"""
tests/agent/memory/test_memory_store.py
Behavior-lock tests for the store's canonical Episodic read accessor (iter_events).

SQLiteHelper is patched with _FakeSQLiteHelper backed by in-memory SQLite. The legacy `memories*`
fixtures are gone with the retired read path, so only the canonical shape is asserted here.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Generator
from unittest.mock import patch

import pytest
from agent.memory.enums import EventType
from agent.memory.models import EpisodicEvent
from agent.memory.store import MemoryStore

from tests.agent._config_test_defaults import MIN_DB_CONFIG

pytestmark = pytest.mark.contract

# ── Schema ────────────────────────────────────────────────────────────────────
_CANONICAL_SCHEMA_SQL = """
CREATE TABLE episodic_events (
    event_id         TEXT PRIMARY KEY,
    event_type       TEXT NOT NULL CHECK (event_type IN ('failure','resolution','review_finding','investigation_result','work_result','decision_history')),
    resolution_state TEXT NOT NULL DEFAULT 'unresolved' CHECK (resolution_state IN ('unresolved','resolved','verified')),
    repository       TEXT NOT NULL DEFAULT '',
    branch           TEXT NOT NULL DEFAULT '',
    session_id       INTEGER,
    turn_id          TEXT,
    tool_call_id     TEXT,
    content          TEXT NOT NULL,
    summary          TEXT NOT NULL DEFAULT '',
    entities         TEXT NOT NULL DEFAULT '[]',
    recurrence       INTEGER NOT NULL DEFAULT 1,
    importance       REAL NOT NULL DEFAULT 0.5,
    event_time       TEXT,
    created_at       TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at       TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE VIRTUAL TABLE episodic_events_fts USING fts5(
    event_id UNINDEXED,
    content,
    summary,
    entities,
    tokenize = 'unicode61'
);
CREATE TABLE episodic_events_vec (
    event_id TEXT PRIMARY KEY,
    embedding BLOB
);
CREATE TABLE episodic_relations (
    source_event_id  TEXT NOT NULL REFERENCES episodic_events(event_id) ON DELETE CASCADE,
    target_event_id  TEXT NOT NULL REFERENCES episodic_events(event_id) ON DELETE CASCADE,
    relation_type    TEXT NOT NULL CHECK (relation_type IN ('duplicate_of','resolution_of','evidence_of')),
    created_at       TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (source_event_id, target_event_id)
);
"""


class _FakeSQLiteHelper:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self.conn: sqlite3.Connection | None = conn

    def open(
        self, *, write_mode: bool = False, row_factory: bool = False
    ) -> _FakeSQLiteHelper:
        self._conn.row_factory = sqlite3.Row if row_factory else None
        self.conn = self._conn
        return self

    def __enter__(self) -> _FakeSQLiteHelper:
        return self

    def __exit__(self, *_: object) -> None:
        pass

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self._conn.execute(sql, params)

    def fetchall(self, sql: str, params: tuple = ()) -> list:
        cur = self._conn.execute(sql, params)
        return cur.fetchall()

    def close(self) -> None:
        pass


@pytest.fixture()
def db_conn() -> Generator[sqlite3.Connection]:
    conn = sqlite3.connect(":memory:")
    conn.executescript(_CANONICAL_SCHEMA_SQL)
    conn.commit()
    yield conn
    conn.close()


@pytest.fixture()
def fake(db_conn: sqlite3.Connection) -> _FakeSQLiteHelper:
    """The in-memory helper the store reads through, so a test can insert rows directly."""
    return _FakeSQLiteHelper(db_conn)


@pytest.fixture()
def store(fake: _FakeSQLiteHelper) -> Generator[MemoryStore]:
    with patch("agent.memory.store.SQLiteHelper", return_value=fake):
        yield MemoryStore(db_config=MIN_DB_CONFIG)


def test_embed_dim_accessor_mirrors_constructor() -> None:
    assert MemoryStore(embed_dim=768, db_config=MIN_DB_CONFIG).embed_dim == 768
    assert MemoryStore(db_config=MIN_DB_CONFIG).embed_dim is None


# ── iter_events() ─────────────────────────────────────────────────────────────


def _insert_timed_event(
    db_conn: sqlite3.Connection,
    event_id: str,
    *,
    event_time: str,
    repository: str = "repo-a",
    branch: str = "main",
) -> None:
    """Insert one row with an explicit event_time, so batch boundaries are testable."""
    db_conn.execute(
        "INSERT INTO episodic_events (event_id, event_type, content, repository,"
        " branch, event_time) VALUES (?,?,?,?,?,?)",
        (event_id, "failure", f"content {event_id}", repository, branch, event_time),
    )
    db_conn.commit()


class TestIterEvents:
    """iter_events walks the whole scope in ordered batches, independent of a limit (REQ-001)."""

    def test_batch_boundary_covers_every_row(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        for i in range(25):
            _insert_timed_event(
                db_conn, f"ev-{i:02d}", event_time=f"2026-01-01T00:{i:02d}:00"
            )
        events = list(store.iter_events("repo-a", "main", batch_size=10))
        assert [e.event_id for e in events] == [
            f"ev-{i:02d}" for i in range(24, -1, -1)
        ]
        # The walk is not bounded: a batch size of 10 still returns all 25 rows.
        assert len(events) == 25

    def test_repository_and_branch_are_hard_filters(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        """An event from another repository or branch is not returned, and the retired permissive
        empty-value fallback is not part of the canonical read."""
        _insert_timed_event(db_conn, "ev-keep", event_time="2026-01-01T00:00:00")
        _insert_timed_event(
            db_conn,
            "ev-other-repo",
            event_time="2026-01-01T00:01:00",
            repository="repo-b",
        )
        _insert_timed_event(
            db_conn,
            "ev-other-branch",
            event_time="2026-01-01T00:02:00",
            branch="release",
        )
        _insert_timed_event(
            db_conn,
            "ev-unscoped",
            event_time="2026-01-01T00:03:00",
            repository="",
            branch="",
        )
        events = list(store.iter_events("repo-a", "main"))
        assert [e.event_id for e in events] == ["ev-keep"]
        assert isinstance(events[0], EpisodicEvent)
        assert events[0].event_type is EventType.FAILURE

    def test_empty_scope_yields_nothing(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        """A scope with no rows ends the walk on the first batch instead of looping."""
        assert list(store.iter_events("repo-a", "main", batch_size=10)) == []

    def test_scope_isolation(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        for i in range(5):
            _insert_timed_event(
                db_conn, f"ev-{i}", event_time=f"2026-01-01T00:{i:02d}:00"
            )
        _insert_timed_event(
            db_conn,
            "ev-other-repo",
            event_time="2026-01-01T00:30:00",
            repository="repo-b",
        )
        _insert_timed_event(
            db_conn,
            "ev-other-branch",
            event_time="2026-01-01T00:31:00",
            branch="release",
        )
        ids = {e.event_id for e in store.iter_events("repo-a", "main", batch_size=2)}
        assert ids == {f"ev-{i}" for i in range(5)}

    def test_duplicate_event_time_cursor_never_skips_or_repeats(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        for i in range(12):
            _insert_timed_event(
                db_conn, f"ev-{i:02d}", event_time="2026-01-01T12:00:00"
            )
        events = list(store.iter_events("repo-a", "main", batch_size=5))
        assert [e.event_id for e in events] == [
            f"ev-{i:02d}" for i in range(11, -1, -1)
        ]
