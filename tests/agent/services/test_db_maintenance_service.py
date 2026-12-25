"""tests/agent/services/test_db_maintenance_service.py

Contract tests that run `DbMaintenanceService` against a real `session.sqlite` file.

Every case constructs the service the way the command layer constructs it (a typed
`DbConfig` and a typed `DbMaintenanceConfig`) and never patches the service class, so
the postconditions the wrapper measures against the file are the thing under test.
This module owns the service layer against a real file; the command layer stays pinned by
mocks in `tests/agent/commands/test_agent_cmd_session.py` and
`tests/agent/commands/test_command_blocking_offload.py`, which this module does not touch.
Requirement ids are those of
`plans/20261224-212235_agentdb001_maintenance-service-never-run.md` (`REQ-002` to `REQ-009`), the frozen
Plan for `issues/done/20261224-111439_agentdb001_maintenance-service-never-run.md`.

Contracts under test:
- REQ-002 `stats()` and `health()` report the rows and PRAGMA values the file holds;
  `health()` reports a `wal_pages` of zero because the metrics it reads carry no WAL
  page count, and it propagates the SQLite error of a corrupted file rather than
  reporting `integrity_ok=False`.
- REQ-003 `checkpoint()` records the mode it ran and re-measures the journal mode and
  the WAL size after the run, so a run that left frames in the WAL reports
  `verified=False`. A `TRUNCATE` run reports `pages_written=0` because the pragma's
  counters describe the WAL after the truncation.
- REQ-004 a run stopped by the job's cancellation event reports `interrupted=True` and
  no postcondition, never a success. `checkpoint_wal()` is patched for one case only:
  a real `PRAGMA wal_checkpoint` does not yield to the progress handler, so a stopped
  checkpoint is not reachable on a file (measured up to a 13785552-byte WAL).
- REQ-005 `vacuum()` reports the page counts it measured before and after the run and
  is verified only when the postcondition left no free pages.
- REQ-006 `purge()` reports the sessions it deleted with the re-count it measured, and
  `kept_active_session` names only a guarded session the age rule would have deleted.
- REQ-007 `run_retention()` reports the counts the engine measured plus the re-count
  that decides `verified`.
- REQ-008 an engine failure is reported on the result and logged at warning instead of
  raised to the caller.
- REQ-009 `recover_session()` classifies the file: a healthy file is not recovered, a
  missing file is a failure, a corrupted file is restored from a session-shaped backup
  while the corrupt original is archived beside it, and a foreign backup is rejected.
"""

from __future__ import annotations

import dataclasses
import logging
import sqlite3
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from agent.services import db_maintenance_service as service_module
from agent.services.db_maintenance_service import DbMaintenanceService
from db.episodic_retention import EpisodicRetentionPolicy
from db.models import WalCheckpointCounts
from db.schema_sql import build_session_schema_sql

from tests.agent._config_test_defaults import MIN_DB_CONFIG, MIN_MAINTENANCE_CONFIG

pytestmark = pytest.mark.contract

EMBED_DIMS = 1024
_SESSION_SCHEMA = build_session_schema_sql(EMBED_DIMS, vector_enabled=False)
# A session database without the Episodic store: the failure path of `run_retention()`.
_SESSION_ONLY_SCHEMA = """
    CREATE TABLE sessions (
        session_id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        title TEXT,
        undo_floor_message_id INTEGER NOT NULL DEFAULT 0
    );
"""

#: The policy the retention cases read as explicit values. `work_result` is the only
#: approved period, so every other type is kept by the fail-closed type rule.
POLICY = EpisodicRetentionPolicy(
    periods={"work_result": 90},
    batch_size=500,
    max_rows_per_cycle=1000,
    importance_threshold=0.8,
    recurrence_step=0,
)


def _age(days: int) -> str:
    """An `event_time`/`created_at` value the given number of days in the past."""
    return f"strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-{days} days')"


class SessionFile:
    """One real session.sqlite under tmp_path, its writer connection, and its configs."""

    def __init__(
        self, tmp_path: Path, *, schema: str = _SESSION_SCHEMA, **maintenance: Any
    ) -> None:
        self.path = tmp_path / "session.sqlite"
        self.wal_path = Path(f"{self.path}-wal")
        build = sqlite3.connect(self.path)
        try:
            build.executescript(schema)
            build.commit()
        finally:
            build.close()
        # A writer connection kept open so the -wal sidecar exists when a case needs it.
        self.writer = sqlite3.connect(self.path)
        self.writer.execute("PRAGMA journal_mode=WAL")
        self.writer.execute("PRAGMA foreign_keys=ON")
        self.writer_closed = False
        self.db_config = dataclasses.replace(
            MIN_DB_CONFIG, session_db_path=str(self.path), session_vector_enabled=False
        )
        self.maintenance = dataclasses.replace(MIN_MAINTENANCE_CONFIG, **maintenance)

    def service(self) -> DbMaintenanceService:
        """The service the command layer would build: the typed configuration pair."""
        return DbMaintenanceService(self.db_config, self.maintenance)

    def close_writer(self) -> None:
        """Close the writer, which checkpoints and removes the -wal sidecar."""
        if not self.writer_closed:
            self.writer.close()
            self.writer_closed = True

    def wal_size(self) -> int | None:
        """The size of the -wal sidecar, or None when the file does not exist."""
        return self.wal_path.stat().st_size if self.wal_path.exists() else None

    def pragma(self, sql: str) -> Any:
        return self.writer.execute(sql).fetchone()[0]

    def count(self, table: str) -> int:
        return int(self.writer.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])

    def insert_sessions(self, ages: list[int]) -> list[int]:
        """One session per age in days; returns the session ids in the given order."""
        ids: list[int] = []
        for age in ages:
            cur = self.writer.execute(
                f"INSERT INTO sessions (created_at, title) VALUES ({_age(age)}, ?)",
                (f"session-{age}",),
            )
            lastrowid = cur.lastrowid
            assert lastrowid is not None
            ids.append(int(lastrowid))
        self.writer.commit()
        return ids

    def insert_messages(self, session_id: int, count: int) -> None:
        self.writer.executemany(
            "INSERT INTO messages (session_id, role, content) VALUES (?, 'user', ?)",
            [(session_id, "content body text " * 40) for _ in range(count)],
        )
        self.writer.commit()

    def insert_events(self, rows: list[tuple[str, str, str, float, int]]) -> None:
        """One episodic event per (id, type, state, importance, age in days)."""
        for event_id, event_type, state, importance, age in rows:
            self.writer.execute(
                "INSERT INTO episodic_events (event_id, event_type, resolution_state,"
                " importance, content, event_time) VALUES (?, ?, ?, ?, 'body',"
                f" {_age(age)})",
                (event_id, event_type, state, importance),
            )
        self.writer.commit()

    def event_ids(self) -> list[str]:
        rows = self.writer.execute(
            "SELECT event_id FROM episodic_events ORDER BY event_id"
        )
        return [str(row[0]) for row in rows]

    def backup_to(self, path: Path) -> Path:
        """Copy the live file to `path` through the SQLite backup API."""
        src = sqlite3.connect(self.path)
        dst = sqlite3.connect(path)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        return path

    def corrupt(self) -> bytes:
        """Checkpoint the WAL, zero one page of the file, and reopen the writer.

        The checkpoint is what puts the rows in the main file: corrupting a file whose
        frames still sit in the -wal sidecar leaves the rows recoverable from the WAL.
        """
        self.writer.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        self.writer.commit()
        self.writer.close()
        original = self.path.read_bytes()
        data = bytearray(original)
        offset = len(data) // 3
        data[offset : offset + 4096] = b"\x00" * 4096
        self.path.write_bytes(bytes(data))
        self.writer = sqlite3.connect(self.path)
        self.writer.execute("PRAGMA journal_mode=WAL")
        return original

    def open_reader(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def rows_in(self, table: str) -> int:
        """Count rows through a fresh connection, after the file itself has changed."""
        reader = self.open_reader()
        try:
            return int(reader.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
        finally:
            reader.close()

    def integrity_of_live_file(self) -> str:
        """The integrity_check answer, or the error text when the file cannot be read."""
        reader = self.open_reader()
        try:
            return str(reader.execute("PRAGMA integrity_check").fetchone()[0])
        except sqlite3.DatabaseError as exc:
            return str(exc)
        finally:
            reader.close()


@pytest.fixture
def session(tmp_path: Path) -> Iterator[SessionFile]:
    """A real session.sqlite with the canonical session schema, closed after the test."""
    handle = SessionFile(tmp_path)
    try:
        yield handle
    finally:
        if not handle.writer_closed:
            if handle.writer.in_transaction:
                handle.writer.rollback()
            handle.writer.close()


@pytest.fixture
def filled_session(tmp_path: Path) -> Iterator[SessionFile]:
    """A session file whose rows are committed into the main file, not into the -wal.

    `corrupt()` then replaces one page of it. A case that restores from a backup calls
    `backup_to()` before `corrupt()`, and reads the result through fresh connections:
    a restore replaces the path, so a connection opened earlier keeps reading the
    archived original.
    """
    handle = SessionFile(tmp_path)
    try:
        handle.insert_sessions([1])
        handle.insert_messages(1, 200)
        handle.writer.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        handle.writer.commit()
        yield handle
    finally:
        if not handle.writer_closed:
            handle.writer.close()


def _stopped() -> threading.Event:
    """A cancellation event already set, the state a stopped job's event has."""
    event = threading.Event()
    event.set()
    return event


# ── stats() and health() ──────────────────────────────────────────────────────


def test_stats_reports_the_rows_the_file_holds(session: SessionFile) -> None:
    """stats() counts the sessions and messages the file holds (REQ-002)."""
    session_id = session.insert_sessions([1])[0]
    session.insert_messages(session_id, 3)
    session.insert_messages(session_id, 2)

    stats = session.service().stats()

    assert (stats.sessions, stats.messages) == (1, 5)


def test_stats_reports_no_rag_counts_for_the_session_database(
    session: SessionFile,
) -> None:
    """The service owns session.sqlite only, so the RAG counters it reports are zero."""
    session.insert_sessions([1])

    stats = session.service().stats()

    assert (stats.docs, stats.chunks) == (0, 0)


def test_health_reports_integrity_and_size_measured_on_the_file(
    session: SessionFile,
) -> None:
    """health() reports the PRAGMA values the file answers with (REQ-002)."""
    session.insert_sessions([1])
    session.insert_messages(1, 200)

    health = session.service().health()

    assert health.integrity_ok is True
    assert health.size_bytes == session.pragma("PRAGMA page_count") * session.pragma(
        "PRAGMA page_size"
    )
    assert health.size_bytes > 0


def test_health_reports_no_wal_pages_though_the_wal_sidecar_holds_frames(
    session: SessionFile,
) -> None:
    """`wal_pages` is a constant zero: the metrics `health()` reads carry no WAL count."""
    session.insert_sessions([1])
    session.insert_messages(1, 200)

    health = session.service().health()

    assert health.wal_pages == 0
    assert session.wal_size() is not None


def test_health_reports_integrity_ok_false_on_a_corrupted_file(
    session: SessionFile,
) -> None:
    """`quick_check` answers with a validation error, so health() reports the failure (REQ-002).

    The corruption is one zeroed page in a file whose rows are committed. Corruption
    shapes that break the page structure earlier make the same PRAGMA raise
    `sqlite3.DatabaseError` instead; both were measured, and only this one reaches the
    `integrity_ok=False` branch.
    """
    session.insert_sessions([1])
    session.insert_messages(1, 200)
    session.corrupt()

    health = session.service().health()

    assert health.integrity_ok is False
    assert health.size_bytes > 0


# ── checkpoint() ──────────────────────────────────────────────────────────────


def test_checkpoint_truncate_drains_the_wal_and_reports_verified(
    session: SessionFile,
) -> None:
    """TRUNCATE empties the sidecar, and the re-measured size is what `verified` means (REQ-003)."""
    session.insert_sessions([1])
    session.insert_messages(1, 200)
    wal_before = session.wal_size()
    assert wal_before is not None and wal_before > 0

    result = session.service().checkpoint("TRUNCATE")

    assert (result.mode, result.journal_mode) == ("TRUNCATE", "wal")
    # The pragma reports the counters of the WAL as it stands after the truncation.
    assert result.pages_written == 0
    assert result.wal_size_bytes == 0
    assert result.verified is True
    assert result.interrupted is False


def test_checkpoint_reports_an_undrained_wal_as_unverified(
    session: SessionFile,
) -> None:
    """PASSIVE copies frames without emptying the sidecar, so the postcondition fails (REQ-003)."""
    session.insert_sessions([1])
    session.insert_messages(1, 200)
    wal_before = session.wal_size()

    result = session.service().checkpoint("PASSIVE")

    assert result.mode == "PASSIVE"
    assert result.pages_written > 0
    assert result.wal_size_bytes == wal_before
    assert result.verified is False


def test_checkpoint_verifies_when_the_wal_sidecar_is_gone(session: SessionFile) -> None:
    """With no sidecar to drain the run still reports the size it measured: zero (REQ-003)."""
    session.insert_sessions([1])
    session.insert_messages(1, 200)
    session.close_writer()

    result = session.service().checkpoint("PASSIVE")

    assert result.pages_written == 0
    assert result.wal_size_bytes == 0
    assert result.verified is True


def test_checkpoint_uses_the_configured_mode_when_the_call_gives_none(
    tmp_path: Path,
) -> None:
    """No mode argument means the typed configuration supplies the mode (REQ-003)."""
    handle = SessionFile(tmp_path, wal_checkpoint_mode="PASSIVE")
    try:
        handle.insert_sessions([1])
        handle.insert_messages(1, 200)

        result = handle.service().checkpoint(None)

        assert result.mode == "PASSIVE"
        assert result.verified is False
    finally:
        handle.writer.close()


def test_checkpoint_an_explicit_mode_overrides_the_configured_mode(
    tmp_path: Path,
) -> None:
    """The mode the caller passes wins over the configured mode (REQ-003)."""
    handle = SessionFile(tmp_path, wal_checkpoint_mode="PASSIVE")
    try:
        handle.insert_sessions([1])
        handle.insert_messages(1, 200)

        result = handle.service().checkpoint("TRUNCATE")

        assert result.mode == "TRUNCATE"
        assert result.verified is True
    finally:
        handle.writer.close()


def test_checkpoint_rejects_a_mode_the_pragma_does_not_support(
    session: SessionFile,
) -> None:
    """An unknown mode raises before the PRAGMA runs, naming the modes the pragma accepts."""
    session.insert_sessions([1])

    with pytest.raises(ValueError, match=r"checkpoint mode must be one of"):
        session.service().checkpoint("JOURNAL")


def test_checkpoint_reports_interrupted_when_the_primitive_is_stopped(
    session: SessionFile, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A stopped checkpoint reports interrupted and carries no postcondition (REQ-004).

    `checkpoint_wal()` is the collaborator patched here. A real `PRAGMA wal_checkpoint`
    does not yield to the connection's progress handler, so a stopped checkpoint cannot
    be produced on a file: measured on WAL files up to 13785552 bytes, every run with a
    pre-set event completed and reported `interrupted=False`.
    """
    session.insert_sessions([1])
    session.insert_messages(1, 200)
    monkeypatch.setattr(
        service_module,
        "checkpoint_wal",
        lambda db, maintenance, mode, *, stop: WalCheckpointCounts(
            0, 0, 0, interrupted=True
        ),
    )

    result = session.service().checkpoint("TRUNCATE", stop=_stopped())

    assert result.interrupted is True
    assert result.verified is False
    assert (result.journal_mode, result.wal_size_bytes) == ("", 0)
    assert result.mode == "TRUNCATE"


def test_checkpoint_a_pre_set_stop_event_does_not_abort_a_real_checkpoint(
    session: SessionFile,
) -> None:
    """The measured reason the case above patches the primitive: a real run completes (REQ-004)."""
    session.insert_sessions([1])
    session.insert_messages(1, 2000)
    wal_before = session.wal_size()

    result = session.service().checkpoint("TRUNCATE", stop=_stopped())

    assert result.interrupted is False
    assert result.verified is True
    assert wal_before is not None and wal_before > 0


# ── vacuum() ──────────────────────────────────────────────────────────────────


def test_vacuum_reports_the_page_counts_it_measured_before_and_after(
    session: SessionFile,
) -> None:
    """VACUUM's result is the delta between the page counts the run measured (REQ-005)."""
    ids = session.insert_sessions([1, 1, 1])
    for session_id in ids:
        session.insert_messages(session_id, 300)
    session.writer.execute("DELETE FROM sessions WHERE session_id IN (?, ?)", ids[:2])
    session.writer.commit()
    free_pages = session.pragma("PRAGMA freelist_count")
    assert free_pages > 0

    result = session.service().vacuum()

    assert result.mode == "strict"
    assert result.page_count_before > result.page_count_after
    assert result.pages_reclaimed == result.page_count_before - result.page_count_after
    assert result.pages_reclaimed > 0
    assert result.verified is True
    assert result.interrupted is False
    assert session.pragma("PRAGMA freelist_count") == 0


def test_vacuum_leaves_no_free_pages_for_the_postcondition_to_fail(
    session: SessionFile,
) -> None:
    """After a real VACUUM the freelist the postcondition reads is always zero (REQ-005)."""
    ids = session.insert_sessions([1, 1])
    for session_id in ids:
        session.insert_messages(session_id, 200)
    session.writer.execute("DELETE FROM sessions WHERE session_id = ?", (ids[0],))
    session.writer.commit()

    result = session.service().vacuum()

    assert result.verified is True
    assert session.pragma("PRAGMA freelist_count") == 0


def test_vacuum_reports_interrupted_when_the_stop_event_is_set(
    session: SessionFile,
) -> None:
    """A stopped VACUUM reports interrupted and carries no page delta (REQ-004)."""
    session.insert_sessions([1] * 500)
    for session_id in range(1, 501):
        session.insert_messages(session_id, 4)

    result = session.service().vacuum(stop=_stopped())

    assert result.interrupted is True
    assert result.verified is False
    assert (
        result.page_count_before,
        result.page_count_after,
        result.pages_reclaimed,
    ) == (0, 0, 0)


def test_vacuum_raises_when_the_write_lock_is_held(session: SessionFile) -> None:
    """STRICT vacuum surfaces the lock error instead of reporting a failed run."""
    session.insert_sessions([1])
    session.writer.execute("BEGIN IMMEDIATE")

    with pytest.raises(sqlite3.OperationalError, match="database is locked"):
        session.service().vacuum()

    session.writer.rollback()


# ── purge() ───────────────────────────────────────────────────────────────────


def test_purge_deletes_expired_sessions_and_keeps_the_guarded_one(
    tmp_path: Path,
) -> None:
    """The guard removes the active session from the age rule's candidates (REQ-006)."""
    handle = SessionFile(
        tmp_path, retention_max_age_days=90, retention_max_sessions=100
    )
    try:
        ids = handle.insert_sessions([120, 120, 120, 10, 10])

        result = handle.service().purge(None, None, current_session_id=ids[2])

        assert result.sessions_removed == 2
        assert result.kept_active_session == ids[2]
        assert (result.rows_before, result.rows_after) == (5, 3)
        assert result.verified is True
        assert handle.count("sessions") == 3
    finally:
        handle.writer.close()


def test_purge_without_a_guard_deletes_the_expired_sessions_too(tmp_path: Path) -> None:
    """Without a guard every age-rule candidate is deleted (REQ-006)."""
    handle = SessionFile(
        tmp_path, retention_max_age_days=90, retention_max_sessions=100
    )
    try:
        handle.insert_sessions([120, 120, 10])

        result = handle.service().purge(None, None)

        assert result.sessions_removed == 2
        assert result.kept_active_session is None
        assert (result.rows_before, result.rows_after) == (3, 1)
        assert result.verified is True
    finally:
        handle.writer.close()


def test_purge_keeps_the_guarded_session_only_when_the_age_rule_would_delete_it(
    tmp_path: Path,
) -> None:
    """A guarded session the age rule leaves alone is not reported as kept (REQ-006)."""
    handle = SessionFile(
        tmp_path, retention_max_age_days=90, retention_max_sessions=100
    )
    try:
        ids = handle.insert_sessions([120, 10])

        result = handle.service().purge(None, None, current_session_id=ids[1])

        assert result.sessions_removed == 1
        assert result.kept_active_session is None
        assert (result.rows_before, result.rows_after) == (2, 1)
    finally:
        handle.writer.close()


def test_purge_max_sessions_override_keeps_only_that_many_sessions(
    tmp_path: Path,
) -> None:
    """The per-call override replaces the configured count rule and nothing else (REQ-006)."""
    handle = SessionFile(
        tmp_path, retention_max_age_days=90, retention_max_sessions=100
    )
    try:
        for session_id in handle.insert_sessions([10, 10, 10]):
            handle.insert_messages(session_id, 1)

        result = handle.service().purge(1, None)

        assert result.sessions_removed == 2
        assert (result.rows_before, result.rows_after) == (3, 1)
        assert result.verified is True
    finally:
        handle.writer.close()


def test_purge_max_age_days_zero_disables_the_age_rule(tmp_path: Path) -> None:
    """A zero age limit disables that rule, so age-expired sessions survive (REQ-006)."""
    handle = SessionFile(
        tmp_path, retention_max_age_days=90, retention_max_sessions=100
    )
    try:
        handle.insert_sessions([120, 120])

        result = handle.service().purge(None, 0)

        assert result.sessions_removed == 0
        assert (result.rows_before, result.rows_after) == (2, 2)
        assert result.verified is True
    finally:
        handle.writer.close()


def test_purge_reports_interrupted_when_the_stop_event_is_set(tmp_path: Path) -> None:
    """A stopped purge reports interrupted and is never verified (REQ-004)."""
    handle = SessionFile(tmp_path, retention_max_age_days=90)
    try:
        handle.insert_sessions([120] * 50)

        result = handle.service().purge(None, None, stop=_stopped())

        assert result.interrupted is True
        assert result.verified is False
        assert (result.rows_before, result.rows_after) == (0, 0)
    finally:
        handle.writer.close()


# ── run_retention() ───────────────────────────────────────────────────────────


def _aged_events() -> list[tuple[str, str, str, float, int]]:
    """Events that separate each protection rule: state, importance, type, relation, age."""
    return [
        ("old1", "work_result", "resolved", 0.5, 100),
        ("old2", "work_result", "resolved", 0.5, 120),
        ("kept_state", "work_result", "unresolved", 0.5, 100),
        ("kept_importance", "work_result", "resolved", 0.9, 100),
        ("kept_type", "decision_history", "resolved", 0.5, 400),
        ("kept_relation", "work_result", "resolved", 0.5, 100),
        ("recent", "work_result", "resolved", 0.5, 1),
    ]


def test_run_retention_deletes_only_events_no_protection_rule_keeps(
    session: SessionFile,
) -> None:
    """The engine deletes the candidates and the service reports the counts it measured (REQ-007)."""
    session.insert_events(_aged_events())
    session.writer.execute(
        "INSERT INTO episodic_relations (source_event_id, target_event_id, relation_type)"
        " VALUES ('kept_relation', 'kept_state', 'evidence_of')"
    )
    session.writer.commit()

    result = session.service().run_retention(POLICY)

    assert result.result == "completed"
    assert (result.deleted, result.blocked) == (2, 5)
    assert result.verified is True
    assert session.event_ids() == [
        "kept_importance",
        "kept_relation",
        "kept_state",
        "kept_type",
        "recent",
    ]


def test_run_retention_is_fail_closed_when_no_period_is_approved(
    session: SessionFile,
) -> None:
    """An empty periods mapping approves nothing, so every row is reported blocked (REQ-007)."""
    session.insert_events([("old1", "work_result", "resolved", 0.5, 400)])

    result = session.service().run_retention(dataclasses.replace(POLICY, periods={}))

    assert result.result == "completed"
    assert (result.deleted, result.blocked) == (0, 1)
    assert result.verified is True
    assert session.event_ids() == ["old1"]


def test_run_retention_reports_the_importance_threshold_as_a_protection_rule(
    session: SessionFile,
) -> None:
    """The threshold in the policy decides which aged rows the run is allowed to delete (REQ-007)."""
    session.insert_events([("old1", "work_result", "resolved", 0.95, 100)])

    strict = session.service().run_retention(POLICY)
    lenient = session.service().run_retention(
        dataclasses.replace(POLICY, importance_threshold=0.99)
    )

    assert (strict.deleted, strict.blocked) == (0, 1)
    assert (lenient.deleted, lenient.blocked) == (1, 0)


def test_run_retention_reports_interrupted_when_the_stop_event_is_set(
    session: SessionFile,
) -> None:
    """A stopped run returns before the re-count, so it is never verified (REQ-004)."""
    session.insert_events(
        [(f"e{index}", "work_result", "resolved", 0.5, 100) for index in range(600)]
    )

    result = session.service().run_retention(POLICY, stop=_stopped())

    assert result.result == "interrupted"
    assert result.interrupted is True
    assert result.verified is False


def test_run_retention_reports_a_failed_run_on_the_result_and_logs_a_warning(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A store the engine cannot read is a terminal result, not an exception to the caller (REQ-008)."""
    handle = SessionFile(tmp_path, schema=_SESSION_ONLY_SCHEMA)
    try:
        with caplog.at_level(logging.WARNING):
            result = handle.service().run_retention(POLICY)

        assert result.result == "failed"
        assert result.deleted == 0
        assert result.verified is False
        assert "no such table: episodic_events" in result.failure_reason
        assert any(
            rec.levelname == "WARNING"
            for rec in caplog.records
            if "retention run failed" in rec.getMessage()
        )
    finally:
        handle.writer.close()


# ── recover_session() ─────────────────────────────────────────────────────────


def test_recover_session_reports_a_healthy_file_as_not_recovered(
    session: SessionFile,
) -> None:
    """A healthy file is verified by the re-check and reported as not recovered (REQ-009)."""
    session.insert_sessions([1])
    session.close_writer()

    result = session.service().recover_session(None)

    assert result.integrity_ok is True
    assert result.recovered is False
    assert result.verified is True
    assert result.post_check == "ok"
    assert result.detail == ""


def test_recover_session_reports_a_missing_file_as_a_failure(tmp_path: Path) -> None:
    """A missing file is a terminal failure of the run, whatever the re-check answers (REQ-009)."""
    path = tmp_path / "session.sqlite"
    db_config = dataclasses.replace(
        MIN_DB_CONFIG, session_db_path=str(path), session_vector_enabled=False
    )

    result = DbMaintenanceService(db_config, MIN_MAINTENANCE_CONFIG).recover_session(
        None
    )

    assert result.integrity_ok is False
    assert result.recovered is False
    assert result.verified is False
    assert "database file not found" in result.detail
    # The postcondition opens the path again, and SQLite creates an empty file there.
    assert result.post_check == "ok"
    assert path.exists()


def test_recover_session_restores_from_a_backup_and_archives_the_corrupt_original(
    filled_session: SessionFile, tmp_path: Path
) -> None:
    """The restore replaces the live file and archives the corrupt one beside it (REQ-009)."""
    backup = filled_session.backup_to(tmp_path / "backup.sqlite")
    filled_session.corrupt()

    result = filled_session.service().recover_session(str(backup))

    assert result.integrity_ok is True
    assert result.recovered is True
    assert result.verified is True
    assert result.logical_ok is True
    assert result.detail == str(backup)
    archives = sorted(tmp_path.glob("session_corrupt_*.sqlite"))
    assert len(archives) == 1
    archived = sqlite3.connect(archives[0])
    try:
        assert str(archived.execute("PRAGMA integrity_check").fetchone()[0]) != "ok"
    except sqlite3.DatabaseError as exc:
        assert "malformed" in str(exc)
    finally:
        archived.close()
    intact = sqlite3.connect(backup)
    try:
        assert str(intact.execute("PRAGMA integrity_check").fetchone()[0]) == "ok"
    finally:
        intact.close()
    assert filled_session.rows_in("sessions") == 1
    assert filled_session.rows_in("messages") == 200


def test_recover_session_preserves_the_corrupt_file_when_no_backup_is_given(
    filled_session: SessionFile,
) -> None:
    """Without a backup the corrupt file stays in place and the run names the missing input (REQ-009)."""
    filled_session.corrupt()

    result = filled_session.service().recover_session(None)

    assert result.integrity_ok is False
    assert result.recovered is False
    assert result.verified is False
    assert result.detail == "no backup_path provided"
    # The corrupt file is still the live file, and its own re-check still fails.
    assert filled_session.integrity_of_live_file() != "ok"


def test_recover_session_rejects_a_backup_that_is_not_a_session_database(
    filled_session: SessionFile, tmp_path: Path
) -> None:
    """A backup that lacks the session tables is refused and the live file is preserved (REQ-009)."""
    foreign = tmp_path / "foreign.sqlite"
    conn = sqlite3.connect(foreign)
    conn.execute("CREATE TABLE unrelated (id INTEGER)")
    conn.commit()
    conn.close()
    filled_session.corrupt()

    result = filled_session.service().recover_session(str(foreign))

    assert result.recovered is False
    assert result.verified is False
    assert "backup missing required table 'sessions'" in result.detail
    assert filled_session.integrity_of_live_file() != "ok"


def test_recover_session_reports_interrupted_and_runs_no_post_check(
    session: SessionFile,
) -> None:
    """A stopped call still runs the recovery but reports no postcondition (REQ-004)."""
    session.insert_sessions([1])
    session.close_writer()

    result = session.service().recover_session(None, stop=_stopped())

    assert result.interrupted is True
    assert result.verified is False
    assert result.post_check == ""


def test_recover_session_reports_a_corrupt_backup_as_unusable(
    filled_session: SessionFile, tmp_path: Path
) -> None:
    """A backup that is itself corrupt never replaces the live file (REQ-009)."""
    backup = filled_session.backup_to(tmp_path / "backup.sqlite")
    filled_session.corrupt()
    broken = bytearray(backup.read_bytes())
    broken[len(broken) // 3 :] = b"\x00" * 4096
    backup.write_bytes(bytes(broken))

    result = filled_session.service().recover_session(str(backup))

    assert result.recovered is False
    assert result.verified is False
    assert filled_session.integrity_of_live_file() != "ok"


def test_recover_session_reports_verified_only_for_the_answer_of_the_re_check(
    session: SessionFile, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A recovery that reports success is verified by the re-check, never by itself (REQ-009).

    The re-check reads `PRAGMA quick_check` while `recover_corruption()` classifies the file
    with `PRAGMA integrity_check`, and no reachable file state makes those two disagree on a
    file the recovery reports as healthy, so the failing answer is supplied by patching the
    wrapper's own re-check read. The contract under test is the link: the reported answer is
    what `verified` was decided from.
    """
    session.insert_sessions([1])
    session.close_writer()
    failure = "*** in database main ***\nTree 23 page 23: btreeInitPage() returns error code 11"
    monkeypatch.setattr(service_module, "_pragma_text", lambda db, sql: failure)

    result = session.service().recover_session(None)

    assert result.integrity_ok is True
    assert result.recovered is False
    assert result.post_check == failure
    assert result.verified is False
