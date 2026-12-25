"""tests/integration/test_audit_recovery_drill.py

The audit store recovery drill (REQ-011, AC-7): the documented runbook path run against a
temporary store. One test function because the value is the sequence, not the modules, which rows
14 and 16 already prove. The Writer runs as a subprocess, each operator command is its own process,
and nothing outside the run directory is touched.

Covers append, backup, a corrupt live store refused at Writer startup, the offline restore of the
validated generation, the chain check after activation, and the completion record landing on the
store that was activated. The `integration` marker keeps this run out of the default suite.
"""

from __future__ import annotations

import os
import shutil
import signal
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

import orjson
import pytest
from audit_store import integrity
from audit_store import ipc_protocol as proto
from audit_store import maintenance_backup as mb
from audit_store import maintenance_restore as mr
from audit_store import writer_config as wc
from audit_store.client import AuditClient
from audit_store.events import AuditEvent
from audit_store.socket_writer import SocketWriter
from audit_store.writer_main import EXIT_INTEGRITY_FAILURE
from audit_store.writer_server import MAINTENANCE_SOCKET_SUFFIX

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
READY_TIMEOUT_SECONDS = 20.0

STARTUP_VERIFY_EVENTS = 5

# The corruption is a stored hash the startup window cannot reproduce, not the file bytes: the
# offline restore opens the live store to compare its identity row before any filesystem change,
# so a file it cannot read stops the run before the documented refusal (owner decision of
# 2026-12-08). The tampered row must be inside the configured window.
STREAM = "drill-stream"
APPENDED_ROWS = 3
CORRUPTED_SEQ = 2
TAMPERED_HASH = "e" * 64

# The backup root has to be named in the test configuration: `tests/conftest.py` rewrites only the
# paths it knows (`/opt/llm/(db|storage|...)`), which does not cover it.
BACKUP_ROOT = "audit_backups"

# Fixed statements for the test-only direct connection. Tampering is the state the store's own
# verification must detect; it is not a read path the production code shares.
_TAMPER_RECORD_HASH = (
    "UPDATE audit_events SET record_hash = ? WHERE stream_id = ? AND event_seq = ?"
)
_SELECT_HEADS = (
    "SELECT stream_id, last_event_seq, last_record_hash FROM audit_stream_heads "
    "ORDER BY stream_id"
)
_SELECT_STORED_HASH = (
    "SELECT record_hash FROM audit_events WHERE stream_id = ? AND event_seq = ?"
)
_SELECT_ROW_COUNT = "SELECT COUNT(*) FROM audit_events"
_SELECT_OP_RECORDS = (
    "SELECT details_json FROM audit_events WHERE event_type = 'maintenance_op' "
    "ORDER BY event_seq"
)


@dataclass
class Writer:
    """A running Writer subprocess and the two socket paths it was given."""

    process: subprocess.Popen[str]
    socket_path: str
    maintenance_socket_path: str
    store_path: str
    config_path: str

    def stop(self) -> int:
        if self.process.poll() is None:
            self.process.send_signal(signal.SIGTERM)
        try:
            return self.process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            self.process.kill()
            return self.process.wait()


def _env(config_path: str, socket_path: str) -> dict[str, str]:
    """The environment the operator shell would have: the runtime path and the configuration.

    The CLI has no `--config` option, so the test configuration reaches it through the environment;
    without this the operator command reads the shipped configuration file.
    """
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SCRIPTS)
    env[proto.SOCKET_ENV_VAR] = socket_path
    env[wc.CONFIG_ENV_VAR] = config_path
    return env


def _run_cli(
    writer: Writer, *args: str, timeout: float = 20.0
) -> subprocess.CompletedProcess[str]:
    """One operator command as its own process, so the CLI, the protocol and the store are in the run."""
    return subprocess.run(
        [sys.executable, "-m", "audit_store.maintenance_cli", *args],
        capture_output=True,
        text=True,
        env=_env(writer.config_path, writer.socket_path),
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
        env=_env(writer.config_path, writer.socket_path),
        timeout=20.0,
        check=False,
    ).returncode


def _writer_run(writer: Writer) -> subprocess.CompletedProcess[str]:
    """One Writer start with the paths the run already has, so the refusal is the operator's view."""
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "audit_store.writer_main",
            "--config",
            writer.config_path,
            "--socket",
            writer.socket_path,
            "--maintenance-socket",
            writer.maintenance_socket_path,
        ],
        capture_output=True,
        text=True,
        env=_env(writer.config_path, writer.socket_path),
        timeout=20.0,
        check=False,
    )


def _start(workdir: Path, *, wait: bool = True) -> Writer:
    config = workdir / "audit_writer.toml"
    store = workdir / "audit.sqlite"
    config.write_text(
        f'store_path = "{store}"\n'
        f"startup_verify_events = {STARTUP_VERIFY_EVENTS}\n"
        f'backup_dir = "{workdir / BACKUP_ROOT}"\n',
        encoding="utf-8",
    )
    sock = str(workdir / "w.sock")
    # The maintenance path is the runtime path with the shared suffix, the rule the CLI resolves.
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
        env=_env(str(config), sock),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    writer = Writer(process, sock, maintenance, str(store), str(config))
    if wait:
        deadline = time.monotonic() + READY_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise AssertionError(
                    f"Writer exited early: {process.stderr.read() if process.stderr is not None else ''}"
                )
            if _check(writer) == 0:
                return writer
            time.sleep(0.2)
        writer.stop()
        raise AssertionError("Writer did not become ready")
    return writer


@pytest.fixture()
def workdir() -> Iterator[Path]:
    path = Path(tempfile.mkdtemp(prefix="ard-", dir="/tmp"))
    path.chmod(0o700)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def _client(socket_path: str) -> AuditClient:
    return AuditClient(
        SocketWriter(socket_path, timeout=5),
        service="integration",
        service_instance_id=STREAM,
    )


def _append(client: AuditClient) -> str:
    """One append through the runtime path; the store stamps `recorded_at` and resolves the pointer."""
    return client.append(
        AuditEvent(
            event_id=str(uuid.uuid4()),
            event_type="turn_start",
            occurred_at=time.time(),
            outcome="ok",
            stream_id=STREAM,
            details_json={"worker_id": STREAM},
        )
    )


def _tamper(store_path: str) -> None:
    conn = sqlite3.connect(str(store_path))
    try:
        conn.execute(_TAMPER_RECORD_HASH, (TAMPERED_HASH, STREAM, CORRUPTED_SEQ))
        conn.commit()
    finally:
        conn.close()


def _ro_connection(store_path: str) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{store_path}?mode=ro", uri=True)


def _read(store_path: str, sql: str, params: Any = ()) -> list[tuple[str, ...]]:
    conn = _ro_connection(store_path)
    try:
        return [tuple(str(value) for value in row) for row in conn.execute(sql, params)]
    finally:
        conn.close()


def _heads(store_path: str) -> dict[str, tuple[str, str]]:
    rows = _read(store_path, _SELECT_HEADS)
    return {row[0]: (row[1], row[2]) for row in rows}


def _ops(store_path: str) -> list[str]:
    """The `op` of each completion record in the file, in record order."""
    return [orjson.loads(row[0])["op"] for row in _read(store_path, _SELECT_OP_RECORDS)]


class TestRecoveryDrill:
    def test_the_drill_runs_the_documented_path(self, workdir: Path) -> None:
        writer = _start(workdir)
        client = _client(writer.socket_path)
        for _ in range(APPENDED_ROWS):
            _append(client)

        # Step 2: backup, which needs the live Writer, so it runs before the store is damaged.
        run = _run_cli(writer, "backup")
        assert run.returncode == 0
        root = workdir / BACKUP_ROOT
        generations = sorted(root.glob(f"*{mb.GENERATION_SUFFIX}"))
        assert len(generations) == 1
        backup_id = generations[0].stem
        manifest = orjson.loads(
            (root / f"{backup_id}{mb.MANIFEST_SUFFIX}").read_bytes()
        )
        assert manifest["row_count"] == APPENDED_ROWS
        # The manifest written before corruption names the generation the drill restores.
        assert manifest["backup_id"] == backup_id
        assert run.stdout == f"backup: backup_id={backup_id} rows={APPENDED_ROWS}\n"
        heads_before = _heads(writer.store_path)
        assert heads_before[STREAM] == (
            str(APPENDED_ROWS),
            _read(writer.store_path, _SELECT_STORED_HASH, (STREAM, APPENDED_ROWS))[0][
                0
            ],
        )

        # The offline restore refuses while the Writer holds the store, so the run stops it here.
        assert writer.stop() == 0
        _tamper(writer.store_path)
        inode = os.stat(writer.store_path).st_ino

        # Step 4: the refusal is the process exit code and its error text, the operator's view.
        refused = _writer_run(writer)
        assert refused.returncode == EXIT_INTEGRITY_FAILURE
        assert "audit store refused" in refused.stderr
        assert STREAM in refused.stderr
        assert str(CORRUPTED_SEQ) in refused.stderr
        assert "hash_mismatch" in refused.stderr
        # The refusal happens before any socket exists.
        assert not Path(writer.socket_path).exists()
        assert not Path(writer.maintenance_socket_path).exists()
        # A refused store is never recreated or repaired: the same file is still there. The damaged
        # value is confirmed after activation, on the file the restore moved aside, because a read
        # connection leaves a `-wal` sibling that the restore rule refuses before any change.
        assert os.stat(writer.store_path).st_ino == inode

        # Step 5: restore activates the validated generation and keeps the damaged file.
        restored = _run_cli(writer, "restore", "--backup-id", backup_id)
        assert restored.returncode == 0
        aside = Path(writer.store_path).with_name(
            Path(writer.store_path).name + mr.PRE_RESTORE_SUFFIX
        )
        assert aside.is_file()
        assert _read(str(aside), _SELECT_STORED_HASH, (STREAM, CORRUPTED_SEQ))[0][
            0
        ] == (TAMPERED_HASH)
        assert restored.stdout == (
            f"restore: backup_id={backup_id} rows={APPENDED_ROWS} "
            f"activated={writer.store_path} replaced={aside}\n"
        )

        # Step 6: the chain is verified by the module's own authority, and the head is the one
        # recorded before corruption. The record the restore run appends belongs to its own stream,
        # so it does not move this drill's head.
        assert integrity.verify_all(_ro_connection(writer.store_path)) == []
        assert _heads(writer.store_path)[STREAM] == heads_before[STREAM]
        identity = _read(writer.store_path, mr.IDENTITY_QUERY)
        assert identity[0] == (
            str(manifest["store_uuid"]),
            str(manifest["generation"]),
            str(manifest["schema_fingerprint"]),
        )
        # The restore record is appended after activation, so it belongs to the activated store and
        # the file moved aside keeps only what the generation had when it was copied. A connection
        # opened before the swap keeps writing to the moved-aside file, so the record in each file
        # is the one that run appended (owner decision of 2026-12-08).
        rows = _read(writer.store_path, _SELECT_ROW_COUNT)[0][0]
        assert int(rows) == APPENDED_ROWS + 1
        assert _ops(writer.store_path) == [mr.OP_RESTORE]
        assert int(_read(str(aside), _SELECT_ROW_COUNT)[0][0]) == APPENDED_ROWS + 1
        assert _ops(str(aside)) == [mb.OP_BACKUP]
        assert int(aside.stat().st_mode & 0o777) >= 0o600
