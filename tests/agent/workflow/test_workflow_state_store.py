"""tests/test_workflow_state_store.py
Unit tests for agent/workflow/state_store.py.
Uses a temp workflow.sqlite to avoid touching /opt/llm/db/.
"""

from __future__ import annotations

import os
import sqlite3
import threading
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest
from agent.tool_preparation import _canonical_args_hash
from agent.workflow import tool_call_state_ops
from agent.workflow.attempt_ops import (
    begin_stage_if_new,
    finish_attempt,
    is_event_processed,
)
from agent.workflow.models import TOOL_CALL_STATES, ArtifactRef, AttemptRecord
from agent.workflow.task_ops import (
    create_task,
    get_task_by_id,
    update_task_status,
)
from db.config import DbConfig
from db.create_schema import create_workflow_schema
from shared.write_outcome import NO_AUTO_RETRY_OUTCOMES

pytestmark = pytest.mark.contract


def _make_cfg(db_path: str) -> DbConfig:
    return DbConfig(
        rag_db_path="/opt/llm/db/rag.sqlite",
        session_db_path="/opt/llm/db/session.sqlite",
        workflow_db_path=db_path,
    )


def _iso(seconds_ago: float) -> str:
    """Production-format Z timestamp N seconds in the past (REQ-009)."""
    return (datetime.now(UTC) - timedelta(seconds=seconds_ago)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


def _iso_future(seconds: float) -> str:
    """Production-format Z timestamp N seconds in the future."""
    return (datetime.now(UTC) + timedelta(seconds=seconds)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


@pytest.fixture()
def workflow_db(tmp_path: Path) -> Path:

    from db.config import DbConfig

    db_path = tmp_path / "workflow.sqlite"
    rag_path = tmp_path / "rag.sqlite"
    session_path = tmp_path / "session.sqlite"
    cfg = DbConfig(
        rag_db_path=str(rag_path),
        session_db_path=str(session_path),
        workflow_db_path=str(db_path),
    )
    create_workflow_schema(db_config=cfg)
    return db_path


@pytest.fixture()
def store(workflow_db: Path):
    from agent.workflow.state_store import StateStore

    cfg = _make_cfg(str(workflow_db))
    s = StateStore(db_config=cfg)
    yield s
    s.close()


class TestCreateTask:
    def test_create_returns_task_record(self, store) -> None:
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        assert task.session_id == "sess1"
        assert task.turn_number == 1
        assert task.workflow_version == "1.0.0"
        assert task.status == "pending"
        assert uuid.UUID(task.task_nonce)  # UUID4
        assert task.task_nonce != "sess1:1"

    def test_same_session_turn_across_runs_no_collision(self, store) -> None:
        """T-1 / AC-1: two simulated runs with the same (session, turn) must not collide."""
        t1 = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        t2 = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        assert t1.task_nonce != t2.task_nonce
        assert uuid.UUID(t1.task_nonce)
        assert uuid.UUID(t2.task_nonce)

    def test_create_task_without_session_id(self, store) -> None:
        task = create_task(store._db, None, None, "1.0.0", "wf-test")
        assert task.session_id is None
        assert task.turn_number is None
        assert task.status == "pending"

    def test_state_store_create_task_issues_unique_keys(self, store) -> None:
        first = store.create_task("X", 1, "1.0.0", "wf-test")
        second = store.create_task("X", 1, "1.0.0", "wf-test")
        uuid.UUID(first.task_nonce)
        uuid.UUID(second.task_nonce)
        assert first.task_nonce != second.task_nonce
        assert first.task_nonce != "X:1"
        assert second.task_nonce != "X:1"
        assert first.task_id != second.task_id  # REQ-006: duplicate call is a new task


class TestUpdateTaskStatus:
    def test_update_status(self, store) -> None:
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        update_task_status(store._db, task.task_id, "running")
        found = get_task_by_id(store._db, task.task_id)
        assert found is not None
        assert found.status == "running"
        # wfaudit005 REQ-002: out-of-vocabulary status raises and writes nothing.
        with pytest.raises(ValueError, match="invalid tasks.status 'done'"):
            update_task_status(store._db, task.task_id, "done")
        found = get_task_by_id(store._db, task.task_id)
        assert found is not None
        assert found.status == "running"


class TestAttempts:
    def test_begin_stage_returns_record(self, store) -> None:
        task = create_task(store._db, "s", 1, "1.0.0", "wf-test")
        attempt = begin_stage_if_new(
            store._db, "evt-ta-1", task.task_id, "plan", lease_duration_sec=300
        )
        assert attempt is not None
        assert attempt.task_id == task.task_id
        assert attempt.stage_id == "plan"
        assert attempt.status == "running"

    def test_attempt_count_via_inline_query(self, store) -> None:
        task = create_task(store._db, "s", 1, "1.0.0", "wf-test")
        begin_stage_if_new(
            store._db, "evt-ta-2", task.task_id, "execute", lease_duration_sec=300
        )
        begin_stage_if_new(
            store._db, "evt-ta-3", task.task_id, "execute", lease_duration_sec=300
        )
        rows = store._db.fetchall(
            "SELECT COUNT(*) as cnt FROM attempts WHERE task_id=? AND stage_id='execute'",
            (task.task_id,),
        )
        assert int(rows[0]["cnt"]) == 2

    def test_finish_attempt_completed(self, store) -> None:
        task = create_task(store._db, "s", 1, "1.0.0", "wf-test")
        attempt = begin_stage_if_new(
            store._db, "evt-ta-4", task.task_id, "plan", lease_duration_sec=300
        )
        assert attempt is not None
        finish_attempt(store._db, attempt.attempt_id, "completed")
        rows = store._db.fetchall(
            "SELECT status FROM attempts WHERE attempt_id=?", (attempt.attempt_id,)
        )
        assert rows[0][0] == "completed"
        # wfaudit005 REQ-002: out-of-vocabulary status raises and writes nothing.
        with pytest.raises(ValueError, match="invalid attempts.status 'done'"):
            finish_attempt(store._db, attempt.attempt_id, "done")
        rows = store._db.fetchall(
            "SELECT status FROM attempts WHERE attempt_id=?", (attempt.attempt_id,)
        )
        assert rows[0][0] == "completed"

    def test_finish_attempt_with_error(self, store) -> None:
        task = create_task(store._db, "s", 1, "1.0.0", "wf-test")
        attempt = begin_stage_if_new(
            store._db, "evt-ta-5", task.task_id, "execute", lease_duration_sec=300
        )
        assert attempt is not None
        finish_attempt(store._db, attempt.attempt_id, "failed", "timeout")
        rows = store._db.fetchall(
            "SELECT status, error_msg FROM attempts WHERE attempt_id=?",
            (attempt.attempt_id,),
        )
        assert rows[0][0] == "failed"
        assert rows[0][1] == "timeout"

    def test_begin_stage_if_new_stamps_lease_columns(self, store) -> None:
        """begin_stage_if_new stamps owner_id/lease_expires_at only with lease_duration_sec (REQ-002)."""
        task = create_task(store._db, "s", 1, "1.0.0", "wf-test")
        stamped = begin_stage_if_new(
            store._db, "evt-ta-lease", task.task_id, "execute", lease_duration_sec=900
        )
        assert stamped is not None
        stamped_rows = store._db.fetchall(
            "SELECT owner_id, lease_expires_at, started_at FROM attempts WHERE attempt_id=?",
            (stamped.attempt_id,),
        )
        assert stamped_rows[0][0] is not None  # owner_id
        assert stamped_rows[0][1] is not None  # lease_expires_at
        assert stamped_rows[0][2] is not None  # started_at
        assert (
            stamped_rows[0][1] > stamped_rows[0][2]
        )  # Z-format string compare: later time

    @pytest.mark.parametrize("bad", [None, False, True, 0, -1, 1.0, "30"])
    def test_begin_stage_if_new_rejects_invalid_lease(self, store, bad) -> None:
        """REQ-001: invalid lease durations raise before any DB mutation."""
        task = create_task(store._db, "s", 1, "1.0.0", "wf-test")
        with pytest.raises((TypeError, ValueError)):
            begin_stage_if_new(
                store._db, "evt-bad", task.task_id, "execute", lease_duration_sec=bad
            )
        # no attempts row was written for any rejected value
        assert store._db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0] == 0

    def test_bool_lease_duration_keeps_its_type_and_message(self, store) -> None:
        """REQ-003: a bool lease duration still raises TypeError with the pinned text."""
        task = create_task(store._db, "s", 1, "1.0.0", "wf-test")
        with pytest.raises(TypeError) as excinfo:
            begin_stage_if_new(
                store._db,
                "evt-bool-lease",
                task.task_id,
                "execute",
                lease_duration_sec=True,
            )
        assert str(excinfo.value) == "lease_duration_sec must be an int, got bool"
        assert store._db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0] == 0

    def test_begin_stage_if_new_valid_positive_lease_computes_expiry(
        self, store
    ) -> None:
        """REQ-001: a valid positive lease stamps lease_expires_at exactly `duration` after started_at."""
        from shared.json_utils import parse_iso_utc

        task = create_task(store._db, "s", 1, "1.0.0", "wf-test")
        attempt = begin_stage_if_new(
            store._db, "evt-val", task.task_id, "execute", lease_duration_sec=300
        )
        assert attempt is not None
        started = parse_iso_utc(attempt.started_at)
        expires = parse_iso_utc(attempt.lease_expires_at)
        assert (expires - started).total_seconds() == 300
        assert attempt.owner_id  # non-empty owner stamped on the returned record

    def test_begin_stage_if_new_atomic_when_owner_generation_fails(self, store) -> None:
        """REQ-001 AC4: if owner/lease generation fails, neither row is written."""
        task = create_task(store._db, "s", 1, "1.0.0", "wf-test")

        def _raise(*_args: object, **_kwargs: object) -> None:
            raise RuntimeError("owner generation failed")

        with patch("agent.workflow.attempt_ops.get_owner_id", side_effect=_raise):
            with pytest.raises(RuntimeError):
                begin_stage_if_new(
                    store._db,
                    "evt-atom",
                    task.task_id,
                    "execute",
                    lease_duration_sec=300,
                )

        # Neither the attempts nor the processed_events row exists (atomic backstop).
        assert store._db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0] == 0
        assert (
            store._db.execute("SELECT COUNT(*) FROM processed_events").fetchone()[0]
            == 0
        )


class TestIdempotency:
    def test_event_not_processed_initially(self, store) -> None:
        assert is_event_processed(store._db, "evt-1") is False

    def test_begin_stage_if_new_returns_attempt(self, store) -> None:
        task = create_task(store._db, "s", 1, "1.0.0", "wf-test")
        result = begin_stage_if_new(
            store._db, "evt-1", task.task_id, "plan", lease_duration_sec=300
        )
        assert result is not None
        assert result.stage_id == "plan"

    def test_begin_stage_if_new_skips_duplicate(self, store) -> None:
        task = create_task(store._db, "s", 1, "1.0.0", "wf-test")
        begin_stage_if_new(
            store._db, "evt-1", task.task_id, "plan", lease_duration_sec=300
        )
        result = begin_stage_if_new(
            store._db, "evt-1", task.task_id, "plan", lease_duration_sec=300
        )
        assert result is None

    def test_event_processed_after_begin(self, store) -> None:
        task = create_task(store._db, "s", 1, "1.0.0", "wf-test")
        begin_stage_if_new(
            store._db, "evt-2", task.task_id, "execute", lease_duration_sec=300
        )
        assert is_event_processed(store._db, "evt-2") is True

    def test_store_facade_begin_stage_if_new_delegates(self, store) -> None:
        """StateStore.begin_stage_if_new produces the same rows as the ops function."""
        task = create_task(store._db, "s", 1, "1.0.0", "wf-test")
        first = store.begin_stage_if_new(
            "evt-1", task.task_id, "plan", lease_duration_sec=300
        )
        assert isinstance(first, AttemptRecord)
        second = store.begin_stage_if_new(
            "evt-1", task.task_id, "plan", lease_duration_sec=300
        )
        assert second is None
        assert is_event_processed(store._db, "evt-1") is True


class TestArtifacts:
    def test_record_artifact(self, store) -> None:
        """The facade owns the insert; the stored row and read path match the return."""
        task = create_task(store._db, "s", 1, "1.0.0", "wf-test")
        ref = store.record_artifact(task.task_id, "execute", "file:///tmp/result.json")
        assert isinstance(ref, ArtifactRef)
        assert ref.task_id == task.task_id
        assert ref.uri == "file:///tmp/result.json"
        row = store._db.execute(
            "SELECT task_id, uri FROM artifacts WHERE artifact_id=?",
            (ref.artifact_id,),
        ).fetchone()
        assert row[0] == task.task_id
        assert row[1] == "file:///tmp/result.json"
        assert "file:///tmp/result.json" in store.get_artifact_uris(task.session_id)


class TestDiagnosticQueries:
    """Characterization tests for StateStore's session-scoped diagnostic counters.

    These methods (get_task_count, get_workflow_count,
    get_execute_attempt_count, get_artifact_uris) were previously exercised only
    via mocks in tests/agent/test_repl.py — added here to lock behavior before
    extracting the shared count-query pattern.
    """

    @pytest.mark.characterization
    def test_get_task_count(self, store) -> None:
        create_task(store._db, "sess-diag", 1, "1.0.0", "wf-a")
        create_task(store._db, "sess-diag", 2, "1.0.0", "wf-a")
        create_task(store._db, "sess-other", 1, "1.0.0", "wf-a")

        assert store.get_task_count("sess-diag") == 2
        assert store.get_task_count("sess-other") == 1
        assert store.get_task_count("sess-none") == 0

    @pytest.mark.characterization
    def test_get_workflow_count_counts_distinct(self, store) -> None:
        create_task(store._db, "sess-diag", 1, "1.0.0", "wf-a")
        create_task(store._db, "sess-diag", 2, "1.0.0", "wf-a")
        create_task(store._db, "sess-diag", 3, "1.0.0", "wf-b")

        assert store.get_workflow_count("sess-diag") == 2
        assert store.get_workflow_count("sess-none") == 0

    @pytest.mark.characterization
    def test_get_execute_attempt_count_filters_by_stage(self, store) -> None:
        task = create_task(store._db, "sess-diag", 1, "1.0.0", "wf-a")
        begin_stage_if_new(
            store._db, "evt-diag-1", task.task_id, "execute", lease_duration_sec=300
        )
        begin_stage_if_new(
            store._db, "evt-diag-2", task.task_id, "execute", lease_duration_sec=300
        )
        begin_stage_if_new(
            store._db, "evt-diag-3", task.task_id, "plan", lease_duration_sec=300
        )

        assert store.get_execute_attempt_count("sess-diag") == 2
        assert store.get_execute_attempt_count("sess-none") == 0

    @pytest.mark.characterization
    def test_get_artifact_uris(self, store) -> None:
        task = create_task(store._db, "sess-diag", 1, "1.0.0", "wf-a")
        store.record_artifact(task.task_id, "execute", "file:///tmp/a.txt")
        store.record_artifact(task.task_id, "execute", "file:///tmp/b.txt")

        uris = store.get_artifact_uris("sess-diag")

        assert sorted(uris) == ["file:///tmp/a.txt", "file:///tmp/b.txt"]
        assert store.get_artifact_uris("sess-none") == []


class TestStateStoreOwnsItsConnection:
    """The store keeps its one connection private and owns its lifecycle."""

    def test_private_helper_is_open_after_construction_and_closed_by_close(
        self, store
    ) -> None:
        assert store._db.conn is not None
        store.close()
        assert store._db.conn is None


class TestStateStoreInterruptWhen:
    """The store-level capability arms and clears the handler on its own connection."""

    def test_pre_set_event_aborts_a_statement_run_through_the_store(
        self, store
    ) -> None:
        """check_every is forwarded: 1 fires the handler on a short statement."""
        stop = threading.Event()
        stop.set()
        store.interrupt_when(stop, check_every=1)
        with pytest.raises(sqlite3.OperationalError, match="interrupted"):
            store._db.execute("SELECT 1").fetchone()

    def test_clearing_the_hook_lets_the_statement_complete(self, store) -> None:
        """interrupt_when(None) removes the handler, so the same statement completes."""
        stop = threading.Event()
        stop.set()
        store.interrupt_when(stop, check_every=1)
        with pytest.raises(sqlite3.OperationalError, match="interrupted"):
            store._db.execute("SELECT 1").fetchone()
        store.interrupt_when(None)
        assert store._db.execute("SELECT 1").fetchone()[0] == 1

    def test_check_every_below_one_raises_value_error(self, store) -> None:
        with pytest.raises(ValueError, match="check_every must be >= 1"):
            store.interrupt_when(threading.Event(), check_every=0)


class TestRecoverStaleAttempts:
    """Recovery on the real fixture DB under lease semantics (wflease001)."""

    def _insert_task_and_attempt(
        self,
        store,
        attempt_id,
        task_id,
        stage_id,
        status,
        started_at,
        owner_id=None,
        lease_expires_at=None,
    ):
        """Helper to insert a task and its attempt together."""
        store._db.execute(
            "INSERT INTO tasks (task_id, session_id, turn_number, task_nonce, status, workflow_version, workflow_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (task_id, "sess-test", 1, f"{task_id}:1", "pending", "1.0.0", "wf-test"),
        )
        store._db.execute(
            "INSERT INTO attempts (attempt_id, task_id, stage_id, status, started_at, owner_id, lease_expires_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                attempt_id,
                task_id,
                stage_id,
                status,
                started_at,
                owner_id,
                lease_expires_at,
            ),
        )
        store._db.commit()

    def _open_store(self, workflow_db):
        from agent.workflow.state_store import StateStore

        cfg = _make_cfg(str(workflow_db))
        return StateStore(db_config=cfg)

    def test_completed_attempt_not_modified(self, workflow_db) -> None:
        """A completed attempt is not modified by recovery."""
        s = self._open_store(workflow_db)
        try:
            self._insert_task_and_attempt(
                s,
                "att-done",
                "task-3",
                "plan",
                "completed",
                "2026-01-01T00:00:00Z",
                owner_id="host-a",
                lease_expires_at=_iso_future(600),
            )

            s.recover_stale_attempts()

            rows = s._db.fetchall(
                "SELECT status FROM attempts WHERE attempt_id='att-done'"
            )
            assert rows[0][0] == "completed"
        finally:
            s.close()

    def test_expired_lease_attempt_marked_failed(self, workflow_db) -> None:
        """AC-4/AC-6: an expired lease is stale even when the row is young."""
        s = self._open_store(workflow_db)
        try:
            self._insert_task_and_attempt(
                s,
                "att-lease",
                "task-5",
                "execute",
                "running",
                _iso(60),
                owner_id="host-a",
                lease_expires_at=_iso(30),
            )

            count = s.recover_stale_attempts()
            assert count == 1

            rows = s._db.fetchall(
                "SELECT status, error_msg FROM attempts WHERE attempt_id='att-lease'"
            )
            assert rows[0][0] == "failed"
            assert "lease expired" in (rows[0][1] or "")
        finally:
            s.close()

    def test_live_lease_attempt_not_recovered(self, workflow_db) -> None:
        """AC-4: an unexpired lease is live no matter how old the row is."""
        s = self._open_store(workflow_db)
        try:
            self._insert_task_and_attempt(
                s,
                "att-live",
                "task-6",
                "execute",
                "running",
                "2026-01-01T00:00:00Z",
                owner_id="host-a",
                lease_expires_at=_iso_future(600),
            )

            count = s.recover_stale_attempts()
            assert count == 0

            rows = s._db.fetchall(
                "SELECT status FROM attempts WHERE attempt_id='att-live'"
            )
            assert rows[0][0] == "running"
        finally:
            s.close()

    def test_unparseable_timestamp_reported_and_row_left_running(
        self, workflow_db, caplog
    ) -> None:
        """AC-3: an unparseable started_at is reported, never recovered or skipped."""
        import logging

        s = self._open_store(workflow_db)
        try:
            self._insert_task_and_attempt(
                s,
                "att-bad",
                "task-7",
                "execute",
                "running",
                "not-a-date",
                owner_id="host-a",
                lease_expires_at=_iso_future(600),
            )
            with caplog.at_level(logging.WARNING, logger="agent.workflow.recovery_ops"):
                count = s.recover_stale_attempts()
            assert count == 0
            rows = s._db.fetchall(
                "SELECT status FROM attempts WHERE attempt_id='att-bad'"
            )
            assert rows[0][0] == "running"
            assert s.last_recovery_report.unparseable == 1
            assert any(
                "unparseable workflow attempt timestamp" in rec.getMessage()
                for rec in caplog.records
            )
        finally:
            s.close()

    @pytest.mark.parametrize("tz_name", ["UTC", "Asia/Tokyo"])
    def test_recovery_is_timezone_independent(
        self, workflow_db, monkeypatch, request, tz_name: str
    ) -> None:
        """AC-2: identical seeds classify identically under UTC and non-UTC TZ."""
        if not hasattr(time, "tzset"):
            pytest.skip("time.tzset() is POSIX-only")
        previous_tz = os.environ.get("TZ")

        def _restore_tz() -> None:
            if previous_tz is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = previous_tz
            time.tzset()

        request.addfinalizer(_restore_tz)
        monkeypatch.setenv("TZ", tz_name)
        time.tzset()

        s = self._open_store(workflow_db)
        try:
            self._insert_task_and_attempt(
                s,
                "att-tz-legacy",
                "task-tz1",
                "execute",
                "running",
                _iso(7200),
                owner_id="host-a",
                lease_expires_at=_iso_future(600),
            )
            self._insert_task_and_attempt(
                s,
                "att-tz-lease",
                "task-tz2",
                "execute",
                "running",
                _iso(60),
                owner_id="host-a",
                lease_expires_at=_iso(30),
            )
            self._insert_task_and_attempt(
                s,
                "att-tz-live",
                "task-tz3",
                "execute",
                "running",
                _iso(60),
                owner_id="host-a",
                lease_expires_at=_iso_future(600),
            )

            count = s.recover_stale_attempts()
            assert (
                count == 1
            )  # only att-tz-lease is expired; att-tz-legacy has a live lease

            statuses = {
                row[0]: row[1]
                for row in s._db.fetchall(
                    "SELECT attempt_id, status FROM attempts "
                    "WHERE attempt_id IN ('att-tz-legacy', 'att-tz-lease', 'att-tz-live')"
                )
            }
            assert (
                statuses["att-tz-legacy"] == "running"
            )  # a live lease stays live regardless of host TZ (REQ-004)
            assert statuses["att-tz-lease"] == "failed"
            assert statuses["att-tz-live"] == "running"
            report = s.last_recovery_report
            assert (report.recovered, report.still_live) == (1, 2)
            assert report.unparseable == 0
        finally:
            s.close()

    def test_recovery_marks_only_old_attempts(self, workflow_db) -> None:
        """recover_stale_attempts marks only lease-expired attempts as failed.

        adrrev005 REQ-004: recovery is decided solely from lease expiration; a
        live-leased row stays running no matter how old it is.
        """
        s = self._open_store(workflow_db)
        try:
            self._insert_task_and_attempt(
                s,
                "att-1",
                "task-1",
                "execute",
                "running",
                _iso(60),
                owner_id="host-a",
                lease_expires_at=_iso(30),
            )
            self._insert_task_and_attempt(
                s,
                "att-2",
                "task-2",
                "execute",
                "running",
                _iso(5),
                owner_id="host-a",
                lease_expires_at=_iso_future(600),
            )

            count = s.recover_stale_attempts()

            assert count == 1
            rows_1 = s._db.fetchall(
                "SELECT status FROM attempts WHERE attempt_id='att-1'"
            )
            assert rows_1[0][0] == "failed"
            rows_2 = s._db.fetchall(
                "SELECT status FROM attempts WHERE attempt_id='att-2'"
            )
            assert rows_2[0][0] == "running"
            assert s.last_recovery_report.still_live == 1
        finally:
            s.close()

    def test_recovered_attempt_has_ended_at_set(self, workflow_db) -> None:
        """A recovered stale attempt has ended_at populated."""
        s = self._open_store(workflow_db)
        try:
            self._insert_task_and_attempt(
                s,
                "att-end",
                "task-4",
                "execute",
                "running",
                _iso(60),
                owner_id="host-a",
                lease_expires_at=_iso(30),
            )

            s.recover_stale_attempts()

            rows = s._db.fetchall(
                "SELECT ended_at FROM attempts WHERE attempt_id='att-end'"
            )
            assert rows[0][0] is not None
        finally:
            s.close()

    def test_recover_multiple_stale_attempts(self, workflow_db) -> None:
        """Multiple stale attempts should all be marked as failed."""
        s = self._open_store(workflow_db)
        try:
            old_ts = _iso(7200)

            task_id = "task-multi"
            conn = sqlite3.connect(str(workflow_db))
            conn.execute(
                "INSERT INTO tasks (task_id, session_id, turn_number, task_nonce, status, workflow_version, workflow_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    task_id,
                    "sess-test",
                    1,
                    f"{task_id}:1",
                    "pending",
                    "1.0.0",
                    "wf-test",
                    old_ts,
                    old_ts,
                ),
            )
            conn.execute(
                "INSERT INTO attempts (attempt_id, task_id, stage_id, status, started_at, owner_id, lease_expires_at)"
                " VALUES (?, ?, ?, 'running', ?, ?, ?)",
                ("att-multi-1", task_id, "execute", old_ts, "host-multi", _iso(60)),
            )
            conn.execute(
                "INSERT INTO attempts (attempt_id, task_id, stage_id, status, started_at, owner_id, lease_expires_at)"
                " VALUES (?, ?, ?, 'running', ?, ?, ?)",
                ("att-multi-2", task_id, "execute", old_ts, "host-multi", _iso(60)),
            )
            conn.commit()
            conn.close()

            count = s.recover_stale_attempts()
            assert count == 2

            rows = s._db.fetchall(
                "SELECT status FROM attempts WHERE attempt_id IN ('att-multi-1', 'att-multi-2')"
            )
            for row in rows:
                assert row[0] == "failed"
        finally:
            s.close()

    def test_recover_no_stale_attempts(self, workflow_db) -> None:
        """Calling recover_stale_attempts when none are stale should return 0.

        Seeds a valid, non-expired leased attempt (owner_id + future lease) and
        asserts recovery reclaims nothing.
        """
        s = self._open_store(workflow_db)
        try:
            now_ts = _iso(5)
            task_id = "task-none"
            conn = sqlite3.connect(str(workflow_db))
            conn.execute(
                "INSERT INTO tasks (task_id, session_id, turn_number, task_nonce, status, workflow_version, workflow_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    task_id,
                    "sess-test",
                    1,
                    f"{task_id}:1",
                    "pending",
                    "1.0.0",
                    "wf-test",
                    now_ts,
                    now_ts,
                ),
            )
            conn.execute(
                "INSERT INTO attempts (attempt_id, task_id, stage_id, status, started_at, owner_id, lease_expires_at) VALUES (?, ?, ?, 'running', ?, ?, ?)",
                ("att-none", task_id, "execute", now_ts, "host-none", _iso_future(600)),
            )
            conn.commit()
            conn.close()

            count = s.recover_stale_attempts()
            assert count == 0
        finally:
            s.close()

    def test_null_lease_attempt_insert_rejected(self, workflow_db) -> None:
        """Corruption case: a null-lease attempts row violates the NOT NULL columns.

        The canonical schema makes owner_id and lease_expires_at NOT NULL, so a
        raw INSERT that omits them is rejected with sqlite3.IntegrityError. This
        models a corrupted/rejected row rather than a supported state (REQ-005,
        REQ-006: raw SQL is used only for intentionally-corrupted seeds).
        """
        task_id = "task-corrupt"
        conn = sqlite3.connect(str(workflow_db))
        conn.execute(
            "INSERT INTO tasks (task_id, session_id, turn_number, task_nonce, status, workflow_version, workflow_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                task_id,
                "sess-test",
                1,
                f"{task_id}:1",
                "pending",
                "1.0.0",
                "wf-test",
                _iso(5),
                _iso(5),
            ),
        )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO attempts (attempt_id, task_id, stage_id, status, started_at) "
                "VALUES (?, ?, ?, 'running', ?)",
                ("att-corrupt", task_id, "execute", _iso(5)),
            )


class TestStaleRecoveryConcurrency:
    def test_concurrent_recovery_claims_only_once(self, workflow_db: Path) -> None:
        import sqlite3

        from agent.workflow.state_store import StateStore
        from db.config import DbConfig

        # Setup: create an expired-lease attempt (adrrev005 REQ-004 removed the
        # lease-less legacy age rule: only a stamped, expired lease is recoverable).
        old_ts = _iso(7200)
        expired_lease = _iso(60)

        # Use raw connection to seed data
        conn = sqlite3.connect(str(workflow_db))
        task_id = "task-concurrent"
        attempt_id = "att-concurrent"
        conn.execute(
            "INSERT INTO tasks (task_id, session_id, turn_number, task_nonce, status, workflow_version, workflow_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                task_id,
                "sess-test",
                1,
                f"{task_id}:1",
                "pending",
                "1.0.0",
                "wf-test",
                old_ts,
                old_ts,
            ),
        )
        conn.execute(
            "INSERT INTO attempts (attempt_id, task_id, stage_id, status, started_at, owner_id, lease_expires_at)"
            " VALUES (?, ?, ?, 'running', ?, ?, ?)",
            (attempt_id, task_id, "execute", old_ts, "host-concurrent", expired_lease),
        )
        conn.commit()
        conn.close()

        results = []
        errors = []

        # The typed configuration is built once in the main thread; each worker opens
        # its own store because SQLite connections are thread-bound.
        cfg = DbConfig(
            rag_db_path="/tmp/rag.sqlite",
            session_db_path="/tmp/session.sqlite",
            workflow_db_path=str(workflow_db),
        )

        def worker():
            try:
                s = StateStore(db_config=cfg)
                count = s.recover_stale_attempts()
                results.append(count)
                s.close()
            except Exception as e:  # noqa: BLE001 — capturing for assertion, not swallowing silently
                errors.append(e)

        threads = [threading.Thread(target=worker) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0, f"Errors occurred during concurrent recovery: {errors}"
        assert sum(results) == 1, (
            f"Expected exactly 1 attempt to be recovered, but got {sum(results)}"
        )

        # Verify final state in DB
        conn = sqlite3.connect(str(workflow_db))
        rows = conn.execute(
            "SELECT status FROM attempts WHERE attempt_id=?", (attempt_id,)
        ).fetchall()
        assert rows[0][0] == "failed"
        conn.close()


def _pending_rows(store, task_id):
    """Return the task's pending tool-call rows, oldest first.

    Test-local helper for the pending-listing assertions: the pending keys are read
    through the store's private helper attribute and each key is mapped with the
    production reader. The oldest-first order comes
    from `ORDER BY created_at ASC`; the `idx_tool_call_state_task_state` index serves the
    production stale scan, not this path.
    """
    conn = store._db
    keys = [
        row["idempotency_key"]
        for row in conn.execute(
            "SELECT idempotency_key FROM tool_call_state"
            " WHERE task_id=? AND state='pending' ORDER BY created_at ASC",
            (task_id,),
        ).fetchall()
    ]
    return [tool_call_state_ops.get_tool_call_state(conn, key) for key in keys]


class TestToolCallStateOps:
    """tool_call_state helpers (toolexec001 row 07): record, pending, finalize, stale."""

    def test_record_then_pending_returns_row_for_that_task_only(self, store) -> None:
        t1 = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        t2 = create_task(store._db, "sess2", 2, "1.0.0", "wf-test")
        store.record_tool_call(
            t1.task_id,
            "key-1",
            "calculator__calculate",
            "retryable",
            _canonical_args_hash({"expression": "1+1"}),
        )
        pending1 = _pending_rows(store, t1.task_id)
        assert [c.idempotency_key for c in pending1] == ["key-1"]
        assert pending1[0].state == "pending"
        assert pending1[0].tool == "calculator__calculate"
        assert pending1[0].retry_class == "retryable"
        # Task isolation: the other task sees nothing (completion criterion).
        assert _pending_rows(store, t2.task_id) == []

    def test_record_duplicate_key_is_ignored(self, store) -> None:
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        store.record_tool_call(
            task.task_id,
            "key-dup",
            "deepresearch__search",
            "retryable",
            _canonical_args_hash({"query": "x"}),
        )
        store.record_tool_call(
            task.task_id,
            "key-dup",
            "deepresearch__search",
            "retryable",
            _canonical_args_hash({"query": "x"}),
        )
        assert len(_pending_rows(store, task.task_id)) == 1

    def test_finalize_moves_state_and_bumps_updated_at(self, store) -> None:
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        store.record_tool_call(
            task.task_id,
            "key-f",
            "calculator__calculate",
            "non_retryable",
            _canonical_args_hash({"expression": "1+1"}),
        )
        before = _pending_rows(store, task.task_id)[0]
        store.finalize_tool_call("key-f", "failed")
        row = tool_call_state_ops.get_tool_call_state(store._db, "key-f")
        assert row is not None and row.state == "failed"
        assert row.updated_at >= before.updated_at
        assert _pending_rows(store, task.task_id) == []
        # wfaudit005 REQ-002: out-of-vocabulary state raises and writes nothing.
        with pytest.raises(ValueError, match="invalid tool_call_state.state 'done'"):
            store.finalize_tool_call("key-f", "done")
        row = tool_call_state_ops.get_tool_call_state(store._db, "key-f")
        assert row is not None and row.state == "failed"

    def test_finalize_scoped_key_leaves_other_task_row_pending(self, store) -> None:
        """wfaudit002 REQ-001/REQ-003: task-scoped keys keep per-task rows apart.

        Identical content recorded under both task-suffixed keys: finalizing
        task A's key leaves task B's row pending, and classify_stale_pending
        for A never lists B's row.
        """
        ta = create_task(store._db, "sessA", 1, "1.0.0", "wf-test")
        tb = create_task(store._db, "sessB", 2, "1.0.0", "wf-test")
        key_a = "base-key:" + ta.task_id
        key_b = "base-key:" + tb.task_id
        store.record_tool_call(
            ta.task_id,
            key_a,
            "calculator__calculate",
            "retryable",
            _canonical_args_hash({"expression": "1+1"}),
        )
        store.record_tool_call(
            tb.task_id,
            key_b,
            "calculator__calculate",
            "retryable",
            _canonical_args_hash({"expression": "1+1"}),
        )
        store.finalize_tool_call(key_a, "completed")
        assert _pending_rows(store, ta.task_id) == []
        assert [c.idempotency_key for c in _pending_rows(store, tb.task_id)] == [key_b]
        # Backdate both rows; classifying A must not touch B's pending row.
        store._db.execute(
            "UPDATE tool_call_state SET created_at=?", (time.time() - 120,)
        )
        store._db.commit()
        stale = store.classify_stale_pending(ta.task_id, 60.0)
        assert [c.idempotency_key for c in stale] == []
        assert [c.idempotency_key for c in _pending_rows(store, tb.task_id)] == [key_b]

    def test_pending_ordered_by_created_at(self, store) -> None:
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        for i in range(3):
            store.record_tool_call(
                task.task_id,
                f"key-{i}",
                "calculator__calculate",
                "retryable",
                _canonical_args_hash({"expression": "1+1"}),
            )
            time.sleep(0.01)
        keys = [c.idempotency_key for c in _pending_rows(store, task.task_id)]
        assert keys == ["key-0", "key-1", "key-2"]

    def test_classify_stale_pending_only_expired_rows_and_idempotent(
        self, store
    ) -> None:
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        store.record_tool_call(
            task.task_id,
            "old",
            "calculator__calculate",
            "retryable",
            _canonical_args_hash({"expression": "1+1"}),
        )
        store.record_tool_call(
            task.task_id,
            "fresh",
            "calculator__calculate",
            "retryable",
            _canonical_args_hash({"expression": "1+1"}),
        )
        # Backdate 'old' past the timeout.
        store._db.execute(
            "UPDATE tool_call_state SET created_at=? WHERE idempotency_key='old'",
            (time.time() - 120,),
        )
        store._db.commit()
        stale = store.classify_stale_pending(task.task_id, 60.0)
        assert [c.idempotency_key for c in stale] == ["old"]
        assert stale[0].state == "interrupted"
        # Fresh row still pending; expired row interrupted.
        assert [c.idempotency_key for c in _pending_rows(store, task.task_id)] == [
            "fresh"
        ]
        # Idempotent on re-run: nothing transitions twice.
        assert store.classify_stale_pending(task.task_id, 60.0) == []

    def test_distinct_logical_ids_never_merge(self, store) -> None:
        """mcpdl001 REQ-005 / row 24: two calls with identical tool, args and
        task but distinct uuid7 logical ids are two rows — the old derived-key
        merge is gone because the key is the per-call id itself."""
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        store.record_tool_call(
            task.task_id,
            "018f0000-0000-7000-8000-0000000000a1",
            "calculator__calculate",
            "retryable",
            _canonical_args_hash({"expression": "1+1"}),
        )
        store.record_tool_call(
            task.task_id,
            "018f0000-0000-7000-8000-0000000000a2",
            "calculator__calculate",
            "retryable",
            _canonical_args_hash({"expression": "1+1"}),
        )
        pending = _pending_rows(store, task.task_id)
        assert [c.idempotency_key for c in pending] == [
            "018f0000-0000-7000-8000-0000000000a1",
            "018f0000-0000-7000-8000-0000000000a2",
        ]
        store.finalize_tool_call("018f0000-0000-7000-8000-0000000000a1", "completed")
        assert [c.idempotency_key for c in _pending_rows(store, task.task_id)] == [
            "018f0000-0000-7000-8000-0000000000a2"
        ]

    def test_dispatch_stage_rows_stay_out_of_pending(self, store) -> None:
        """mcpdl001 REQ-005 / row 24: a row walked through the intermediate
        intent states is no longer 'pending' and never re-enters the pending
        listing, though it is still live for stale classification."""
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        store.record_tool_call(
            task.task_id,
            "walk-1",
            "calculator__calculate",
            "retryable",
            _canonical_args_hash({"expression": "1+1"}),
        )
        store.finalize_tool_call("walk-1", "dispatch_starting")
        assert _pending_rows(store, task.task_id) == []
        store.finalize_tool_call("walk-1", "dispatched")
        assert _pending_rows(store, task.task_id) == []
        store.finalize_tool_call("walk-1", "response_received")
        assert _pending_rows(store, task.task_id) == []
        row = tool_call_state_ops.get_tool_call_state(store._db, "walk-1")
        assert row is not None and row.state == "response_received"

    def test_classify_stale_pending_splits_by_dispatch_stage(self, store) -> None:
        """REQ-009/AC-6: never-dispatched stale rows become 'interrupted'
        (replayable); dispatch-stage stale rows become 'outcome_unknown' and are
        never replayed."""
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        store.record_tool_call(
            task.task_id,
            "never",
            "calculator__calculate",
            "retryable",
            _canonical_args_hash({"expression": "1+1"}),
        )
        store.record_tool_call(
            task.task_id,
            "starting",
            "calculator__calculate",
            "retryable",
            _canonical_args_hash({"expression": "1+1"}),
        )
        store.finalize_tool_call("starting", "dispatch_starting")
        store.record_tool_call(
            task.task_id,
            "sent",
            "filesystem__write_file",
            "non_retryable",
            _canonical_args_hash({"path": "/a"}),
        )
        store.finalize_tool_call("sent", "dispatched")
        store.record_tool_call(
            task.task_id,
            "resp",
            "filesystem__write_file",
            "non_retryable",
            _canonical_args_hash({"path": "/a"}),
        )
        store.finalize_tool_call("resp", "response_received")
        store._db.execute(
            "UPDATE tool_call_state SET created_at=?", (time.time() - 120,)
        )
        store._db.commit()
        states = {
            c.idempotency_key: c.state
            for c in store.classify_stale_pending(task.task_id, 60.0)
        }
        assert states == {
            "never": "interrupted",
            "starting": "interrupted",
            "sent": "outcome_unknown",
            "resp": "outcome_unknown",
        }
        # Idempotent on re-run; outcome_unknown rows never re-enter the scan.
        assert store.classify_stale_pending(task.task_id, 60.0) == []

    def test_classify_stale_pending_forwards_the_resolver(self, store) -> None:
        """mcpdl004 REQ-005: the wrapper passes the resolver to the classifier, and the
        answer it gives replaces 'outcome_unknown' for the row it read."""
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        store.record_tool_call(
            task.task_id,
            "sent",
            "git__remote_update",
            "non_retryable",
            _canonical_args_hash({"path": "/a"}),
        )
        store.finalize_tool_call("sent", "dispatched")
        store._db.execute(
            "UPDATE tool_call_state SET created_at=?", (time.time() - 120,)
        )
        store._db.commit()

        seen: list[str] = []

        class _Recorder:
            def resolve_state(self, row) -> str | None:
                seen.append(row.idempotency_key)
                return "completed"

        stale = store.classify_stale_pending(task.task_id, 60.0, resolver=_Recorder())
        assert seen == ["sent"]
        assert [(c.idempotency_key, c.state) for c in stale] == [("sent", "completed")]
        # Without the resolver the same row keeps the outcome it would have had.
        assert store.classify_stale_pending(task.task_id, 60.0) == []

    def test_stale_scan_reads_each_row_once_without_requerying(self, store) -> None:
        """flowrev019 REQ-001/REQ-004: the scan selects the whole row and the loop maps it
        once, so the resolver receives the scanned record and no lookup runs before the
        guarded UPDATE. For three transitioned rows the statement count is one scan SELECT
        plus one re-read SELECT per row, and three UPDATEs."""
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        for key, state in (
            ("never-dispatched", "pending"),
            ("dispatched-1", "dispatched"),
            ("dispatched-2", "response_received"),
        ):
            store.record_tool_call(
                task.task_id, key, "git__remote_update", "retryable", "hash-once"
            )
            if state != "pending":
                store.finalize_tool_call(key, state)
        store._db.execute(
            "UPDATE tool_call_state SET created_at=?", (time.time() - 120,)
        )
        store._db.commit()

        statements: list[str] = []
        seen: list[tool_call_state_ops.ToolCallState] = []

        class _Recorder:
            def resolve_state(self, row) -> str | None:
                seen.append(row)
                return "completed"

        conn = store._db.conn
        conn.set_trace_callback(statements.append)
        try:
            stale = store.classify_stale_pending(
                task.task_id, 60.0, resolver=_Recorder()
            )
        finally:
            conn.set_trace_callback(None)

        selects = [s for s in statements if s.upper().startswith("SELECT")]
        updates = [s for s in statements if s.upper().startswith("UPDATE")]
        assert len(stale) == 3
        assert len(selects) == 4
        assert len(updates) == 3
        assert sorted(r.idempotency_key for r in seen) == [
            "dispatched-1",
            "dispatched-2",
        ]
        # The resolver gets the full record, not a key-and-state projection.
        assert all(
            r.tool == "git__remote_update" and r.args_hash == "hash-once" for r in seen
        )

    def test_re_read_reflects_a_concurrent_change_after_the_guarded_update(
        self, store
    ) -> None:
        """flowrev019 REQ-005: the post-UPDATE re-read returns the persisted row, so a
        concurrent re-transition in the window between the guarded UPDATE and the re-read is
        reflected rather than masked by the intended state."""
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        store.record_tool_call(
            task.task_id, "raced", "git__remote_update", "retryable", "hash-hedge"
        )
        store._db.execute(
            "UPDATE tool_call_state SET created_at=?", (time.time() - 120,)
        )
        store._db.commit()

        original_execute = store._db.execute
        guarded = False

        def execute(sql: str, params: tuple = ()) -> sqlite3.Cursor:
            nonlocal guarded
            cursor = original_execute(sql, params)
            if sql.startswith("UPDATE tool_call_state SET state=?, updated_at=?"):
                guarded = True
                # A second writer re-transitions the same row before the re-read.
                original_execute(
                    "UPDATE tool_call_state SET state='failed' WHERE idempotency_key=?",
                    ("raced",),
                )
            return cursor

        store._db.execute = execute
        try:
            stale = store.classify_stale_pending(task.task_id, 60.0)
        finally:
            store._db.execute = original_execute
        assert guarded
        assert [(c.idempotency_key, c.state) for c in stale] == [("raced", "failed")]

    def test_resolver_answers_that_cannot_be_stored(self, store) -> None:
        """Closed-vocabulary guard: an answer that is nothing, outside the vocabulary, or
        an error leaves the row at 'outcome_unknown', the outcome it would have had
        without a resolver (mcpdl004 REQ-005). A missing row is the same answer."""
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        answers = {
            "nothing": None,
            "outside": "reused_completed",
            "error": RuntimeError("evidence read failed"),
        }
        for key in answers:
            store.record_tool_call(
                task.task_id,
                key,
                "git__remote_update",
                "non_retryable",
                _canonical_args_hash({"remote": "origin"}),
            )
            store.finalize_tool_call(key, "dispatched")
        store._db.execute(
            "UPDATE tool_call_state SET created_at=?", (time.time() - 120,)
        )
        store._db.commit()

        class _Answering:
            def resolve_state(self, row) -> str | None:
                answer = answers[row.idempotency_key]
                if isinstance(answer, Exception):
                    raise answer
                return answer

        stale = store.classify_stale_pending(task.task_id, 60.0, resolver=_Answering())
        assert {c.idempotency_key: c.state for c in stale} == {
            key: "outcome_unknown" for key in answers
        }
        # A row the resolver cannot see is the same answer, and no row is written.
        assert tool_call_state_ops._resolved_target(_Answering(), None) == (
            "outcome_unknown"
        )

    def test_recorded_row_exposes_args_hash(self, store) -> None:
        """REQ-006: the hash written by `record_tool_call` is the canonical hash the
        replay match compares against, and `_row_to_state` exposes it."""
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        args = {"expression": "1+1"}
        store.record_tool_call(
            task.task_id,
            "key-hash",
            "calculator__calculate",
            "retryable",
            _canonical_args_hash(args),
        )
        row = _pending_rows(store, task.task_id)[0]
        assert row.args_hash == _canonical_args_hash(args)

    def test_reconstruct_returns_only_interrupted_replayable_rows(self, store) -> None:
        """REQ-004/REQ-006: reconstruction lists `interrupted` rows with retry_class
        'retryable' only — a non-retryable interrupted row and a fresh pending row are
        not directives, and the rows come back oldest first."""
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        args = {"expression": "1+1"}
        store.record_tool_call(
            task.task_id,
            "r1",
            "calculator__calculate",
            "retryable",
            _canonical_args_hash(args),
        )
        store.record_tool_call(
            task.task_id,
            "r2",
            "calculator__calculate",
            "non_retryable",
            _canonical_args_hash(args),
        )
        store.record_tool_call(
            task.task_id,
            "r3",
            "calculator__calculate",
            "retryable",
            _canonical_args_hash({"expression": "2+2"}),
        )
        # Backdate r1 and r2 so classification transitions both to interrupted; r3 stays
        # fresh pending and is not a directive source.
        store._db.execute(
            "UPDATE tool_call_state SET created_at=? WHERE idempotency_key IN ('r1','r2')",
            (time.time() - 120,),
        )
        store._db.commit()
        store.classify_stale_pending(task.task_id, 60.0)
        rows = tool_call_state_ops.reconstruct_replay_directives(
            store._db, task.task_id
        )
        assert [r.idempotency_key for r in rows] == ["r1"]
        assert rows[0].args_hash == _canonical_args_hash(args)

    def test_refused_dispatch_ends_at_the_existing_terminal_state(self, store) -> None:
        """Plan `auditsql004` (UNK-03, closed 2026-12-04): a dispatch refused after the
        intent commit ends at the existing terminal state `failed`. No member is added to
        the state vocabulary, and the row is never a replay directive."""
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        args = {"expression": "1+1"}
        store.record_tool_call(
            task.task_id,
            "refused",
            "calculator__calculate",
            "retryable",
            _canonical_args_hash(args),
        )
        store.finalize_tool_call("refused", "failed")
        row = tool_call_state_ops.get_tool_call_state(store._db, "refused")
        assert row is not None and row.state == "failed"
        # No new member: the refusal state is a vocabulary member, not an extension.
        assert row.state in TOOL_CALL_STATES
        assert (
            tool_call_state_ops.reconstruct_replay_directives(store._db, task.task_id)
            == []
        )

    def test_crash_windows_stay_distinct_through_the_directive_path(
        self, store
    ) -> None:
        """Plan `auditsql004` REQ-007, AC-6: the intent-then-crash window (never
        dispatched) stays replayable, and the post-dispatch window lands on the
        no-auto-retry outcome and produces no directive."""
        representable = sorted(NO_AUTO_RETRY_OUTCOMES & TOOL_CALL_STATES)
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        args = {"path": "/a"}
        store.record_tool_call(
            task.task_id,
            "before-dispatch",
            "filesystem__write_file",
            "retryable",
            _canonical_args_hash(args),
        )
        store.record_tool_call(
            task.task_id,
            "after-dispatch",
            "filesystem__write_file",
            "retryable",
            _canonical_args_hash(args),
        )
        store.finalize_tool_call("after-dispatch", "dispatched")
        store._db.execute(
            "UPDATE tool_call_state SET created_at=?", (time.time() - 120,)
        )
        store._db.commit()
        states = {
            c.idempotency_key: c.state
            for c in store.classify_stale_pending(task.task_id, 60.0)
        }
        assert states == {
            "before-dispatch": "interrupted",
            "after-dispatch": representable[0],
        }
        directives = tool_call_state_ops.reconstruct_replay_directives(
            store._db, task.task_id
        )
        assert [d.idempotency_key for d in directives] == ["before-dispatch"]
        assert all(d.state not in NO_AUTO_RETRY_OUTCOMES for d in directives)

    def test_no_auto_retry_gate_is_read_from_the_shared_constant(self, store) -> None:
        """Plan `auditsql004` REQ-004: the no-auto-retry skip is enforced through the
        shared constant, not a restated literal. Only the member this vocabulary can
        store is enforceable here; `applied_audit_failed` has no state representation
        and stays gated on `NC-004` (open, owned by Plan `auditsql005`). The SQL clause alone
        already excludes an `outcome_unknown` row from the listing, so the constructed-row
        test below is the one that exercises the filter itself."""
        representable = NO_AUTO_RETRY_OUTCOMES & TOOL_CALL_STATES
        assert tool_call_state_ops._NO_AUTO_RETRY_STATES == representable
        task = create_task(store._db, "sess1", 1, "1.0.0", "wf-test")
        state = sorted(representable)[0]
        store.record_tool_call(
            task.task_id,
            "gated",
            "filesystem__write_file",
            "retryable",
            _canonical_args_hash({"path": "/a"}),
        )
        store.finalize_tool_call("gated", state)
        assert tool_call_state_ops._is_no_auto_retry(state)
        assert (
            tool_call_state_ops.reconstruct_replay_directives(store._db, task.task_id)
            == []
        )

    def test_filter_drops_a_constructed_no_auto_retry_row(self) -> None:
        """REQ-003: the surviving filter is pinned by a reachable input the SQL cannot
        produce. An `outcome_unknown` row never satisfies the `interrupted` clause, so the
        only way to hand the filter such a row is to construct it and call the pure seam."""
        unknown = tool_call_state_ops.ToolCallState(
            idempotency_key="u1",
            task_id="t1",
            tool="filesystem__write_file",
            state="outcome_unknown",
            retry_class="retryable",
            args_hash="hash-1",
            created_at=1.0,
            updated_at=1.0,
        )
        interrupted = tool_call_state_ops.ToolCallState(
            idempotency_key="i1",
            task_id="t1",
            tool="filesystem__write_file",
            state="interrupted",
            retry_class="retryable",
            args_hash="hash-2",
            created_at=2.0,
            updated_at=2.0,
        )
        assert tool_call_state_ops._without_no_auto_retry([unknown, interrupted]) == [
            interrupted
        ]
