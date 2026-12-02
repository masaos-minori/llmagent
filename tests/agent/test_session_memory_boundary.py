"""tests/agent/test_session_memory_boundary.py
Acceptance tests for the session / memory responsibility boundary.

Session operations change `sessions` and `messages` only; memory operations
change `memories*` only. `memories.session_id` is provenance, not ownership.
The canonical shape is asserted on the same rule: the Memory side is the legacy
fixture plus the canonical tables the DDL declares, so a canonical relation write
is a Memory-table change and a session operation must not touch either shape.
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
from agent.memory.store import MemoryStore
from agent.memory.types import MemoryEntry
from agent.memory.write_ops import add, delete, write_relation
from agent.session import AgentSession
from db.schema_sql import build_session_schema_sql

from tests.agent._config_test_defaults import MIN_DB_CONFIG

_SCHEMA_SQL = """
CREATE TABLE sessions (
    session_id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    title TEXT,
    undo_floor_message_id INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE messages (
    message_id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    role       TEXT NOT NULL,
    content    TEXT NOT NULL,
    tool_calls TEXT,
    tool_call_id TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE memories (
    memory_id   TEXT PRIMARY KEY,
    memory_type TEXT NOT NULL,
    source_type TEXT NOT NULL DEFAULT 'conversation',
    session_id  INTEGER,
    turn_id     TEXT,
    project     TEXT NOT NULL DEFAULT '',
    repo        TEXT NOT NULL DEFAULT '',
    branch      TEXT NOT NULL DEFAULT '',
    content     TEXT NOT NULL,
    summary     TEXT NOT NULL DEFAULT '',
    tags        TEXT NOT NULL DEFAULT '[]',
    importance  REAL NOT NULL DEFAULT 0.5,
    pinned      INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE VIRTUAL TABLE memories_fts USING fts5(
    memory_id UNINDEXED, content, summary, tags
);
CREATE TABLE memories_vec (memory_id TEXT PRIMARY KEY, embedding BLOB);
CREATE TABLE memory_links (
    src_id  TEXT NOT NULL REFERENCES memories(memory_id),
    dst_id  TEXT NOT NULL REFERENCES memories(memory_id),
    PRIMARY KEY (src_id, dst_id)
);
"""

# Fixture dimension for the DDL text the canonical part of the fixture is built from. The plain
# stand-in carries no vec0 dimension, so this value never reaches a compared shape.
_EMBED_DIM = 4

_VEC0_PLAIN_SUBSTITUTES: dict[str, str] = {
    "memories_vec": (
        "CREATE TABLE IF NOT EXISTS memories_vec "
        "(memory_id TEXT PRIMARY KEY, embedding BLOB)"
    ),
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

# The hand-written block above names the legacy shape; the canonical names come from the DDL source,
# so this file does not invent them. The boundary's two sides are then the derived sets.
_LEGACY_MEMORY_TABLES = {"memories", "memories_fts", "memories_vec", "memory_links"}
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


def _canonical_ddl(ddl: str) -> str:
    """The statements for the tables the hand-written legacy block does not declare."""
    canonical = _canonical_names(ddl)
    return ";\n".join(
        statement.strip()
        for statement in ddl.split(";")
        if statement.strip() and any(name in statement for name in canonical)
    )


def _canonical_names(ddl: str) -> set[str]:
    """The names the DDL declares that the hand-written legacy block does not."""
    return _ddl_table_names(ddl) - _LEGACY_MEMORY_TABLES - _SESSION_TABLES


def _memory_tables(ddl: str) -> set[str]:
    """The Memory side of the boundary: the legacy fixture plus the canonical names the DDL declares."""
    return _LEGACY_MEMORY_TABLES | _canonical_names(ddl)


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
    return {
        name: sorted(
            str(row) for row in conn.execute(f"SELECT * FROM {name}").fetchall()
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


def _entry(memory_id: str, session_id: int | None) -> MemoryEntry:
    return MemoryEntry(
        memory_id=memory_id,
        memory_type="semantic",
        source_type="rule",
        session_id=session_id,
        turn_id=None,
        project="proj",
        repo="repo",
        branch="main",
        content=f"fact {memory_id}",
        summary="",
        tags=[],
        importance=0.5,
        pinned=False,
        created_at="2025-01-01T00:00:00Z",
        updated_at="2025-01-01T00:00:00Z",
    )


@pytest.fixture()
def conn() -> Generator[sqlite3.Connection]:
    c = sqlite3.connect(":memory:")
    c.execute("PRAGMA foreign_keys=ON")
    ddl = _plain_ddl(build_session_schema_sql(_EMBED_DIM))
    c.executescript(_SCHEMA_SQL)
    c.executescript(_canonical_ddl(ddl))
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
        patch("agent.session.SQLiteHelper", return_value=fake),
        # undo_last_turn() delegates to SessionMessageRepository.undo_deleted_rows,
        # which resolves SQLiteHelper in its own module; mock it too so the
        # delegation routes to this in-memory test connection.
        patch("agent.session_message_repo.SQLiteHelper", return_value=fake),
        patch("agent.memory.write_ops.SQLiteHelper", return_value=fake),
        patch("agent.memory.store.SQLiteHelper", return_value=fake),
    ):
        MemoryStore(db_config=MIN_DB_CONFIG)
        add(_entry("m1", session_id=1), db_config=MIN_DB_CONFIG)
        add(_entry("m2", session_id=2), db_config=MIN_DB_CONFIG)
        yield AgentSession(db_config=MIN_DB_CONFIG)


def _memory_ids(conn: sqlite3.Connection) -> list[str]:
    return [
        r[0] for r in conn.execute("SELECT memory_id FROM memories ORDER BY memory_id")
    ]


class TestSessionOperationsKeepMemory:
    def test_delete_session_keeps_memory_and_provenance(
        self, wired: AgentSession, conn: sqlite3.Connection
    ) -> None:
        assert wired.delete_session(1) is True
        assert (
            conn.execute("SELECT COUNT(*) FROM messages WHERE session_id=1").fetchone()[
                0
            ]
            == 0
        )
        assert _memory_ids(conn) == ["m1", "m2"]
        # provenance is retained and no foreign-key error occurs
        assert conn.execute(
            "SELECT session_id FROM memories WHERE memory_id='m1'"
        ).fetchone() == (1,)
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []

    def test_deleted_source_memory_stays_searchable(
        self, wired: AgentSession, conn: sqlite3.Connection
    ) -> None:
        wired.delete_session(1)
        rows = conn.execute(
            "SELECT memory_id FROM memories_fts WHERE memories_fts MATCH 'fact'"
        ).fetchall()
        assert {r[0] for r in rows} == {"m1", "m2"}

    def test_undo_changes_messages_only(
        self, wired: AgentSession, conn: sqlite3.Connection
    ) -> None:
        wired.session_id = 1
        assert len(wired.undo_last_turn()) == 2
        assert (
            conn.execute("SELECT COUNT(*) FROM messages WHERE session_id=1").fetchone()[
                0
            ]
            == 0
        )
        assert _memory_ids(conn) == ["m1", "m2"]


class TestMemoryOperationsKeepSession:
    @pytest.fixture(autouse=True)
    def _suppress_archive_write(self) -> Generator[None]:
        """Prevent delete()'s SQLite-first archive append from touching disk.

        ``delete()`` appends a ``delete`` change event to the JSONL archive after
        committing; patch the helper so this boundary test never writes to the
        real production archive (test isolation).
        """
        with patch("agent.memory.write_ops._emit_delete_event"):
            yield

    def test_memory_delete_removes_target_only(
        self, wired: AgentSession, conn: sqlite3.Connection
    ) -> None:
        # delete() reports the rows it actually removed and the measured postcondition,
        # so the boundary is asserted on the result the run returns.
        result = delete("m1", db_config=MIN_DB_CONFIG)
        assert result.operation == "delete"
        assert result.count == 1
        assert result.verified
        assert not result.interrupted
        assert _memory_ids(conn) == ["m2"]
        assert conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 2
        assert conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 3


class TestCanonicalShapeBoundary:
    """The boundary on the additive canonical shape, where the Memory side also names the canonical tables."""

    def _seed_event(self, conn: sqlite3.Connection) -> None:
        conn.execute(
            "INSERT INTO episodic_events (event_id, event_type, content, session_id) "
            "VALUES ('e1', 'failure', 'fact e1', 1)"
        )
        conn.execute(
            "INSERT INTO episodic_events_fts (event_id, content, summary, entities) "
            "VALUES ('e1', 'fact e1', '', '[]')"
        )
        conn.execute(
            "INSERT INTO episodic_events_vec (event_id, embedding) VALUES ('e1', NULL)"
        )
        conn.commit()

    def test_canonical_names_are_the_tables_the_ddl_declares(
        self, conn: sqlite3.Connection
    ) -> None:
        # The legacy part of the fixture is hand-written and does not declare every session-domain
        # table, so this asserts that the part the fixture adds is the canonical set the DDL declares.
        assert _canonical_names(
            build_session_schema_sql(_EMBED_DIM)
        ) <= _observed_tables(conn)

    def test_canonical_relation_write_changes_only_memory_tables(
        self, wired: AgentSession, conn: sqlite3.Connection
    ) -> None:
        ddl = build_session_schema_sql(_EMBED_DIM)
        self._seed_event(conn)
        before = _snapshot(conn)
        write_relation("e1", "e1", RelationType.DUPLICATE_OF, db_config=MIN_DB_CONFIG)
        changed = _changed_tables(conn, before)
        assert changed, "the relation write must change the canonical relation table"
        # A canonical relation row is a Memory-table change, not a cross-domain one.
        assert changed <= _memory_tables(ddl)
        assert changed & _SESSION_TABLES == set()

    def test_session_delete_changes_only_session_tables(
        self, wired: AgentSession, conn: sqlite3.Connection
    ) -> None:
        ddl = build_session_schema_sql(_EMBED_DIM)
        self._seed_event(conn)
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
        assert changed & _memory_tables(ddl) == set()


class TestSchemaProvenance:
    def test_memories_session_id_has_no_foreign_key(self) -> None:
        ddl = build_session_schema_sql(4)
        match = re.search(
            r"CREATE TABLE IF NOT EXISTS memories \((.*?)\n\s*\);", ddl, re.DOTALL
        )
        assert match is not None
        assert "REFERENCES" not in match.group(1).upper()
        assert "Provenance only" in match.group(1)
