"""tests/integration/test_audit_maintenance_roundtrip.py

Real-socket evidence for the maintenance path (plan `auditops001`, REQ-002, REQ-003, REQ-004):
the Writer runs as a subprocess on a temporary store with the runtime socket and the maintenance
socket in the same run directory, and the operator commands reach it as a separate process.

Covers: the purge stop rule at a hold, verification from the anchor, a tampered retained row,
the startup refusal observed as a process exit code, and the two cross-socket refusals (AC-2).
The `integration` marker keeps this run out of the default suite.
"""

from __future__ import annotations

import os
import shutil
import signal
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from audit_store import ipc_protocol as proto
from audit_store.client import AuditClient
from audit_store.events import AuditEvent
from audit_store.socket_writer import SocketWriter
from audit_store.writer_server import MAINTENANCE_SOCKET_SUFFIX

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
READY_TIMEOUT_SECONDS = 20.0

# Small values so the run does not depend on the shipped configuration (REQ-007).
RETENTION_DAYS = 1
BATCH_ROWS = 50
STARTUP_VERIFY_EVENTS = 5
BEYOND_WINDOW_SECONDS = 2 * 86400

# Fixed statements for the test-only direct connection. Tampering is the state the store's own
# verification must detect; it is not a read path the production code shares.
_TAMPER_OUTCOME = (
    "UPDATE audit_events SET outcome = ? WHERE stream_id = ? AND event_seq = ?"
)
_TAMPER_PREVIOUS_HASH = (
    "UPDATE audit_events SET previous_hash = ? WHERE stream_id = ? AND event_seq = ?"
)
_SELECT_ANCHOR = "SELECT anchor_seq, anchor_record_hash FROM audit_retention_anchors WHERE stream_id = ?"


@dataclass
class Writer:
    """A running Writer subprocess and the two socket paths it was given."""

    process: subprocess.Popen[str]
    socket_path: str
    maintenance_socket_path: str
    store_path: str
    config_path: str

    def stderr_text(self) -> str:
        """Everything the process wrote to stderr (call after it has exited)."""
        assert self.process.stderr is not None
        return self.process.stderr.read()

    def stop(self) -> int:
        if self.process.poll() is None:
            self.process.send_signal(signal.SIGTERM)
        try:
            return self.process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            self.process.kill()
            return self.process.wait()


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SCRIPTS)
    return env


def _env_for(writer: Writer) -> dict[str, str]:
    """The environment the operator shell would have: the runtime path the CLI resolves from."""
    env = _env()
    env[proto.SOCKET_ENV_VAR] = writer.socket_path
    return env


def _run_cli(
    writer: Writer, *args: str, timeout: float = 20.0
) -> subprocess.CompletedProcess[str]:
    """One operator command as its own process, so the CLI, the protocol and the Writer are all in the run."""
    return subprocess.run(
        [sys.executable, "-m", "audit_store.maintenance_cli", *args],
        capture_output=True,
        text=True,
        env=_env_for(writer),
        timeout=timeout,
        check=False,
    )


def _check(writer: Writer) -> int:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "audit_store.writer_main",
            "--config",
            writer.config_path,
            "--socket",
            writer.socket_path,
            "--check",
        ],
        capture_output=True,
        text=True,
        env=_env(),
        timeout=20.0,
        check=False,
    ).returncode


def _start(workdir: Path, *, wait: bool = True) -> Writer:
    config = workdir / "audit_writer.toml"
    store = workdir / "audit.sqlite"
    config.write_text(
        f'store_path = "{store}"\n'
        f"retention_days = {RETENTION_DAYS}\n"
        f"batch_rows = {BATCH_ROWS}\n"
        f"startup_verify_events = {STARTUP_VERIFY_EVENTS}\n",
        encoding="utf-8",
    )
    sock = str(workdir / "w.sock")
    # The maintenance path is the runtime path with the shared suffix, the rule the CLI resolves,
    # so the operator command reaches this process.
    maintenance = f"{sock}{MAINTENANCE_SOCKET_SUFFIX}"
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "audit_store.writer_main",
            "--config",
            str(config),
            "--socket",
            sock,
            "--maintenance-socket",
            maintenance,
        ],
        env=_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    writer = Writer(process, sock, maintenance, str(store), str(config))
    if wait:
        deadline = time.monotonic() + READY_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise AssertionError(f"Writer exited early: {writer.stderr_text()}")
            if _check(writer) == 0:
                return writer
            time.sleep(0.2)
        writer.stop()
        raise AssertionError("Writer did not become ready")
    return writer


@pytest.fixture()
def workdir() -> Iterator[Path]:
    path = Path(tempfile.mkdtemp(prefix="amr-", dir="/tmp"))
    path.chmod(0o700)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


@pytest.fixture()
def writer(workdir: Path) -> Iterator[Writer]:
    running = _start(workdir)
    try:
        yield running
    finally:
        running.stop()


def _client(socket_path: str, instance_id: str) -> AuditClient:
    return AuditClient(
        SocketWriter(socket_path, timeout=5),
        service="integration",
        service_instance_id=instance_id,
    )


def _event(stream_id: str, *, old: bool = False, previous_hash: str = "") -> AuditEvent:
    """One valid contract event; `occurred_at` is set here because the store stamps `recorded_at`."""
    return AuditEvent(
        event_id=str(uuid.uuid4()),
        event_type="turn_start",
        occurred_at=time.time() - BEYOND_WINDOW_SECONDS if old else time.time(),
        outcome="ok",
        details_json={"worker_id": stream_id},
        stream_id=stream_id,
        previous_hash=previous_hash,
    )


def _append(
    client: AuditClient, stream_id: str, *, old: bool, previous_hash: str
) -> str:
    """One append through the runtime path, carrying the pointer the walk reads.

    The client stamps the identity fields but not `previous_hash`: the store returns the row's own
    hash, so the caller carries it to the next row. Without that the stored pointer is empty and
    the walk reports the row as unprovable, which is not what this run is testing.
    """
    return client.append(_event(stream_id, old=old, previous_hash=previous_hash))


def _rows(store_path: str, stream_id: str) -> list[sqlite3.Row]:
    conn = sqlite3.connect(f"file:{store_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(
            "SELECT event_seq FROM audit_events WHERE stream_id = ? ORDER BY event_seq",
            (stream_id,),
        ).fetchall()
    finally:
        conn.close()


def _anchor(store_path: str, stream_id: str) -> tuple[int, str] | None:
    conn = sqlite3.connect(f"file:{store_path}?mode=ro", uri=True)
    try:
        row = conn.execute(_SELECT_ANCHOR, (stream_id,)).fetchone()
        return None if row is None else (int(row[0]), str(row[1]))
    finally:
        conn.close()


def _tamper(
    store_path: str, statement: str, value: str, stream_id: str, event_seq: int
) -> None:
    """The test-only direct connection: the state the store's own verification must detect."""
    conn = sqlite3.connect(store_path, timeout=10)
    try:
        conn.execute(statement, (value, stream_id, event_seq))
        conn.commit()
    finally:
        conn.close()


def _reply(socket_path: str, frame: dict[str, Any]) -> dict[str, Any]:
    """One request and one reply on a raw connection, so the vocabulary boundary is the only rule in the run."""
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(10)
    try:
        sock.connect(socket_path)
        sock.sendall(proto.encode_frame(frame))
        return proto.recv_frame(sock)
    finally:
        sock.close()


class TestPurgeStopsAtAHold:
    def test_append_then_purge_stops_at_a_hold(self, writer: Writer) -> None:
        stream = "roundtrip-hold"
        client = _client(writer.socket_path, stream)
        pointer = ""
        for _ in range(3):
            pointer = _append(client, stream, old=True, previous_hash=pointer)
        # The anchor is the last row the purge deleted, so its hash is the one the append reported.
        expected_anchor = (3, pointer)

        held = _run_cli(
            writer, "hold", "--scope", f"stream:{stream}", "--hold-id", "hold-1"
        )
        assert held.returncode == 0
        assert held.stdout == f"hold: hold-1 scope=stream:{stream} created=1\n"

        stopped = _run_cli(writer, "purge", "--stream-id", stream)
        assert stopped.returncode == 0
        assert stopped.stdout == "purge: deleted=0 blocked=1 batches=1\n"
        assert [row["event_seq"] for row in _rows(writer.store_path, stream)] == [
            1,
            2,
            3,
        ]
        assert _anchor(writer.store_path, stream) is None

        released = _run_cli(writer, "release", "--hold-id", "hold-1")
        assert released.returncode == 0
        assert released.stdout == "release: hold-1 released=1\n"

        ran = _run_cli(writer, "purge", "--stream-id", stream)
        assert ran.returncode == 0
        assert ran.stdout == "purge: deleted=3 blocked=0 batches=1\n"
        assert _rows(writer.store_path, stream) == []
        assert _anchor(writer.store_path, stream) == expected_anchor


class TestVerifyFromTheAnchor:
    def test_verify_walks_from_the_anchor(self, writer: Writer) -> None:
        stream = "roundtrip-verify"
        client = _client(writer.socket_path, stream)
        pointer = _append(client, stream, old=True, previous_hash="")
        pointer = _append(client, stream, old=True, previous_hash=pointer)
        retained_seq = 3
        pointer = _append(client, stream, old=False, previous_hash=pointer)

        purge = _run_cli(writer, "purge", "--stream-id", stream)
        assert purge.returncode == 0
        assert purge.stdout == "purge: deleted=2 blocked=0 batches=1\n"

        clean = _run_cli(writer, "verify", "--stream-id", stream)
        assert clean.returncode == 0
        assert clean.stdout == "verify: no finding\n"

        # The retention run appends its own event through the normal append path, which is its own
        # chain (the module stamps no stream), so the walk of this stream stays clean.

        # A retained row whose stored values no longer match its own hash is the tamper the walk must name.
        _tamper(writer.store_path, _TAMPER_OUTCOME, "error", stream, retained_seq)
        found = _run_cli(writer, "verify", "--stream-id", stream)
        assert found.returncode == 0
        assert found.stdout == f"verify: {stream} {retained_seq} hash_mismatch\n"


class TestStartupRefusal:
    def test_startup_verification_refuses(self, workdir: Path) -> None:
        stream = "roundtrip-startup"
        running = _start(workdir)
        client = _client(running.socket_path, stream)
        pointer = ""
        for _ in range(4):
            pointer = _append(client, stream, old=True, previous_hash=pointer)
        for _ in range(2):
            pointer = _append(client, stream, old=False, previous_hash=pointer)
        assert _run_cli(running, "purge", "--stream-id", stream).returncode == 0
        assert _anchor(running.store_path, stream) is not None
        assert running.stop() == 0

        # The window is the last `startup_verify_events` rows, so the break must be inside it.
        _tamper(running.store_path, _TAMPER_PREVIOUS_HASH, "f" * 64, stream, 6)
        second = _start(workdir, wait=False)
        assert second.process.wait(timeout=20) == 4
        refused = second.stderr_text()
        assert "audit store refused" in refused
        assert stream in refused
        assert "hash_mismatch" in refused
        # The refusal happens before any socket exists.
        assert not Path(second.socket_path).exists()
        assert not Path(second.maintenance_socket_path).exists()


class TestCrossSocketRefusal:
    def test_maintenance_kind_on_runtime_socket_is_refused(
        self, writer: Writer
    ) -> None:
        assert _reply(writer.socket_path, {"kind": "purge", "arguments": {}}) == {
            "ok": False,
            "error": proto.ERR_BAD_REQUEST,
        }

    def test_runtime_kind_on_maintenance_socket_is_refused(
        self, writer: Writer
    ) -> None:
        assert _reply(
            writer.maintenance_socket_path, {"kind": "append", "arguments": {}}
        ) == {
            "ok": False,
            "error": proto.ERR_BAD_REQUEST,
        }
