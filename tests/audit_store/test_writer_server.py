"""
tests/audit_store/test_writer_server.py
Unit tests for audit_store/writer_server.py (the Audit Writer socket server).

Covers: caller authentication against the allow-list with an injected peer reader,
`queue_full` on a saturated queue, acknowledgment only after commit, the identity
override of a client-stamped hash, refusal states of the store, typed protocol
refusals, and that only the worker thread touches the store (REQ-003, AC-3, AC-4).
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import shutil
import sqlite3
import tempfile
import threading
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any

import pytest
from audit_store import ipc_protocol as proto
from audit_store import writer_server as mod
from audit_store.events import AuditEvent
from audit_store.identity import AuditStoreIdentityError, marker_path
from audit_store.store import AuditStore
from audit_store.writer_config import WriterConfig

STREAM = "instance-a"


def _event(n: int = 1, **overrides: object) -> AuditEvent:
    base: dict[str, object] = {
        "event_id": f"0198f3a6-0000-7000-8000-{n:012d}",
        "event_type": "turn_start",
        "outcome": "ok",
        "service": "agent",
        "service_instance_id": STREAM,
        "stream_id": STREAM,
    }
    base.update(overrides)
    return AuditEvent(**base)  # type: ignore[arg-type] — dict unpacking


@pytest.fixture()
def workdir() -> Iterator[Path]:
    """A short directory: Unix socket paths are limited to about 100 characters."""
    path = Path(tempfile.mkdtemp(prefix="aw-", dir="/tmp"))
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def _config(workdir: Path, **overrides: Any) -> WriterConfig:
    values: dict[str, Any] = {
        "store_path": str(workdir / "audit.sqlite"),
        "request_timeout_seconds": 3.0,
    }
    values.update(overrides)
    return WriterConfig(**values)


async def _call(path: str, payload: dict[str, Any]) -> dict[str, Any]:
    reader, writer = await asyncio.open_unix_connection(path)
    try:
        writer.write(proto.encode_frame(payload))
        await writer.drain()
        return await proto.read_frame(reader)
    finally:
        writer.close()


def _append_payload(event: AuditEvent) -> dict[str, Any]:
    return {"kind": proto.KIND_APPEND, **proto.event_to_payload(event)}


@pytest.fixture()
async def server(workdir: Path) -> AsyncIterator[mod.AuditWriterServer]:
    instance = mod.AuditWriterServer(_config(workdir), str(workdir / "w.sock"))
    await instance.start()
    try:
        yield instance
    finally:
        await instance.stop()


def _socket(workdir: Path) -> str:
    return str(workdir / "w.sock")


def _rows(workdir: Path) -> list[sqlite3.Row]:
    conn = sqlite3.connect(f"file:{workdir / 'audit.sqlite'}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute("SELECT * FROM audit_events").fetchall()
    finally:
        conn.close()


class TestAuthentication:
    async def test_hello_returns_the_derived_identity(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        reply = await _call(_socket(workdir), {"kind": proto.KIND_HELLO})
        assert reply["ok"] is True
        assert reply["identity"] == f"uid:{os.geteuid()}"

    async def test_peer_not_on_the_allow_list_is_refused(self, workdir: Path) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir, allowed_uids=(os.geteuid(),)),
            _socket(workdir),
            peer_reader=lambda sock: os.geteuid() + 1,
        )
        await instance.start()
        try:
            reply = await _call(_socket(workdir), _append_payload(_event()))
            assert reply == {"ok": False, "error": proto.ERR_UNAUTHORIZED}
            assert _rows(workdir) == []
        finally:
            await instance.stop()

    async def test_peer_on_the_allow_list_is_served(self, workdir: Path) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir, allowed_uids=(4242,)),
            _socket(workdir),
            peer_reader=lambda sock: 4242,
        )
        await instance.start()
        try:
            reply = await _call(_socket(workdir), {"kind": proto.KIND_HELLO})
            assert reply["identity"] == "uid:4242"
        finally:
            await instance.stop()


class TestAppend:
    async def test_acknowledged_event_is_committed(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        reply = await _call(_socket(workdir), _append_payload(_event()))
        assert reply["ok"] is True
        rows = _rows(workdir)
        assert len(rows) == 1
        assert rows[0]["record_hash"] == reply["record_hash"]

    async def test_client_stamped_identity_is_replaced(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        forged = _event(actor_id_hash="f" * 64)
        reply = await _call(_socket(workdir), _append_payload(forged))
        assert reply["ok"] is True
        expected = hashlib.sha256(f"uid:{os.geteuid()}".encode()).hexdigest()
        assert _rows(workdir)[0]["actor_id_hash"] == expected

    async def test_invalid_event_is_refused_and_not_stored(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        reply = await _call(_socket(workdir), _append_payload(_event(outcome="bogus")))
        assert reply == {"ok": False, "error": proto.ERR_INVALID_EVENT}
        assert _rows(workdir) == []

    async def test_unknown_kind_is_a_bad_request(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        reply = await _call(_socket(workdir), {"kind": "delete"})
        assert reply == {"ok": False, "error": proto.ERR_BAD_REQUEST}

    async def test_unknown_event_field_is_a_bad_request(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        payload = _append_payload(_event())
        payload["extra"] = "x"
        reply = await _call(_socket(workdir), payload)
        assert reply == {"ok": False, "error": proto.ERR_BAD_REQUEST}

    async def test_oversized_frame_is_refused(self, workdir: Path) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir, max_frame_bytes=64), _socket(workdir)
        )
        await instance.start()
        try:
            reader, writer = await asyncio.open_unix_connection(_socket(workdir))
            writer.write(proto.encode_frame({"kind": "hello", "pad": "x" * 500}, 4096))
            await writer.drain()
            reply = await proto.read_frame(reader)
            writer.close()
            assert reply == {"ok": False, "error": proto.ERR_FRAME_TOO_LARGE}
        finally:
            await instance.stop()

    async def test_status_reports_store_and_queue(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        reply = await _call(_socket(workdir), {"kind": proto.KIND_STATUS})
        assert reply["ok"] is True
        assert reply["store_open"] is True
        assert reply["queue_depth"] == 0
        assert reply["protocol_version"] == proto.PROTOCOL_VERSION


class _GatedStore(AuditStore):
    """A store whose append blocks until released, to saturate the queue."""

    started = threading.Event()
    gate = threading.Event()
    threads: set[int] = set()

    def __init__(self, db_path: str) -> None:
        type(self).threads.add(threading.get_ident())
        super().__init__(db_path)

    def append(self, event: AuditEvent) -> str:
        type(self).threads.add(threading.get_ident())
        type(self).started.set()
        type(self).gate.wait(timeout=10)
        return super().append(event)


class TestQueueAndThreading:
    async def test_full_queue_answers_queue_full_then_drains(
        self, workdir: Path
    ) -> None:
        _GatedStore.started.clear()
        _GatedStore.gate.clear()
        instance = mod.AuditWriterServer(
            _config(workdir, queue_bound=1),
            _socket(workdir),
            store_factory=_GatedStore,
        )
        await instance.start()
        try:
            first = asyncio.create_task(
                _call(_socket(workdir), _append_payload(_event(1)))
            )
            await asyncio.get_running_loop().run_in_executor(
                None, _GatedStore.started.wait, 5
            )
            second = asyncio.create_task(
                _call(_socket(workdir), _append_payload(_event(2)))
            )
            for _ in range(100):
                if instance.status_snapshot()["queue_depth"] == 1:
                    break
                await asyncio.sleep(0.02)
            refused = await _call(_socket(workdir), _append_payload(_event(3)))
            assert refused == {"ok": False, "error": proto.ERR_QUEUE_FULL}
            _GatedStore.gate.set()
            assert (await first)["ok"] is True
            assert (await second)["ok"] is True
            assert len(_rows(workdir)) == 2
        finally:
            _GatedStore.gate.set()
            await instance.stop()

    async def test_only_the_worker_thread_touches_the_store(
        self, workdir: Path
    ) -> None:
        _GatedStore.threads.clear()
        _GatedStore.started.clear()
        _GatedStore.gate.set()
        instance = mod.AuditWriterServer(
            _config(workdir), _socket(workdir), store_factory=_GatedStore
        )
        await instance.start()
        try:
            for n in range(3):
                reply = await _call(_socket(workdir), _append_payload(_event(n + 1)))
                assert reply["ok"] is True
        finally:
            await instance.stop()
        assert len(_GatedStore.threads) == 1
        assert threading.get_ident() not in _GatedStore.threads

    async def test_stop_drains_the_queue(self, workdir: Path) -> None:
        instance = mod.AuditWriterServer(_config(workdir), _socket(workdir))
        await instance.start()
        for n in range(5):
            assert (await _call(_socket(workdir), _append_payload(_event(n + 1))))["ok"]
        await instance.stop()
        assert len(_rows(workdir)) == 5


class TestShutdown:
    async def test_stop_completes_while_a_client_holds_its_connection(
        self, workdir: Path
    ) -> None:
        instance = mod.AuditWriterServer(_config(workdir), _socket(workdir))
        await instance.start()
        reader, writer = await asyncio.open_unix_connection(_socket(workdir))
        writer.write(proto.encode_frame(_append_payload(_event())))
        await writer.drain()
        assert (await proto.read_frame(reader))["ok"] is True
        # The client keeps the connection open: stop must still return.
        await asyncio.wait_for(instance.stop(), timeout=5)
        writer.close()
        assert len(_rows(workdir)) == 1


class TestRefusedStore:
    async def test_corrupt_store_stops_start_with_the_typed_state(
        self, workdir: Path
    ) -> None:
        store = AuditStore(str(workdir / "audit.sqlite"))
        store.close()
        marker_path(str(workdir / "audit.sqlite")).unlink()
        instance = mod.AuditWriterServer(_config(workdir), _socket(workdir))
        with pytest.raises(AuditStoreIdentityError):
            await instance.start()
        assert not (workdir / "w.sock").exists()

    async def test_missing_store_with_marker_is_not_recreated(
        self, workdir: Path
    ) -> None:
        db = workdir / "audit.sqlite"
        AuditStore(str(db)).close()
        for suffix in ("", "-wal", "-shm"):
            Path(str(db) + suffix).unlink(missing_ok=True)
        instance = mod.AuditWriterServer(_config(workdir), _socket(workdir))
        with pytest.raises(AuditStoreIdentityError) as exc:
            await instance.start()
        assert exc.value.state == "lost"
        assert not db.exists()


class _FailingStore(AuditStore):
    """A store whose append always fails, to prove a store failure is a typed refusal."""

    def append(self, event: AuditEvent) -> str:
        raise RuntimeError("disk full")


class TestFailuresAreTyped:
    async def test_store_failure_is_a_store_refusal_not_a_hang(
        self, workdir: Path
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir), _socket(workdir), store_factory=_FailingStore
        )
        await instance.start()
        try:
            reply = await _call(_socket(workdir), _append_payload(_event()))
            assert reply == {"ok": False, "error": proto.ERR_STORE_REFUSED}
        finally:
            await instance.stop()

    async def test_unreadable_peer_credentials_close_the_connection(
        self, workdir: Path
    ) -> None:
        def broken(sock: Any) -> int:
            raise OSError("no credentials")

        instance = mod.AuditWriterServer(
            _config(workdir), _socket(workdir), peer_reader=broken
        )
        await instance.start()
        try:
            reader, writer = await asyncio.open_unix_connection(_socket(workdir))
            writer.write(proto.encode_frame({"kind": proto.KIND_HELLO}))
            await writer.drain()
            with pytest.raises((proto.ProtocolError, ConnectionError)):
                await proto.read_frame(reader)
            writer.close()
        finally:
            await instance.stop()

    async def test_garbage_frame_is_a_bad_request(self, workdir: Path) -> None:
        instance = mod.AuditWriterServer(_config(workdir), _socket(workdir))
        await instance.start()
        try:
            reader, writer = await asyncio.open_unix_connection(_socket(workdir))
            body = b"not json"
            writer.write(len(body).to_bytes(4, "big") + body)
            await writer.drain()
            reply = await proto.read_frame(reader)
            writer.close()
            assert reply == {"ok": False, "error": proto.ERR_BAD_REQUEST}
        finally:
            await instance.stop()

    def test_peer_uid_reads_the_kernel_credentials(self) -> None:
        import socket as socket_mod

        left, right = socket_mod.socketpair()
        try:
            assert mod.peer_uid(left) == os.geteuid()
        finally:
            left.close()
            right.close()
