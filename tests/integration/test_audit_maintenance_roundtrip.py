"""tests/integration/test_audit_maintenance_roundtrip.py

Real-socket evidence for the maintenance path (plan `auditops001`, REQ-002, REQ-003, REQ-004):
the Writer runs as a subprocess on a temporary store with the runtime socket and the maintenance
socket in the same run directory, and the operator commands reach it as a separate process.

Covers: the purge stop rule at a hold, verification from the anchor, a tampered retained row,
the startup refusal observed as a process exit code, the two cross-socket refusals (AC-2), and
the three operator commands on a real Writer: the query reply shape, the export file inside its
root with the asserted modes, the backup generation and its manifest, the reply read at the
configured frame limit, and the `maintenance_op` record each run leaves in the store
(REQ-002, REQ-004, REQ-008; AC-3, AC-4, AC-6).
The `integration` marker keeps this run out of the default suite.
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
from audit_store import maintenance_export as mex
from audit_store import maintenance_protocol as mp
from audit_store import maintenance_query as mq
from audit_store import writer_config as wc
from audit_store.client import AuditClient
from audit_store.events import DETAILS_ALLOW_LIST, AuditEvent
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

# The read and copy bounds are named in the test configuration so the run measures the shipped
# values rather than whatever the shipped configuration file holds, and so the two roots the new
# kinds write to stay inside the temporary directory. `tests/conftest.py` rewrites only the paths
# it knows (`/opt/llm/(db|storage|...)`), which does not cover the export and backup roots, so
# naming them here is what keeps the run off the production paths.
QUERY_ROW_CAP = 1000
MAINTENANCE_FRAME_LIMIT = 1048576
EXPORT_ROOT = "audit_exports"
BACKUP_ROOT = "audit_backups"

# Fixed statements for the test-only direct connection. Tampering is the state the store's own
# verification must detect; it is not a read path the production code shares.
_TAMPER_OUTCOME = (
    "UPDATE audit_events SET outcome = ? WHERE stream_id = ? AND event_seq = ?"
)
_TAMPER_PREVIOUS_HASH = (
    "UPDATE audit_events SET previous_hash = ? WHERE stream_id = ? AND event_seq = ?"
)
_SELECT_ANCHOR = "SELECT anchor_seq, anchor_record_hash FROM audit_retention_anchors WHERE stream_id = ?"
# The existing read helper returns `event_seq` only, so the audited run is checked with its own
# read: the record's contract fields are the evidence for AC-6. The maintenance modules stamp no
# stream, so the records are read by event type, not by stream.
_SELECT_RECORDS = (
    "SELECT event_seq, event_type, source, outcome, details_json "
    "FROM audit_events WHERE event_type = 'maintenance_op' ORDER BY event_seq"
)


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
    """The environment the operator shell would have: the runtime path and the configuration.

    The CLI has no `--config` option, so the test configuration reaches it through the
    environment; without this the operator command reads the shipped configuration file.
    """
    env = _env()
    env[proto.SOCKET_ENV_VAR] = writer.socket_path
    env[wc.CONFIG_ENV_VAR] = writer.config_path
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
        f"startup_verify_events = {STARTUP_VERIFY_EVENTS}\n"
        f'export_dir = "{workdir / EXPORT_ROOT}"\n'
        f'backup_dir = "{workdir / BACKUP_ROOT}"\n'
        f"query_row_cap = {QUERY_ROW_CAP}\n"
        f"maintenance_frame_bytes = {MAINTENANCE_FRAME_LIMIT}\n",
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


def _reply(
    socket_path: str,
    frame: dict[str, Any],
    max_frame_bytes: int = proto.DEFAULT_MAX_FRAME_BYTES,
) -> dict[str, Any]:
    """One request and one reply on a raw connection, so the vocabulary boundary is the only rule in the run."""
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(10)
    try:
        sock.connect(socket_path)
        sock.sendall(proto.encode_frame(frame))
        return proto.recv_frame(sock, max_frame_bytes)
    finally:
        sock.close()


def _period() -> tuple[str, str]:
    """The window a read run is given: the protocol keeps every argument a non-empty string."""
    now = time.time()
    return str(now - 60.0), str(now + 60.0)


def _read_request(kind: str, stream_id: str, **extra: str) -> dict[str, Any]:
    """One read request for the stream the case appended, with the period the kind requires."""
    start, end = _period()
    arguments = {
        "period_start": start,
        "period_end": end,
        "filter_column": "stream_id",
        "filter_value": stream_id,
    }
    arguments.update(extra)
    return {"kind": kind, "arguments": arguments}


def _cli_read_args(kind: str, stream_id: str, **extra: str) -> list[str]:
    """The same request as operator options, so the CLI path is the one under test."""
    start, end = _period()
    args = [
        kind,
        "--period-start",
        start,
        "--period-end",
        end,
        "--filter-column",
        "stream_id",
        "--filter-value",
        stream_id,
    ]
    for name, value in extra.items():
        args.extend([f"--{name.replace('_', '-')}", value])
    return args


def _mode(path: Path) -> int:
    """The permission bits as the modules set them, read back from the filesystem."""
    return path.stat().st_mode & 0o777


def _records(store_path: str) -> list[sqlite3.Row]:
    conn = sqlite3.connect(f"file:{store_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(_SELECT_RECORDS).fetchall()
    finally:
        conn.close()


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


class TestQueryReplyShape:
    def test_query_reply_is_the_projection_and_the_counts(self, writer: Writer) -> None:
        stream = "roundtrip-query"
        client = _client(writer.socket_path, stream)
        for _ in range(2):
            _append(client, stream, old=False, previous_hash="")

        reply = _reply(
            writer.maintenance_socket_path, _read_request(mp.KIND_QUERY, stream)
        )
        assert reply["ok"] is True
        assert set(reply) == {"ok", "kind", "rows", "truncated"}
        assert reply["truncated"] is False
        assert len(reply["rows"]) == 2
        for row in reply["rows"]:
            assert set(row) == set(mq.ROW_FIELDS)
            # The projection excludes details_json and the hash-chain fields (REQ-003).
            assert "details_json" not in row
        assert [row["event_seq"] for row in reply["rows"]] == [1, 2]

    def test_filter_column_outside_the_whitelist_is_refused_through_the_cli(
        self, writer: Writer
    ) -> None:
        stream = "roundtrip-query-refused"
        client = _client(writer.socket_path, stream)
        _append(client, stream, old=False, previous_hash="")

        refused = _run_cli(
            writer, *_cli_read_args(mp.KIND_QUERY, stream, filter_column="details_json")
        )
        assert refused.returncode == 1
        assert "maintenance command refused: store_refused" in refused.stderr
        # A refused request appends nothing: the run never started.
        assert _records(writer.store_path) == []


class TestExportWritesInsideItsRoot:
    def test_export_file_and_root_carry_the_asserted_modes(
        self, writer: Writer, workdir: Path
    ) -> None:
        stream = "roundtrip-export"
        client = _client(writer.socket_path, stream)
        _append(client, stream, old=False, previous_hash="")

        run = _run_cli(writer, *_cli_read_args(mp.KIND_EXPORT, stream, format="csv"))
        assert run.returncode == 0
        root = workdir / EXPORT_ROOT
        files = sorted(root.glob("*.csv"))
        assert len(files) == 1
        assert _mode(root) == mex.DIRECTORY_MODE
        assert _mode(files[0]) == mex.FILE_MODE
        # The reply carries the path only as its hash, so the printed line is the hash of the
        # file the run wrote; the run id that names the file is the Writer's job id.
        assert run.stdout == (
            "export: format=csv rows=1 truncated=false "
            f"path_hash={hashlib.sha256(str(files[0]).encode()).hexdigest()}\n"
        )
        lines = files[0].read_text(encoding="utf-8").splitlines()
        assert lines[0] == ",".join(mex.EXPORT_FIELDS)
        assert len(lines) == 2


class TestBackupGenerationAndManifest:
    def test_generation_and_manifest_describe_a_verified_generation(
        self, writer: Writer, workdir: Path
    ) -> None:
        stream = "roundtrip-backup"
        client = _client(writer.socket_path, stream)
        _append(client, stream, old=False, previous_hash="")

        run = _run_cli(writer, "backup")
        assert run.returncode == 0
        root = workdir / BACKUP_ROOT
        generations = sorted(root.glob(f"*{mb.GENERATION_SUFFIX}"))
        assert len(generations) == 1
        assert _mode(root) == mb.DIRECTORY_MODE
        assert _mode(generations[0]) == mb.FILE_MODE
        backup_id = generations[0].stem
        manifest_path = root / f"{backup_id}{mb.MANIFEST_SUFFIX}"
        assert _mode(manifest_path) == mb.FILE_MODE
        # The record is appended after the manifest, so the count is the row the case appended.
        assert run.stdout == f"backup: backup_id={backup_id} rows=1\n"

        manifest = orjson.loads(manifest_path.read_bytes())
        assert set(manifest) == set(mb.MANIFEST_FIELDS)
        assert manifest["backup_id"] == backup_id
        assert manifest["row_count"] == 1
        assert manifest["source_store_path_hash"] == (
            hashlib.sha256(writer.store_path.encode()).hexdigest()
        )
        assert isinstance(manifest["verified_at"], str) and manifest["verified_at"]

        conn = sqlite3.connect(f"file:{writer.store_path}?mode=ro", uri=True)
        try:
            live_uuid = conn.execute(
                "SELECT store_uuid FROM store_meta WHERE id = 1"
            ).fetchone()[0]
        finally:
            conn.close()
        assert manifest["store_uuid"] == live_uuid

        conn = sqlite3.connect(f"file:{generations[0]}?mode=ro", uri=True)
        try:
            assert integrity.verify_all(conn) == []
        finally:
            conn.close()


class TestReplyAtTheConfiguredLimit:
    def test_the_full_cap_reply_is_read_with_the_configured_limit(
        self, writer: Writer
    ) -> None:
        stream = "roundtrip-large-reply"
        client = _client(writer.socket_path, stream)
        pointer = ""
        for _ in range(QUERY_ROW_CAP + 1):
            pointer = _append(client, stream, old=False, previous_hash=pointer)

        request = _read_request(mp.KIND_QUERY, stream)
        # The runtime default cannot carry the full-cap reply; the configured maintenance limit
        # is what reads it, so the truncation the reply reports is the query module's, not the
        # CLI's (AC-3, AC-4).
        with pytest.raises(proto.ProtocolError):
            _reply(writer.maintenance_socket_path, request)
        reply = _reply(
            writer.maintenance_socket_path,
            request,
            max_frame_bytes=MAINTENANCE_FRAME_LIMIT,
        )
        assert len(reply["rows"]) == QUERY_ROW_CAP
        assert reply["truncated"] is True
        assert (
            len(proto.encode_frame(reply, MAINTENANCE_FRAME_LIMIT))
            > proto.DEFAULT_MAX_FRAME_BYTES
        )
        assert _run_cli(writer, *_cli_read_args(mp.KIND_QUERY, stream)).stdout == (
            f"query: rows={QUERY_ROW_CAP} truncated=true\n"
        )


class TestAuditedRecords:
    def test_one_record_per_run_with_the_contract_fields(
        self, writer: Writer, workdir: Path
    ) -> None:
        stream = "roundtrip-records"
        client = _client(writer.socket_path, stream)
        _append(client, stream, old=False, previous_hash="")

        assert _run_cli(writer, *_cli_read_args(mp.KIND_QUERY, stream)).returncode == 0
        assert (
            _run_cli(
                writer, *_cli_read_args(mp.KIND_EXPORT, stream, format="jsonl")
            ).returncode
            == 0
        )
        assert _run_cli(writer, "backup").returncode == 0

        records = _records(writer.store_path)
        assert len(records) == 3
        for record in records:
            assert record["event_type"] == "maintenance_op"
            assert record["source"] == "maintenance"
            assert record["outcome"] == "ok"
            assert (
                set(orjson.loads(record["details_json"]))
                <= (DETAILS_ALLOW_LIST["maintenance_op"])
            )

        by_op = {
            orjson.loads(record["details_json"])["op"]: record for record in records
        }
        assert set(by_op) == {mq.OP_QUERY, mex.OP_EXPORT, mb.OP_BACKUP}
        # Each record names the run it came from: the file the export wrote and the generation
        # the backup accepted. A query run writes no file, so its path key stays the empty value.
        query_details = orjson.loads(by_op[mq.OP_QUERY]["details_json"])
        export_details = orjson.loads(by_op[mex.OP_EXPORT]["details_json"])
        backup_details = orjson.loads(by_op[mb.OP_BACKUP]["details_json"])
        assert query_details["path_hash"] == ""
        export_files = sorted((workdir / EXPORT_ROOT).glob("*.jsonl"))
        assert len(export_files) == 1
        assert export_details["path_hash"] == (
            hashlib.sha256(str(export_files[0]).encode()).hexdigest()
        )
        assert export_details["rows_returned"] == "1"
        generations = sorted((workdir / BACKUP_ROOT).glob(f"*{mb.GENERATION_SUFFIX}"))
        assert len(generations) == 1
        assert backup_details["backup_id"] == generations[0].stem
        assert backup_details["path_hash"] == (
            hashlib.sha256(str(generations[0]).encode()).hexdigest()
        )
        # The query and export records were appended before the backup run copied the store, so
        # the backup record's count is the rows the store held at the copy: the run's row plus
        # the two records.
        assert backup_details["rows_returned"] == "3"
