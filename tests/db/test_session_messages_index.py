"""Index coverage of the session `messages` table and the in-place upgrade.

Requirement source:
`issues/done/20261224-211810_sess005_messages-session-index.md`.
"""

from __future__ import annotations

import sqlite3

import pytest
from db.schema_sql import build_session_schema_sql
from shared.schema_fingerprint import assert_matches

pytestmark = pytest.mark.contract

_STATEMENT = (
    "CREATE INDEX IF NOT EXISTS idx_messages_session "
    "ON messages(session_id, message_id);"
)
# Vector-disabled mode needs no sqlite-vec extension.
_DDL = build_session_schema_sql(1024, vector_enabled=False)


@pytest.fixture
def conn():
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(_DDL)
    connection.execute("INSERT INTO sessions (session_id) VALUES (1)")
    connection.execute(
        "INSERT INTO messages (session_id, role, content) VALUES (1, 'user', 'hi')"
    )
    yield connection
    connection.close()


def _plan(conn: sqlite3.Connection, sql: str) -> str:
    return " ".join(str(row[-1]) for row in conn.execute("EXPLAIN QUERY PLAN " + sql))


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM messages WHERE session_id = 1 ORDER BY message_id",
        "SELECT MAX(message_id) FROM messages WHERE session_id = 1",
        "DELETE FROM sessions WHERE session_id = 1",
    ],
)
def test_session_access_paths_use_the_index(conn: sqlite3.Connection, sql: str) -> None:
    assert "idx_messages_session" in _plan(conn, sql)


def test_previous_shape_is_refused_until_the_statement_runs(
    conn: sqlite3.Connection,
) -> None:
    conn.execute("DROP INDEX idx_messages_session")
    with pytest.raises(RuntimeError, match="messages"):
        assert_matches(conn, _DDL, label="session")

    conn.execute(_STATEMENT)

    assert_matches(conn, _DDL, label="session")
    assert conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 1
