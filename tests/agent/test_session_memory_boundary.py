"""tests/agent/test_session_memory_boundary.py
Acceptance tests for the session / memory responsibility boundary.

Session operations change `sessions` and `messages` only; Memory operations change
the canonical Episodic tables only. `episodic_events.session_id` is provenance, not
ownership. The retired shape's manual-write assertions are gone (amem008 row 72), so
the boundary is asserted on the tables the DDL declares.
"""

from __future__ import annotations

import re
import sqlite3
import threading
from collections.abc import Generator
from contextlib import contextmanager
from unittest.mock import patch

import pytest
from agent.memory.enums import RelationType
from agent.memory.write_ops import write_relation
from agent.session import AgentSession
from db.schema_sql import build_session_schema_sql

from tests.agent._config_test_defaults import MIN_DB_CONFIG

# Fixture dimension for the DDL text the fixture is built from. The plain stand-in carries no
# vec0 dimension, so this value never reaches a compared shape.
_EMBED_DIM = 4

_VEC0_PLAIN_SUBSTITUTES: dict[str, str] = {
    # Canonical Vector stand-in, so the fixture builds without the extension and keeps the DDL's name.
    "episodic_events_vec": (
        "CREATE TABLE IF NOT EXISTS episodic_events_vec "
        "(event_id TEXT PRIMARY KEY, embedding BLOB)"
    ),
}

_VEC0_STMT_RE = re.compile(
    r"CREATE VIRTUAL TABLE IF NOT EXISTS (\w+) USING vec0\(.*?\n    \)",
    re.DOTALL,
)

_SESSION_TABLES = {"sessions", "messages", "session_diagnostics"}

# sqlite_master also lists each fts5 table's shadow tables, which the DDL text does not name, and
# its own bookkeeping table for an AUTOINCREMENT column.
_FTS5_SHADOW_SUFFIXES = ("_config", "_content", "_data", "_docsize", "_idx")
_SQLITE_MANAGED_TABLES = {"sqlite_sequence"}


def _ddl_table_names(ddl: str) -> set[str]:
    """Table names a DDL text declares, virtual tables included."""
    return {
        match.group(1)
        for match in re.finditer(r"CREATE (?:VIRTUAL )?TABLE IF NOT EXISTS (\w+)", ddl)
    }


def _plain_ddl(ddl: str) -> str:
    """The DDL text with each vec0 table replaced by its plain stand-in."""

    def sub(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in _VEC0_PLAIN_SUBSTITUTES:
            raise AssertionError(f"no plain stand-in defined for vec0 table {name!r}")
        return _VEC0_PLAIN_SUBSTITUTES[name]

    return _VEC0_STMT_RE.sub(sub, ddl)


def _memory_names(ddl: str) -> set[str]:
    """The Memory side of the boundary: the names the DDL declares outside the session side."""
    return _ddl_table_names(ddl) - _SESSION_TABLES


def _observed_tables(conn: sqlite3.Connection) -> set[str]:
    """The fixture's tables, excluding fts5 shadow tables and SQLite's own bookkeeping."""
    names = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    }
    return {
        name
        for name in names
        if name not in _SQLITE_MANAGED_TABLES
        and not any(name.endswith(suffix) for suffix in _FTS5_SHADOW_SUFFIXES)
    }


def _snapshot(conn: sqlite3.Connection) -> dict[str, list[str]]:
    """Table contents as they stand now, keyed by table name."""
    # tuple() keeps the comparison independent of the connection's row_factory, which the
    # stores change when they open it.
    return {
        name: sorted(
            str(tuple(row)) for row in conn.execute(f"SELECT * FROM {name}").fetchall()
        )
        for name in sorted(_observed_tables(conn))
    }


def _changed_tables(conn: sqlite3.Connection, before: dict[str, list[str]]) -> set[str]:
    """Tables whose contents differ from the snapshot taken before the operation."""
    after = _snapshot(conn)
    return {name for name, rows in after.items() if rows != before.get(name)}


class _FakeSQLiteHelper:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def open(
        self, *, write_mode: bool = False, row_factory: bool = False
    ) -> _FakeSQLiteHelper:
        self._conn.row_factory = sqlite3.Row if row_factory else None
        return self

    def __enter__(self) -> _FakeSQLiteHelper:
        return self

    def __exit__(self, *_: object) -> None:
        pass

    def execute(self, sql: str, params: tuple | dict = ()) -> sqlite3.Cursor:
        return self._conn.execute(sql, params)

    def fetchall(self, sql: str, params: tuple | dict = ()) -> list:
        return self._conn.execute(sql, params).fetchall()

    def commit(self) -> None:
        self._conn.commit()

    def interrupt_when(self, stop: threading.Event, *, check_every: int = 1000) -> None:
        """Mirror `helper.interrupt_when`; the fake records the event it was given."""
        self._stop = stop

    @contextmanager
    def begin_immediate(self) -> Generator[None]:
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            yield
            self._conn.execute("COMMIT")
        except BaseException:
            self._conn.execute("ROLLBACK")
            raise


def _seed_event(conn: sqlite3.Connection, session_id: int | None = 1) -> None:
    """One canonical event on both its read shapes."""
    conn.execute(
        "INSERT INTO episodic_events (event_id, event_type, content, session_id) "
        "VALUES ('e1', 'failure', 'fact e1', ?)",
        (session_id,),
    )
    conn.execute(
        "INSERT INTO episodic_events_fts (event_id, content, summary, entities) "
        "VALUES ('e1', 'fact e1', '', '[]')",
    )
    conn.execute(
        "INSERT INTO episodic_events_vec (event_id, embedding) VALUES ('e1', NULL)"
    )
    conn.commit()


@pytest.fixture()
def conn() -> Generator[sqlite3.Connection]:
    c = sqlite3.connect(":memory:")
    c.execute("PRAGMA foreign_keys=ON")
    c.executescript(_plain_ddl(build_session_schema_sql(_EMBED_DIM)))
    c.execute("INSERT INTO sessions (session_id) VALUES (1)")
    c.execute("INSERT INTO sessions (session_id) VALUES (2)")
    c.executemany(
        "INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)",
        [(1, "user", "q1"), (1, "assistant", "a1"), (2, "user", "q2")],
    )
    c.commit()
    yield c
    c.close()


@pytest.fixture()
def wired(conn: sqlite3.Connection) -> Generator[AgentSession]:
    fake = _FakeSQLiteHelper(conn)
    with (
        patch("agent.session_store_repo.SQLiteHelper", return_value=fake),
        # undo_last_turn() delegates to SessionMessageRepository.undo_deleted_rows,
        # which resolves SQLiteHelper in its own module; mock it too so the
        # delegation routes to this in-memory test connection.
        patch("agent.session_message_repo.SQLiteHelper", return_value=fake),
        patch("agent.memory.write_ops.SQLiteHelper", return_value=fake),
    ):
        yield AgentSession(db_config=MIN_DB_CONFIG)


class TestSessionOperationsKeepCanonicalMemory:
    def test_delete_session_keeps_event_and_provenance(
        self, wired: AgentSession, conn: sqlite3.Connection
    ) -> None:
        _seed_event(conn)
        assert wired.delete_session(1) is True
        assert (
            conn.execute("SELECT COUNT(*) FROM messages WHERE session_id=1").fetchone()[
                0
            ]
            == 0
        )
        # provenance is retained and no foreign-key error occurs
        assert conn.execute(
            "SELECT session_id FROM episodic_events WHERE event_id='e1'"
        ).fetchone() == (1,)
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []

    def test_deleted_source_event_stays_searchable(
        self, wired: AgentSession, conn: sqlite3.Connection
    ) -> None:
        _seed_event(conn)
        wired.delete_session(1)
        rows = conn.execute(
            "SELECT event_id FROM episodic_events_fts WHERE episodic_events_fts MATCH 'fact'"
        ).fetchall()
        assert {r[0] for r in rows} == {"e1"}

    def test_undo_changes_messages_only(
        self, wired: AgentSession, conn: sqlite3.Connection
    ) -> None:
        _seed_event(conn)
        before = _snapshot(conn)
        wired.session_id = 1
        assert len(wired.undo_last_turn()) == 2
        assert (
            conn.execute("SELECT COUNT(*) FROM messages WHERE session_id=1").fetchone()[
                0
            ]
            == 0
        )
        changed = _changed_tables(conn, before)
        assert changed <= _SESSION_TABLES
        assert changed & _memory_names(build_session_schema_sql(_EMBED_DIM)) == set()


class TestCanonicalShapeBoundary:
    """The boundary on the canonical shape, where the Memory side is the DDL's own names."""

    def test_canonical_names_are_the_tables_the_ddl_declares(
        self, conn: sqlite3.Connection
    ) -> None:
        assert _memory_names(build_session_schema_sql(_EMBED_DIM)) <= _observed_tables(
            conn
        )

    def test_canonical_relation_write_changes_only_memory_tables(
        self, wired: AgentSession, conn: sqlite3.Connection
    ) -> None:
        ddl = build_session_schema_sql(_EMBED_DIM)
        _seed_event(conn)
        before = _snapshot(conn)
        write_relation("e1", "e1", RelationType.DUPLICATE_OF, db_config=MIN_DB_CONFIG)
        changed = _changed_tables(conn, before)
        assert changed, "the relation write must change the canonical relation table"
        # A canonical relation row is a Memory-table change, not a cross-domain one.
        assert changed <= _memory_names(ddl)
        assert changed & _SESSION_TABLES == set()

    def test_session_delete_changes_only_session_tables(
        self, wired: AgentSession, conn: sqlite3.Connection
    ) -> None:
        ddl = build_session_schema_sql(_EMBED_DIM)
        _seed_event(conn)
        conn.execute(
            "INSERT INTO episodic_relations (source_event_id, target_event_id, relation_type) "
            "VALUES ('e1', 'e1', 'duplicate_of')"
        )
        before = _snapshot(conn)
        assert wired.delete_session(1) is True
        changed = _changed_tables(conn, before)
        assert changed, "the session delete must change the session side"
        # The canonical Memory rows carry session provenance, not ownership, so they stay.
        assert changed <= _SESSION_TABLES
        assert changed & _memory_names(ddl) == set()


class TestSchemaProvenance:
    def test_canonical_event_session_id_has_no_foreign_key(self) -> None:
        ddl = build_session_schema_sql(_EMBED_DIM)
        match = re.search(
            r"CREATE TABLE IF NOT EXISTS episodic_events \((.*?)\n\s*\);",
            ddl,
            re.DOTALL,
        )
        assert match is not None
        # session_id is provenance on this table: nothing cascades a session delete into it.
        assert "REFERENCES" not in match.group(1).upper()
