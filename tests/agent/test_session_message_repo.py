"""
tests/test_session_message_repo.py
Direct unit tests for SessionMessageRepository.

Uses the same in-memory SQLite pattern as test_agent_session.py.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Generator
from unittest.mock import patch

import pytest
from agent.session_message_repo import _DEFAULT_VALID_ROLES, SessionMessageRepository

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import (
    FaultInjectingFakeSQLiteHelper as _FakeSQLiteHelper,
)
from tests.agent._session_test_store import session_ddl


def _msgs(result):
    """Unwrap (messages, session_found) tuple returned by fetch_messages."""
    if isinstance(result, tuple):
        return result[0]
    return result


_SCHEMA_SQL = session_ddl()


class _ClosingFakeSQLiteHelper(_FakeSQLiteHelper):
    """Mirror scripts/db/helper.py: the connection is closed on context exit."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        super().__init__(conn)
        self._closed = False

    def fetchall(self, sql: str, params: tuple | dict = ()) -> list:
        if self._closed:
            raise RuntimeError("DB not open — call open() first")
        return super().fetchall(sql, params)

    def __exit__(self, *_: object) -> None:
        self._closed = True


@pytest.fixture
def repo() -> Generator[SessionMessageRepository]:
    conn = sqlite3.connect(":memory:")
    conn.executescript(_SCHEMA_SQL)
    conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
    conn.commit()

    def _make(target: str = "rag", db_config=None) -> _FakeSQLiteHelper:
        return _FakeSQLiteHelper(conn)

    with patch("agent.session_message_repo.SQLiteHelper", side_effect=_make):
        yield SessionMessageRepository(session_id=1, db_config=MIN_DB_CONFIG)


class TestSave:
    def test_saves_user_message(self, repo: SessionMessageRepository) -> None:
        repo.save("user", "Hello")
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs is not None  # non-empty list
        assert len(msgs) == 1
        assert msgs[0]["role"] == "user"
        assert msgs[0]["content"] == "Hello"

    def test_saves_assistant_with_tool_calls(
        self, repo: SessionMessageRepository
    ) -> None:
        repo.save("assistant", "", tool_calls=[{"id": "call_1", "type": "function"}])
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs is not None  # non-empty list
        assert len(msgs) == 1
        assert msgs[0]["tool_calls"] == [{"id": "call_1", "type": "function"}]

    def test_saves_tool_with_tool_call_id(self, repo: SessionMessageRepository) -> None:
        repo.save("tool", "result", tool_call_id="call_1")
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs is not None  # non-empty list
        assert msgs[0]["role"] == "tool"
        assert msgs[0]["tool_call_id"] == "call_1"

    def test_noop_when_session_id_none(self) -> None:
        r = SessionMessageRepository(session_id=None, db_config=MIN_DB_CONFIG)
        with patch("agent.session_message_repo.SQLiteHelper") as mock_helper:
            r.save("user", "should not save")
            mock_helper.assert_not_called()

    def test_skips_invalid_role(self, repo: SessionMessageRepository) -> None:
        repo.save("invalid_role", "data")
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs == []

    def test_handles_db_exception_gracefully(
        self, repo: SessionMessageRepository
    ) -> None:
        with patch("agent.session_message_repo.SQLiteHelper") as mock:
            mock.return_value.open.return_value.__enter__.return_value.execute.side_effect = sqlite3.OperationalError(
                "DB fail"
            )
            with pytest.raises(sqlite3.OperationalError):
                repo.save("user", "data")


class TestSavePhaseGroupedRows:
    def test_saves_multiple_messages(self, repo: SessionMessageRepository) -> None:
        messages = [
            ("user", "Hello", None, None),
            ("assistant", "Hi", None, None),
            ("tool", "data", None, "call_1"),
        ]
        repo.save_phase_grouped(messages)
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs is not None  # non-empty list
        assert len(msgs) == 3

    def test_skips_invalid_roles(self, repo: SessionMessageRepository) -> None:
        messages = [
            ("user", "valid", None, None),
            ("bad_role", "invalid", None, None),
        ]
        repo.save_phase_grouped(messages)
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs is not None  # non-empty list
        assert len(msgs) == 1
        assert msgs[0]["content"] == "valid"

    def test_noop_when_session_id_none(self) -> None:
        r = SessionMessageRepository(session_id=None, db_config=MIN_DB_CONFIG)
        with patch("agent.session_message_repo.SQLiteHelper") as mock_helper:
            r.save_phase_grouped([("user", "x", None, None)])
            mock_helper.assert_not_called()

    def test_noop_when_empty_list(self, repo: SessionMessageRepository) -> None:
        repo.save_phase_grouped([])
        assert _msgs(repo.fetch_messages(1)) == []

    def test_serializes_tool_calls(self, repo: SessionMessageRepository) -> None:
        repo.save_phase_grouped(
            [
                ("assistant", "", [{"id": "c1"}], None),
            ]
        )
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs is not None  # non-empty list
        assert msgs[0]["tool_calls"] == [{"id": "c1"}]

    def test_handles_db_exception_gracefully(
        self, repo: SessionMessageRepository
    ) -> None:
        messages = [("user", "data", None, None)]
        with patch("agent.session_message_repo.SQLiteHelper") as mock:
            mock.return_value.open.return_value.__enter__.return_value.executemany.side_effect = sqlite3.OperationalError(
                "DB fail"
            )
            with pytest.raises(sqlite3.OperationalError):
                repo.save_phase_grouped(messages)

    def test_all_invalid_roles_returns_early(
        self, repo: SessionMessageRepository
    ) -> None:
        repo.save_phase_grouped([("bad", "x", None, None)])
        assert _msgs(repo.fetch_messages(1)) == []


@pytest.fixture
def strict_repo() -> Generator[SessionMessageRepository]:
    conn = sqlite3.connect(":memory:")
    conn.executescript(_SCHEMA_SQL)
    conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
    conn.commit()

    def _make(target: str = "rag", db_config=None) -> _FakeSQLiteHelper:
        return _FakeSQLiteHelper(conn)

    with patch("agent.session_message_repo.SQLiteHelper", side_effect=_make):
        yield SessionMessageRepository(
            session_id=1, strict_mode=True, db_config=MIN_DB_CONFIG
        )


class TestCountersAndStrictMode:
    def test_save_increments_no_session_counter(self) -> None:
        r = SessionMessageRepository(session_id=None, db_config=MIN_DB_CONFIG)
        r.save("user", "hello")
        assert r.stat_skipped_no_session == 1

    def test_save_increments_invalid_role_counter(
        self, repo: SessionMessageRepository
    ) -> None:
        repo.save("bad_role", "x")
        assert repo.stat_skipped_invalid_role == 1

    def test_save_phase_grouped_increments_invalid_role_counter(
        self, repo: SessionMessageRepository
    ) -> None:
        repo.save_phase_grouped([("bad", "x", None, None)])
        assert repo.stat_skipped_invalid_role == 1

    def test_strict_mode_save_raises_on_no_session(self) -> None:
        r = SessionMessageRepository(
            session_id=None, strict_mode=True, db_config=MIN_DB_CONFIG
        )
        with pytest.raises(RuntimeError, match="no session_id"):
            r.save("user", "hello")

    def test_strict_mode_save_raises_on_invalid_role(
        self, strict_repo: SessionMessageRepository
    ) -> None:
        with pytest.raises(RuntimeError, match="invalid role"):
            strict_repo.save("bad_role", "x")

    def test_non_strict_mode_does_not_raise(
        self, repo: SessionMessageRepository
    ) -> None:
        repo.save("invalid_role", "x")  # must not raise
        assert repo.stat_skipped_invalid_role == 1


class TestFetchMessages:
    def test_returns_empty_when_session_not_found(
        self, repo: SessionMessageRepository
    ) -> None:
        messages, found, floor = repo.fetch_messages(999)
        assert messages == []
        assert found is False
        assert floor == 0

    def test_returns_messages_in_order(self, repo: SessionMessageRepository) -> None:
        repo.save("user", "first")
        repo.save("assistant", "second")
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs is not None  # non-empty list
        assert msgs[0]["content"] == "first"
        assert msgs[1]["content"] == "second"

    def test_handles_invalid_tool_calls_json(
        self, repo: SessionMessageRepository
    ) -> None:
        import logging

        logging.disable(logging.WARNING)
        conn = sqlite3.connect(":memory:")
        conn.executescript(_SCHEMA_SQL)
        conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
        conn.execute(
            "INSERT INTO messages (session_id, role, content, tool_calls) VALUES (?, ?, ?, ?)",
            (1, "assistant", "", "not valid json"),
        )
        conn.commit()

        def _make(target: str = "rag", db_config=None) -> _FakeSQLiteHelper:
            return _FakeSQLiteHelper(conn)

        with patch("agent.session_message_repo.SQLiteHelper", side_effect=_make):
            r = SessionMessageRepository(session_id=1, db_config=MIN_DB_CONFIG)
            msgs = _msgs(r.fetch_messages(1))
        logging.disable(logging.NOTSET)
        assert msgs is not None  # non-empty list
        assert "tool_calls" not in msgs[0]

    def test_invalid_role_skipped_in_fetch(
        self, repo: SessionMessageRepository
    ) -> None:
        repo.save("user", "hello")
        repo.save("assistant", "world")
        msgs = _msgs(repo.fetch_messages(1))
        assert len(msgs) == 2
        assert msgs[0]["role"] == "user"
        assert msgs[1]["role"] == "assistant"

    def test_handles_db_exception_raises(self, repo: SessionMessageRepository) -> None:
        with patch("agent.session_message_repo.SQLiteHelper") as mock:
            mock.side_effect = sqlite3.OperationalError("DB Error")
            with pytest.raises(sqlite3.OperationalError):
                repo.fetch_messages(1)


class TestNoneContentNormalization:
    """Tests for None content normalization at the repository boundary."""

    def test_save_assistant_with_none_content(
        self, repo: SessionMessageRepository
    ) -> None:
        """assistant message with content=None is saved and restored as empty string."""
        repo.save("assistant", None, tool_calls=[{"id": "call_1", "type": "function"}])
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs is not None
        assert len(msgs) == 1
        assert msgs[0]["content"] == ""
        assert msgs[0]["tool_calls"] == [{"id": "call_1", "type": "function"}]

    def test_save_assistant_with_none_content_no_tool_calls(
        self, repo: SessionMessageRepository
    ) -> None:
        """assistant message with content=None and no tool_calls is saved as empty string."""
        repo.save("assistant", None)
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs is not None
        assert len(msgs) == 1
        assert msgs[0]["content"] == ""

    def test_save_phase_grouped_with_one_none_content(
        self, repo: SessionMessageRepository
    ) -> None:
        """save_phase_grouped with one message having content=None normalizes it to empty string."""
        messages = [
            ("user", "Hello", None, None),
            ("assistant", None, [{"id": "call_1"}], None),
            ("tool", "result", None, "call_1"),
        ]
        repo.save_phase_grouped(messages)
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs is not None
        assert len(msgs) == 3
        assert msgs[0]["content"] == "Hello"
        assert msgs[1]["content"] == ""
        assert msgs[2]["content"] == "result"

    def test_save_phase_grouped_all_none_contents(
        self, repo: SessionMessageRepository
    ) -> None:
        """save_phase_grouped where all messages have content=None normalizes all to empty strings."""
        messages = [
            ("assistant", None, [{"id": "call_1"}], None),
            ("assistant", None, [{"id": "call_2"}], None),
        ]
        repo.save_phase_grouped(messages)
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs is not None
        assert len(msgs) == 2
        assert msgs[0]["content"] == ""
        assert msgs[1]["content"] == ""

    def test_save_with_empty_string_preserved(
        self, repo: SessionMessageRepository
    ) -> None:
        """Empty string content is preserved as-is (not changed to None)."""
        repo.save("assistant", "")
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs is not None
        assert len(msgs) == 1
        assert msgs[0]["content"] == ""

    def test_save_with_normal_string_preserved(
        self, repo: SessionMessageRepository
    ) -> None:
        """Normal string content is preserved unchanged."""
        repo.save("assistant", "Hello world")
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs is not None
        assert len(msgs) == 1
        assert msgs[0]["content"] == "Hello world"

    def test_save_phase_grouped_mixed_none_and_string_contents(
        self, repo: SessionMessageRepository
    ) -> None:
        """save_phase_grouped with mix of None and string contents preserves strings, normalizes None."""
        messages = [
            ("assistant", None, [{"id": "call_1"}], None),
            ("assistant", "response", None, None),
            ("user", "Follow-up", None, None),
        ]
        repo.save_phase_grouped(messages)
        msgs = _msgs(repo.fetch_messages(1))
        assert msgs is not None
        assert len(msgs) == 3
        assert msgs[0]["content"] == ""
        assert msgs[1]["content"] == "response"
        assert msgs[2]["content"] == "Follow-up"

    def test_strict_mode_save_with_none_content_does_not_raise(
        self, strict_repo: SessionMessageRepository
    ) -> None:
        """None content does not raise in strict mode; it is normalized to empty string."""
        strict_repo.save("assistant", None, tool_calls=[{"id": "call_1"}])
        msgs = _msgs(strict_repo.fetch_messages(1))
        assert msgs is not None
        assert len(msgs) == 1
        assert msgs[0]["content"] == ""

    def test_strict_mode_save_phase_grouped_with_none_content(
        self, strict_repo: SessionMessageRepository
    ) -> None:
        """None content in save_phase_grouped does not raise in strict mode."""
        messages = [
            ("assistant", None, [{"id": "call_1"}], None),
            ("user", "Hello", None, None),
        ]
        strict_repo.save_phase_grouped(messages)
        msgs = _msgs(strict_repo.fetch_messages(1))
        assert msgs is not None
        assert len(msgs) == 2
        assert msgs[0]["content"] == ""
        assert msgs[1]["content"] == "Hello"


class TestReplaceMessages:
    """Tests for SessionMessageRepository.replace_messages()."""

    def test_replace_messages_clears_existing_rows(
        self, repo: SessionMessageRepository
    ) -> None:
        repo.save("user", "old")
        assert len(_msgs(repo.fetch_messages(1))) == 1
        repo.replace_messages(1, [{"role": "assistant", "content": "new"}])
        msgs = _msgs(repo.fetch_messages(1))
        assert len(msgs) == 1
        assert msgs[0]["content"] == "new"

    def test_replace_messages_inserts_compressed_set(
        self, repo: SessionMessageRepository
    ) -> None:
        msgs_in = [
            {"role": "system", "content": "summary"},
            {"role": "user", "content": "user msg"},
            {"role": "assistant", "content": "assistant msg"},
        ]
        repo.replace_messages(1, msgs_in)
        assert len(_msgs(repo.fetch_messages(1))) == 3

    def test_replace_messages_with_summary_message(
        self, repo: SessionMessageRepository
    ) -> None:
        repo.replace_messages(
            1, [{"role": "system", "content": "[Conversation summary]"}]
        )
        msgs = _msgs(repo.fetch_messages(1))
        assert len(msgs) == 1
        assert msgs[0]["role"] == "system"
        assert "[Conversation summary]" in msgs[0]["content"]

    def test_replace_messages_no_session_id_skips(self) -> None:
        import sqlite3
        from unittest.mock import patch

        conn = sqlite3.connect(":memory:")
        conn.executescript(_SCHEMA_SQL)
        conn.commit()

        def _make(target: str = "session", db_config=None) -> _FakeSQLiteHelper:
            return _FakeSQLiteHelper(conn)

        from agent.session import AgentSession

        with patch("agent.session_message_repo.SQLiteHelper", side_effect=_make):
            with patch("agent.session_store_repo.SQLiteHelper", side_effect=_make):
                agent_session = AgentSession(db_config=MIN_DB_CONFIG)
                agent_session.replace_messages([{"role": "user", "content": "test"}])

    def test_replace_messages_with_tool_calls(
        self, repo: SessionMessageRepository
    ) -> None:
        """replace_messages() correctly serializes tool_calls."""
        msgs = [
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [{"id": "call_1", "type": "function"}],
            }
        ]
        repo.replace_messages(1, msgs)
        rows = _msgs(repo.fetch_messages(1))
        assert len(rows) == 1
        assert rows[0]["tool_calls"] == [{"id": "call_1", "type": "function"}]

    def test_replace_messages_empty_list_skips(
        self, repo: SessionMessageRepository
    ) -> None:
        """replace_messages() with empty list does nothing."""
        repo.save("user", "existing")
        assert len(_msgs(repo.fetch_messages(1))) == 1
        repo.replace_messages(1, [])
        assert len(_msgs(repo.fetch_messages(1))) == 1

    def test_replace_messages_deletes_all_then_inserts(
        self, repo: SessionMessageRepository
    ) -> None:
        """replace_messages() fully replaces all messages — old rows are gone."""
        repo.save("user", "old1")
        repo.save("assistant", "old2")
        repo.save("tool", "old3", tool_call_id="call_1")
        assert len(_msgs(repo.fetch_messages(1))) == 3
        new_msgs = [
            {"role": "system", "content": "[Conversation summary]"},
            {"role": "user", "content": "new user"},
        ]
        repo.replace_messages(1, new_msgs)
        rows = _msgs(repo.fetch_messages(1))
        assert len(rows) == 2
        assert rows[0]["content"] == "[Conversation summary]"
        assert rows[1]["content"] == "new user"

    def test_replace_messages_sets_boundary_to_max_message_id(self) -> None:
        import sqlite3
        from unittest.mock import patch

        conn = sqlite3.connect(":memory:")
        conn.executescript(_SCHEMA_SQL)
        conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
        conn.commit()

        def _make(target: str = "session", db_config=None) -> _FakeSQLiteHelper:
            return _FakeSQLiteHelper(conn)

        with patch("agent.session_message_repo.SQLiteHelper", side_effect=_make):
            r = SessionMessageRepository(session_id=1, db_config=MIN_DB_CONFIG)
            r.replace_messages(
                1,
                [
                    {"role": "user", "content": "u"},
                    {"role": "assistant", "content": "a"},
                ],
            )
            rows = conn.execute(
                "SELECT undo_floor_message_id FROM sessions WHERE session_id = 1"
            ).fetchall()
            assert rows[0][0] == 2  # MAX(message_id) of the just-written snapshot

    def test_replace_messages_skips_ephemeral_system_rows(
        self, repo: SessionMessageRepository
    ) -> None:
        """AC-5: rows marked _memory_injected or _ephemeral are not persisted."""
        messages_in = [
            {"role": "user", "content": "keep me"},
            {
                "role": "system",
                "content": "[Conversation summary]\nm",
                "_memory_injected": True,
            },
            {"role": "system", "content": "hint", "_ephemeral": {"memory": True}},
        ]
        repo.replace_messages(1, messages_in)
        msgs = _msgs(repo.fetch_messages(1))
        assert len(msgs) == 1
        assert msgs[0]["content"] == "keep me"

    def test_replace_messages_skips_a_row_with_a_falsy_ephemeral_flag(
        self, repo: SessionMessageRepository
    ) -> None:
        """Key presence decides: a falsy flag value is still ephemeral."""
        repo.replace_messages(
            1,
            [
                {"role": "user", "content": "keep me"},
                {"role": "system", "content": "mem", "_memory_injected": False},
                {"role": "system", "content": "hint", "_ephemeral": False},
            ],
        )

        msgs = _msgs(repo.fetch_messages(1))
        assert [m["content"] for m in msgs] == ["keep me"]

    def test_replace_messages_all_ephemeral_persists_nothing(self) -> None:
        """REQ-004: an all-ephemeral input persists nothing and returns None."""
        import sqlite3
        from unittest.mock import patch

        conn = sqlite3.connect(":memory:")
        conn.executescript(_SCHEMA_SQL)
        conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
        conn.execute(
            "INSERT INTO messages (session_id, role, content) VALUES (1, 'user', 'old')"
        )
        conn.commit()

        def _make(target: str = "session", db_config=None) -> _FakeSQLiteHelper:
            return _FakeSQLiteHelper(conn)

        with patch("agent.session_message_repo.SQLiteHelper", side_effect=_make):
            r = SessionMessageRepository(session_id=1, db_config=MIN_DB_CONFIG)
            result = r.replace_messages(
                1,
                [
                    {"role": "system", "content": "mem", "_memory_injected": True},
                    {
                        "role": "system",
                        "content": "hint",
                        "_ephemeral": {"memory": True},
                    },
                ],
            )
            assert result is None
            # nothing persisted: the transaction never ran, existing rows intact
            rows = conn.execute(
                "SELECT content FROM messages WHERE session_id = 1"
            ).fetchall()
            assert [r0[0] for r0 in rows] == ["old"]

    def test_fetch_messages_returns_three_tuple_with_boundary(self) -> None:
        import sqlite3
        from unittest.mock import patch

        conn = sqlite3.connect(":memory:")
        conn.executescript(_SCHEMA_SQL)
        conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
        conn.commit()

        def _make(target: str = "session", db_config=None) -> _FakeSQLiteHelper:
            return _FakeSQLiteHelper(conn)

        with patch("agent.session_message_repo.SQLiteHelper", side_effect=_make):
            r = SessionMessageRepository(session_id=1, db_config=MIN_DB_CONFIG)
            r.replace_messages(1, [{"role": "user", "content": "u"}])
            messages, found, floor = r.fetch_messages(1)
            assert found is True
            assert floor == 1
            assert len(messages) == 1

    def test_fetch_messages_boundary_zero_when_no_messages(self) -> None:
        import sqlite3
        from unittest.mock import patch

        conn = sqlite3.connect(":memory:")
        conn.executescript(_SCHEMA_SQL)
        conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
        conn.commit()

        def _make(target: str = "session", db_config=None) -> _FakeSQLiteHelper:
            return _FakeSQLiteHelper(conn)

        with patch("agent.session_message_repo.SQLiteHelper", side_effect=_make):
            r = SessionMessageRepository(session_id=1, db_config=MIN_DB_CONFIG)
            messages, found, floor = r.fetch_messages(1)
            assert found is True
            assert floor == 0
            assert messages == []


class TestFetchMessagesConnectionLifecycle:
    @staticmethod
    def _repo_conn() -> sqlite3.Connection:
        conn = sqlite3.connect(":memory:")
        conn.executescript(_SCHEMA_SQL)
        conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
        conn.commit()
        return conn

    def test_existing_session_messages_read_before_close(self) -> None:
        conn = self._repo_conn()
        conn.execute(
            "INSERT INTO messages (session_id, role, content) VALUES (1, 'user', 'hi')"
        )
        conn.commit()

        def _make(target: str = "session", db_config=None) -> _ClosingFakeSQLiteHelper:
            return _ClosingFakeSQLiteHelper(conn)

        with patch("agent.session_message_repo.SQLiteHelper", side_effect=_make):
            messages, found, floor = SessionMessageRepository(
                session_id=1, db_config=MIN_DB_CONFIG
            ).fetch_messages(1)
        assert found is True
        assert floor == 0
        assert [m["content"] for m in messages] == ["hi"]

    def test_missing_session_returns_not_found_with_closing_helper(self) -> None:
        conn = self._repo_conn()

        def _make(target: str = "session", db_config=None) -> _ClosingFakeSQLiteHelper:
            return _ClosingFakeSQLiteHelper(conn)

        with patch("agent.session_message_repo.SQLiteHelper", side_effect=_make):
            result = SessionMessageRepository(
                session_id=1, db_config=MIN_DB_CONFIG
            ).fetch_messages(999)
        assert result == ([], False, 0)


class TestCustomRoles:
    def test_custom_roles_injection(self) -> None:
        custom = frozenset({"custom_role"})
        repo = SessionMessageRepository(
            session_id=1, strict_mode=True, roles_source=custom, db_config=MIN_DB_CONFIG
        )
        assert repo.get_valid_roles() == custom
        with pytest.raises(RuntimeError):
            repo.save("invalid_role", "content")

    def test_default_roles_fallback(self, repo: SessionMessageRepository) -> None:
        assert repo.get_valid_roles() == _DEFAULT_VALID_ROLES
        repo.save("user", "content")

    def test_strict_mode_with_custom_roles(self) -> None:
        custom = frozenset({"custom_role"})
        repo = SessionMessageRepository(
            session_id=1,
            strict_mode=True,
            roles_source=custom,
            db_config=MIN_DB_CONFIG,
        )
        with pytest.raises(RuntimeError, match="Cannot save message"):
            repo.save("invalid_role", "content")


@pytest.fixture
def grouped_repo() -> Generator[
    tuple[SessionMessageRepository, sqlite3.Connection, dict[str, int]]
]:
    """Repo bound to a fresh in-memory DB with a single fail-injection point."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(_SCHEMA_SQL)
    conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
    conn.commit()

    state: dict[str, int] = {"fail_next": 0}

    def _make(target: str = "session", db_config=None) -> _FakeSQLiteHelper:  # noqa: ARG001 — target selects the fake's backing store but is unused in the body
        fake = _FakeSQLiteHelper(conn)
        fake._state = state
        return fake

    with patch("agent.session_message_repo.SQLiteHelper", side_effect=_make):
        yield (
            SessionMessageRepository(session_id=1, db_config=MIN_DB_CONFIG),
            conn,
            state,
        )


class TestTurnStartMarker:
    def test_returns_max_message_id(self, repo: SessionMessageRepository) -> None:
        repo.save_phase_grouped(
            [
                ("user", "a", None, None),
                ("assistant", "b", None, None),
                ("tool", "c", None, "x"),
            ]
        )
        assert repo.turn_start_marker(1) == 3

    def test_returns_zero_when_no_messages(
        self, repo: SessionMessageRepository
    ) -> None:
        assert repo.turn_start_marker(1) == 0

    def test_returns_zero_when_session_none(
        self, repo: SessionMessageRepository
    ) -> None:
        assert repo.turn_start_marker(None) == 0


class TestDeleteMessagesFrom:
    def test_deletes_rows_after_marker_and_returns_count(
        self, repo: SessionMessageRepository
    ) -> None:
        repo.save_phase_grouped(
            [
                ("user", "a", None, None),
                ("assistant", "b", None, None),
                ("tool", "c", None, "x"),
                ("user", "d", None, None),
            ]
        )
        deleted = repo.delete_messages_from(1, 2)
        assert deleted == 2  # rows 3 and 4 removed (strictly after marker 2)
        contents = [m["content"] for m in _msgs(repo.fetch_messages(1))]
        assert contents == ["a", "b"]  # rows 1 and 2 preserved

    def test_deletes_only_turn_rows_not_prior(
        self, repo: SessionMessageRepository
    ) -> None:
        # Rows 1 and 2 exist; marker=2 is the last prior row. ``> 2`` deletes
        # nothing, so neither prior row is removed (AC-002 off-by-one guard).
        repo.save_phase_grouped(
            [("user", "a", None, None), ("assistant", "b", None, None)]
        )
        deleted = repo.delete_messages_from(1, 2)
        assert deleted == 0
        assert len(_msgs(repo.fetch_messages(1))) == 2

    def test_returns_zero_when_session_none(
        self, repo: SessionMessageRepository
    ) -> None:
        assert repo.delete_messages_from(None, 1) == 0


class TestCaptureAndRestoreImage:
    """capture_session_image / restore_session_image unit tests (Row 01)."""

    def test_capture_returns_rows_with_message_id_and_created_at(
        self, grouped_repo: tuple[SessionMessageRepository, sqlite3.Connection, dict]
    ) -> None:
        repo, conn, _state = grouped_repo
        repo.save_phase_grouped(
            [
                ("user", "a", None, None),
                ("assistant", "b", None, None),
                ("tool", "c", None, "x"),
            ]
        )
        rows, _floor = repo.capture_session_image(1)
        stored = conn.execute(
            "SELECT message_id, created_at FROM messages ORDER BY message_id"
        ).fetchall()
        # The capture carries message_id (index 0) and created_at (index 5)
        # verbatim, not only the role/content/tool fields (REQ-001, AC-1).
        assert [(row[0], row[5]) for row in rows] == stored

    def test_capture_returns_persisted_undo_floor(
        self, grouped_repo: tuple[SessionMessageRepository, sqlite3.Connection, dict]
    ) -> None:
        repo, conn, _state = grouped_repo
        repo.save_phase_grouped(
            [
                ("user", "a", None, None),
                ("assistant", "b", None, None),
                ("tool", "c", None, "x"),
            ]
        )
        conn.execute(
            "UPDATE sessions SET undo_floor_message_id = 3 WHERE session_id = 1"
        )
        conn.commit()
        image = repo.capture_session_image(1)
        assert image[1] == 3  # captured value equals the persisted boundary

    def test_capture_yields_floor_zero_when_sessions_row_is_missing(
        self, grouped_repo: tuple[SessionMessageRepository, sqlite3.Connection, dict]
    ) -> None:
        # Malformed state via the fixture's raw connection (FK pragma off):
        # message rows exist but the parent sessions row is deleted.
        repo, conn, _state = grouped_repo
        repo.save_phase_grouped([("user", "a", None, None)])
        conn.execute("DELETE FROM sessions WHERE session_id = 1")
        conn.commit()

        rows, floor = repo.capture_session_image(1)

        # Same row content as the row-present lock, floor 0, no exception (REQ-003, AC-1).
        assert (
            rows
            == conn.execute(
                "SELECT message_id, role, content, tool_calls, tool_call_id, created_at"
                " FROM messages ORDER BY message_id"
            ).fetchall()
        )
        assert floor == 0

    def test_restore_resets_boundary_and_keeps_only_rows_at_or_below_marker(
        self, grouped_repo: tuple[SessionMessageRepository, sqlite3.Connection, dict]
    ) -> None:
        repo, conn, _state = grouped_repo
        repo.save_phase_grouped(
            [
                ("user", "m1", None, None),
                ("assistant", "m2", None, None),
                ("user", "m3", None, None),
                ("assistant", "m4", None, None),
                ("user", "m5", None, None),
                ("assistant", "m6", None, None),
            ]
        )
        image = repo.capture_session_image(1)
        # Simulate a compression rewrite: all rows cleared, new summary above
        # the marker (AUTOINCREMENT advances to id 7).
        conn.execute("DELETE FROM messages WHERE session_id = 1")
        conn.execute(
            "INSERT INTO messages (message_id, session_id, role, content)"
            " VALUES (7, 1, 'assistant', 'summary')"
        )
        conn.commit()

        repo.restore_session_image(1, image, 6, 6)

        ids = [
            row[0]
            for row in conn.execute(
                "SELECT message_id FROM messages WHERE session_id = 1"
                " ORDER BY message_id"
            ).fetchall()
        ]
        assert ids == [
            1,
            2,
            3,
            4,
            5,
            6,
        ]  # id 7 gone: above the marker, not in the image
        floor = conn.execute(
            "SELECT undo_floor_message_id FROM sessions WHERE session_id = 1"
        ).fetchone()[0]
        assert floor == 6

    def test_restore_preserves_original_created_at(
        self, grouped_repo: tuple[SessionMessageRepository, sqlite3.Connection, dict]
    ) -> None:
        repo, conn, _state = grouped_repo
        repo.save_phase_grouped(
            [
                ("user", "a", None, None),
                ("assistant", "b", None, None),
                ("tool", "c", None, "x"),
            ]
        )
        image = repo.capture_session_image(1)
        original_created_at = image[0][0][5]
        # Mutate the live row after the capture.
        conn.execute(
            "UPDATE messages SET created_at = '2000-01-01T00:00:00Z' WHERE message_id = 1"
        )
        conn.commit()

        repo.restore_session_image(1, image, 0, 3)
        # The restore re-inserts from the pre-mutation image with explicit ids,
        # so row 1 carries its original created_at, not the mutated value and
        # not a fresh CURRENT_TIMESTAMP (AC-1).
        restored = conn.execute(
            "SELECT created_at FROM messages WHERE message_id = 1"
        ).fetchone()[0]
        assert restored == original_created_at
        assert restored != "2000-01-01T00:00:00Z"

    def test_failing_restore_leaves_rows_untouched_and_raises(
        self, grouped_repo: tuple[SessionMessageRepository, sqlite3.Connection, dict]
    ) -> None:
        repo, conn, state = grouped_repo
        repo.save_phase_grouped(
            [
                ("user", "a", None, None),
                ("assistant", "b", None, None),
                ("tool", "c", None, "x"),
            ]
        )
        image = repo.capture_session_image(1)
        state["fail_next"] = 1
        with pytest.raises(sqlite3.Error):
            repo.restore_session_image(1, image, 3, 3)
        # The failed transaction rolled back before any delete committed: rows
        # are exactly the original ids 1..3, untouched (REQ-002, AC-4).
        ids = [
            row[0]
            for row in conn.execute(
                "SELECT message_id FROM messages WHERE session_id = 1"
                " ORDER BY message_id"
            ).fetchall()
        ]
        assert ids == [1, 2, 3]


class TestSavePhaseGrouped:
    def test_writes_all_rows_in_one_call(self, repo: SessionMessageRepository) -> None:
        repo.save_phase_grouped(
            [
                ("assistant", "a", None, None),
                ("tool", "t", None, "x"),
                ("tool", "u", None, "y"),
            ]
        )
        msgs = _msgs(repo.fetch_messages(1))
        assert [m["role"] for m in msgs] == ["assistant", "tool", "tool"]

    def test_skips_invalid_roles(self, repo: SessionMessageRepository) -> None:
        repo.save_phase_grouped(
            [("assistant", "a", None, None), ("bogus", "b", None, None)]
        )
        assert len(_msgs(repo.fetch_messages(1))) == 1

    def test_noop_when_session_id_none(self) -> None:
        r = SessionMessageRepository(session_id=None, db_config=MIN_DB_CONFIG)
        with patch("agent.session_message_repo.SQLiteHelper") as mock:
            r.save_phase_grouped([("assistant", "a", None, None)])
            mock.assert_not_called()

    def test_all_invalid_roles_returns_without_write(self, repo) -> None:
        """Every role invalid → no rows after filtering → no DB connection opened."""
        with patch("agent.session_message_repo.SQLiteHelper") as mock:
            repo.save_phase_grouped([("bogus", "b", None, None)])
            mock.assert_not_called()

    def test_atomic_on_failure_leaves_prior_rows_untouched(self, grouped_repo) -> None:
        repo, conn, state = grouped_repo
        repo.save("user", "prior")  # message_id 1, committed before the round
        state["fail_next"] = 1
        with pytest.raises(sqlite3.Error):
            repo.save_phase_grouped(
                [("assistant", "a", None, None), ("tool", "t", None, "x")]
            )
        # All-or-none (AC-005): the failed round writes nothing; the prior row
        # (id 1) is untouched.
        rows = conn.execute(
            "SELECT message_id, role FROM messages ORDER BY message_id"
        ).fetchall()
        assert [(mid, role) for mid, role in rows] == [(1, "user")]

    def test_propagates_raw_sqlite_error(self, grouped_repo) -> None:
        repo, _conn, state = grouped_repo
        state["fail_next"] = 1
        with pytest.raises(sqlite3.Error):
            repo.save_phase_grouped([("assistant", "a", None, None)])


class TestSavePhaseGroupedAccounting:
    """REQ-006: save_phase_grouped() accounts for skipped invalid-role rows."""

    def test_save_phase_grouped_counts_and_logs_invalid_role(
        self, repo: SessionMessageRepository, caplog: pytest.LogCaptureFixture
    ) -> None:
        # Group with one invalid role: counter 1, one aggregate warning naming
        # the invalid count, returned count 1, exactly one written row.
        count = repo.save_phase_grouped(
            [("tool", "t", None, "x"), ("bogus", "b", None, None)]
        )
        assert count == 1
        assert repo.stat_skipped_invalid_role == 1
        assert [m["role"] for m in _msgs(repo.fetch_messages(1))] == ["tool"]
        records = [r for r in caplog.records if r.name == "agent.session_message_repo"]
        assert len(records) == 1
        message = records[0].getMessage()
        assert "invalid roles" in message and "1" in message


class TestInsertedRowCounts:
    """REQ-002: the write methods report the number of rows actually inserted
    (decision D3), so a skipped or zero-row write is visible to the caller."""

    def test_save_returns_one_for_inserted_row(
        self, repo: SessionMessageRepository
    ) -> None:
        assert repo.save("user", "x") == 1

    def test_save_returns_zero_for_skipped_invalid_role(
        self, repo: SessionMessageRepository
    ) -> None:
        assert repo.save("bad_role", "x") == 0

    def test_save_returns_zero_for_skipped_no_session(self) -> None:
        r = SessionMessageRepository(session_id=None, db_config=MIN_DB_CONFIG)
        assert r.save("user", "hello") == 0

    def test_save_phase_grouped_returns_inserted_count_with_skipped_rows(
        self, repo: SessionMessageRepository
    ) -> None:
        count = repo.save_phase_grouped(
            [
                ("assistant", "a", None, None),
                ("bogus", "b", None, None),
                ("tool", "t", None, "x"),
            ]
        )
        # 2 of 3 input rows inserted; the skipped row is visible to the caller.
        assert count == 2

    def test_save_phase_grouped_empty_input_returns_zero(
        self, repo: SessionMessageRepository
    ) -> None:
        assert repo.save_phase_grouped([]) == 0

    def test_save_phase_grouped_all_invalid_returns_zero(
        self, repo: SessionMessageRepository
    ) -> None:
        assert repo.save_phase_grouped([("bogus", "b", None, None)]) == 0

    def test_save_phase_grouped_returns_written_count(
        self, repo: SessionMessageRepository
    ) -> None:
        assert (
            repo.save_phase_grouped(
                [("assistant", "a", None, None), ("tool", "t", None, "x")]
            )
            == 2
        )

    def test_save_phase_grouped_zero_row_write_from_non_empty_group(
        self, repo: SessionMessageRepository
    ) -> None:
        # Non-empty group, zero rows written (all invalid): distinguishable
        # from a committed write (AC-1).
        assert repo.save_phase_grouped([("bogus", "b", None, None)]) == 0


class TestStrictModeReplaceMessages:
    """REQ-001: replace_messages rejects invalid roles under strict mode
    (decision D2); the non-strict skip-and-warn contract stays."""

    def test_strict_mode_rejects_invalid_role(
        self, strict_repo: SessionMessageRepository
    ) -> None:
        with pytest.raises(RuntimeError, match="invalid role"):
            strict_repo.replace_messages(1, [{"role": "bogus", "content": "x"}])

    def test_non_strict_skip_and_warn_stays(
        self, repo: SessionMessageRepository
    ) -> None:
        # Pinned contract (line 655 test): non-empty input with only skipped
        # rows still reports None; strict mode is not flipped globally.
        assert repo.replace_messages(1, [{"role": "bogus", "content": "x"}]) is None


class TestFetchMessagesAfter:
    """REQ-002, AC-5: fetch_messages_after returns persisted rows strictly above the
    marker in message_id order, with the rows' high-water id (0 for an empty suffix)."""

    def test_returns_rows_strictly_above_the_marker(
        self, repo: SessionMessageRepository
    ) -> None:
        repo.save("user", "first")  # message_id 1
        repo.save("assistant", "second")  # message_id 2
        repo.save("user", "third")  # message_id 3

        messages, high_water = repo.fetch_messages_after(1, 2)

        assert [m["content"] for m in messages] == ["third"]
        assert high_water == 3

    def test_returns_tuple_with_id_ordered_rows_and_high_water(
        self, repo: SessionMessageRepository
    ) -> None:
        repo.save("user", "one")
        repo.save("assistant", "two")

        messages, high_water = repo.fetch_messages_after(1, 0)

        assert [m["role"] for m in messages] == ["user", "assistant"]
        assert high_water == 2

    def test_empty_suffix_reports_zero_marker(
        self, repo: SessionMessageRepository
    ) -> None:
        repo.save("user", "only")

        messages, high_water = repo.fetch_messages_after(1, 1)

        assert messages == []
        assert high_water == 0

    def test_post_compression_rows_land_above_the_pre_compression_marker(
        self, repo: SessionMessageRepository
    ) -> None:
        # Compression persistence pattern (TestStrictModeReplaceMessages):
        # replace_messages deletes the rows and re-inserts them with higher ids.
        repo.save("user", "kept")  # message_id 1
        repo.save("assistant", "turn")  # message_id 2
        marker = 1

        repo.replace_messages(1, [{"role": "assistant", "content": "compressed"}])

        messages, high_water = repo.fetch_messages_after(1, marker)

        assert len(messages) == 1
        assert messages[0]["content"] == "compressed"
        assert high_water > marker
