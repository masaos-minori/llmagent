"""tests/integration/test_audit_capacity_roundtrip.py

Real-socket evidence for the capacity path of the Audit Writer (Plan `auditops002`,
REQ-003, REQ-004): a Writer started with thresholds that put its store at critical refuses
an intent append with the typed code, accepts the completion record of the same operation,
reports the state and the readings through `status`, and closes the client gate for a new
side-effecting call while a read-only call still runs. The `integration` marker keeps this
run out of the default suite.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import socket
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
from audit_store import capacity
from audit_store import ipc_protocol as proto
from audit_store.client import AuditClient, AuditUnavailableError
from audit_store.events import AuditEvent
from audit_store.socket_writer import SocketWriter
from audit_store.writer_config import DEFAULT_WAL_SIZE_WARNING_MB
from mcp_servers import dispatch
from mcp_servers.dispatch import dispatch_tool
from mcp_servers.execution_context import ExecutionContext

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
READY_TIMEOUT_SECONDS = 20.0
STATE_TIMEOUT_SECONDS = 20.0

# The pair that decides the state, written into the test's own configuration file so the
# shipped file is not read. A test store is far below this value, so the run extends the store
# file past the critical value instead of writing rows: the classification is still the
# Writer's own reading of the file it holds, and the run depends on neither a row count nor
# the host's free space.
WARNING_MB = 1
CRITICAL_MB = 2

# The pairs that cannot be crossed by a test store, so the store-size measure is the only
# contributor to the state.
FREE_DISK_WARNING_PERCENT = 1.0
FREE_DISK_CRITICAL_PERCENT = 0.5
SAMPLING_INTERVAL_SECONDS = 1.0


@dataclass
class Writer:
    """A running Writer subprocess at the critical state and the paths it was given."""

    process: subprocess.Popen[str]
    socket_path: str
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


def _run_main(*args: str, timeout: float = 20.0) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "audit_store.writer_main", *args],
        capture_output=True,
        text=True,
        env=_env(),
        timeout=timeout,
        check=False,
    )


def _check(socket_path: str) -> int:
    return _run_main("--socket", socket_path, "--check").returncode


def _start(workdir: Path) -> Writer:
    store = workdir / "audit.sqlite"
    config = workdir / "audit_writer.toml"
    config.write_text(
        "\n".join(
            [
                f'store_path = "{store}"',
                f"store_size_warning_mb = {WARNING_MB}",
                f"store_size_critical_mb = {CRITICAL_MB}",
                f"free_disk_warning_percent = {FREE_DISK_WARNING_PERCENT}",
                f"free_disk_critical_percent = {FREE_DISK_CRITICAL_PERCENT}",
                f"sampling_interval_seconds = {SAMPLING_INTERVAL_SECONDS}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    sock = str(workdir / "w.sock")
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "audit_store.writer_main",
            "--config",
            str(config),
            "--socket",
            sock,
        ],
        env=_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    writer = Writer(process, sock, str(store), str(config))
    deadline = time.monotonic() + READY_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AssertionError(f"Writer exited early: {writer.stderr_text()}")
        if _check(sock) == 0:
            break
        time.sleep(0.2)
    else:
        writer.stop()
        raise AssertionError("Writer did not become ready")
    # The store is created by the Writer, so the reading that decides the state exists only
    # after the process opened it. The file is extended, not filled with rows.
    os.truncate(store, CRITICAL_MB * capacity.BYTES_PER_MB)
    return writer


@pytest.fixture()
def workdir() -> Iterator[Path]:
    path = Path(tempfile.mkdtemp(prefix="awc-", dir="/tmp"))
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


def _client(socket_path: str, service: str = "capacity-roundtrip") -> AuditClient:
    return AuditClient(
        SocketWriter(socket_path, timeout=5),
        service=service,
        service_instance_id=uuid.uuid4().hex,
    )


def _request(socket_path: str, frame: dict[str, Any]) -> dict[str, Any]:
    """One frame exchange with the real Writer, so the reply's own code is observable."""
    conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    conn.settimeout(5)
    try:
        conn.connect(socket_path)
        conn.sendall(proto.encode_frame(frame))
        return proto.recv_frame(conn)
    finally:
        conn.close()


def _state(socket_path: str) -> str:
    """Wait for the sampling task to report the state the thresholds describe."""
    reply: dict[str, Any] = {}
    deadline = time.monotonic() + STATE_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        reply = _request(socket_path, {"kind": proto.KIND_STATUS})
        if reply.get("capacity_state") == capacity.STATE_CRITICAL:
            return str(reply["capacity_state"])
        time.sleep(0.2)
    raise AssertionError(f"state never reached critical: {reply}")


def _operation_event(operation_id: str, outcome: str) -> AuditEvent:
    """One event of the same operation: the intent record or the completion record."""
    return AuditEvent(
        event_id=str(uuid.uuid4()),
        event_type="tool_exec",
        outcome=outcome,
        operation_id=operation_id,
        tool_name="write_file",
        details_json={"operation_type": "write"},
    )


class TestCapacityRoundtrip:
    def test_status_reports_the_state_and_the_readings(self, writer: Writer) -> None:
        assert _state(writer.socket_path) == capacity.STATE_CRITICAL
        reply = _request(writer.socket_path, {"kind": proto.KIND_STATUS})
        readings = reply["readings"]

        assert reply["capacity_state"] == capacity.STATE_CRITICAL
        # Only the reading fields are carried, so no path or identity reaches the reply (AC-5).
        assert set(readings) == {
            "store_size_mb",
            "wal_size_mb",
            "free_disk_percent",
            "queue_depth",
            "last_commit_time",
            "p50_ms",
            "p95_ms",
            "p99_ms",
            "timeout_count",
            "busy_count",
        }
        assert all(not isinstance(value, str) for value in readings.values())
        # The store-size measure is the one that crosses: the other two stay below warning.
        assert readings["store_size_mb"] >= CRITICAL_MB
        assert readings["wal_size_mb"] < DEFAULT_WAL_SIZE_WARNING_MB
        assert readings["free_disk_percent"] > FREE_DISK_WARNING_PERCENT

    def test_intent_append_is_refused_with_the_typed_code(self, writer: Writer) -> None:
        assert _state(writer.socket_path) == capacity.STATE_CRITICAL
        reply = _request(
            writer.socket_path,
            {
                "kind": proto.KIND_APPEND,
                **proto.event_to_payload(_operation_event(uuid.uuid4().hex, "allowed")),
            },
        )

        assert reply.get("ok") is False
        # The capacity decision, not a saturated queue (AC-3).
        assert reply.get("error") == proto.ERR_CAPACITY_CRITICAL

    def test_completion_append_for_the_same_operation_succeeds(
        self, writer: Writer
    ) -> None:
        operation_id = uuid.uuid4().hex
        client = _client(writer.socket_path)

        assert _state(writer.socket_path) == capacity.STATE_CRITICAL
        record_hash = client.append(_operation_event(operation_id, "ok"))
        assert len(record_hash) == 64

    def test_the_client_gate_reports_false_while_availability_stays_true(
        self, writer: Writer
    ) -> None:
        client = _client(writer.socket_path)

        assert _state(writer.socket_path) == capacity.STATE_CRITICAL
        assert client.capacity_state() == capacity.STATE_CRITICAL
        assert client.is_available() is True
        assert client.accepts_new_operations() is False

    @pytest.mark.asyncio
    async def test_a_side_effecting_call_is_refused_and_a_read_only_call_runs(
        self, writer: Writer
    ) -> None:
        client = _client(writer.socket_path)
        assert _state(writer.socket_path) == capacity.STATE_CRITICAL
        previous = dispatch.audit_client()
        dispatch.configure_audit_client(client)
        calls: list[str] = []
        try:

            async def side_effecting(args: dict[str, Any]) -> str:
                calls.append("side_effecting")
                return "wrote"

            async def read_only(args: dict[str, Any]) -> str:
                calls.append("read_only")
                return "contents"

            handlers = {"write_file": side_effecting, "read_text_file": read_only}
            with pytest.raises(AuditUnavailableError):
                await dispatch_tool(
                    handlers,
                    "write_file",
                    {"p": "a"},
                    context=ExecutionContext(
                        request_id="",
                        session_id="",
                        idempotency_key=uuid.uuid4().hex,
                        execution_mode="applied",
                    ),
                )
            result = await dispatch_tool(
                handlers,
                "read_text_file",
                {"p": "a"},
                context=ExecutionContext(
                    request_id="",
                    session_id="",
                    idempotency_key="",
                    execution_mode="applied",
                ),
            )

            assert not result.is_error
            assert calls == ["read_only"]
        finally:
            dispatch.configure_audit_client(previous)

    def test_status_printer_reports_the_state_and_check_still_exits_zero(
        self, writer: Writer
    ) -> None:
        assert _state(writer.socket_path) == capacity.STATE_CRITICAL
        printed = _run_main("--socket", writer.socket_path, "--status")

        assert printed.returncode == 0
        body = json.loads(printed.stdout)
        assert body["capacity_state"] == capacity.STATE_CRITICAL
        assert "readings" in body
        assert _check(writer.socket_path) == 0
