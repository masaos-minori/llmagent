"""tests/integration/test_session_recovery.py

Integration tests: Agent Session <-> SQLite, real corruption + recovery
(TC-E01 through TC-E05).

Companion to test_session_sqlite.py (TC-B01-B08, which covers WAL/busy
-lock/FK/rollback but not physical corruption or recover_corruption()).
Uses the corrupt_wal_db fixture (tests/integration/conftest.py) for a
real, byte-truncated SQLite file rather than a MagicMock connection
(see tests/test_db_maintenance.py::TestRecoverCorruption for the
existing mock-based unit coverage this file complements).

Neither AgentSession nor recover_corruption() accept a direct db_path override (confirmed by
direct read of agent/session.py and db/recovery.py); both take the typed configuration, so
`_db_config()` below supplies the config that points their target path at the fixture's
session DB file.
"""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from unittest.mock import patch

import pytest
from db.config import DbConfig

from tests.integration.conftest import (
    _VEC_SO,
    apply_session_schema,
    hold_write_lock,
)


def _db_config(tmp_path: Path, session_db_path: str) -> DbConfig:
    """Typed configuration pointing at session_db_path.

    rag/workflow paths are unused placeholders in tmp_path -- DbConfig
    only requires their parent directory to exist, not the files themselves.
    sqlite_timeout/sqlite_busy_timeout_ms are shortened so lock-contention
    tests (E05) resolve quickly instead of waiting out the 30s default.
    sqlite_vec_so is supplied so the logical verification can read the canonical
    vec0 table that the canonical fixture creates; the fail-closed logical layer
    would otherwise report a healthy canonical database as inconsistent.
    """
    return DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=session_db_path,
        workflow_db_path=str(tmp_path / "workflow.sqlite"),
        sqlite_timeout=1,
        sqlite_busy_timeout_ms=500,
        sqlite_vec_so=_VEC_SO,
    )


def test_e01_session_start_on_corrupted_db_raises(
    corrupt_wal_db: str, tmp_path: Path
) -> None:
    """AgentSession.start() on a physically corrupted DB raises, not a silent session_id=None."""
    from agent.session import AgentSession

    cfg = _db_config(tmp_path, corrupt_wal_db)

    session = AgentSession(db_config=cfg)
    with pytest.raises((sqlite3.DatabaseError, sqlite3.OperationalError)):
        session.start()
    assert session.session_id is None


def test_e02_recover_corruption_raises_uncaught_database_error(
    corrupt_wal_db: str, tmp_path: Path
) -> None:
    """_run_integrity_check()'s except clause now catches Exception broadly
    (widened since this test was first written, per its own follow-up
    candidate below), so sqlite3.DatabaseError from the corrupt target no
    longer propagates uncaught -- recover_corruption() classifies it and
    proceeds to _restore_from_backup(), which then finds the supplied
    backup_path itself isn't a valid SQLite file either (placeholder text),
    and returns a graceful "bad_backup" result rather than raising.

    Historical note (no longer current): this test used to document a latent
    bug where _run_integrity_check()'s except clause only caught
    (sqlite3.OperationalError, ValueError, RuntimeError), letting
    sqlite3.DatabaseError from `PRAGMA journal_mode=WAL` propagate uncaught.
    """
    from db.recovery import recover_corruption

    cfg = _db_config(tmp_path, corrupt_wal_db)
    backup_path = str(tmp_path / "backup.sqlite")
    Path(backup_path).write_bytes(
        b"placeholder backup -- presence is all that matters here"
    )

    result = recover_corruption(
        db_config=cfg, backup_path=backup_path, target="session"
    )
    assert result.success is False
    assert result.action == "bad_backup"


def test_e03_recover_corruption_no_backup_raises_uncaught_database_error(
    corrupt_wal_db: str, tmp_path: Path
) -> None:
    """Same widened except-clause behavior as test_e02 (see its docstring),
    with no backup_path at all -- the corrupt target is classified rather
    than raising, and _restore_from_backup()'s own None-check then produces
    action="no_backup"."""
    from db.recovery import recover_corruption

    cfg = _db_config(tmp_path, corrupt_wal_db)

    result = recover_corruption(db_config=cfg, backup_path=None, target="session")
    assert result.success is False
    assert result.action == "no_backup"


def test_e04_recover_corruption_dry_run_raises_before_mutation_check(
    corrupt_wal_db: str, tmp_path: Path
) -> None:
    """Same widened except-clause behavior as test_e02 (see its docstring).
    dry_run=True short-circuits recover_corruption() before it ever reaches
    _restore_from_backup(): the corrupt-condition dry_run branch returns
    action="error" without touching the file, preserving the "no mutation"
    guarantee."""
    from db.recovery import recover_corruption

    cfg = _db_config(tmp_path, corrupt_wal_db)
    before_mtime = Path(corrupt_wal_db).stat().st_mtime
    before_size = Path(corrupt_wal_db).stat().st_size

    result = recover_corruption(
        db_config=cfg, backup_path=None, target="session", dry_run=True
    )
    assert result.success is False
    assert result.dry_run is True

    after_mtime = Path(corrupt_wal_db).stat().st_mtime
    after_size = Path(corrupt_wal_db).stat().st_size
    assert before_mtime == after_mtime
    assert before_size == after_size


def test_e05_concurrent_session_start_under_exclusive_lock(tmp_path: Path) -> None:
    """Extends TC-B02's pattern (test_session_sqlite.py), but driven through
    AgentSession.start() itself rather than raw SQL -- confirms the documented
    "no try/except, propagates" behavior is the actual behavior through the
    real class, not just raw SQL.
    """
    from agent.session import AgentSession

    db_path = str(tmp_path / "e05.sqlite")
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    apply_session_schema(conn)
    conn.commit()
    conn.close()

    cfg = _db_config(tmp_path, db_path)

    lock_t = hold_write_lock(db_path, 2.0)
    time.sleep(0.1)  # let lock thread acquire before starting the session
    try:
        session = AgentSession(db_config=cfg)
        with pytest.raises(sqlite3.OperationalError, match="database is locked"):
            session.start()
    finally:
        lock_t.join(timeout=3.0)


def test_e06_recover_corruption_unknown_preserves_session_db(tmp_path: Path) -> None:
    """UNKNOWN classification preserves the session DB file untouched."""
    from unittest.mock import patch

    from db.recovery import DbCondition, recover_corruption

    session_db = tmp_path / "session.sqlite"
    original_bytes = b"not a real sqlite file, but presence/content is what matters"
    session_db.write_bytes(original_bytes)
    cfg = _db_config(tmp_path, str(session_db))

    with patch(
        "db.recovery._run_integrity_check",
        return_value=(DbCondition.UNKNOWN, "simulated unclassifiable failure"),
    ):
        with patch("db.recovery._restore_from_backup") as mock_restore:
            result = recover_corruption(db_config=cfg, target="session")

    mock_restore.assert_not_called()
    assert result.success is False
    assert result.action == "preserved_operator_intervention_required"
    assert "operator intervention required" in (result.detail or "")
    assert session_db.read_bytes() == original_bytes


def _make_partial_session_db(tmp_path: Path, table_to_drop: str | None = None) -> str:
    """Create a session.sqlite with optional table dropped, return path."""
    from db.schema_sql import build_session_schema_sql

    db_path = str(tmp_path / "partial.sqlite")
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    schema = build_session_schema_sql(4)
    if table_to_drop:
        # Drop the specified table from the schema before executing
        tables_to_drop = [table_to_drop]
        for tbl in tables_to_drop:
            schema = schema.replace(f"\nCREATE TABLE IF NOT EXISTS {tbl}", "")
            schema = schema.replace(f"\nCREATE INDEX IF NOT EXISTS idx_{tbl}", "")
    apply_session_schema(conn, schema)
    conn.commit()
    conn.close()
    return db_path


def _make_orphaned_message_db(tmp_path: Path) -> str:
    """Create a session.sqlite with an orphaned messages row, return path."""

    db_path = str(tmp_path / "orphan_msg.sqlite")
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    apply_session_schema(conn)
    conn.execute(
        "INSERT INTO sessions(session_id, created_at) VALUES (1, '2026-01-01T00:00:00Z')"
    )
    conn.execute(
        "INSERT INTO messages(message_id, session_id, role, content) VALUES (9999, 9999, 'user', 'orphan_content_placeholder')"
    )
    conn.commit()
    conn.close()
    return db_path


def test_e07_session_logical_verify_failed_on_missing_table(tmp_path: Path) -> None:
    """Recovering from a backup missing the canonical event table fails the domain identity check."""
    from db.recovery import DbCondition, recover_corruption

    session_db = tmp_path / "session.sqlite"
    backup_db = tmp_path / "backup.sqlite"
    # Create a backup with the legacy session tables only, without the canonical event table.
    backup_conn = sqlite3.connect(str(backup_db))
    # Only create the sessions table, not the full schema
    sessions_ddl = """
CREATE TABLE IF NOT EXISTS sessions(
    session_id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""
    backup_conn.executescript(sessions_ddl)
    backup_conn.commit()
    backup_conn.close()
    # Corrupt the target DB so recovery is triggered
    session_db.write_bytes(b"corrupted data")
    cfg = _db_config(tmp_path, str(session_db))

    with patch(
        "db.recovery._run_integrity_check",
        side_effect=[
            (DbCondition.CORRUPTION, "DB corruption"),  # current DB
            (DbCondition.HEALTHY, None),  # backup
        ],
    ):
        # session_db/backup_db are real files created above, so their own
        # .exists() checks resolve naturally -- no need to (and, since
        # _restore_from_backup() now also probes for nonexistent -wal/-shm
        # sidecar files via Path.exists(), actively harmful to) blanket-patch
        # Path.exists() to always return True.
        result = recover_corruption(
            db_config=cfg,
            backup_path=str(backup_db),
            target="session",
        )

    assert result.success is False
    assert result.action == "backup_wrong_domain"
    assert "episodic_events" in (result.detail or "")


# ── Canonical Episodic shape (amem003 REQ-012) ───────────────────────────────


def _make_canonical_session_db(tmp_path: Path, name: str) -> str:
    """Create a session.sqlite on the canonical shape with one event, return path."""
    db_path = str(tmp_path / name)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    apply_session_schema(conn)
    conn.execute(
        "INSERT INTO episodic_events(event_id, event_type, resolution_state, content, importance) "
        "VALUES ('canonical_event', 'failure', 'unresolved', 'canonical content', 0.5)"
    )
    conn.execute(
        "INSERT INTO episodic_events_fts(event_id, content, summary, entities) "
        "VALUES ('canonical_event', 'canonical content', '', '[]')"
    )
    conn.commit()
    conn.close()
    return db_path


@pytest.mark.skipif(
    not Path(_VEC_SO).exists(),
    reason="sqlite-vec extension required for the canonical vec0 table",
)
def test_e08_canonical_data_survives_backup_and_restore(tmp_path: Path) -> None:
    """A backup taken from a canonical session DB preserves the canonical event row."""
    from db.recovery import DbCondition, recover_corruption

    session_db = _make_canonical_session_db(tmp_path, "session.sqlite")
    backup_db = tmp_path / "backup.sqlite"
    src = sqlite3.connect(session_db)
    dst = sqlite3.connect(str(backup_db))
    src.backup(dst)
    dst.close()
    src.close()

    Path(session_db).write_bytes(b"corrupted data")
    cfg = _db_config(tmp_path, session_db)

    with patch(
        "db.recovery._run_integrity_check",
        side_effect=[
            (DbCondition.CORRUPTION, "DB corruption"),  # current DB
            (DbCondition.HEALTHY, None),  # backup
            (DbCondition.HEALTHY, None),  # staged candidate
            (DbCondition.HEALTHY, None),  # post-restore
        ],
    ):
        result = recover_corruption(
            db_config=cfg, backup_path=str(backup_db), target="session"
        )

    assert result.success is True
    assert result.action == "restored"
    restored = sqlite3.connect(str(tmp_path / "session.sqlite"))
    row = restored.execute(
        "SELECT event_id FROM episodic_events WHERE event_id = 'canonical_event'"
    ).fetchone()
    restored.close()
    assert row is not None


def test_e09_backup_missing_canonical_event_table_is_refused(tmp_path: Path) -> None:
    """The session-domain identity expectation includes the canonical event table."""
    from db.recovery import DbCondition, recover_corruption

    legacy_db = _make_canonical_session_db(tmp_path, "legacy_source.sqlite")
    backup_db = tmp_path / "legacy_backup.sqlite"
    src = sqlite3.connect(legacy_db)
    dst = sqlite3.connect(str(backup_db))
    src.backup(dst)
    dst.execute("DROP TABLE IF EXISTS episodic_events")
    dst.commit()
    dst.close()
    src.close()

    session_db = tmp_path / "session.sqlite"
    Path(session_db).write_bytes(b"corrupted data")
    cfg = _db_config(tmp_path, str(session_db))

    with patch(
        "db.recovery._run_integrity_check",
        side_effect=[
            (DbCondition.CORRUPTION, "DB corruption"),  # current DB
            (DbCondition.HEALTHY, None),  # backup
        ],
    ):
        result = recover_corruption(
            db_config=cfg, backup_path=str(backup_db), target="session"
        )

    assert result.success is False
    assert result.action == "backup_wrong_domain"
    assert "episodic_events" in (result.detail or "")


# ── Vector-disabled schema mode (ADR-008 INV-21 recovery half) ────────────────


def _disabled_config(tmp_path: Path, session_db_path: str) -> DbConfig:
    """Typed configuration of the vector-disabled mode; the extension path is unusable."""
    return DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=session_db_path,
        workflow_db_path=str(tmp_path / "workflow.sqlite"),
        sqlite_timeout=1,
        sqlite_busy_timeout_ms=500,
        sqlite_vec_so="/nonexistent/vec0.so",
        session_vector_enabled=False,
    )


def _build_disabled_session_db(path: Path, *, corrupt: bool) -> None:
    from db.schema_sql import build_session_schema_sql
    from shared.vector_validation import get_embedding_dims

    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(
        build_session_schema_sql(get_embedding_dims(), vector_enabled=False)
    )
    conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
    conn.commit()
    conn.close()
    if corrupt:
        size = path.stat().st_size
        with open(path, "r+b") as f:
            f.seek(size // 2)
            f.truncate()


def test_e06_vector_disabled_session_is_restored_from_a_verified_backup(
    tmp_path: Path,
) -> None:
    from db.recovery import recover_corruption

    live = tmp_path / "live.sqlite"
    backup = tmp_path / "backup.sqlite"
    _build_disabled_session_db(backup, corrupt=False)
    _build_disabled_session_db(live, corrupt=True)
    cfg = _disabled_config(tmp_path, str(live))

    result = recover_corruption(
        db_config=cfg, backup_path=str(backup), target="session"
    )

    assert result.success is True
    assert result.action == "restored"
    conn = sqlite3.connect(str(live))
    try:
        assert conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 1
        tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
    finally:
        conn.close()
    assert "episodic_events_vec" not in tables


def test_e07_invalid_backup_is_rejected_and_the_live_database_is_untouched(
    tmp_path: Path,
) -> None:
    from db.recovery import recover_corruption

    live = tmp_path / "live.sqlite"
    backup = tmp_path / "backup.sqlite"
    _build_disabled_session_db(live, corrupt=True)
    backup.write_bytes(b"not a verified sqlite backup" * 4)
    before = live.read_bytes()
    cfg = _disabled_config(tmp_path, str(live))

    result = recover_corruption(
        db_config=cfg, backup_path=str(backup), target="session"
    )

    assert result.success is False
    assert result.action == "bad_backup"
    assert live.read_bytes() == before

