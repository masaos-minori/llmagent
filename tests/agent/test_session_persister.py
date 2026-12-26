"""tests/agent/test_session_persister.py

SessionPersister: the write-or-skip gate and failure containment.

The gate is checked against a real in-memory ``session_diagnostics`` table with
row-count assertions, so a skipped write cannot be satisfied by accident.
"""

from __future__ import annotations

import dataclasses
import logging
import sqlite3
import time
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock, patch

import orjson
import pytest
from agent.config_dataclasses import DiagnosticsConfig
from agent.context import RuntimeStats
from agent.diagnostic_store import DiagnosticStore
from agent.memory.models import HistoryMessage
from agent.output_tags import OutputTag
from agent.session_lifecycle import reset_session_stats
from agent.session_persister import (
    SessionPersistenceSnapshot,
    SessionPersister,
    SessionStatsSnapshot,
)
from agent.workflow.state_store import StateStore
from shared.capacity_metrics import CapacityLevel, RevalidationTracker

from tests.agent._config_test_defaults import MIN_DB_CONFIG

_SCHEMA = """
CREATE TABLE session_diagnostics (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  INTEGER,
    kind        TEXT NOT NULL,
    content     TEXT NOT NULL,
    workflow_id TEXT,
    task_id     TEXT,
    storage_format TEXT NOT NULL DEFAULT 'plaintext',
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
"""


class _MemDb:
    """Minimal SQLiteHelper stand-in over one in-memory connection."""

    def __init__(self) -> None:
        self.conn = sqlite3.connect(":memory:")
        self.conn.executescript(_SCHEMA)

    def open(self, **_: object) -> _MemDb:
        return self

    def __enter__(self) -> _MemDb:
        return self

    def __exit__(self, *_: object) -> None:
        pass

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self.conn.execute(sql, params)

    def fetchall(self, sql: str, params: tuple = ()) -> list:
        return self.conn.execute(sql, params).fetchall()

    def commit(self) -> None:
        self.conn.commit()

    def count(self) -> int:
        return int(
            self.conn.execute("SELECT COUNT(*) FROM session_diagnostics").fetchone()[0]
        )


@pytest.fixture
def db():
    mem = _MemDb()
    with (
        patch("agent.diagnostic_store.SQLiteHelper", return_value=mem),
        # Store failures are injected per test from now on: a swallowed read
        # failure is no longer invisible in the summary - it labels partial_sections.
        patch("agent.workflow.state_store.StateStore", return_value=_mock_store()),
    ):
        yield mem


def _ctx(session_id: int | None) -> MagicMock:
    ctx = MagicMock()
    ctx.session.session_id = session_id
    ctx.session.generation = 4
    ctx.turn.current_turn_id = "turn-1"
    ctx.stats.stat_turns = 3
    ctx.stats.stat_tool_calls = 1
    ctx.stats.stat_tool_errors = 0
    ctx.stats.stat_partial_completions = 0
    ctx.stats.stat_input_tokens = 10
    ctx.stats.stat_output_tokens = 5
    ctx.services = None
    ctx.conv.history = []
    return ctx


class TestPersistSessionDiagnosticsGate:
    @pytest.mark.asyncio
    async def test_skips_write_when_no_session(self, db, caplog) -> None:
        view = MagicMock()
        persister = SessionPersister(
            _ctx(None),
            DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG),
            view,
        )

        with caplog.at_level(logging.INFO, logger="agent.session_persister"):
            await persister.persist_session_diagnostics()

        assert db.count() == 0
        assert "no started session" in caplog.text
        view.write_warning.assert_not_called()

    @pytest.mark.asyncio
    async def test_writes_row_when_session_exists(self, db) -> None:
        persister = SessionPersister(
            _ctx(1),
            DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG),
            MagicMock(),
        )

        await persister.persist_session_diagnostics()

        rows = db.conn.execute("SELECT session_id, kind FROM session_diagnostics")
        assert rows.fetchall() == [(1, "session_summary")]

    @pytest.mark.asyncio
    async def test_store_accepts_null_session_id_directly(self, db) -> None:
        persister = SessionPersister(
            _ctx(None),
            DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG),
            MagicMock(),
        )
        await persister.persist_session_diagnostics()
        assert db.count() == 0

        DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG).save(
            None, kind="session_summary", content="{}"
        )

        assert db.count() == 1


class TestPersistSessionDiagnosticsContainment:
    @pytest.mark.asyncio
    async def test_payload_defect_is_reported_and_does_not_escape(self, db) -> None:
        ctx = _ctx(1)
        ctx.stats.stat_turns = MagicMock()  # not JSON serializable
        view = MagicMock()
        persister = SessionPersister(
            ctx, DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG), view
        )

        await persister.persist_session_diagnostics()

        view.write_warning.assert_called_once()
        assert "Session persistence failed" in view.write_warning.call_args[0][0]
        assert db.count() == 0

    @pytest.mark.asyncio
    async def test_store_failure_is_reported_and_does_not_escape(self, db) -> None:
        store = DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG)
        view = MagicMock()
        persister = SessionPersister(_ctx(1), store, view)

        with patch.object(store, "save", side_effect=RuntimeError("store down")):
            await persister.persist_session_diagnostics()

        view.write_warning.assert_called_once()
        assert "store down" in view.write_warning.call_args[0][0]


class TestPersistSessionDiagnosticsErrorText:
    """REQ-004 (AC-2) and AC-1: the reported failure carries the type name plus a masked message."""

    _FAIL = "unable to open database file: /opt/llm/rag.sqlite password=SECRETVALUE"
    _MASKED = "unable to open database file: rag.sqlite password=***MASKED***"

    @pytest.mark.asyncio
    async def test_save_failure_warning_and_log_are_masked(self, db, caplog) -> None:
        store = DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG)
        view = MagicMock()
        persister = SessionPersister(_ctx(1), store, view)

        with caplog.at_level(logging.DEBUG, logger="agent.session_persister"):
            with patch.object(
                store, "save", side_effect=sqlite3.OperationalError(self._FAIL)
            ):
                await persister.persist_session_diagnostics()

        assert view.write_warning.call_args[0][0] == (
            f"Diagnostics could not be saved: OperationalError: {self._MASKED}"
        )
        assert f"OperationalError: {self._MASKED}" in caplog.text
        assert "SECRETVALUE" not in caplog.text
        assert "/opt/llm" not in caplog.text

    @pytest.mark.asyncio
    async def test_payload_defect_warning_carries_the_type_name(self, db) -> None:
        view = MagicMock()
        persister = SessionPersister(
            _ctx(1), DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG), view
        )

        with patch(
            "agent.session_persister._deadline_spent",
            side_effect=sqlite3.OperationalError(self._FAIL),
        ):
            await persister.persist_session_diagnostics()

        assert view.write_warning.call_args[0][0] == (
            f"{OutputTag.NON_FATAL} Session persistence failed: "
            f"OperationalError: {self._MASKED}"
        )

    @pytest.mark.asyncio
    async def test_close_failure_log_is_masked(self, db, caplog) -> None:
        store = _mock_store()
        store.close.side_effect = sqlite3.OperationalError(self._FAIL)
        persister = SessionPersister(
            _ctx(1),
            DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG),
            MagicMock(),
        )

        with caplog.at_level(logging.WARNING, logger="agent.session_persister"):
            with patch("agent.workflow.state_store.StateStore", return_value=store):
                await persister.persist_session_diagnostics()

        assert f"OperationalError: {self._MASKED}" in caplog.text
        assert "SECRETVALUE" not in caplog.text
        assert "/opt/llm" not in caplog.text


def _mock_store() -> MagicMock:
    store = MagicMock(spec=StateStore)
    store.get_task_count.return_value = 2
    store.get_workflow_count.return_value = 1
    store.get_execute_attempt_count.return_value = 3
    store.get_artifact_uris.return_value = []
    return store


class TestPersistSessionDiagnosticsStoreClose:
    """The StateStore the persister opens is closed on every exit path."""

    @staticmethod
    async def _persist(db_session_id: int, store: MagicMock) -> None:
        persister = SessionPersister(
            _ctx(db_session_id),
            DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG),
            MagicMock(),
        )
        with patch("agent.workflow.state_store.StateStore", return_value=store):
            await persister.persist_session_diagnostics()

    @pytest.mark.asyncio
    async def test_closes_store_on_success(self, db) -> None:
        store = _mock_store()

        await self._persist(1, store)

        store.close.assert_called_once_with()
        assert db.count() == 1

    @pytest.mark.asyncio
    async def test_closes_store_when_a_query_raises_sqlite_error(self, db) -> None:
        store = _mock_store()
        store.get_task_count.side_effect = sqlite3.Error("db")

        await self._persist(1, store)

        store.close.assert_called_once_with()

    @pytest.mark.asyncio
    async def test_close_failure_is_logged_and_contained(self, db, caplog) -> None:
        store = _mock_store()
        store.close.side_effect = sqlite3.Error("close failed")

        with caplog.at_level(logging.WARNING, logger="agent.session_persister"):
            await self._persist(1, store)

        assert "close" in caplog.text
        assert db.count() == 1


class TestPersistSessionDiagnosticsRoundTrip:
    """Producer/read symmetry: stored `session_summary` content must parse with
    orjson (the read-side serializer used by the rag_entries reader and the
    diagnostic store readers) and preserve every summary key and value."""

    EXPECTED_KEYS = {
        "session_id",
        "timestamp",
        "turns",
        "tool_calls",
        "tool_errors",
        "partial_completions",
        "parse_errors",
        "heartbeat_timeouts",
        "reconnects",
        "input_tokens",
        "output_tokens",
        "compress_count",
        "fallback_truncate_count",
        "workflow_count",
        "task_count",
        "retry_count",
        "artifacts",
        "counter_scopes",
    }

    @staticmethod
    def _stored_content(db) -> str:
        (content,) = db.conn.execute(
            "SELECT content FROM session_diagnostics WHERE kind='session_summary'"
        ).fetchone()
        return cast("str", content)

    @pytest.mark.asyncio
    async def test_stored_content_parses_with_orjson_and_preserves_keys(
        self, db
    ) -> None:
        ctx = _ctx(1)
        persister = SessionPersister(
            ctx,
            DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG),
            MagicMock(),
        )

        await persister.persist_session_diagnostics()

        content = self._stored_content(db)
        assert isinstance(content, str)
        parsed = orjson.loads(content)
        assert set(parsed) == self.EXPECTED_KEYS
        assert parsed["session_id"] == 1
        assert parsed["turns"] == ctx.stats.stat_turns
        assert parsed["tool_calls"] == ctx.stats.stat_tool_calls
        assert parsed["tool_errors"] == ctx.stats.stat_tool_errors
        assert parsed["input_tokens"] == ctx.stats.stat_input_tokens
        assert parsed["output_tokens"] == ctx.stats.stat_output_tokens


class TestSessionPersistenceSnapshot:
    def test_capture_copies_state_once(self) -> None:
        ctx = _ctx(7)
        ctx.conv.history = [{"role": "user", "content": "hello"}]
        persister = SessionPersister(ctx, MagicMock(), MagicMock())

        snap = persister.capture_snapshot()

        assert snap.session_id == 7
        assert snap.generation == 4
        assert snap.turn_id == "turn-1"
        assert snap.stats.turns == 3
        assert snap.history == ({"role": "user", "content": "hello"},)

    def test_history_mutation_after_capture_does_not_change_snapshot(self) -> None:
        ctx = _ctx(7)
        ctx.conv.history = [{"role": "user", "content": "hello"}]
        persister = SessionPersister(ctx, MagicMock(), MagicMock())
        snap = persister.capture_snapshot()

        ctx.conv.history[0]["content"] = "changed"
        ctx.conv.history.append({"role": "assistant", "content": "extra"})
        ctx.stats.stat_turns = 99

        assert snap.history == ({"role": "user", "content": "hello"},)
        assert snap.stats.turns == 3

    def test_snapshot_is_frozen(self) -> None:
        persister = SessionPersister(_ctx(7), MagicMock(), MagicMock())
        snap = persister.capture_snapshot()
        with pytest.raises(AttributeError):
            setattr(snap, "generation", 1)

    @pytest.mark.asyncio
    async def test_persist_step_uses_the_snapshot_state(self, db) -> None:
        ctx = _ctx(7)
        ctx.conv.history = [{"role": "user", "content": "hello"}]
        persister = SessionPersister(
            ctx,
            DiagnosticStore(
                diagnostics_cfg=DiagnosticsConfig(), db_config=MIN_DB_CONFIG
            ),
            MagicMock(),
        )
        snap = persister.capture_snapshot()
        # Live state moves on after capture: the step must still read the snapshot.
        ctx.conv.history = [{"role": "user", "content": "later"}]
        ctx.stats.stat_turns = 50

        await persister.persist_session_diagnostics(snap)

        row = db.conn.execute("SELECT content FROM session_diagnostics").fetchone()
        assert orjson.loads(row[0])["turns"] == 3

    @pytest.mark.asyncio
    async def test_stale_generation_rejected_without_writes(self, db, caplog) -> None:
        ctx = _ctx(7)
        persister = SessionPersister(
            ctx,
            DiagnosticStore(
                diagnostics_cfg=DiagnosticsConfig(), db_config=MIN_DB_CONFIG
            ),
            MagicMock(),
        )
        snap = persister.capture_snapshot()
        ctx.session.generation = 5  # a transition advanced the generation

        with caplog.at_level(logging.WARNING, logger="agent.session_persister"):
            await persister.persist_session_diagnostics(snap)

        assert db.count() == 0
        assert "no longer matches the live session" in caplog.text

    @pytest.mark.asyncio
    async def test_snapshot_without_session_skips(self, db) -> None:
        persister = SessionPersister(_ctx(7), MagicMock(), MagicMock())
        empty = SessionPersistenceSnapshot(
            session_id=None,
            generation=4,
            history=(),
            turn_id=None,
            stats=persister.capture_snapshot().stats,
        )

        await persister.persist_session_diagnostics(empty)

        assert db.count() == 0


class TestSingleSnapshotAndBoundedReads:
    """REQ-007, AC-3: one snapshot per step, and reads that stop at the deadline."""

    @pytest.mark.asyncio
    async def test_supplied_snapshot_is_never_recaptured(self, db) -> None:
        """A persist call that receives a snapshot does not read the session again."""
        persister = SessionPersister(
            _ctx(7),
            DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG),
            MagicMock(),
        )
        snap = persister.capture_snapshot()

        with patch.object(persister, "capture_snapshot") as capture:
            await persister.persist_session_diagnostics(snap)

        capture.assert_not_called()

    @pytest.mark.asyncio
    async def test_both_persist_calls_consume_the_same_snapshot_object(
        self, db
    ) -> None:
        """The step's one snapshot is what both writes read, not a fresh read each."""
        ctx = _ctx(7)
        ctx.stats.stat_turns = 3
        persister = SessionPersister(
            ctx,
            DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG),
            MagicMock(),
        )
        snap = persister.capture_snapshot()
        ctx.stats.stat_turns = 99  # live state moves on after the step captured it

        await persister.persist_session_diagnostics(snap)

        row = db.conn.execute("SELECT content FROM session_diagnostics").fetchone()
        assert orjson.loads(row[0])["turns"] == 3

    @pytest.mark.asyncio
    async def test_spent_deadline_skips_the_read_group_and_labels_the_summary(
        self, db
    ) -> None:
        """A bounded step reports the sections it did not read instead of hiding them."""
        view = MagicMock()
        persister = SessionPersister(
            _ctx(7),
            DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG),
            view,
        )

        await persister.persist_session_diagnostics(deadline=time.monotonic() - 0.1)

        summary = orjson.loads(
            db.conn.execute("SELECT content FROM session_diagnostics").fetchone()[0]
        )
        assert summary["partial_sections"] == ["workflow_counts"]
        # The values the snapshot already holds are still persisted.
        assert summary["turns"] == 3
        warning = view.write_warning.call_args.args[0]
        assert "captured partially" in warning
        assert "workflow_counts" in warning

    @pytest.mark.asyncio
    async def test_live_deadline_reads_normally_and_labels_nothing(self, db) -> None:
        """REQ-007: a deadline that has not passed changes nothing."""
        view = MagicMock()
        persister = SessionPersister(
            _ctx(7),
            DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG),
            view,
        )

        await persister.persist_session_diagnostics(deadline=time.monotonic() + 5.0)

        summary = orjson.loads(
            db.conn.execute("SELECT content FROM session_diagnostics").fetchone()[0]
        )
        assert "partial_sections" not in summary
        # The removed rag_query aggregates are never written (agentobs001).
        assert "rag_query_count" not in summary
        assert "rag_stage_outcomes" not in summary
        view.write_warning.assert_not_called()

    @pytest.mark.asyncio
    async def test_read_groups_are_checked_before_starting_not_inside_a_query(
        self, db, caplog
    ) -> None:
        """The deadline is a gate before each read group, so a partial snapshot is defined."""
        ctx = _ctx(7)
        persister = SessionPersister(
            ctx,
            DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG),
            MagicMock(),
        )
        deadline = time.monotonic() - 0.1
        with (
            patch.object(
                persister, "_workflow_counts", wraps=persister._workflow_counts
            ) as wf,
            caplog.at_level(logging.WARNING, logger="agent.session_persister"),
        ):
            await persister.persist_session_diagnostics(deadline=deadline)

        assert wf.call_args.args[1] == deadline
        assert db.count() == 1  # the shortened summary is still written, labeled


class TestCapacityAdmission:
    """REQ-005, AC-4: the Session write path refuses at critical, diagnostics stays writable.

    The admission rule is consulted before the stale-generation skip, so the order is still
    asserted on the remaining write path; the guard itself has no remaining caller after row 63.
    """

    def _critical_tracker(self) -> RevalidationTracker:
        tracker = RevalidationTracker()
        tracker.record("session", CapacityLevel.CRITICAL, integrity_ok=False)
        return tracker

    @pytest.mark.asyncio
    async def test_diagnostics_are_still_written_at_critical(self, db) -> None:
        ctx = _ctx(7)
        store = DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG)
        persister = SessionPersister(
            ctx, store, MagicMock(), capacity=self._critical_tracker()
        )

        await persister.persist_session_diagnostics()

        assert db.count() == 1

    @pytest.mark.asyncio
    async def test_existing_skip_behavior_is_unchanged_at_critical(
        self, db, caplog
    ) -> None:
        """A stale generation is skipped before the admission rule is consulted."""
        ctx = _ctx(7)
        view = MagicMock()
        persister = SessionPersister(
            ctx,
            DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG),
            view,
            capacity=self._critical_tracker(),
        )
        snap = persister.capture_snapshot()
        ctx.session.generation = 5

        with caplog.at_level(logging.WARNING, logger="agent.session_persister"):
            await persister.persist_session_diagnostics(snap)

        assert db.count() == 0
        assert "generation" in caplog.text
        view.write_warning.assert_not_called()


# ── persist_session_memories ──────────────────────────────────────────────────


def _memory_ctx(session_id: int | None = 7) -> MagicMock:
    """A context whose `services.memory` records `on_session_stop` and the finalized marker."""
    ctx = _ctx(session_id)
    ctx.conv.history = [
        {"role": "user", "content": "How do I fix the build?"},
        {"role": "assistant", "content": None},
    ]
    ctx.services = MagicMock()
    ctx.services.memory.on_session_stop = AsyncMock()
    ctx.session.memory_finalized_marker.return_value = 0
    # First finalize: no recorded marker, so the full persisted row set is the suffix.
    ctx.session.fetch_messages_after.return_value = (
        [dict(m, message_id=i) for i, m in enumerate(ctx.conv.history, start=1)],
        2,
    )
    return ctx


class TestPersistSessionMemories:
    @pytest.mark.asyncio
    async def test_converts_history_and_records_finalized_after_success(self) -> None:
        ctx = _memory_ctx()
        persister = SessionPersister(ctx, MagicMock(), MagicMock())

        await persister.persist_session_memories(deadline=None)

        call = ctx.services.memory.on_session_stop.await_args
        assert call.kwargs["session_id"] == 7
        assert call.kwargs["turn_id"] == "turn-1"
        assert call.kwargs["history"] == [
            HistoryMessage(role="user", content="How do I fix the build?"),
            HistoryMessage(role="assistant", content=""),
        ]
        ctx.session.record_memory_finalized_marker.assert_called_once_with(7, 2)

    @pytest.mark.asyncio
    async def test_skips_when_no_session(self, caplog) -> None:
        ctx = _memory_ctx(session_id=None)
        persister = SessionPersister(ctx, MagicMock(), MagicMock())

        with caplog.at_level(logging.INFO, logger="agent.session_persister"):
            await persister.persist_session_memories()

        ctx.services.memory.on_session_stop.assert_not_awaited()
        assert "no started session" in caplog.text

    @pytest.mark.asyncio
    async def test_skips_a_stale_generation(self, caplog) -> None:
        ctx = _memory_ctx()
        persister = SessionPersister(ctx, MagicMock(), MagicMock())
        snap = persister.capture_snapshot()
        ctx.session.generation = 5

        with caplog.at_level(logging.WARNING, logger="agent.session_persister"):
            await persister.persist_session_memories(snap)

        ctx.services.memory.on_session_stop.assert_not_awaited()
        assert "no longer matches the live session" in caplog.text

    @pytest.mark.asyncio
    async def test_skips_and_reports_when_the_deadline_is_spent(self) -> None:
        ctx = _memory_ctx()
        view = MagicMock()
        persister = SessionPersister(ctx, MagicMock(), view)

        await persister.persist_session_memories(deadline=time.monotonic() - 1.0)

        ctx.services.memory.on_session_stop.assert_not_awaited()
        ctx.session.record_memory_finalized_marker.assert_not_called()
        assert OutputTag.NON_FATAL in view.write_warning.call_args.args[0]

    @pytest.mark.asyncio
    async def test_skips_an_already_finalized_history(self) -> None:
        ctx = _memory_ctx()
        ctx.session.memory_finalized_marker.return_value = 2
        ctx.session.fetch_messages_after.return_value = ([], 2)
        persister = SessionPersister(ctx, MagicMock(), MagicMock())

        await persister.persist_session_memories()

        ctx.services.memory.on_session_stop.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_re_entry_finalizes_only_the_new_suffix(self) -> None:
        ctx = _memory_ctx()
        ctx.session.memory_finalized_marker.return_value = 10
        ctx.session.fetch_messages_after.return_value = (
            [
                {"message_id": 11, "role": "user", "content": "new turn"},
                {"message_id": 12, "role": "assistant", "content": "reply"},
            ],
            12,
        )
        persister = SessionPersister(ctx, MagicMock(), MagicMock())

        await persister.persist_session_memories()

        call = ctx.services.memory.on_session_stop.await_args
        assert call.kwargs["history"] == [
            HistoryMessage(role="user", content="new turn"),
            HistoryMessage(role="assistant", content="reply"),
        ]
        ctx.session.fetch_messages_after.assert_called_once_with(7, 10)
        ctx.session.record_memory_finalized_marker.assert_called_once_with(7, 12)

    @pytest.mark.asyncio
    async def test_a_grown_history_is_finalized_again(self) -> None:
        ctx = _memory_ctx()
        ctx.session.memory_finalized_marker.return_value = 1
        ctx.session.fetch_messages_after.return_value = (
            [{"message_id": 2, "role": "assistant", "content": "grown turn"}],
            2,
        )
        persister = SessionPersister(ctx, MagicMock(), MagicMock())

        await persister.persist_session_memories()

        ctx.services.memory.on_session_stop.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_a_compressed_shorter_history_still_finalizes(self) -> None:
        # The snapshot history is shorter than the recorded marker, but persisted
        # rows beyond the boundary exist: the new turns must still be finalized.
        ctx = _memory_ctx()
        ctx.conv.history = [{"role": "assistant", "content": "compressed summary"}]
        ctx.session.memory_finalized_marker.return_value = 10
        ctx.session.fetch_messages_after.return_value = (
            [{"message_id": 11, "role": "user", "content": "post-compression turn"}],
            11,
        )
        persister = SessionPersister(ctx, MagicMock(), MagicMock())

        await persister.persist_session_memories()

        ctx.services.memory.on_session_stop.assert_awaited_once()
        ctx.session.record_memory_finalized_marker.assert_called_once_with(7, 11)

    @pytest.mark.asyncio
    async def test_critical_capacity_refuses_the_write(self) -> None:
        ctx = _memory_ctx()
        capacity = MagicMock(spec=RevalidationTracker)
        capacity.level.return_value = CapacityLevel.CRITICAL
        view = MagicMock()
        persister = SessionPersister(ctx, MagicMock(), view, capacity=capacity)

        await persister.persist_session_memories()

        ctx.services.memory.on_session_stop.assert_not_awaited()
        assert "memories" in view.write_warning.call_args.args[0]

    @pytest.mark.asyncio
    async def test_no_memory_facade_is_a_silent_skip(self) -> None:
        ctx = _memory_ctx()
        ctx.services.memory = None
        persister = SessionPersister(ctx, MagicMock(), MagicMock())

        await persister.persist_session_memories()

        ctx.session.record_memory_finalized_marker.assert_not_called()

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "error", [RuntimeError("x"), sqlite3.OperationalError("x"), OSError("x")]
    )
    async def test_failure_is_contained_and_not_recorded(self, error) -> None:
        ctx = _memory_ctx()
        ctx.services.memory.on_session_stop = AsyncMock(side_effect=error)
        persister = SessionPersister(ctx, MagicMock(), MagicMock())

        await persister.persist_session_memories()

        ctx.session.record_memory_finalized_marker.assert_not_called()

    @pytest.mark.asyncio
    async def test_a_partial_run_is_reported_and_not_recorded(self) -> None:
        ctx = _memory_ctx()
        ctx.services.memory.on_session_stop = AsyncMock(return_value=False)
        view = MagicMock()
        persister = SessionPersister(ctx, MagicMock(), view)

        await persister.persist_session_memories()

        ctx.session.record_memory_finalized_marker.assert_not_called()
        assert "partially persisted" in view.write_warning.call_args.args[0]

    @pytest.mark.asyncio
    async def test_a_complete_run_is_recorded_without_a_warning(self) -> None:
        ctx = _memory_ctx()
        ctx.services.memory.on_session_stop = AsyncMock(return_value=True)
        view = MagicMock()
        persister = SessionPersister(ctx, MagicMock(), view)

        await persister.persist_session_memories()

        ctx.session.record_memory_finalized_marker.assert_called_once_with(7, 2)
        view.write_warning.assert_not_called()

    @pytest.mark.asyncio
    async def test_the_deadline_callable_reflects_the_monotonic_deadline(
        self,
    ) -> None:
        ctx = _memory_ctx()
        persister = SessionPersister(ctx, MagicMock(), MagicMock())
        deadline = time.monotonic() + 60

        await persister.persist_session_memories(deadline=deadline)

        spent = ctx.services.memory.on_session_stop.await_args.kwargs["deadline_spent"]
        assert spent() is False
        with patch("agent.session_persister.time.monotonic", return_value=deadline + 1):
            assert spent() is True


class TestPersistSessionDiagnosticsReadFailure:
    """A failed bounded read labels its section and logs itself once (REQ-001, REQ-002)."""

    _FAIL = "unable to open database file: /opt/llm/rag.sqlite password=SECRETVALUE"
    _MASKED = "unable to open database file: rag.sqlite password=***MASKED***"

    @staticmethod
    def _warnings(caplog) -> list:
        return [
            r
            for r in caplog.records
            if r.levelno == logging.WARNING and r.name == "agent.session_persister"
        ]

    @staticmethod
    def _stored_summary(db) -> dict:
        (content,) = db.conn.execute(
            "SELECT content FROM session_diagnostics WHERE kind='session_summary'"
        ).fetchone()
        return cast("dict[Any, Any]", orjson.loads(content))

    @pytest.mark.asyncio
    async def test_operational_error_labels_workflow_counts_and_logs_once(
        self, db, caplog
    ) -> None:
        store = _mock_store()
        store.get_task_count.side_effect = sqlite3.OperationalError(self._FAIL)
        view = MagicMock()
        persister = SessionPersister(
            _ctx(1), DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG), view
        )

        with caplog.at_level(logging.WARNING, logger="agent.session_persister"):
            with patch("agent.workflow.state_store.StateStore", return_value=store):
                await persister.persist_session_diagnostics()

        assert self._stored_summary(db)["partial_sections"] == ["workflow_counts"]
        assert db.count() == 1
        warning = view.write_warning.call_args.args[0]
        assert "captured partially" in warning and "workflow_counts" in warning
        assert len(self._warnings(caplog)) == 1
        assert f"OperationalError: {self._MASKED}" in caplog.text
        assert "SECRETVALUE" not in caplog.text
        assert "/opt/llm" not in caplog.text

    @pytest.mark.asyncio
    async def test_runtime_error_labels_workflow_counts_and_logs_once(
        self, db, caplog
    ) -> None:
        store = _mock_store()
        store.get_task_count.side_effect = RuntimeError(self._FAIL)
        view = MagicMock()
        persister = SessionPersister(
            _ctx(1), DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG), view
        )

        with caplog.at_level(logging.WARNING, logger="agent.session_persister"):
            with patch("agent.workflow.state_store.StateStore", return_value=store):
                await persister.persist_session_diagnostics()

        assert self._stored_summary(db)["partial_sections"] == ["workflow_counts"]
        assert len(self._warnings(caplog)) == 1
        assert f"RuntimeError: {self._MASKED}" in caplog.text
        assert "SECRETVALUE" not in caplog.text
        assert "/opt/llm" not in caplog.text


class TestSessionResetSummaryContract:
    """Regression (sessrev007 REQ-008 row 2): reset then persist (AC-2, AC-4)."""

    @staticmethod
    def _stored_summary(db) -> dict:
        (content,) = db.conn.execute(
            "SELECT content FROM session_diagnostics WHERE kind='session_summary'"
        ).fetchone()
        return cast("dict[Any, Any]", orjson.loads(content))

    @pytest.mark.asyncio
    async def test_reset_then_persist_fresh_per_session_carried_process_lifetime(
        self, db
    ) -> None:
        ctx = _ctx(1)
        ctx.stats = RuntimeStats(
            stat_turns=11,
            stat_tool_calls=12,
            stat_tool_errors=13,
            stat_input_tokens=101,
            stat_output_tokens=202,
            stat_partial_completions=7,
        )
        ctx.services = SimpleNamespace(
            llm=SimpleNamespace(
                stat_parse_errors=2, stat_heartbeat_timeouts=1, stat_reconnects=3
            ),
            hist_mgr=SimpleNamespace(
                stat_compress_count=4, stat_fallback_truncate_count=5
            ),
        )
        persister = SessionPersister(
            ctx,
            DiagnosticStore(DiagnosticsConfig(), db_config=MIN_DB_CONFIG),
            MagicMock(),
        )

        reset_session_stats(ctx)
        await persister.persist_session_diagnostics()

        summary = self._stored_summary(db)
        # The declared per-session set is fresh after the reset...
        assert summary["turns"] == 0
        assert summary["tool_calls"] == 0
        assert summary["tool_errors"] == 0
        assert summary["partial_completions"] == 0
        assert summary["input_tokens"] is None
        assert summary["output_tokens"] is None
        # ...while the process-lifetime counters keep their carried values (AC-4).
        assert summary["parse_errors"] == 2
        assert summary["heartbeat_timeouts"] == 1
        assert summary["reconnects"] == 3
        assert summary["compress_count"] == 4
        assert summary["fallback_truncate_count"] == 5
        assert summary["counter_scopes"] == [
            "parse_errors",
            "heartbeat_timeouts",
            "reconnects",
            "compress_count",
            "fallback_truncate_count",
        ]

    def test_every_snapshot_field_maps_to_a_reset_covered_field(self) -> None:
        """AC-2 subset check: the summary fields are a subset of the declared set."""
        fresh = RuntimeStats()
        seeded = RuntimeStats(
            stat_turns=1,
            stat_tool_calls=1,
            stat_tool_errors=1,
            stat_input_tokens=1,
            stat_output_tokens=1,
            stat_partial_completions=1,
        )
        seeded.stat_serialization_events = [{"step": "serialize"}]

        seeded.reset_session()

        assert seeded == fresh  # the declaration covers every RuntimeStats field
        stat_fields = {f.name for f in dataclasses.fields(RuntimeStats)}
        for snapshot_field in dataclasses.fields(SessionStatsSnapshot):
            mapped = f"stat_{snapshot_field.name}"
            assert mapped in stat_fields
            assert getattr(seeded, mapped) == getattr(fresh, mapped)


class TestPersistRowsBeforeCoverage:
    """ADR-021 DD-12: memory extraction reads rows before they leave the payload."""

    @staticmethod
    def _persister(completed: bool) -> tuple[SessionPersister, MagicMock]:
        ctx = _ctx(7)
        ctx.session.memory_finalized_marker.return_value = 3
        ctx.session.fetch_messages_after.return_value = (
            [{"role": "user", "content": "q"}],
            9,
        )
        ctx.services = MagicMock()
        ctx.services.memory.on_session_stop = AsyncMock(return_value=completed)
        return SessionPersister(ctx, MagicMock(), MagicMock()), ctx

    async def test_extracts_up_to_the_marker_and_advances_it(self) -> None:
        persister, ctx = self._persister(completed=True)

        await persister.persist_rows_before_coverage(7, 12, "turn-1")

        ctx.session.fetch_messages_after.assert_called_once_with(7, 3, 12)
        ctx.session.record_memory_finalized_marker.assert_called_once_with(7, 9)

    async def test_an_incomplete_extraction_keeps_the_marker(self) -> None:
        persister, ctx = self._persister(completed=False)

        await persister.persist_rows_before_coverage(7, 12, "turn-1")

        ctx.session.record_memory_finalized_marker.assert_not_called()

    async def test_a_failure_is_contained(self) -> None:
        persister, ctx = self._persister(completed=True)
        ctx.services.memory.on_session_stop.side_effect = RuntimeError("down")

        await persister.persist_rows_before_coverage(7, 12, "turn-1")

        ctx.session.record_memory_finalized_marker.assert_not_called()


class TestMemoryProgress:
    """memextract001: the finalized marker advances per processed source message."""

    @staticmethod
    def _ctx_that_stops_after_the_first_row() -> MagicMock:
        ctx = _memory_ctx()
        ctx.session.memory_finalized_marker.return_value = 10
        ctx.session.fetch_messages_after.return_value = (
            [
                {"role": "user", "content": "one"},
                {"role": "user", "content": "two"},
            ],
            14,
        )
        ctx.session.fetch_message_ids_after.return_value = [11, 14]

        async def stop_after_the_first(**kwargs: object) -> bool:
            kwargs["on_processed"](0)  # type: ignore[operator]  # — kwargs is a fixture dict typed object; on_processed holds the callback the persister received
            return False

        ctx.services.memory.on_session_stop = AsyncMock(
            side_effect=stop_after_the_first
        )
        return ctx

    @pytest.mark.asyncio
    async def test_a_stopped_run_records_only_the_processed_row(self) -> None:
        ctx = self._ctx_that_stops_after_the_first_row()
        persister = SessionPersister(ctx, MagicMock(), MagicMock())

        await persister.persist_session_memories()

        ctx.session.record_memory_finalized_marker.assert_called_once_with(7, 11)
        assert ctx.services.memory.on_session_stop.await_args.kwargs["resumed"] is True

    @pytest.mark.asyncio
    async def test_extraction_before_coverage_records_progress_too(self) -> None:
        ctx = self._ctx_that_stops_after_the_first_row()
        persister = SessionPersister(ctx, MagicMock(), MagicMock())

        await persister.persist_rows_before_coverage(7, 14, "turn-1")

        ctx.session.fetch_message_ids_after.assert_called_once_with(7, 10, 14)
        ctx.session.record_memory_finalized_marker.assert_called_once_with(7, 11)

    @pytest.mark.asyncio
    async def test_a_run_from_the_start_is_not_resumed(self) -> None:
        ctx = _memory_ctx()
        persister = SessionPersister(ctx, MagicMock(), MagicMock())

        await persister.persist_session_memories()

        assert ctx.services.memory.on_session_stop.await_args.kwargs["resumed"] is False
