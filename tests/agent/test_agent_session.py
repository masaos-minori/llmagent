"""
tests/test_agent_session.py
Behavior-lock tests for AgentSession.

Covers: start, save, save_phase_grouped, fetch_messages, set_title,
        list_sessions, delete_session.
SQLiteHelper is replaced with an in-memory SQLite connection so no
real DB file or sqlite-vec extension is required.
"""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Generator
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from agent.context import ConversationState
from agent.services.models import SessionTarget
from agent.session import AgentSession
from agent.session_message_repo import SessionMissingError
from agent.session_store_repo import SchemaMissingError
from agent.turn_persistence import ConversationPersistenceError, TurnPersistence
from agent.workflow.task_ops import create_task, get_task_count
from db.config import DbConfig
from db.create_schema import create_workflow_schema
from db.helper import SQLiteHelper
from db.schema_sql import build_session_schema_sql
from shared.session_lock import SessionLockedError

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import SESSION_FIXTURE_DIMS, session_ddl
from tests.agent._session_test_store import (
    ResettableFakeSQLiteHelper as _FakeSQLiteHelper,
)


def _msgs(result):
    """Unwrap (messages, session_found) tuple returned by fetch_messages."""
    if isinstance(result, tuple):
        return result[0]
    return result


_SCHEMA_SQL = session_ddl()


@pytest.fixture(autouse=True)
def reset_fake_helper() -> Generator[None]:
    """Reset class-level state before each test."""
    _FakeSQLiteHelper.reset()
    yield


@pytest.fixture
def session() -> Generator[AgentSession]:
    """AgentSession wired to a fresh in-memory SQLite DB."""
    # check_same_thread=False: the turn boundary writes on worker threads.
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.execute("PRAGMA foreign_keys=ON")  # enable cascade deletes
    conn.executescript(_SCHEMA_SQL)
    conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
    conn.commit()

    def _make(target: str = "rag", db_config=None) -> _FakeSQLiteHelper:  # noqa: ARG001
        return _FakeSQLiteHelper(conn)

    with (
        patch("agent.session_store_repo.SQLiteHelper", side_effect=_make),
        patch("agent.session_message_repo.SQLiteHelper", side_effect=_make),
    ):
        yield AgentSession(db_config=MIN_DB_CONFIG)
    conn.close()


# ── start() ───────────────────────────────────────────────────────────────────


class TestStart:
    def test_sets_session_id(self, session: AgentSession) -> None:
        assert session.session_id is None
        session.start()
        assert session.session_id is not None
        assert isinstance(session.session_id, int)

    def test_inserts_row_in_sessions(self, session: AgentSession) -> None:
        session.start()
        # Verify via list_sessions: doesn't raise
        session.list_sessions()

    def test_multiple_starts_increment_id(self, session: AgentSession) -> None:
        session.start()
        first_id = session.session_id
        session.start()
        assert session.session_id != first_id


class TestDegradedAcrossTransitions:
    """`is_degraded` holds only for the generation at which the session was marked."""

    def test_a_switch_to_another_id_starts_a_non_degraded_session(
        self, session: AgentSession
    ) -> None:
        session.start()
        session.mark_degraded()
        assert session.is_degraded

        session.switch_session(99)

        assert not session.is_degraded

    def test_loading_the_same_id_also_clears_the_state(
        self, session: AgentSession
    ) -> None:
        session.start()
        session.mark_degraded()

        session.switch_session(session.session_id)

        assert not session.is_degraded

    def test_start_begins_a_non_degraded_session(self, session: AgentSession) -> None:
        session.start()
        session.mark_degraded()

        session.start()

        assert not session.is_degraded

    def test_a_rolled_back_transition_keeps_the_old_session_degraded(
        self, session: AgentSession
    ) -> None:
        session.start()
        session.mark_degraded()
        previous_id, previous_generation = session.session_id, session.generation

        session.switch_session(99)
        session.restore_identity(previous_id, previous_generation)

        assert session.is_degraded


class TestGenerationAndTarget:
    def test_generation_starts_at_zero(self, session: AgentSession) -> None:
        assert session.generation == 0
        assert session.capture_target() == SessionTarget(None, 0)

    def test_start_increments_generation_each_time(self, session: AgentSession) -> None:
        session.start()
        first = session.generation
        session.start()
        assert first >= 1
        assert session.generation == first + 1

    def test_assigning_a_new_id_advances_generation(
        self, session: AgentSession
    ) -> None:
        session.start()
        before = session.generation
        session.session_id = 99
        assert session.generation == before + 1

    def test_assigning_the_same_id_keeps_generation(
        self, session: AgentSession
    ) -> None:
        session.start()
        before = session.generation
        session.session_id = session.session_id
        assert session.generation == before

    def test_switch_session_always_advances_generation(
        self, session: AgentSession
    ) -> None:
        session.start()
        before = session.generation
        session.switch_session(session.session_id)
        assert session.generation == before + 1

    def test_restore_identity_puts_back_both_fields(
        self, session: AgentSession
    ) -> None:
        session.start()
        target = session.capture_target()
        session.switch_session(42)
        session.restore_identity(target.session_id, target.generation)
        assert session.capture_target() == target

    def test_target_is_immutable(self, session: AgentSession) -> None:
        target = session.capture_target()
        with pytest.raises(AttributeError):
            target.generation = 5  # type: ignore[misc]  # — frozen dataclass write is the assertion

    def test_is_current_target_detects_stale_generation(
        self, session: AgentSession
    ) -> None:
        session.start()
        target = session.capture_target()
        assert session.is_current_target(target)
        session.switch_session(session.session_id)
        assert not session.is_current_target(target)


# ── save() ────────────────────────────────────────────────────────────────────


class TestStartSchemaMissing:
    """start() reports a missing table and passes other errors through."""

    @staticmethod
    def _real_no_such_table_error() -> sqlite3.OperationalError:
        conn = sqlite3.connect(":memory:")
        try:
            conn.execute("INSERT INTO sessions (title) VALUES (NULL)")
        except sqlite3.OperationalError as err:
            return err  # genuine object: carries sqlite_errorcode / sqlite_errorname
        finally:
            conn.close()
        raise AssertionError("expected OperationalError was not raised")

    class _ExplodingHelper(_FakeSQLiteHelper):
        """Fake helper whose sessions INSERT raises a stored error."""

        injected: sqlite3.OperationalError

        def execute(self, sql: str, params: tuple | dict = ()) -> sqlite3.Cursor:
            if "INSERT INTO sessions" in sql:
                raise self.injected
            cursor: sqlite3.Cursor = super().execute(sql, params)
            return cursor

    def _make_exploding(self, error: sqlite3.OperationalError):
        conn = sqlite3.connect(":memory:")

        def _make(
            name: str = "session",
            db_config=None,
        ) -> TestStartSchemaMissing._ExplodingHelper:
            helper = TestStartSchemaMissing._ExplodingHelper(conn)
            helper.injected = error
            return helper

        # The caller owns the connection: it closes it once the patch scope ends
        # (sqlres001 REQ-002).
        return _make, conn

    def test_insert_error_after_preflight_propagates(self) -> None:
        factory, conn = self._make_exploding(self._real_no_such_table_error())
        try:
            with patch(
                "agent.session_store_repo.SQLiteHelper",
                side_effect=factory,
            ):
                s = AgentSession(db_config=MIN_DB_CONFIG)
                with pytest.raises(sqlite3.OperationalError, match="no such table"):
                    s.start()
        finally:
            conn.close()

    def test_non_schema_operational_error_propagates(self) -> None:
        factory, conn = self._make_exploding(
            sqlite3.OperationalError("table sessions is locked")
        )
        try:
            with patch(
                "agent.session_store_repo.SQLiteHelper",
                side_effect=factory,
            ):
                s = AgentSession(db_config=MIN_DB_CONFIG)
                with pytest.raises(sqlite3.OperationalError, match="locked"):
                    s.start()
        finally:
            conn.close()

    def test_real_db_missing_schema_raises_schema_missing(self, tmp_path: Path) -> None:
        from db.helper import SQLiteHelper

        with patch(
            "agent.session_store_repo.SQLiteHelper",
            side_effect=lambda _name, db_config=None: SQLiteHelper(
                "session", db_path=str(tmp_path / "unseeded.db")
            ),
        ):
            s = AgentSession(db_config=MIN_DB_CONFIG)
            with pytest.raises(SchemaMissingError, match="Session schema missing"):
                s.start()


class TestSave:
    def test_saves_user_message(self, session: AgentSession) -> None:
        session.start()
        session.save("user", "hello")
        msgs = _msgs(session.fetch_messages(session.session_id))  # type: ignore[arg-type]  # session_id narrowed by start() but typed int | None
        assert msgs is not None
        assert len(msgs) == 1
        assert msgs[0]["role"] == "user"
        assert msgs[0]["content"] == "hello"

    def test_saves_assistant_message(self, session: AgentSession) -> None:
        session.start()
        session.save("assistant", "world")
        msgs = _msgs(session.fetch_messages(session.session_id))  # type: ignore[arg-type]  # session_id narrowed by start() but typed int | None
        assert msgs is not None
        assert msgs[0]["role"] == "assistant"

    def test_saves_tool_calls_json(self, session: AgentSession) -> None:
        session.start()
        tcs = [
            {
                "id": "tc1",
                "type": "function",
                "function": {"name": "f", "arguments": "{}"},
            }
        ]
        session.save("assistant", "", tool_calls=tcs)
        msgs = _msgs(session.fetch_messages(session.session_id))  # type: ignore[arg-type]  # session_id narrowed by start() but typed int | None
        assert msgs is not None
        assert msgs[0].get("tool_calls") == tcs

    def test_saves_tool_call_id(self, session: AgentSession) -> None:
        session.start()
        session.save("tool", "result text", tool_call_id="tc1")
        msgs = _msgs(session.fetch_messages(session.session_id))  # type: ignore[arg-type]  # session_id narrowed by start() but typed int | None
        assert msgs is not None
        assert msgs[0]["role"] == "tool"
        assert msgs[0].get("tool_call_id") == "tc1"

    def test_no_op_when_session_id_none(
        self, session: AgentSession, caplog: pytest.LogCaptureFixture
    ) -> None:
        # No start() called — session_id is None
        assert session.save("user", "orphan") == 0
        assert "Persistence skipped: no session_id" in caplog.text

    def test_invalid_role_is_skipped(
        self, session: AgentSession, caplog: pytest.LogCaptureFixture
    ) -> None:
        session.start()
        session.save("invalid_role", "content")
        msgs = _msgs(session.fetch_messages(session.session_id))  # type: ignore[arg-type]  # session_id narrowed by start() but typed int | None
        assert msgs is None or len(msgs) == 0
        assert "Invalid role 'invalid_role'" in caplog.text


# ── save_phase_grouped() ──────────────────────────────────────────────────────


class TestSavePhaseGroupedFacade:
    def test_saves_multiple_messages(self, session: AgentSession) -> None:
        session.start()
        rows: list[tuple[str, str | None, list[dict] | None, str | None]] = [
            ("tool", "result A", None, "tc1"),
            ("tool", "result B", None, "tc2"),
        ]
        session.save_phase_grouped(rows)
        msgs = _msgs(session.fetch_messages(session.session_id))  # type: ignore[arg-type]  # session_id narrowed by start() but typed int | None
        assert msgs is not None
        assert len(msgs) == 2
        assert msgs[0]["content"] == "result A"
        assert msgs[0].get("tool_call_id") == "tc1"
        assert msgs[1].get("tool_call_id") == "tc2"

    def test_no_op_when_empty(self, session: AgentSession) -> None:
        session.start()
        session.save_phase_grouped([])  # should not raise

    def test_no_op_when_session_id_none(self, session: AgentSession) -> None:
        session.save_phase_grouped([("user", "orphan", None, None)])  # no error

    def test_filters_invalid_roles(self, session: AgentSession) -> None:
        session.start()
        rows: list[tuple[str, str | None, list[dict] | None, str | None]] = [
            ("user", "valid", None, None),
            ("bad_role", "invalid", None, None),
        ]
        session.save_phase_grouped(rows)
        msgs = _msgs(session.fetch_messages(session.session_id))  # type: ignore[arg-type]  # session_id narrowed by start() but typed int | None
        assert msgs is not None
        assert len(msgs) == 1
        assert msgs[0]["role"] == "user"


# ── fetch_messages() ──────────────────────────────────────────────────────────


class TestFetchMessages:
    def test_returns_messages_in_order(self, session: AgentSession) -> None:
        session.start()
        session.save("user", "first")
        session.save("assistant", "second")
        msgs = _msgs(session.fetch_messages(session.session_id))  # type: ignore[arg-type]  # session_id narrowed by start() but typed int | None
        assert msgs is not None
        assert msgs[0]["role"] == "user"
        assert msgs[1]["role"] == "assistant"

    def test_returns_empty_for_unknown_session(self, session: AgentSession) -> None:
        result = _msgs(session.fetch_messages(99999))
        assert result == []

    def test_tool_call_id_restored(self, session: AgentSession) -> None:
        session.start()
        session.save("tool", "content", tool_call_id="abc-123")
        msgs = _msgs(session.fetch_messages(session.session_id))  # type: ignore[arg-type]  # session_id narrowed by start() but typed int | None
        assert msgs is not None
        assert msgs[0].get("tool_call_id") == "abc-123"

    def test_tool_call_id_absent_when_null(self, session: AgentSession) -> None:
        session.start()
        session.save("user", "no tool_call_id")
        msgs = _msgs(session.fetch_messages(session.session_id))  # type: ignore[arg-type]  # session_id narrowed by start() but typed int | None
        assert msgs is not None
        assert "tool_call_id" not in msgs[0]

    def test_tool_calls_json_roundtrip(self, session: AgentSession) -> None:
        session.start()
        tcs = [
            {
                "id": "x",
                "type": "function",
                "function": {"name": "g", "arguments": "{}"},
            }
        ]
        session.save("assistant", "ok", tool_calls=tcs)
        msgs = _msgs(session.fetch_messages(session.session_id))  # type: ignore[arg-type]  # session_id narrowed by start() but typed int | None
        assert msgs is not None
        assert msgs[0]["tool_calls"] == tcs

    def test_invalid_tool_calls_json_skipped(self, session: AgentSession) -> None:
        # Directly insert a corrupted tool_calls value
        session.start()
        session.save("assistant", "text")
        # Corrupt the tool_calls column post-insert
        with patch("agent.session_store_repo.SQLiteHelper") as mock_cls:
            conn = sqlite3.connect(":memory:")
            try:
                conn.executescript(_SCHEMA_SQL)
                conn.commit()
                conn.execute("INSERT INTO sessions DEFAULT VALUES")
                conn.commit()
                sid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                conn.execute(
                    "INSERT INTO messages (session_id, role, content, tool_calls)"
                    " VALUES (?, 'assistant', 'bad', 'NOT_JSON')",
                    (sid,),
                )
                conn.commit()
                mock_cls.side_effect = lambda target="rag": _FakeSQLiteHelper(conn)  # noqa: ARG005
                s2 = AgentSession(db_config=MIN_DB_CONFIG)
                s2.session_id = sid
                msgs = _msgs(s2.fetch_messages(sid))
            finally:
                conn.close()
        # Corrupted row should still return without KeyError; tool_calls absent
        assert msgs is not None
        assert "tool_calls" not in (msgs[0] if msgs else {})


# ── set_title() ───────────────────────────────────────────────────────────────


class TestSetTitle:
    def test_updates_title(self, session: AgentSession) -> None:
        session.start()
        session.set_title("My Session")
        rows = session.list_sessions()
        assert any(r.title == "My Session" for r in rows)

    def test_stores_at_max_chars(self, session: AgentSession) -> None:
        session.start()
        session.set_title("A" * 100)
        rows = session.list_sessions()
        # title is stored at the canonical max (32) chars
        assert any(len(r.title or "") == 32 for r in rows)
        stored = next(r.title for r in rows if r.title)
        assert len(stored) == 32

    def test_no_op_when_session_id_none(self, session: AgentSession) -> None:
        session.set_title("ghost")  # should not raise

    def test_matching_target_writes(self, session: AgentSession) -> None:
        session.start()
        target = session.capture_target()
        assert session.set_title("Fresh", target=target) is True
        assert any(r.title == "Fresh" for r in session.list_sessions())

    def test_stale_target_returns_false_without_write(
        self, session: AgentSession
    ) -> None:
        session.start()
        old_id = session.session_id
        target = session.capture_target()
        session.start()
        assert session.set_title("Stale", target=target) is False
        rows: dict[Any, str | None] = {
            r.session_id: r.title for r in session.list_sessions()
        }
        assert rows[old_id] is None
        assert rows[session.session_id] is None

    def test_stale_target_clears_pending_of_its_own_session_only(
        self, session: AgentSession
    ) -> None:
        session.start()
        old_id = session.session_id
        target = session.capture_target()
        session.set_title_pending(True, old_id)
        session.start()
        session.set_title_pending(True)
        session.set_title("Stale", target=target)
        assert not session.is_title_pending(old_id)
        assert session.is_title_pending()


class TestMemoryFinalizedMarker:
    def test_marker_defaults_to_zero_and_records(self, session: AgentSession) -> None:
        session.start()
        first = session.session_id
        session.start()
        second = session.session_id
        assert first is not None and second is not None
        assert session.memory_finalized_marker(first) == 0
        session.record_memory_finalized_marker(first, 3)
        assert session.memory_finalized_marker(first) == 3
        assert session.memory_finalized_marker(second) == 0


class TestTitlePendingPerSession:
    def test_pending_is_tracked_per_session_id(self, session: AgentSession) -> None:
        session.start()
        first = session.session_id
        session.set_title_pending(True)
        session.start()
        assert not session.is_title_pending()
        assert session.is_title_pending(first)

    def test_set_title_resets_pending_for_current_session(
        self, session: AgentSession
    ) -> None:
        session.start()
        session.set_title_pending(True)
        session.set_title("done")
        assert not session.is_title_pending()


# ── list_sessions() ───────────────────────────────────────────────────────────


class TestListSessions:
    def test_returns_sessions_when_exist(self, session: AgentSession) -> None:
        session.start()
        rows = session.list_sessions()
        assert len(rows) > 0
        assert rows[0].session_id is not None

    def test_returns_empty_list_when_no_sessions(self) -> None:
        conn = sqlite3.connect(":memory:")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(_SCHEMA_SQL)
        conn.commit()

        def _make(target: str = "rag", db_config=None) -> _FakeSQLiteHelper:  # noqa: ARG001
            return _FakeSQLiteHelper(conn)

        try:
            with (
                patch("agent.session_store_repo.SQLiteHelper", side_effect=_make),
                patch("agent.session_message_repo.SQLiteHelper", side_effect=_make),
            ):
                s = AgentSession(db_config=MIN_DB_CONFIG)
                rows = s.list_sessions()
                assert rows == []
        finally:
            conn.close()

    def test_marks_current_session(self, session: AgentSession) -> None:
        session.start()
        rows = session.list_sessions()
        assert any(r.is_current for r in rows)

    def test_message_count_counts_messages_per_session(
        self, session: AgentSession
    ) -> None:
        session.start()
        session.save("user", "a")
        session.save("user", "b")
        rows = {r.session_id: r for r in session.list_sessions()}
        sid = session.session_id
        assert sid is not None
        assert rows[sid].message_count == 2
        assert rows[1].message_count == 0


# ── delete_session() ─────────────────────────────────────────────────────────


class TestDeleteSession:
    def test_returns_true_on_success(self, session: AgentSession) -> None:
        session.start()
        sid = session.session_id
        result = session.delete_session(sid)  # type: ignore[arg-type]  # session_id narrowed by start() but typed int | None
        assert result is True

    def test_returns_false_for_unknown_id(self, session: AgentSession) -> None:
        result = session.delete_session(99999)
        assert result is False

    def test_cascades_to_messages(self, session: AgentSession) -> None:
        session.start()
        sid = session.session_id
        session.save("user", "to be deleted")
        session.delete_session(sid)  # type: ignore[arg-type]  # session_id narrowed by start() but typed int | None
        # After deletion, fetch_messages returns [] (no messages in DB)
        msgs = _msgs(session.fetch_messages(sid))  # type: ignore[arg-type]  # session_id narrowed by start() but typed int | None
        assert msgs == []


# ── TestSessionIdConcurrency ──────────────────────────────────────────────────


class TestSessionIdConcurrency:
    """Tests for concurrent session_id generation via AgentSession.start()."""

    def test_concurrent_starts_produce_unique_ids(self, tmp_path: Path) -> None:
        db_path = tmp_path / "sessions.db"
        opened: list[sqlite3.Connection] = []

        def _helper(target: str, db_config=None) -> _FakeSQLiteHelper:  # noqa: ARG001
            conn = sqlite3.connect(str(db_path), check_same_thread=False, timeout=5)
            opened.append(conn)
            return _FakeSQLiteHelper(conn)

        try:
            with (
                patch("agent.session_store_repo.SQLiteHelper", side_effect=_helper),
                patch("agent.session_message_repo.SQLiteHelper", side_effect=_helper),
            ):
                from concurrent.futures import ThreadPoolExecutor

                def _make_and_start(_: int = 0) -> AgentSession:
                    s = AgentSession(db_config=MIN_DB_CONFIG)
                    s.start()
                    return s

                with ThreadPoolExecutor(max_workers=4) as executor:
                    sessions = list(executor.map(_make_and_start, range(8)))
        finally:
            for conn in opened:
                conn.close()

        ids = [s.session_id for s in sessions]
        assert all(isinstance(sid, int) for sid in ids)
        assert len(set(ids)) == 8

    def test_concurrent_starts_all_persisted(self, tmp_path: Path) -> None:
        db_path = tmp_path / "sessions.db"
        opened: list[sqlite3.Connection] = []

        def _helper(target: str, db_config=None) -> _FakeSQLiteHelper:  # noqa: ARG001
            conn = sqlite3.connect(str(db_path), check_same_thread=False, timeout=5)
            opened.append(conn)
            return _FakeSQLiteHelper(conn)

        try:
            with (
                patch("agent.session_store_repo.SQLiteHelper", side_effect=_helper),
                patch("agent.session_message_repo.SQLiteHelper", side_effect=_helper),
            ):
                from concurrent.futures import ThreadPoolExecutor

                def _make_and_start(_: int = 0) -> AgentSession:
                    s = AgentSession(db_config=MIN_DB_CONFIG)
                    s.start()
                    return s

                with ThreadPoolExecutor(max_workers=4) as executor:
                    list(executor.map(_make_and_start, range(8)))
        finally:
            for conn in opened:
                conn.close()

        conn = sqlite3.connect(str(db_path), check_same_thread=False, timeout=5)
        try:
            count = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        finally:
            conn.close()
        assert count == 8


# ── TestAgentSessionRagBoundary ────────────────────────────────────────────────


class TestAgentSessionRagBoundary:
    """Confirm AgentSession has zero RAG-layer imports."""

    def test_session_has_no_rag_imports(self) -> None:
        import ast
        import pathlib

        src = pathlib.Path(__file__).parent.parent.parent / "scripts/agent/session.py"
        tree = ast.parse(src.read_text())
        rag_imports = [
            node
            for node in ast.walk(tree)
            if isinstance(node, (ast.Import, ast.ImportFrom))
            and any(
                (alias.name or "").startswith("rag")
                or getattr(node, "module", "").startswith("rag")
                for alias in getattr(node, "names", [])
            )
        ]
        assert not rag_imports, (
            f"AgentSession must not import from rag.*; found: {rag_imports}"
        )

    def test_delete_last_turn_absent_from_facade(self) -> None:
        # Row 03 removed AgentSession.delete_last_turn; no such attribute remains.
        assert not hasattr(AgentSession, "delete_last_turn")

    def test_save_diagnostic_absent_from_facade(self) -> None:
        # sessrev001 removed AgentSession.save_diagnostic; no such attribute remains.
        assert not hasattr(AgentSession, "save_diagnostic")


# ── turn_boundary() ───────────────────────────────────────────────────────────


class TestTurnBoundary:
    async def test_returns_turn_persistence_bound_to_session(
        self, session: AgentSession
    ) -> None:
        conv = ConversationState()
        boundary = await session.turn_boundary(conv)
        assert isinstance(boundary, TurnPersistence)
        assert boundary.session is session
        assert boundary.conv is conv

    async def test_marker_is_max_message_id(self, session: AgentSession) -> None:
        session.session_id = 1
        session.save_phase_grouped(
            [("user", "a", None, None), ("assistant", "b", None, None)]
        )
        conv = ConversationState()
        boundary = await session.turn_boundary(conv)
        assert boundary.turn_start_message_id == 2

    async def test_marker_zero_for_fresh_session(self, session: AgentSession) -> None:
        conv = ConversationState()
        boundary = await session.turn_boundary(conv)
        assert boundary.turn_start_message_id == 0

    async def test_snapshot_captured_at_turn_start(self, session: AgentSession) -> None:
        session.session_id = 1
        conv = ConversationState()
        await conv.append_message({"role": "user", "content": "hi"})
        boundary = await session.turn_boundary(conv)
        assert boundary._snapshot == [{"role": "user", "content": "hi"}]

    async def test_snapshot_stable_across_turn_writes(
        self, session: AgentSession
    ) -> None:
        session.session_id = 1
        conv = ConversationState()
        await conv.append_message({"role": "user", "content": "start"})
        boundary = await session.turn_boundary(conv)
        # History mutates during the turn; the snapshot must not change.
        await conv.append_message({"role": "assistant", "content": "during"})
        assert boundary._snapshot == [{"role": "user", "content": "start"}]


def test_shared_session_ddl_matches_production_schema() -> None:
    """The shared fixture DDL equals the production session schema minus vec0."""
    ddl = session_ddl()
    assert ddl == build_session_schema_sql(SESSION_FIXTURE_DIMS, vector_enabled=False)
    assert "strftime('%Y-%m-%dT%H:%M:%SZ', 'now')" in ddl
    assert "datetime('now')" not in ddl
    assert "vec0" not in ddl


# ── Single-writer lock ────────────────────────────────────────────────────────


class TestSessionLockClaims:
    """Two instances on one database: a session has one holder."""

    def test_second_instance_cannot_switch_to_a_held_session(
        self, session: AgentSession
    ) -> None:
        other = AgentSession(db_config=MIN_DB_CONFIG)
        session.start()
        other.start()
        other_id = other.session_id
        generation = other.generation

        with pytest.raises(SessionLockedError):
            other.switch_session(session.session_id)

        assert (other.session_id, other.generation) == (other_id, generation)

        session.release_claims()
        other.switch_session(session.session_id)

    def test_delete_refuses_a_session_held_elsewhere(
        self, session: AgentSession
    ) -> None:
        other = AgentSession(db_config=MIN_DB_CONFIG)
        session.start()
        held = session.session_id
        assert held is not None

        with pytest.raises(SessionLockedError):
            other.delete_session(held)

        session.release_claims()
        assert other.delete_session(held)

    def test_write_to_a_deleted_session_names_the_condition(
        self, session: AgentSession
    ) -> None:
        session.start()
        assert session.session_id is not None
        session.delete_session(session.session_id)

        with pytest.raises(SessionMissingError, match="/clear new"):
            session.save_phase_grouped([("assistant", "lost", None, None)])
        with pytest.raises(SessionMissingError, match="/clear new"):
            session.save("user", "lost")

    async def test_boundary_marks_a_missing_session_degraded(
        self, session: AgentSession
    ) -> None:
        session.start()
        assert session.session_id is not None
        boundary = await session.turn_boundary(ConversationState())
        session.delete_session(session.session_id)

        with pytest.raises(ConversationPersistenceError, match="/clear new"):
            await boundary.save("user", "lost")

        assert session.is_degraded


class TestReissuedSessionId:
    def test_a_new_session_inherits_no_workflow_rows(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cfg = DbConfig(
            rag_db_path=str(tmp_path / "rag.sqlite"),
            session_db_path=str(tmp_path / "session.sqlite"),
            workflow_db_path=str(tmp_path / "workflow.sqlite"),
        )
        create_workflow_schema(db_config=cfg)
        with SQLiteHelper("workflow", db_config=cfg).open(write_mode=True) as db:
            create_task(db, "1", 1, "v1", "wf")
            db.commit()
        # A recreated session database issues id 1 again.
        conn = sqlite3.connect(tmp_path / "session.sqlite")
        conn.executescript(_SCHEMA_SQL)
        conn.close()
        session = AgentSession(db_config=cfg)
        monkeypatch.setattr(session._store_repo, "create_session", lambda: 1)

        session.start()

        with SQLiteHelper("workflow", db_config=cfg).open(row_factory=True) as db:
            assert get_task_count(db, "1") == 0
        session.release_claims()

    def test_unreadable_workflow_store_does_not_block_the_session(
        self,
        tmp_path: Path,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        broken = tmp_path / "workflow.sqlite"
        broken.write_bytes(b"not a database" * 100)
        cfg = DbConfig(
            rag_db_path=str(tmp_path / "rag.sqlite"),
            session_db_path=str(tmp_path / "session.sqlite"),
            workflow_db_path=str(broken),
        )
        session = AgentSession(db_config=cfg)
        monkeypatch.setattr(session._store_repo, "create_session", lambda: 1)
        monkeypatch.setattr(logging.getLogger("agent.session"), "propagate", True)

        session.start()

        assert session.session_id == 1
        assert "not detached" in caplog.text
        session.release_claims()
