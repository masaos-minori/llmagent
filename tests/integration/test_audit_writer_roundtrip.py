"""tests/integration/test_audit_writer_roundtrip.py

Real-socket evidence for the Audit Writer (ADR-018, plan `auditwriter001`): the Writer runs
as a subprocess on a temporary store and socket, and clients reach it through the
socket-backed Writer and the two binding functions.

Covers append and acknowledge, concurrent clients, identity ownership, the lifecycle
(corrupt and missing store refused and never recreated, stale and live sockets, SIGTERM
drain, `--check`), and an unavailable Writer. The `integration` marker keeps this run out of
the default suite.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import signal
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
from agent.factory import _build_audit_client
from audit_store.client import AuditClient, AuditUnavailableError
from audit_store.events import AuditEvent
from audit_store.identity import marker_path
from audit_store.socket_writer import SocketWriter
from mcp_servers.server import build_audit_client

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
READY_TIMEOUT_SECONDS = 20.0


@dataclass
class Writer:
    """A running Writer subprocess and the paths it was given."""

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


def _start(workdir: Path, *, wait: bool = True) -> Writer:
    config = workdir / "audit_writer.toml"
    store = workdir / "audit.sqlite"
    config.write_text(f'store_path = "{store}"\n', encoding="utf-8")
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
    if wait:
        deadline = time.monotonic() + READY_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise AssertionError(f"Writer exited early: {writer.stderr_text()}")
            if _check(sock) == 0:
                return writer
            time.sleep(0.2)
        writer.stop()
        raise AssertionError("Writer did not become ready")
    return writer


@pytest.fixture()
def workdir() -> Iterator[Path]:
    path = Path(tempfile.mkdtemp(prefix="awi-", dir="/tmp"))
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


def _client(socket_path: str, service: str = "agent") -> AuditClient:
    return AuditClient(
        SocketWriter(socket_path, timeout=5),
        service=service,
        service_instance_id=uuid.uuid4().hex,
    )


def _event() -> AuditEvent:
    return AuditEvent(event_id=str(uuid.uuid4()), event_type="turn_start", outcome="ok")


def _rows(store_path: str) -> list[sqlite3.Row]:
    conn = sqlite3.connect(f"file:{store_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(
            "SELECT * FROM audit_events ORDER BY recorded_at"
        ).fetchall()
    finally:
        conn.close()


class TestServing:
    def test_append_is_acknowledged_with_the_stored_hash(self, writer: Writer) -> None:
        record_hash = _client(writer.socket_path).append(_event())
        rows = _rows(writer.store_path)
        assert len(rows) == 1
        assert rows[0]["record_hash"] == record_hash
        assert rows[0]["service"] == "agent"

    def test_identity_is_owned_by_the_writer(self, writer: Writer) -> None:
        _client(writer.socket_path).append(_event())
        expected = hashlib.sha256(f"uid:{os.geteuid()}".encode()).hexdigest()
        assert _rows(writer.store_path)[0]["actor_id_hash"] == expected

    def test_concurrent_clients_are_all_acknowledged(self, writer: Writer) -> None:
        errors: list[BaseException] = []

        def run() -> None:
            client = _client(writer.socket_path)
            try:
                for _ in range(5):
                    client.append(_event())
            except BaseException as exc:  # noqa: BLE001 — reported by the assertion below
                errors.append(exc)

        threads = [threading.Thread(target=run) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=60)
        assert errors == []
        assert len(_rows(writer.store_path)) == 40

    def test_status_check_succeeds_only_while_a_writer_runs(
        self, workdir: Path
    ) -> None:
        running = _start(workdir)
        try:
            assert _check(running.socket_path) == 0
        finally:
            running.stop()
        assert _check(running.socket_path) == 3

    def test_sigterm_drains_and_removes_the_socket(self, workdir: Path) -> None:
        running = _start(workdir)
        client = _client(running.socket_path)
        for _ in range(5):
            client.append(_event())
        assert running.stop() == 0
        assert not Path(running.socket_path).exists()
        assert len(_rows(running.store_path)) == 5


class TestBindings:
    def test_agent_and_mcp_clients_append_to_the_real_writer(
        self, writer: Writer, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("AUDIT_WRITER_SOCKET", writer.socket_path)
        agent_client = _build_audit_client(cast(Any, SimpleNamespace()))
        mcp_client = build_audit_client("shell")
        agent_client.append(_event())
        mcp_client.append(_event())
        services = {row["service"] for row in _rows(writer.store_path)}
        assert services == {"agent", "shell"}

    def test_both_clients_refuse_when_the_writer_is_down(
        self, workdir: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("AUDIT_WRITER_SOCKET", str(workdir / "absent.sock"))
        for client in (
            _build_audit_client(cast(Any, SimpleNamespace())),
            build_audit_client("git"),
        ):
            with pytest.raises(AuditUnavailableError):
                client.append(_event())


class TestRefusedStartup:
    def test_corrupt_store_is_refused_and_no_socket_is_created(
        self, workdir: Path
    ) -> None:
        (workdir / "audit.sqlite").write_bytes(b"this is not a sqlite database" * 50)
        running = _start(workdir, wait=False)
        assert running.process.wait(timeout=20) == 1
        assert "audit store refused" in running.stderr_text()
        assert not Path(running.socket_path).exists()
        assert (workdir / "audit.sqlite").read_bytes().startswith(b"this is not")

    def test_missing_store_with_its_marker_is_not_recreated(
        self, workdir: Path
    ) -> None:
        first = _start(workdir)
        _client(first.socket_path).append(_event())
        first.stop()
        for suffix in ("", "-wal", "-shm"):
            Path(first.store_path + suffix).unlink(missing_ok=True)
        assert marker_path(first.store_path).exists()
        again = _start(workdir, wait=False)
        assert again.process.wait(timeout=20) == 1
        assert "lost" in again.stderr_text()
        assert not Path(first.store_path).exists()
        assert not Path(first.socket_path).exists()

    def test_stale_socket_is_replaced(self, workdir: Path) -> None:
        stale = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        stale.bind(str(workdir / "w.sock"))
        stale.close()
        assert (workdir / "w.sock").exists()
        running = _start(workdir)
        try:
            _client(running.socket_path).append(_event())
        finally:
            running.stop()

    def test_a_second_writer_on_a_live_socket_is_refused(self, writer: Writer) -> None:
        second = _run_main(
            "--config", writer.config_path, "--socket", writer.socket_path
        )
        assert second.returncode == 2
        # The first Writer is unaffected.
        assert _check(writer.socket_path) == 0
