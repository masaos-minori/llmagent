"""
tests/test_regression_undo_artifact.py
Regression tests: undo + DB consistency.

Locks down:
  - session.undo_last_turn() deletes the last user message and everything after it.
  - After undo, fetch_messages() returns only pre-undo messages.
  - History length after undo matches DB row count.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Generator
from unittest.mock import patch

import pytest
from agent.session import AgentSession

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import (
    ResettableFakeSQLiteHelper as _FakeSQLiteHelper,
)
from tests.agent._session_test_store import session_ddl


def _msgs(result):
    """Unwrap (messages, session_found) tuple returned by fetch_messages."""
    if isinstance(result, tuple):
        return result[0]
    return result


_SCHEMA_SQL = session_ddl()


@pytest.fixture(autouse=True)
def reset_fake_helper() -> Generator[None]:
    _FakeSQLiteHelper.reset()
    yield


@pytest.fixture
def session() -> Generator[AgentSession]:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(_SCHEMA_SQL)
    conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
    conn.commit()

    def _make(target: str = "session", db_config=None) -> _FakeSQLiteHelper:
        return _FakeSQLiteHelper(conn)

    with (
        patch("agent.session_store_repo.SQLiteHelper", side_effect=_make),
        patch("agent.session_message_repo.SQLiteHelper", side_effect=_make),
        patch("agent.diagnostic_store.SQLiteHelper", side_effect=_make),
    ):
        s = AgentSession(db_config=MIN_DB_CONFIG)
        s.start()
        yield s


class TestUndoLastTurnDeletesFromDb:
    def test_undo_removes_user_and_assistant(self, session: AgentSession) -> None:
        """undo_last_turn() deletes user + assistant from DB."""
        sid = session.session_id
        session.save_phase_grouped(
            [
                ("user", "Hello", None, None),
                ("assistant", "Hi there", None, None),
            ]
        )
        assert len(_msgs(session.fetch_messages(sid))) == 2

        deleted = session.undo_last_turn()

        assert len(deleted) == 2
        assert _msgs(session.fetch_messages(sid)) == []

    def test_undo_preserves_earlier_turns(self, session: AgentSession) -> None:
        """undo_last_turn() only removes the last turn, not earlier ones."""
        sid = session.session_id
        session.save_phase_grouped(
            [
                ("user", "First question", None, None),
                ("assistant", "First answer", None, None),
                ("user", "Second question", None, None),
                ("assistant", "Second answer", None, None),
            ]
        )

        session.undo_last_turn()

        msgs = _msgs(session.fetch_messages(sid))
        assert len(msgs) == 2
        assert msgs[0]["content"] == "First question"
        assert msgs[1]["content"] == "First answer"


class TestUndoHistoryDbParity:
    def test_history_length_matches_db_after_undo(self, session: AgentSession) -> None:
        """DB row count after undo matches expected history length."""
        sid = session.session_id
        session.save_phase_grouped(
            [
                ("system", "system prompt", None, None),
                ("user", "Hello", None, None),
                ("assistant", "Hi", None, None),
            ]
        )

        session.undo_last_turn()

        msgs = _msgs(session.fetch_messages(sid))
        assert len(msgs) == 1
        assert msgs[0]["role"] == "system"

    def test_undo_noop_when_no_messages(self, session: AgentSession) -> None:
        """undo_last_turn() returns 0 and leaves DB empty when no messages exist."""
        deleted = session.undo_last_turn()

        assert deleted == []
        assert _msgs(session.fetch_messages(session.session_id)) == []


class TestUndoReturnValue:
    def test_undo_returns_count_of_deleted_rows(self, session: AgentSession) -> None:
        """undo_last_turn() returns the number of rows deleted."""
        session.save_phase_grouped(
            [
                ("user", "q1", None, None),
                ("assistant", "a1", None, None),
            ]
        )

        count = session.undo_last_turn()

        assert len(count) == 2

    def test_undo_single_message_returns_one(self, session: AgentSession) -> None:
        """undo_last_turn() returns 1 when only one message exists (e.g., LLM never replied)."""
        session.save_phase_grouped(
            [
                ("user", "orphaned user turn", None, None),
            ]
        )

        count = session.undo_last_turn()

        assert len(count) == 1
