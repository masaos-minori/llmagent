"""
tests/agent/test_session_store_repo.py
Direct unit tests for SessionStoreRepository.

Owner-level pinning of the four sessions-table statements moved from
AgentSession (sessrev003), written against the shared sessrev013 fixture module.

Requirement source:
`issues/done/20261214-111827_sessrev003_extract-sessions-table-sql.md` (REQ-005).
"""

from __future__ import annotations

import sqlite3
from collections.abc import Generator
from typing import cast
from unittest.mock import patch

import pytest
from agent.session_store_repo import (
    SESSION_TITLE_MAX_CHARS,
    UNTITLED_SESSION_PLACEHOLDER,
    SchemaMissingError,
    SessionStoreRepository,
)

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import FakeSQLiteHelper, session_ddl

pytestmark = pytest.mark.contract

_SCHEMA_SQL = session_ddl()


class _NoInitFakeSQLiteHelper(FakeSQLiteHelper):
    """Fake whose connection is never schema-initialized (schema-missing path)."""

    def execute(self, sql: str, params: tuple | dict = ()) -> sqlite3.Cursor:
        return cast("sqlite3.Cursor", self._conn.execute(sql, params))


class _VanishedTableFakeSQLiteHelper(FakeSQLiteHelper):
    """Preflight sees the sessions table, then the INSERT hits the real
    ``no such table`` failure (pre-flight race)."""

    def execute(self, sql: str, params: tuple | dict = ()) -> sqlite3.Cursor:
        if "sqlite_master" in sql:
            return cast(
                "sqlite3.Cursor", self._conn.execute("SELECT 'sessions' AS name")
            )
        error = sqlite3.OperationalError("no such table: sessions")
        error.sqlite_errorcode = 1
        error.sqlite_errorname = "SQLITE_ERROR"
        raise error


class _BrokenDiskFakeSQLiteHelper(FakeSQLiteHelper):
    """Every statement fails with an OperationalError that is not SQLITE_ERROR."""

    def execute(self, sql: str, params: tuple | dict = ()) -> sqlite3.Cursor:
        raise sqlite3.OperationalError("disk I/O is disabled")


def _patch_store(helper_cls: type[FakeSQLiteHelper], conn: sqlite3.Connection):
    """Patch the module's SQLiteHelper to a fixed fake over one connection."""

    def _make(target: str = "rag", db_config=None) -> FakeSQLiteHelper:
        return helper_cls(conn)

    return patch("agent.session_store_repo.SQLiteHelper", side_effect=_make)


@pytest.fixture
def store() -> Generator[tuple[SessionStoreRepository, sqlite3.Connection]]:
    """A real-schema store repo over a patched fake helper and its connection."""
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(_SCHEMA_SQL)
    with _patch_store(FakeSQLiteHelper, conn):
        yield SessionStoreRepository(db_config=MIN_DB_CONFIG), conn


class TestCreateSession:
    def test_returns_lastrowid(self, store) -> None:
        repo, conn = store
        first = repo.create_session()
        second = repo.create_session()
        assert (first, second) == (1, 2)  # AUTOINCREMENT row ids
        rows = conn.execute("SELECT session_id, title FROM sessions").fetchall()
        assert rows == [(1, None), (2, None)]

    def test_raises_schema_missing_error(self) -> None:
        conn = sqlite3.connect(":memory:")
        with _patch_store(_NoInitFakeSQLiteHelper, conn):
            repo = SessionStoreRepository(db_config=MIN_DB_CONFIG)
            with pytest.raises(SchemaMissingError, match="Session schema missing"):
                repo.create_session()
        assert conn.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0] == 0

    def test_insert_error_with_sqlite_error_code_propagates(self) -> None:
        conn = sqlite3.connect(":memory:")
        with _patch_store(_VanishedTableFakeSQLiteHelper, conn):
            repo = SessionStoreRepository(db_config=MIN_DB_CONFIG)
            with pytest.raises(sqlite3.OperationalError, match="no such table"):
                repo.create_session()

    def test_propagates_unrelated_operational_error(self) -> None:
        conn = sqlite3.connect(":memory:")
        with _patch_store(_BrokenDiskFakeSQLiteHelper, conn):
            repo = SessionStoreRepository(db_config=MIN_DB_CONFIG)
            with pytest.raises(sqlite3.OperationalError, match="disk I/O"):
                repo.create_session()


class TestSetTitle:
    def test_truncates_at_storage_cap(self, store) -> None:
        repo, conn = store
        session_id = repo.create_session()
        repo.set_title(session_id, "a" * (SESSION_TITLE_MAX_CHARS + 1))
        stored = conn.execute(
            "SELECT title FROM sessions WHERE session_id = ?", (session_id,)
        ).fetchone()[0]
        assert stored == "a" * SESSION_TITLE_MAX_CHARS
        assert len(stored) == SESSION_TITLE_MAX_CHARS


class TestSetTitleIfUntitled:
    @pytest.mark.parametrize("stored", [None, "", UNTITLED_SESSION_PLACEHOLDER])
    def test_untitled_session_is_written(self, store, stored: str | None) -> None:
        repo, conn = store
        session_id = repo.create_session()
        conn.execute(
            "UPDATE sessions SET title = ? WHERE session_id = ?", (stored, session_id)
        )
        conn.commit()

        assert repo.needs_title(session_id) is True
        assert repo.set_title_if_untitled(session_id, "new") is True
        assert repo.needs_title(session_id) is False

    def test_existing_title_is_kept(self, store) -> None:
        repo, conn = store
        session_id = repo.create_session()
        repo.set_title(session_id, "mine")

        assert repo.needs_title(session_id) is False
        assert repo.set_title_if_untitled(session_id, "generated") is False
        stored = conn.execute(
            "SELECT title FROM sessions WHERE session_id = ?", (session_id,)
        ).fetchone()[0]
        assert stored == "mine"

    def test_missing_session_needs_no_title(self, store) -> None:
        repo, _ = store

        assert repo.needs_title(999) is False
        assert repo.set_title_if_untitled(999, "generated") is False


class TestListSessions:
    def test_returns_raw_joined_rows(self, store) -> None:
        repo, conn = store
        first = repo.create_session()
        second = repo.create_session()
        conn.execute(
            "INSERT INTO messages (session_id, role, content) VALUES (?, 'user', 'x')",
            (first,),
        )
        conn.commit()
        rows = repo.list_sessions(limit=10)
        assert [r["session_id"] for r in rows] == [second, first]  # newest first
        assert [r["message_count"] for r in rows] == [0, 1]  # LEFT JOIN counts
        assert [r["title"] for r in rows] == [None, None]
        # Raw rows only: the facade owns is_current, the owner does not inject it.
        for row in rows:
            assert set(row) == {"session_id", "created_at", "title", "message_count"}
        assert [r["session_id"] for r in repo.list_sessions(limit=1)] == [second]


class TestDeleteSession:
    def test_returns_true_and_cascades(self, store) -> None:
        repo, conn = store
        session_id = repo.create_session()
        conn.execute(
            "INSERT INTO messages (session_id, role, content) VALUES (?, 'user', 'x')",
            (session_id,),
        )
        conn.commit()
        assert repo.delete_session(session_id) is True
        assert conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0
        assert (
            conn.execute(
                "SELECT COUNT(*) FROM messages WHERE session_id = ?", (session_id,)
            ).fetchone()[0]
            == 0
        )

    def test_returns_false_when_not_found(self, store) -> None:
        repo, conn = store
        assert repo.delete_session(9999) is False
        assert conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0
