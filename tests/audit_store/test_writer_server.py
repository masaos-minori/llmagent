"""
tests/audit_store/test_writer_server.py
Unit tests for audit_store/writer_server.py (the Audit Writer socket server).

Covers: caller authentication against the allow-list with an injected peer reader,
`queue_full` on a saturated queue, acknowledgment only after commit, the identity
override of a client-stamped hash, refusal states of the store, typed protocol
refusals, that only the worker thread touches the store, the capacity state and readings
in `status`, an intent append refused with `capacity_critical` while its completion
record is still written, `queue_full` still winning at critical, a persisted resend
acknowledged with `persisted` true, a running-job timeout answered `append_unknown` and
an abandoned-job timeout answered `store_refused`, the first reading being
taken before the socket accepts, the maintenance socket serving only its own kinds, the
maintenance allow-list, its error replies, the startup verification refusing before
serving, and that the same worker owns both connections (REQ-002, REQ-003, REQ-004,
REQ-005; AC-1, AC-2, AC-3, AC-4, AC-5). The routing of `query`, `export` and `backup` to
their modules, the refusal of those kinds on the runtime socket, and the configured
maintenance frame limit in both directions while the runtime limit stays its own are covered by
`TestMaintenanceSocket` (implementation procedure 18).
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import threading
import time
from collections.abc import AsyncIterator, Iterator
from concurrent.futures import Future
from pathlib import Path
from typing import Any, cast

import pytest
from audit_store import capacity, integrity
from audit_store import ipc_protocol as proto
from audit_store import maintenance_backup as mb
from audit_store import maintenance_protocol as mp
from audit_store import writer_server as mod
from audit_store.events import AuditEvent
from audit_store.identity import AuditStoreIdentityError, marker_path
from audit_store.maintenance_store import MaintenanceStore
from audit_store.store import AuditStore
from audit_store.writer_config import WriterConfig
from shared.capacity_metrics import CapacityLevel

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
    return AuditEvent(**cast("dict[str, Any]", base))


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


def _maintenance_socket(workdir: Path) -> str:
    """The default maintenance path of a server bound to the runtime socket."""
    return str(workdir / f"w.sock{mod.MAINTENANCE_SOCKET_SUFFIX}")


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

    async def test_resend_of_a_committed_event_is_acknowledged_as_persisted(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        # The store recognizes the resend and the Writer acknowledges it as
        # persisted, with no second row (REQ-003, AC-3).
        payload = _append_payload(_event())
        first = await _call(_socket(workdir), payload)
        assert first["ok"] is True
        second = await _call(_socket(workdir), payload)
        assert second == {
            "ok": True,
            "record_hash": first["record_hash"],
            "persisted": True,
        }
        assert len(_rows(workdir)) == 1

    async def test_status_reports_store_and_queue(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        reply = await _call(_socket(workdir), {"kind": proto.KIND_STATUS})
        assert reply["ok"] is True
        assert reply["store_open"] is True
        assert reply["queue_depth"] == 0
        assert reply["protocol_version"] == proto.PROTOCOL_VERSION


class _GatedStore(AuditStore):
    """A store whose append blocks until released, to saturate the queue.

    The gate state lives on the class object, so a test takes a fresh subclass from the
    `gated_store` fixture: no event or thread set is shared between tests of one worker.
    """

    started: threading.Event
    gate: threading.Event
    finished: threading.Event
    threads: set[int]

    def __init__(self, db_path: str) -> None:
        type(self).threads.add(threading.get_ident())
        super().__init__(db_path)

    def append(self, event: AuditEvent) -> str:
        type(self).threads.add(threading.get_ident())
        type(self).started.set()
        type(self).gate.wait(timeout=10)
        record_hash = super().append(event)
        type(self).finished.set()
        return record_hash


class _FirstGateStore(_GatedStore):
    """Blocks only the first append, so a running job can outlive its requester."""

    def append(self, event: AuditEvent) -> str:
        if not type(self).started.is_set():
            type(self).threads.add(threading.get_ident())
            type(self).started.set()
            type(self).gate.wait(timeout=10)
            record_hash = AuditStore.append(self, event)
            type(self).finished.set()
            return record_hash
        return super().append(event)


def _fresh_gated(base: type[_GatedStore]) -> type[_GatedStore]:
    """A subclass of `base` that owns its own gate events and thread set."""
    return type(
        f"Fresh{base.__name__}",
        (base,),
        {
            "started": threading.Event(),
            "gate": threading.Event(),
            "finished": threading.Event(),
            "threads": set(),
        },
    )


@pytest.fixture
def gated_store() -> type[_GatedStore]:
    return _fresh_gated(_GatedStore)


@pytest.fixture
def first_gate_store() -> type[_GatedStore]:
    return _fresh_gated(_FirstGateStore)


class TestGatedStoreIsolation:
    def test_a_fresh_gated_store_starts_in_the_entry_state(
        self, gated_store: type[_GatedStore]
    ) -> None:
        assert not gated_store.started.is_set()
        assert not gated_store.gate.is_set()
        assert not gated_store.finished.is_set()
        assert gated_store.threads == set()
        gated_store.started.set()
        gated_store.gate.set()
        gated_store.finished.set()
        gated_store.threads.add(1)
        other = _fresh_gated(_GatedStore)
        assert not other.started.is_set()
        assert not other.gate.is_set()
        assert not other.finished.is_set()
        assert other.threads == set()
        assert other.started is not gated_store.started
        assert other.gate is not gated_store.gate
        assert other.finished is not gated_store.finished
        assert other.threads is not gated_store.threads


class TestQueueAndThreading:
    async def test_full_queue_answers_queue_full_then_drains(
        self, workdir: Path, gated_store: type[_GatedStore]
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir, queue_bound=1),
            _socket(workdir),
            store_factory=gated_store,
        )
        await instance.start()
        try:
            first = asyncio.create_task(
                _call(_socket(workdir), _append_payload(_event(1)))
            )
            await asyncio.get_running_loop().run_in_executor(
                None, gated_store.started.wait, 5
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
            gated_store.gate.set()
            assert (await first)["ok"] is True
            assert (await second)["ok"] is True
            assert len(_rows(workdir)) == 2
        finally:
            gated_store.gate.set()
            await instance.stop()

    async def test_timeout_of_a_running_job_answers_unknown(
        self, workdir: Path, first_gate_store: type[_GatedStore]
    ) -> None:
        # The requester gave up while the job was already running, so the record
        # may still appear (REQ-003, AC-4).
        instance = mod.AuditWriterServer(
            _config(workdir, request_timeout_seconds=1.0),
            _socket(workdir),
            store_factory=first_gate_store,
        )
        await instance.start()
        try:
            reply = await _call(_socket(workdir), _append_payload(_event(1)))
            assert reply == {"ok": False, "error": proto.ERR_APPEND_UNKNOWN}
            first_gate_store.gate.set()
            for _ in range(100):
                if len(_rows(workdir)) == 1:
                    break
                await asyncio.sleep(0.02)
            assert len(_rows(workdir)) == 1
        finally:
            first_gate_store.gate.set()
            await instance.stop()

    async def test_timeout_of_an_abandoned_job_answers_store_refused(
        self, workdir: Path, first_gate_store: type[_GatedStore]
    ) -> None:
        # A job the worker never started is never written, so the refusal stays
        # `store_refused` (REQ-003, AC-4). The blocked job is put on the queue
        # directly, so the worker stays occupied and cannot start the timed-out one.
        instance = mod.AuditWriterServer(
            _config(workdir, queue_bound=2, request_timeout_seconds=1.0),
            _socket(workdir),
            store_factory=first_gate_store,
        )
        await instance.start()
        try:
            blocking = mod._Request(event=_event(1), future=Future())
            instance._queue.put(blocking)
            reply = await _call(_socket(workdir), _append_payload(_event(2)))
            assert reply == {"ok": False, "error": proto.ERR_STORE_REFUSED}
            # UNK-03: the timed-out job was still unstarted, so its future is cancelled.
            abandoned = instance._queue.get_nowait()
            assert isinstance(abandoned, mod._Request)
            assert abandoned.future.cancelled() is True
            first_gate_store.gate.set()
            assert blocking.future.result(timeout=5) is not None
        finally:
            first_gate_store.gate.set()
            await instance.stop()

    async def test_timeout_of_a_running_maintenance_job_answers_unknown(
        self, workdir: Path
    ) -> None:
        # A started job keeps running, so it must not be reported as refused.
        instance = mod.AuditWriterServer(
            _config(workdir, request_timeout_seconds=0.3), _socket(workdir)
        )
        gate = threading.Event()

        def slow(*_: object) -> dict[str, Any]:
            gate.wait(timeout=10)
            return proto.ok_reply()

        setattr(instance, "_execute", slow)  # the test replaces the method to delay it
        await instance.start()
        try:
            reply = await _call(
                _maintenance_socket(workdir),
                {"kind": mp.KIND_VERIFY, "arguments": {}},
            )
            assert reply == {"ok": False, "error": proto.ERR_APPEND_UNKNOWN}
        finally:
            gate.set()
            await instance.stop()

    async def test_timeout_of_an_unstarted_maintenance_job_answers_store_refused(
        self, workdir: Path, first_gate_store: type[_GatedStore]
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir, request_timeout_seconds=0.3),
            _socket(workdir),
            store_factory=first_gate_store,
        )
        await instance.start()
        try:
            instance._queue.put(mod._Request(event=_event(1), future=Future()))
            reply = await _call(
                _maintenance_socket(workdir),
                {"kind": mp.KIND_VERIFY, "arguments": {}},
            )
            assert reply == {"ok": False, "error": proto.ERR_STORE_REFUSED}
            queued = cast("mod._Request", instance._queue.get_nowait())
            assert queued.future.cancelled() is True
        finally:
            first_gate_store.gate.set()
            await instance.stop()

    async def test_only_the_worker_thread_touches_the_store(
        self, workdir: Path, gated_store: type[_GatedStore]
    ) -> None:
        gated_store.gate.set()
        instance = mod.AuditWriterServer(
            _config(workdir), _socket(workdir), store_factory=gated_store
        )
        await instance.start()
        try:
            for n in range(3):
                reply = await _call(_socket(workdir), _append_payload(_event(n + 1)))
                assert reply["ok"] is True
        finally:
            await instance.stop()
        assert len(gated_store.threads) == 1
        assert threading.get_ident() not in gated_store.threads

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
    async def test_store_failure_is_logged_without_event_content(
        self, workdir: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir), _socket(workdir), store_factory=_FailingStore
        )
        await instance.start()
        try:
            with caplog.at_level("ERROR", logger=mod.__name__):
                await _call(
                    _socket(workdir),
                    _append_payload(_event(tool_name="secret-tool")),
                )
        finally:
            await instance.stop()

        records = [r for r in caplog.records if r.name == mod.__name__]
        assert [r.getMessage() for r in records] == [
            "audit store append failed: RuntimeError "
        ]
        assert "secret-tool" not in caplog.text

    async def test_failure_after_the_request_timed_out_is_logged(
        self, workdir: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        release = threading.Event()

        class _LateFailingStore(AuditStore):
            def append(self, event: AuditEvent) -> str:
                release.wait(5)
                raise RuntimeError("disk full")

        instance = mod.AuditWriterServer(
            _config(workdir, request_timeout_seconds=0.1),
            _socket(workdir),
            store_factory=_LateFailingStore,
        )
        await instance.start()
        with caplog.at_level("ERROR", logger=mod.__name__):
            try:
                reply = await _call(_socket(workdir), _append_payload(_event()))
            finally:
                release.set()
                await instance.stop()

        assert reply == {"ok": False, "error": proto.ERR_APPEND_UNKNOWN}
        assert "audit store append failed: RuntimeError" in caplog.text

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


# Thresholds that classify a store file of any size as critical, so the published state is
# deterministic without writing a large file; the free-disk pair sits far below any real
# filesystem so only the store size decides here.
CRITICAL_THRESHOLDS = capacity.Thresholds(
    store_size_warning_mb=0.000001,
    store_size_critical_mb=0.000001,
    wal_size_warning_mb=0.000001,
    wal_size_critical_mb=0.000001,
    free_disk_warning_mb=0.000001,
    free_disk_critical_mb=0.0000005,
)

# The same measures with limits no test file can reach, so a reading classifies as healthy.
HEALTHY_THRESHOLDS = capacity.Thresholds(
    store_size_warning_mb=1_000_000.0,
    store_size_critical_mb=1_000_001.0,
    wal_size_warning_mb=1_000_000.0,
    wal_size_critical_mb=1_000_001.0,
    free_disk_warning_mb=1.0,
    free_disk_critical_mb=0.5,
)

_INTENT = {"event_type": "tool_exec", "outcome": "allowed"}
_COMPLETION = {"event_type": "tool_exec", "outcome": "ok"}


async def _published_reading(
    instance: mod.AuditWriterServer, key: str, expected: object
) -> dict[str, Any]:
    """Wait for the sampler to publish a reading in which `key` reaches `expected`.

    The handler and the worker only increment counters; the published reading changes at the
    next interval, so a test that asserts a counter has to wait for the interval (AC-1).
    """
    snapshot = instance.status_snapshot()
    for _ in range(100):
        snapshot = instance.status_snapshot()
        if snapshot["readings"][key] == expected:
            return snapshot
        await asyncio.sleep(0.05)
    return snapshot


class TestCapacityState:
    async def test_the_first_reading_is_taken_before_the_socket_accepts(
        self, workdir: Path
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir), _socket(workdir), thresholds=HEALTHY_THRESHOLDS
        )
        await instance.start()
        try:
            # Nothing has been requested over the socket yet, so the reply is not empty.
            snapshot = instance.status_snapshot()
            assert snapshot["capacity_state"] == CapacityLevel.OK
            assert snapshot["readings"]["store_size_mb"] > 0.0
        finally:
            await instance.stop()

    async def test_status_reports_state_and_readings(self, workdir: Path) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir), _socket(workdir), thresholds=HEALTHY_THRESHOLDS
        )
        await instance.start()
        try:
            reply = await _call(_socket(workdir), {"kind": proto.KIND_STATUS})
            assert reply["capacity_state"] == CapacityLevel.OK
            readings = reply["readings"]
            assert readings["free_disk_mb"] > 0.0
            assert readings["queue_depth"] == 0
            # AC-5: the readings carry sizes and counts only, never a path or an identity.
            assert set(readings) == {
                "store_size_mb",
                "wal_size_mb",
                "free_disk_mb",
                "queue_depth",
                "last_commit_time",
                "p50_ms",
                "p95_ms",
                "p99_ms",
                "timeout_count",
                "busy_count",
            }
            assert all(not isinstance(value, str) for value in readings.values())
        finally:
            await instance.stop()

    async def test_leaving_critical_takes_two_consecutive_normal_samples(
        self, workdir: Path
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir), _socket(workdir), thresholds=CRITICAL_THRESHOLDS
        )
        await instance.start()
        try:
            state = instance.status_snapshot
            assert state()["capacity_state"] == CapacityLevel.CRITICAL
            instance._thresholds = HEALTHY_THRESHOLDS
            await asyncio.to_thread(instance._sample)
            assert state()["capacity_state"] == CapacityLevel.CRITICAL
            await asyncio.to_thread(instance._sample)
            assert state()["capacity_state"] == CapacityLevel.OK
        finally:
            await instance.stop()

    async def test_a_non_normal_sample_resets_the_recovery_count(
        self, workdir: Path
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir), _socket(workdir), thresholds=CRITICAL_THRESHOLDS
        )
        await instance.start()
        try:
            state = instance.status_snapshot
            instance._thresholds = HEALTHY_THRESHOLDS
            await asyncio.to_thread(instance._sample)
            instance._thresholds = CRITICAL_THRESHOLDS
            await asyncio.to_thread(instance._sample)
            instance._thresholds = HEALTHY_THRESHOLDS
            await asyncio.to_thread(instance._sample)
            assert state()["capacity_state"] == CapacityLevel.CRITICAL
            await asyncio.to_thread(instance._sample)
            assert state()["capacity_state"] == CapacityLevel.OK
        finally:
            await instance.stop()

    async def test_status_reports_the_published_reading_not_a_new_sample(
        self, workdir: Path
    ) -> None:
        window = capacity.Window()
        instance = mod.AuditWriterServer(
            _config(workdir, sampling_interval_seconds=0.2),
            _socket(workdir),
            thresholds=HEALTHY_THRESHOLDS,
            window=window,
        )
        await instance.start()
        try:
            reply = await _call(_socket(workdir), {"kind": proto.KIND_STATUS})
            assert reply["readings"]["p50_ms"] is None
            # The sampler task publishes a new reading at the interval; `status` only reads it.
            window.add(7.0)
            snapshot = await _published_reading(instance, "p50_ms", 7.0)
            assert snapshot["readings"]["p50_ms"] == 7.0
        finally:
            await instance.stop()

    async def test_the_counters_and_the_commit_time_reach_the_published_reading(
        self, workdir: Path, gated_store: type[_GatedStore]
    ) -> None:
        """The handler increments a counter and the worker records the commit, so `status`
        reports both at the next interval (AC-1)."""
        instance = mod.AuditWriterServer(
            _config(
                workdir, request_timeout_seconds=0.5, sampling_interval_seconds=0.2
            ),
            _socket(workdir),
            store_factory=gated_store,
            thresholds=HEALTHY_THRESHOLDS,
        )
        await instance.start()
        try:
            # The store is gated, so the handler times out before the commit happens.
            refused = await _call(
                _socket(workdir), _append_payload(_event(1, **_COMPLETION))
            )
            assert refused == {"ok": False, "error": proto.ERR_APPEND_UNKNOWN}
            snapshot = await _published_reading(instance, "timeout_count", 1)
            assert snapshot["readings"]["p50_ms"] is None
            gated_store.gate.set()
            # The released first job commits before the second append is sent, so the
            # second request's budget covers one commit, not two.
            await asyncio.get_running_loop().run_in_executor(
                None, gated_store.finished.wait, 5
            )
            reply = await _call(
                _socket(workdir), _append_payload(_event(2, **_COMPLETION))
            )
            assert reply["ok"] is True
            # The commit time and the latency of the committed request reach the reply at
            # the next interval, both published by the sampler.
            snapshot = instance.status_snapshot()
            for _ in range(100):
                snapshot = instance.status_snapshot()
                if snapshot["readings"]["last_commit_time"] is not None:
                    break
                await asyncio.sleep(0.05)
            assert snapshot["readings"]["last_commit_time"] is not None
            assert snapshot["readings"]["p50_ms"] is not None
        finally:
            gated_store.gate.set()
            await instance.stop()

    async def test_an_intent_append_is_refused_at_critical_while_its_completion_is_written(
        self, workdir: Path
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir), _socket(workdir), thresholds=CRITICAL_THRESHOLDS
        )
        await instance.start()
        try:
            assert (
                instance.status_snapshot()["capacity_state"] == CapacityLevel.CRITICAL
            )
            refused = await _call(
                _socket(workdir), _append_payload(_event(1, **_INTENT))
            )
            assert refused == {"ok": False, "error": proto.ERR_CAPACITY_CRITICAL}
            written = await _call(
                _socket(workdir), _append_payload(_event(2, **_COMPLETION))
            )
            assert written["ok"] is True
            assert [row["outcome"] for row in _rows(workdir)] == ["ok"]
        finally:
            await instance.stop()

    async def test_a_full_queue_still_answers_queue_full_at_critical(
        self, workdir: Path, gated_store: type[_GatedStore]
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir, queue_bound=1),
            _socket(workdir),
            store_factory=gated_store,
            thresholds=CRITICAL_THRESHOLDS,
        )
        await instance.start()
        try:
            assert (
                instance.status_snapshot()["capacity_state"] == CapacityLevel.CRITICAL
            )
            first = asyncio.create_task(
                _call(_socket(workdir), _append_payload(_event(1, **_COMPLETION)))
            )
            await asyncio.get_running_loop().run_in_executor(
                None, gated_store.started.wait, 5
            )
            second = asyncio.create_task(
                _call(_socket(workdir), _append_payload(_event(2, **_COMPLETION)))
            )
            for _ in range(100):
                if instance.status_snapshot()["queue_depth"] == 1:
                    break
                await asyncio.sleep(0.02)
            # REQ-003: a saturated queue keeps its own reply even at critical.
            refused = await _call(
                _socket(workdir), _append_payload(_event(3, **_INTENT))
            )
            assert refused == {"ok": False, "error": proto.ERR_QUEUE_FULL}
            gated_store.gate.set()
            assert (await first)["ok"] is True
            assert (await second)["ok"] is True
            assert len(_rows(workdir)) == 2
        finally:
            gated_store.gate.set()
            await instance.stop()


class _TrackingMaintenance(MaintenanceStore):
    """A maintenance connection that records the thread that opened it."""

    threads: set[int] = set()

    def __init__(self, db_path: str) -> None:
        type(self).threads.add(threading.get_ident())
        super().__init__(db_path)


class _FailingMaintenance(MaintenanceStore):
    """A maintenance connection that fails when asked to run a job, not when opened.

    The startup window reads the connection before serving, so the failure is raised only
    after that first read: otherwise `start()` reports it instead of the request.
    """

    reads = 0

    @property
    def connection(self) -> sqlite3.Connection:
        type(self).reads += 1
        if type(self).reads == 1:
            return super().connection
        raise RuntimeError("maintenance connection lost")


class TestUnauthorizedOrdering:
    async def test_a_bad_frame_from_an_unauthorized_peer_is_a_framing_error(
        self, workdir: Path
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir, allowed_uids=(os.geteuid(),)),
            _socket(workdir),
            peer_reader=lambda sock: os.geteuid() + 1,
        )
        await instance.start()
        try:
            reader, writer = await asyncio.open_unix_connection(_socket(workdir))
            writer.write(len(b"not json").to_bytes(4, "big") + b"not json")
            await writer.drain()
            reply = await proto.read_frame(reader)
            writer.close()
            assert reply == {"ok": False, "error": proto.ERR_BAD_REQUEST}
        finally:
            await instance.stop()

    async def test_the_maintenance_refusal_does_not_wait_for_a_frame(
        self, workdir: Path
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir, maintenance_allowed_uids=(4242,)), _socket(workdir)
        )
        await instance.start()
        try:
            reader, writer = await asyncio.open_unix_connection(
                _maintenance_socket(workdir)
            )
            reply = await asyncio.wait_for(proto.read_frame(reader), timeout=5)
            writer.close()
            assert reply == {"ok": False, "error": proto.ERR_UNAUTHORIZED}
        finally:
            await instance.stop()


class TestMaintenanceKindSelection:
    def test_an_unrecognized_kind_runs_nothing(self, workdir: Path) -> None:
        instance = mod.AuditWriterServer(_config(workdir), _socket(workdir))
        job = mod._MaintenanceJob(
            request=mp.MaintenanceRequest(kind="unrecognized"),
            job_id="job-1",
            future=Future(),
        )
        with pytest.raises(KeyError):
            instance._execute(
                cast(AuditStore, None), cast(MaintenanceStore, None), job
            )  # the stores are never reached


class TestMaintenanceSocket:
    async def test_a_maintenance_kind_on_the_runtime_socket_is_refused(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        reply = await _call(_socket(workdir), {"kind": mp.KIND_PURGE, "arguments": {}})
        assert reply == {"ok": False, "error": proto.ERR_BAD_REQUEST}

    async def test_append_on_the_maintenance_socket_is_refused(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        reply = await _call(_maintenance_socket(workdir), _append_payload(_event()))
        assert reply == {"ok": False, "error": proto.ERR_BAD_REQUEST}
        assert _rows(workdir) == []

    async def test_a_peer_outside_the_maintenance_allow_list_is_refused(
        self, workdir: Path
    ) -> None:
        # The same peer is served on the runtime socket: the two lists are separate.
        instance = mod.AuditWriterServer(
            _config(workdir, maintenance_allowed_uids=(4242,)), _socket(workdir)
        )
        await instance.start()
        try:
            assert (await _call(_socket(workdir), {"kind": proto.KIND_HELLO}))["ok"]
            assert await _call(
                _maintenance_socket(workdir), {"kind": mp.KIND_VERIFY, "arguments": {}}
            ) == {"ok": False, "error": proto.ERR_UNAUTHORIZED}
        finally:
            await instance.stop()

    async def test_hold_purge_and_release_run_through_the_maintenance_socket(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        assert (await _call(_socket(workdir), _append_payload(_event(1))))["ok"] is True
        assert await _call(
            _maintenance_socket(workdir),
            {"kind": mp.KIND_HOLD, "arguments": {"hold_id": "h1", "scope": "all"}},
        ) == {"ok": True, "kind": "hold", "created": 1}
        # A held row cannot be deleted, so the batch reports it as blocked.
        assert await _call(
            _maintenance_socket(workdir), {"kind": mp.KIND_PURGE, "arguments": {}}
        ) == {
            "ok": True,
            "kind": "purge",
            "deleted": 0,
            "blocked": 1,
            "batches": 1,
            "findings": [],
        }
        assert await _call(
            _maintenance_socket(workdir),
            {"kind": mp.KIND_RELEASE, "arguments": {"hold_id": "h1"}},
        ) == {"ok": True, "kind": "release", "released": 1}
        assert await _call(
            _maintenance_socket(workdir),
            {"kind": mp.KIND_PURGE, "arguments": {"stream_id": STREAM}},
        ) == {
            "ok": True,
            "kind": "purge",
            "deleted": 1,
            "blocked": 0,
            "batches": 1,
            "findings": [],
        }
        # The deleted row is gone; only the two batch events remain.
        stored = [row["event_type"] for row in _rows(workdir)]
        assert stored.count("retention_purged") == 2
        assert "turn_start" not in stored

    async def test_verify_reports_the_chain_through_the_maintenance_socket(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        assert (await _call(_socket(workdir), _append_payload(_event(1))))["ok"] is True
        assert await _call(
            _maintenance_socket(workdir),
            {"kind": mp.KIND_VERIFY, "arguments": {"stream_id": STREAM}},
        ) == {"ok": True, "kind": "verify", "findings": []}

    async def test_the_three_new_kinds_on_the_runtime_socket_are_refused(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        # AC-2: adding kinds to the maintenance vocabulary does not widen the runtime set.
        for kind in (mp.KIND_QUERY, mp.KIND_EXPORT, mp.KIND_BACKUP):
            assert await _call(_socket(workdir), {"kind": kind, "arguments": {}}) == {
                "ok": False,
                "error": proto.ERR_BAD_REQUEST,
            }

    async def test_query_runs_through_the_maintenance_socket(
        self, server: mod.AuditWriterServer, workdir: Path
    ) -> None:
        now = time.time()
        assert (
            await _call(_socket(workdir), _append_payload(_event(1, occurred_at=now)))
        )["ok"] is True
        reply = await _call(
            _maintenance_socket(workdir),
            {
                "kind": mp.KIND_QUERY,
                "arguments": {
                    "period_start": str(now - 60),
                    "period_end": str(now + 60),
                },
            },
        )
        assert reply["ok"] is True and reply["kind"] == "query"
        assert reply["truncated"] is False
        assert [row["stream_id"] for row in reply["rows"]] == [STREAM]
        # The reply row is the projection: the excluded fields are not in it.
        assert set(reply["rows"][0]) == set(mp.QUERY_ROW_FIELDS)

    async def test_export_writes_its_file_and_answers_the_manifest(
        self, workdir: Path
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir, export_dir=str(workdir / "exports")), _socket(workdir)
        )
        await instance.start()
        try:
            now = time.time()
            assert (
                await _call(
                    _socket(workdir), _append_payload(_event(1, occurred_at=now))
                )
            )["ok"] is True
            reply = await _call(
                _maintenance_socket(workdir),
                {
                    "kind": mp.KIND_EXPORT,
                    "arguments": {
                        "period_start": str(now - 60),
                        "period_end": str(now + 60),
                        "format": "jsonl",
                    },
                },
            )
            # The reply is the manifest object, not `rows` (owner decision of 2026-12-08).
            assert reply["ok"] is True and reply["kind"] == "export"
            assert reply["manifest"]["format"] == "jsonl"
            assert reply["manifest"]["rows_returned"] == "1"
            written = list((workdir / "exports").glob("*"))
            assert [path.name for path in written] == [
                f"{reply['manifest']['backup_id']}.jsonl"
            ]
            assert written[0].stat().st_mode & 0o777 == 0o600
            assert len(written[0].read_text(encoding="utf-8").splitlines()) == 1
            assert [row["event_type"] for row in _rows(workdir)] == [
                "turn_start",
                "maintenance_op",
            ]
        finally:
            await instance.stop()

    async def test_backup_answers_its_manifest_through_the_maintenance_socket(
        self, workdir: Path
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir, backup_dir=str(workdir / "backups")), _socket(workdir)
        )
        await instance.start()
        try:
            assert (await _call(_socket(workdir), _append_payload(_event(1))))[
                "ok"
            ] is True
            reply = await _call(
                _maintenance_socket(workdir), {"kind": mp.KIND_BACKUP, "arguments": {}}
            )
            assert reply["ok"] is True and reply["kind"] == "backup"
            manifest = reply["manifest"]
            assert set(manifest) == set(mb.MANIFEST_FIELDS)
            assert manifest["row_count"] == 1
            root = workdir / "backups"
            assert sorted(path.name for path in root.iterdir()) == sorted(
                [
                    f"{manifest['backup_id']}{mb.GENERATION_SUFFIX}",
                    f"{manifest['backup_id']}{mb.MANIFEST_SUFFIX}",
                ]
            )
            assert [row["event_type"] for row in _rows(workdir)] == [
                "turn_start",
                "maintenance_op",
            ]
        finally:
            await instance.stop()

    async def test_resolve_appends_one_record_and_never_runs_a_backup(
        self, workdir: Path
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir, backup_dir=str(workdir / "backups")), _socket(workdir)
        )
        await instance.start()
        try:
            event = _event(1, operation_id="op-1")
            assert (await _call(_socket(workdir), _append_payload(event)))["ok"] is True
            reply = await _call(
                _maintenance_socket(workdir),
                {"kind": mp.KIND_RESOLVE, "arguments": {"operation_id": "op-1"}},
            )
            assert reply == {"ok": True, "kind": "resolve", "resolved": 1}
            rows = _rows(workdir)
            assert [row["event_type"] for row in rows] == [
                "turn_start",
                "maintenance_op",
            ]
            details = json.loads(rows[1]["details_json"])
            assert details["op"] == "resolve"
            assert details["resolved_operation"] == "op-1"
            # The default branch did not run: the root is created here, so a backup run
            # would have written a generation into it.
            root = workdir / "backups"
            root.mkdir()
            assert [path.name for path in root.iterdir()] == []
        finally:
            await instance.stop()

    async def test_resolve_for_an_unknown_operation_is_refused_and_writes_nothing(
        self, workdir: Path
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir, backup_dir=str(workdir / "backups")), _socket(workdir)
        )
        await instance.start()
        try:
            reply = await _call(
                _maintenance_socket(workdir),
                {"kind": mp.KIND_RESOLVE, "arguments": {"operation_id": "no-such-op"}},
            )
            # The refusal is the module's ProtocolError; the dispatch classifies it as a
            # store failure because the audack001 Plan owns the timeout classification here.
            assert reply == {"ok": False, "error": proto.ERR_STORE_REFUSED}
            assert _rows(workdir) == []
            root = workdir / "backups"
            root.mkdir()
            assert [path.name for path in root.iterdir()] == []
        finally:
            await instance.stop()

    async def test_the_maintenance_limit_is_read_on_the_maintenance_socket_only(
        self, workdir: Path
    ) -> None:
        # A frame whose body is between the two configured limits is accepted on the maintenance
        # socket and refused on the runtime socket, so the runtime boundary keeps its own value
        # while the maintenance socket reads up to its configured limit (AC-3).
        instance = mod.AuditWriterServer(
            _config(workdir, max_frame_bytes=64, maintenance_frame_bytes=256),
            _socket(workdir),
        )
        await instance.start()
        try:
            payload = {"kind": mp.KIND_VERIFY, "arguments": {"stream_id": "s" * 80}}
            frame = proto.encode_frame(payload)
            # `encode_frame` prefixes the body length, so the declared size is the frame less 4.
            assert 64 < len(frame) - 4 < 256
            reader, writer = await asyncio.open_unix_connection(
                _maintenance_socket(workdir)
            )
            writer.write(frame)
            await writer.drain()
            reply = await proto.read_frame(reader)
            writer.close()
            assert reply == {"ok": True, "kind": "verify", "findings": []}

            reader, writer = await asyncio.open_unix_connection(_socket(workdir))
            writer.write(frame)
            await writer.drain()
            reply = await proto.read_frame(reader)
            writer.close()
            assert reply == {"ok": False, "error": proto.ERR_FRAME_TOO_LARGE}
        finally:
            await instance.stop()

    async def test_a_reply_above_the_runtime_limit_is_sent_on_the_maintenance_socket(
        self, workdir: Path
    ) -> None:
        # The reply is encoded with the limit of the socket it is written to, so a reply that is
        # inside the maintenance limit and above the runtime limit is delivered on the maintenance
        # socket (REQ-003, AC-3). Before the fix the handler raised on the send side and the
        # connection closed inside the frame.
        instance = mod.AuditWriterServer(
            _config(workdir, max_frame_bytes=1024, maintenance_frame_bytes=4096),
            _socket(workdir),
        )
        await instance.start()
        try:
            padded = {
                "occurred_at": time.time(),
                "tool_name": "t" * 120,
                "session_id": "s" * 64,
                "actor_id_hash": "a" * 64,
            }
            for seq in (1, 2, 3):
                assert (
                    await _call(
                        _socket(workdir), _append_payload(_event(seq, **padded))
                    )
                )["ok"]
            request = {
                "kind": mp.KIND_QUERY,
                "arguments": {
                    "period_start": str(time.time() - 60.0),
                    "period_end": str(time.time() + 60.0),
                },
            }
            # Every request stays inside the runtime limit, so only the reply needs the
            # maintenance limit.
            assert len(proto.encode_frame(request, 4096)) - 4 < 1024
            reader, writer = await asyncio.open_unix_connection(
                _maintenance_socket(workdir)
            )
            writer.write(proto.encode_frame(request, 4096))
            await writer.drain()
            reply = await proto.read_frame(reader, 4096)
            writer.close()
            assert reply["ok"] is True
            assert len(reply["rows"]) == 3
            assert len(proto.encode_frame(reply, 4096)) - 4 > 1024
        finally:
            await instance.stop()

    async def test_unreadable_peer_credentials_close_the_maintenance_connection(
        self, workdir: Path
    ) -> None:
        def broken(sock: Any) -> int:
            raise OSError("no credentials")

        instance = mod.AuditWriterServer(
            _config(workdir), _socket(workdir), peer_reader=broken
        )
        await instance.start()
        try:
            reader, writer = await asyncio.open_unix_connection(
                _maintenance_socket(workdir)
            )
            writer.write(proto.encode_frame({"kind": mp.KIND_VERIFY, "arguments": {}}))
            await writer.drain()
            with pytest.raises((proto.ProtocolError, ConnectionError)):
                await proto.read_frame(reader)
            writer.close()
        finally:
            await instance.stop()

    async def test_oversized_frame_on_the_maintenance_socket_is_refused(
        self, workdir: Path
    ) -> None:
        # The limit is above the size of an error reply, so the refusal itself can be sent.
        # The maintenance socket is read with its own configured limit, so the refusal needs the
        # maintenance limit set, not the runtime one (`rules/toolchain.md` finding of 2026-12-08).
        instance = mod.AuditWriterServer(
            _config(workdir, maintenance_frame_bytes=64), _socket(workdir)
        )
        await instance.start()
        try:
            reader, writer = await asyncio.open_unix_connection(
                _maintenance_socket(workdir)
            )
            body = proto.encode_frame(
                {"kind": mp.KIND_VERIFY, "arguments": {"stream_id": "s" * 80}}
            )
            assert len(body) > 64
            writer.write(len(body).to_bytes(4, "big") + body)
            await writer.drain()
            reply = await proto.read_frame(reader)
            writer.close()
            assert reply == {"ok": False, "error": proto.ERR_FRAME_TOO_LARGE}
        finally:
            await instance.stop()

    async def test_garbage_frame_on_the_maintenance_socket_is_a_bad_request(
        self, workdir: Path
    ) -> None:
        instance = mod.AuditWriterServer(_config(workdir), _socket(workdir))
        await instance.start()
        try:
            reader, writer = await asyncio.open_unix_connection(
                _maintenance_socket(workdir)
            )
            body = b"not json"
            writer.write(len(body).to_bytes(4, "big") + body)
            await writer.drain()
            reply = await proto.read_frame(reader)
            writer.close()
            assert reply == {"ok": False, "error": proto.ERR_BAD_REQUEST}
        finally:
            await instance.stop()

    async def test_maintenance_store_failure_is_a_store_refusal(
        self, workdir: Path
    ) -> None:
        _FailingMaintenance.reads = 0
        instance = mod.AuditWriterServer(
            _config(workdir), _socket(workdir), maintenance_factory=_FailingMaintenance
        )
        await instance.start()
        try:
            assert await _call(
                _maintenance_socket(workdir), {"kind": mp.KIND_VERIFY, "arguments": {}}
            ) == {"ok": False, "error": proto.ERR_STORE_REFUSED}
        finally:
            await instance.stop()

    async def test_a_full_queue_answers_queue_full_for_a_maintenance_job(
        self, workdir: Path, gated_store: type[_GatedStore]
    ) -> None:
        instance = mod.AuditWriterServer(
            _config(workdir, queue_bound=1),
            _socket(workdir),
            store_factory=gated_store,
        )
        await instance.start()
        try:
            first = asyncio.create_task(
                _call(_socket(workdir), _append_payload(_event(1)))
            )
            await asyncio.get_running_loop().run_in_executor(
                None, gated_store.started.wait, 5
            )
            # The worker is busy, so the second append fills the queue before the job does.
            second = asyncio.create_task(
                _call(_socket(workdir), _append_payload(_event(2)))
            )
            for _ in range(100):
                if instance.status_snapshot()["queue_depth"] == 1:
                    break
                await asyncio.sleep(0.02)
            assert await _call(
                _maintenance_socket(workdir), {"kind": mp.KIND_VERIFY, "arguments": {}}
            ) == {"ok": False, "error": proto.ERR_QUEUE_FULL}
            gated_store.gate.set()
            assert (await first)["ok"] is True
            assert (await second)["ok"] is True
        finally:
            gated_store.gate.set()
            await instance.stop()

    async def test_one_worker_owns_both_connections(
        self, workdir: Path, gated_store: type[_GatedStore]
    ) -> None:
        gated_store.gate.set()
        _TrackingMaintenance.threads.clear()
        instance = mod.AuditWriterServer(
            _config(workdir),
            _socket(workdir),
            store_factory=gated_store,
            maintenance_factory=_TrackingMaintenance,
        )
        await instance.start()
        try:
            assert (await _call(_socket(workdir), _append_payload(_event(1))))["ok"]
            reply = await _call(
                _maintenance_socket(workdir), {"kind": mp.KIND_VERIFY, "arguments": {}}
            )
            assert reply["ok"] is True
        finally:
            await instance.stop()
        assert gated_store.threads == _TrackingMaintenance.threads
        assert len(gated_store.threads) == 1
        assert threading.get_ident() not in gated_store.threads


class TestStartupVerification:
    def _break(self, workdir: Path, event_seq: int, hash_value: str) -> None:
        """Point one stored row at a hash the walk cannot reproduce."""
        conn = sqlite3.connect(str(workdir / "audit.sqlite"))
        conn.execute(
            "UPDATE audit_events SET record_hash = ? WHERE event_seq = ?",
            (hash_value, event_seq),
        )
        conn.commit()
        conn.close()

    async def test_a_broken_window_refuses_before_any_socket_exists(
        self, workdir: Path
    ) -> None:
        store = AuditStore(str(workdir / "audit.sqlite"))
        try:
            store.append(_event(1))
            store.append(_event(2))
        finally:
            store.close()
        self._break(workdir, 2, "9" * 64)
        instance = mod.AuditWriterServer(_config(workdir), _socket(workdir))
        with pytest.raises(integrity.IntegrityError) as exc:
            await instance.start()
        assert exc.value.reason == integrity.REASON_HASH_MISMATCH
        assert not (workdir / "w.sock").exists()
        assert not Path(_maintenance_socket(workdir)).exists()

    async def test_startup_checks_only_the_configured_window(
        self, workdir: Path
    ) -> None:
        store = AuditStore(str(workdir / "audit.sqlite"))
        try:
            for seq in (1, 2, 3):
                store.append(_event(seq))
        finally:
            store.close()
        self._break(workdir, 1, "8" * 64)
        # The broken row is outside a window of one, so startup serves and reports it later.
        instance = mod.AuditWriterServer(
            _config(workdir, startup_verify_events=1), _socket(workdir)
        )
        await instance.start()
        try:
            reply = await _call(
                _maintenance_socket(workdir),
                {"kind": mp.KIND_VERIFY, "arguments": {"stream_id": STREAM}},
            )
            assert reply == {
                "ok": True,
                "kind": "verify",
                "findings": [
                    {
                        "stream_id": STREAM,
                        "event_seq": seq,
                        "reason": integrity.REASON_HASH_MISMATCH,
                    }
                    for seq in (1, 2)
                ],
            }
            # Row 1 is the tampered row. Row 2 is reported because its stored pointer is the hash
            # the tampered row had before, and row 3 is provable: `append` stores the pointer it
            # resolved from the head, so a row that carried no pointer is verifiable from the chain.
        finally:
            await instance.stop()
