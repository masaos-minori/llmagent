"""
tests/audit_store/test_maintenance_restore.py
Unit tests for audit_store/maintenance_restore.py (implementation procedure 16).

Covers: validation before any filesystem change, the refusal while the maintenance socket answers,
the `-wal` rule as the offline command's pre-open step, activation as one atomic swap, rollback at a
named verification failure, both files preserved on an unknown failure, the record appended only after
activation, and the identity stamp staying outside the restore path (REQ-007, REQ-008; AC-2, AC-5).

Rows are written through the runtime append path and the connections are closed before a restore
runs, because restore is the offline path. The generation is staged through the backup module, so
the manifest this module reads is the one the backup path writes. The model for the rejected
candidate cases is `tests/db/test_db_recovery.py`, which pins that a rejected candidate leaves the
target untouched.
"""

from __future__ import annotations

import hashlib
import socket
import sqlite3
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import orjson
import pytest
from audit_store import maintenance_backup as backup
from audit_store import maintenance_protocol as protocol
from audit_store import maintenance_restore as mod
from audit_store import store as store_mod
from audit_store.events import AuditEvent
from audit_store.maintenance_store import MaintenanceStore
from audit_store.writer_config import WriterConfig

DB = "audit.sqlite"
NOW = time.time()
PLACEHOLDER_HASH = "0" * 64
RUN_ID = "run-1"
EMITTED: list[AuditEvent] = []

Env = tuple[Path, Path, str]


@pytest.fixture(autouse=True)
def clear_emitted() -> None:
    """Reset the recorded events between tests."""
    EMITTED.clear()


def _recorder() -> Callable[[AuditEvent], str]:
    """Stand in for the runtime append path, the callable `run_restore()` takes."""

    def record(event: AuditEvent) -> str:
        EMITTED.append(event)
        return PLACEHOLDER_HASH

    return record


def _config(store_path: Path, backup_root: Path) -> WriterConfig:
    """The default configuration with the store path and the backup root replaced."""
    defaults = WriterConfig()
    values = {
        field_name: getattr(defaults, field_name) for field_name in defaults.__dict__
    }
    values["store_path"] = str(store_path)
    values["backup_dir"] = str(backup_root)
    return WriterConfig(**values)


def _event(event_seq: int) -> AuditEvent:
    """A stored row for the generation to carry."""
    return AuditEvent(
        event_id=f"{event_seq:08d}",
        event_type="maintenance_op",
        occurred_at=NOW,
        service="agent",
        stream_id="st",
        event_seq=event_seq,
        source="test",
        actor_type="service",
        actor_id_hash=PLACEHOLDER_HASH,
        outcome="ok",
        details_json={"op": "query"},
    )


@pytest.fixture
def env(tmp_path: Path) -> Iterator[Env]:
    """A live store with one row, one verified generation in the root, and no answering socket."""
    store_path = tmp_path / DB
    runtime = store_mod.AuditStore(str(store_path))
    runtime.append(_event(1))
    maintenance = MaintenanceStore(str(store_path))
    root = tmp_path / "backups"
    backup.run_backup(
        maintenance,
        append=_recorder(),
        config=_config(store_path, root),
        request=protocol.parse_maintenance_request(
            {"kind": protocol.KIND_BACKUP, "arguments": {}}
        ),
        run_id=RUN_ID,
    )
    maintenance.close()
    runtime.close()
    EMITTED.clear()
    yield store_path, root, str(tmp_path / "not-listening.sock")


def _run(env: Env) -> mod.RestoreResult:
    """One restore run on the staged generation."""
    store_path, root, socket_path = env
    return mod.run_restore(_config(store_path, root), RUN_ID, _recorder(), socket_path)


def _generation(env: Env) -> Path:
    _, root, _ = env
    return root / f"{RUN_ID}{backup.GENERATION_SUFFIX}"


def _manifest_path(env: Env) -> Path:
    _, root, _ = env
    return root / f"{RUN_ID}{backup.MANIFEST_SUFFIX}"


def _rewrite_manifest(env: Env, field: str, value: object) -> None:
    """One manifest field changed, so a mismatch case keeps the candidate itself valid."""
    manifest = dict(backup.read_manifest(_manifest_path(env)) or {})
    manifest[field] = value
    _manifest_path(env).write_text(
        orjson.dumps(manifest).decode("utf-8"), encoding="utf-8"
    )


def _aside(env: Env) -> Path:
    store_path, _, _ = env
    return store_path.with_name(store_path.name + mod.PRE_RESTORE_SUFFIX)


def _tamper_generation(env: Env) -> None:
    """Break the chain on the staged generation through a plain connection."""
    conn = sqlite3.connect(str(_generation(env)), isolation_level=None)
    conn.execute(
        "UPDATE audit_events SET record_hash = ? WHERE event_id = ?",
        (PLACEHOLDER_HASH, "00000001"),
    )
    conn.close()


class TestValidationBeforeActivation:
    def test_a_validated_generation_is_activated_and_recorded(self, env: Env) -> None:
        store_path, _, _ = env
        before = store_path.read_bytes()
        result = _run(env)
        assert result.backup_id == RUN_ID
        assert result.store_path == str(store_path)
        assert result.aside_path == str(_aside(env))
        assert result.rows_returned == 1
        # The pre-restore file is the original content, kept rather than deleted.
        assert _aside(env).read_bytes() == before
        assert EMITTED[0].event_type == "maintenance_op"
        assert EMITTED[0].details_json["op"] == "restore"
        assert EMITTED[0].details_json["backup_id"] == RUN_ID
        assert (
            EMITTED[0].details_json["path_hash"]
            == hashlib.sha256(str(store_path).encode("utf-8")).hexdigest()
        )
        assert EMITTED[0].details_json["rows_returned"] == "1"
        assert EMITTED[0].details_json["format"] == ""
        assert EMITTED[0].details_json["truncated"] == ""

    def test_a_manifest_field_mismatch_leaves_the_target_untouched(
        self, env: Env
    ) -> None:
        store_path, _, _ = env
        before = store_path.read_bytes()
        _rewrite_manifest(env, "user_version", 3)
        with pytest.raises(mod.RestoreError, match="does not match the manifest"):
            _run(env)
        assert store_path.read_bytes() == before
        assert not _aside(env).exists()
        assert EMITTED == []

    def test_a_generation_not_in_the_root_is_refused(self, env: Env) -> None:
        store_path, _, _ = env
        before = store_path.read_bytes()
        _generation(env).unlink()
        with pytest.raises(
            mod.RestoreError, match="is not in the configured backup root"
        ):
            _run(env)
        assert store_path.read_bytes() == before
        assert not _aside(env).exists()

    def test_a_candidate_with_no_identity_row_is_refused_not_recreated(
        self, env: Env
    ) -> None:
        store_path, _, _ = env
        before = store_path.read_bytes()
        _generation(env).unlink()
        sqlite3.connect(str(_generation(env)), isolation_level=None).close()
        with pytest.raises(
            mod.RestoreError, match="carries no store_meta identity row"
        ):
            _run(env)
        assert store_path.read_bytes() == before
        assert EMITTED == []

    def test_a_generation_from_another_store_path_is_refused(self, env: Env) -> None:
        store_path, _, _ = env
        before = store_path.read_bytes()
        _rewrite_manifest(
            env,
            "source_store_path_hash",
            hashlib.sha256(b"/opt/llm/data/other.sqlite").hexdigest(),
        )
        with pytest.raises(mod.RestoreError, match="backed up from another store path"):
            _run(env)
        assert store_path.read_bytes() == before
        assert EMITTED == []

    def test_a_stale_sidecar_refuses_before_any_filesystem_change(
        self, env: Env
    ) -> None:
        # The rule stays on this module; the offline command applies it before it opens the live
        # store, because its own append connection creates the sidecar (owner decision of
        # 2026-12-08). The order the command applies it in is pinned by
        # `tests/audit_store/test_maintenance_cli.py`.
        store_path, _, _ = env
        before = store_path.read_bytes()
        store_path.with_name(store_path.name + "-wal").write_bytes(b"stale frames")
        with pytest.raises(
            mod.RestoreError, match="refuses before any filesystem change"
        ):
            mod.refuse_open_wal(store_path)
        assert store_path.read_bytes() == before
        assert not _aside(env).exists()

    def test_the_run_does_not_apply_the_sidecar_refusal_itself(self, env: Env) -> None:
        # A sidecar that exists because the caller has the store open is not this run's refusal:
        # the run activates, and the file it replaced is kept aside.
        store_path, _, _ = env
        store_path.with_name(store_path.name + "-wal").write_bytes(
            b"the caller's frames"
        )
        result = _run(env)
        assert result.store_path == str(store_path)
        assert _aside(env).is_file()

    def test_the_identity_stamp_is_not_part_of_the_restore_path(self, env: Env) -> None:
        # The candidate is read through the maintenance grant, which refuses any write, so the
        # restore path cannot stamp an identity onto a generation.
        store_path, _, _ = env
        result = _run(env)
        granted = backup.open_granted(Path(result.store_path))
        try:
            with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
                granted.execute("UPDATE store_meta SET generation = 9 WHERE id = 1")
        finally:
            granted.close()
        row = (
            sqlite3.connect(str(_aside(env)), isolation_level=None)
            .execute(backup.IDENTITY_QUERY)
            .fetchone()
        )
        manifest = backup.read_manifest(_manifest_path(env))
        assert manifest is not None and row is not None
        assert int(row[1]) == int(manifest["generation"])


class TestLiveWriterRefusal:
    def test_restore_refuses_while_the_maintenance_socket_answers(
        self, env: Env
    ) -> None:
        store_path, root, _ = env
        before = store_path.read_bytes()
        path = str(store_path.parent / "answers.sock")
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        server.bind(path)
        server.listen(1)
        try:
            with pytest.raises(
                mod.RestoreError, match="restore runs only with the Writer stopped"
            ):
                mod.run_restore(_config(store_path, root), RUN_ID, _recorder(), path)
        finally:
            server.close()
        assert store_path.read_bytes() == before
        assert not _aside(env).exists()
        assert EMITTED == []

    def test_a_socket_that_does_not_answer_is_not_refused(self, env: Env) -> None:
        assert _run(env).rows_returned == 1


class TestRollbackAndPreservation:
    def test_a_named_verification_failure_rolls_the_original_back(
        self, env: Env
    ) -> None:
        store_path, _, _ = env
        before = store_path.read_bytes()
        _tamper_generation(env)
        with pytest.raises(mod.RestoreError, match="rolled back"):
            _run(env)
        assert store_path.read_bytes() == before
        assert EMITTED == []

    def test_an_unknown_failure_preserves_both_files(
        self, env: Env, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        store_path, _, _ = env
        before = store_path.read_bytes()

        def refuse(store: Path) -> tuple[list[object], int]:
            raise sqlite3.DatabaseError("cannot read the activated store")

        monkeypatch.setattr(mod, "verify_activated", refuse)
        with pytest.raises(mod.RestoreError, match="both files are preserved"):
            _run(env)
        assert store_path.is_file()
        assert store_path.read_bytes() != before
        assert _aside(env).read_bytes() == before
        assert EMITTED == []

    def test_a_failure_before_the_swap_returns_the_original(
        self, env: Env, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        store_path, _, _ = env
        before = store_path.read_bytes()

        def refuse(candidate: Path, store: Path) -> None:
            raise OSError("no space left on device")

        monkeypatch.setattr(mod, "activate", refuse)
        with pytest.raises(mod.RestoreError, match="the original is back"):
            _run(env)
        assert store_path.read_bytes() == before
        assert EMITTED == []


def test_a_generation_that_is_not_a_database_is_refused(env: Env) -> None:
    store_path, root, _ = env
    _generation(env).write_bytes(b"not a database" * 200)

    with pytest.raises(mod.RestoreError, match="cannot be read as an audit store"):
        mod.validate_candidate(_config(store_path, root), RUN_ID)


@pytest.mark.parametrize("field", ["generation", "user_version"])
def test_a_non_numeric_manifest_field_is_refused(env: Env, field: str) -> None:
    store_path, root, _ = env
    _rewrite_manifest(env, field, "not-a-number")

    with pytest.raises(mod.RestoreError, match="is not a number"):
        mod.validate_candidate(_config(store_path, root), RUN_ID)
