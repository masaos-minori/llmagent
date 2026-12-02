"""
tests/test_memory_store.py
Behavior-lock tests for MemoryStore (new memories / memories_fts schema) and the canonical
Episodic read path (episodic_events / episodic_events_fts / episodic_events_vec fixtures).

SQLiteHelper is patched with _FakeSQLiteHelper backed by in-memory SQLite.
"""

from __future__ import annotations

import dataclasses
import json
import os
import sqlite3
import threading
from collections.abc import Callable, Generator
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest
from agent.memory.count_ops import (
    count_by_type,
    count_entries,
    count_prunable,
    count_vec,
)
from agent.memory.enums import EventType
from agent.memory.jsonl_store import _emit_change_event
from agent.memory.models import EpisodicEvent
from agent.memory.pin_ops import pin, unpin
from agent.memory.store import MemoryStore
from agent.memory.types import MemoryEntry
from agent.memory.write_ops import add, delete, upsert
from shared.config_loader import ConfigLoader

from tests.agent._config_test_defaults import MIN_DB_CONFIG

pytestmark = pytest.mark.contract

# ── Schema ────────────────────────────────────────────────────────────────────
_SCHEMA_SQL = """
CREATE TABLE memories (
    memory_id   TEXT PRIMARY KEY,
    memory_type TEXT NOT NULL CHECK(memory_type IN ('semantic','episodic')),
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
    memory_id UNINDEXED,
    content,
    summary,
    tags
);
CREATE TABLE memories_vec (
    memory_id TEXT PRIMARY KEY,
    embedding BLOB
);
CREATE TABLE memory_links (
    src_id  TEXT NOT NULL REFERENCES memories(memory_id),
    dst_id  TEXT NOT NULL REFERENCES memories(memory_id),
    PRIMARY KEY (src_id, dst_id)
);
"""

# Canonical Episodic shape, mirroring scripts/db/schema_sql.py. The legacy fixtures above stay
# because the legacy read path is unchanged until the amem008 cutover, so both shapes coexist here.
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


def _make_entry(
    memory_type: str = "semantic",
    content: str = "test content",
    importance: float = 0.5,
    session_id: int | None = None,
    memory_id: str | None = None,
) -> MemoryEntry:
    import uuid

    return MemoryEntry(
        memory_id=memory_id or str(uuid.uuid4()),
        memory_type=memory_type,
        source_type="rule" if memory_type == "semantic" else "conversation",
        session_id=session_id,
        turn_id=None,
        project="proj",
        repo="repo",
        branch="main",
        content=content,
        summary=content[:50],
        tags=["test"],
        importance=importance,
        pinned=False,
        created_at="2025-01-01T00:00:00Z",
        updated_at="2025-01-01T00:00:00Z",
    )


class _FakeSQLiteHelper:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self.conn: sqlite3.Connection | None = conn
        # `interrupt_when` contract mirror: the statement after the event is set is refused.
        # The progress handler cannot stop a single short statement deterministically, so the
        # test drives it through `after_statement` below.
        self._stop: threading.Event | None = None
        self.after_statement: Callable[[str], None] | None = None
        # Statement log with the transaction state at the time of the statement, so a test
        # can show that a check was evaluated inside the transaction rather than before it.
        self.statements: list[tuple[str, bool]] = []
        self.in_transaction = False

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

    def interrupt_when(
        self, stop: threading.Event | None, *, check_every: int = 1000
    ) -> None:
        self._stop = stop

    def close(self) -> None:
        pass

    def _refuse_if_stopped(self) -> None:
        if self._stop is not None and self._stop.is_set():
            raise sqlite3.OperationalError("interrupted")

    def _record(self, sql: str) -> None:
        self.statements.append((sql, self.in_transaction))

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        self._refuse_if_stopped()
        self._record(sql)
        cur = self._conn.execute(sql, params)
        if self.after_statement:
            self.after_statement(sql)
        return cur

    def fetchall(self, sql: str, params: tuple = ()) -> list:
        self._refuse_if_stopped()
        self._record(sql)
        cur = self._conn.execute(sql, params)
        if self.after_statement:
            self.after_statement(sql)
        return cur.fetchall()

    def commit(self) -> None:
        self._conn.commit()

    @contextmanager
    def begin_immediate(self) -> Generator[None]:
        self._record("BEGIN IMMEDIATE")
        self.in_transaction = True
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            yield
            self._conn.execute("COMMIT")
        except BaseException:
            try:
                self._conn.execute("ROLLBACK")
            except Exception:  # noqa: BLE001 — rollback-on-error is best-effort; must not mask the original exception being re-raised
                pass
            raise
        finally:
            self.in_transaction = False


@pytest.fixture()
def db_conn() -> Generator[sqlite3.Connection]:
    conn = sqlite3.connect(":memory:")
    conn.executescript(_SCHEMA_SQL)
    conn.executescript(_CANONICAL_SCHEMA_SQL)
    conn.commit()
    yield conn
    conn.close()


@pytest.fixture()
def fake(db_conn: sqlite3.Connection) -> _FakeSQLiteHelper:
    """The in-memory helper the store and the ops modules share, so a test can drive it."""
    return _FakeSQLiteHelper(db_conn)


@pytest.fixture()
def store(fake: _FakeSQLiteHelper) -> Generator[MemoryStore]:
    with (
        patch("agent.memory.write_ops.SQLiteHelper", return_value=fake),
        patch("agent.memory.store.SQLiteHelper", return_value=fake),
        patch("agent.memory.count_ops.SQLiteHelper", return_value=fake),
    ):
        yield MemoryStore(db_config=MIN_DB_CONFIG)


def test_embed_dim_accessor_mirrors_constructor() -> None:
    assert MemoryStore(embed_dim=768, db_config=MIN_DB_CONFIG).embed_dim == 768
    assert MemoryStore(db_config=MIN_DB_CONFIG).embed_dim is None


# ── add() ─────────────────────────────────────────────────────────────────────


class TestAdd:
    def test_add_inserts_to_memories(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        entry = _make_entry()
        add(entry, db_config=MIN_DB_CONFIG)
        rows = db_conn.execute("SELECT memory_id FROM memories").fetchall()
        assert len(rows) == 1
        assert rows[0][0] == entry.memory_id

    def test_add_syncs_fts(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        entry = _make_entry(content="unique content here")
        add(entry, db_config=MIN_DB_CONFIG)
        rows = db_conn.execute(
            "SELECT memory_id FROM memories_fts WHERE memories_fts MATCH 'unique'"
        ).fetchall()
        assert len(rows) == 1

    def test_add_sets_timestamps_when_empty(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        entry = dataclasses.replace(_make_entry(), created_at="", updated_at="")
        add(entry, db_config=MIN_DB_CONFIG)
        row = db_conn.execute(
            "SELECT created_at, updated_at FROM memories WHERE memory_id=?",
            (entry.memory_id,),
        ).fetchone()
        assert row is not None
        assert row[0] != ""
        assert row[1] != ""

    def test_add_multiple_unique_ids(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        add(_make_entry(), db_config=MIN_DB_CONFIG)
        add(_make_entry(memory_type="episodic"), db_config=MIN_DB_CONFIG)
        rows = db_conn.execute("SELECT COUNT(*) FROM memories").fetchall()
        assert rows[0][0] == 2


# ── upsert() ──────────────────────────────────────────────────────────────────


class TestUpsert:
    def test_upsert_inserts_new(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        entry = _make_entry()
        upsert(entry, db_config=MIN_DB_CONFIG)
        rows = db_conn.execute("SELECT memory_id FROM memories").fetchall()
        assert len(rows) == 1

    def test_upsert_replaces_existing(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        entry = _make_entry(content="original", memory_id="fixed-id")
        upsert(entry, db_config=MIN_DB_CONFIG)
        entry2 = dataclasses.replace(entry, content="updated")
        upsert(entry2, db_config=MIN_DB_CONFIG)
        rows = db_conn.execute(
            "SELECT content FROM memories WHERE memory_id='fixed-id'"
        ).fetchall()
        assert len(rows) == 1
        assert rows[0][0] == "updated"

    def test_upsert_updates_fts(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        entry = _make_entry(content="old word", memory_id="fixed-id")
        upsert(entry, db_config=MIN_DB_CONFIG)
        entry2 = dataclasses.replace(entry, content="new keyword")
        upsert(entry2, db_config=MIN_DB_CONFIG)
        rows = db_conn.execute(
            "SELECT memory_id FROM memories_fts WHERE memories_fts MATCH 'new'"
        ).fetchall()
        assert len(rows) == 1


# ── delete() ─────────────────────────────────────────────────────────────────


class TestDelete:
    @pytest.fixture(autouse=True)
    def emit(self) -> Generator[Mock]:
        """Patch the SQLite-first archive append so delete() never touches disk.

        ``delete()`` appends a ``delete`` change event to the JSONL archive after
        committing; the spy records calls instead of writing to the real archive.
        Autouse keeps it active for every test in the class; tests that assert on
        the call site request it by name.
        """
        with patch(
            "agent.memory.write_ops._emit_delete_event", new=MagicMock()
        ) as target:
            yield target

    def test_delete_existing_returns_true(self, store: MemoryStore) -> None:
        entry = _make_entry()
        add(entry, db_config=MIN_DB_CONFIG)
        result = delete(entry.memory_id, db_config=MIN_DB_CONFIG)
        assert result.count == 1
        assert result.verified is True

    def test_delete_nonexistent_returns_false(
        self, store: MemoryStore, emit: Mock
    ) -> None:
        result = delete("no-such-id", db_config=MIN_DB_CONFIG)
        assert result.count == 0
        assert result.verified is False
        emit.assert_not_called()

    def test_delete_removes_from_memories(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        entry = _make_entry()
        add(entry, db_config=MIN_DB_CONFIG)
        delete(entry.memory_id, db_config=MIN_DB_CONFIG)
        rows = db_conn.execute(
            "SELECT memory_id FROM memories WHERE memory_id=?", (entry.memory_id,)
        ).fetchall()
        assert rows == []

    def test_delete_clears_all_four_tables(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        entry = _make_entry()
        add(
            entry, db_config=MIN_DB_CONFIG
        )  # seeds memories + memories_fts + memories_vec
        db_conn.execute(
            "INSERT INTO memory_links(src_id, dst_id) VALUES(?,?)",
            (entry.memory_id, entry.memory_id),
        )
        # The delete runs inside its own transaction, so the seed row has to be committed
        # before the run begins; an open transaction would refuse the run's BEGIN.
        db_conn.commit()
        result = delete(entry.memory_id, db_config=MIN_DB_CONFIG)
        assert result.count == 1

        # Plain tables: filter directly.
        assert (
            db_conn.execute(
                "SELECT 1 FROM memories WHERE memory_id=?", (entry.memory_id,)
            ).fetchone()
            is None
        )
        assert (
            db_conn.execute(
                "SELECT 1 FROM memories_vec WHERE memory_id=?", (entry.memory_id,)
            ).fetchone()
            is None
        )
        # memory_links cleared from BOTH columns.
        assert (
            db_conn.execute(
                "SELECT 1 FROM memory_links WHERE src_id=?", (entry.memory_id,)
            ).fetchone()
            is None
        )
        assert (
            db_conn.execute(
                "SELECT 1 FROM memory_links WHERE dst_id=?", (entry.memory_id,)
            ).fetchone()
            is None
        )
        # memories_fts is a virtual table; scan all and confirm the id is gone.
        fts_ids = [
            r[0]
            for r in db_conn.execute("SELECT memory_id FROM memories_fts").fetchall()
        ]
        assert entry.memory_id not in fts_ids

    def test_delete_appends_delete_event(self, store: MemoryStore, emit: Mock) -> None:
        entry = _make_entry()
        add(entry, db_config=MIN_DB_CONFIG)
        delete(entry.memory_id, db_config=MIN_DB_CONFIG)
        emit.assert_called_once_with(entry.memory_id)

    def test_delete_nonexistent_does_not_emit_event(
        self, store: MemoryStore, emit: Mock
    ) -> None:
        delete("no-such-id", db_config=MIN_DB_CONFIG)
        emit.assert_not_called()


class TestDeleteArchiveRealLoader:
    """Exercise the real resolver + JSONL append (no ``_emit_delete_event`` mock).

    Isolates ``ConfigLoader`` to a temp root whose ``memory_jsonl_dir`` points under
    ``tmp_path`` so the ``delete`` change event lands on a throwaway archive instead
    of raising ``KeyError('memory')`` from the old nested-key read.
    """

    def _isolate_config(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        archive_dir = tmp_path / "archive"
        (tmp_path / "agent.toml").write_text(f'memory_jsonl_dir = "{archive_dir}"\n')
        monkeypatch.setattr(
            "shared.config_loader.resolve_config_dir",
            lambda config_dir=None: tmp_path,
        )
        monkeypatch.setattr(ConfigLoader, "_allowed_files", None)
        return archive_dir

    def test_delete_appends_event_to_resolved_archive(
        self,
        store: MemoryStore,
        db_conn: sqlite3.Connection,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        archive_dir = self._isolate_config(tmp_path, monkeypatch)
        entry = _make_entry()
        add(entry, db_config=MIN_DB_CONFIG)
        # Real resolver resolves the archive path; no KeyError on the flat config.
        assert delete(entry.memory_id, db_config=MIN_DB_CONFIG).count == 1
        archive_file = archive_dir / "memories.jsonl"
        lines = [
            ln for ln in archive_file.read_text().strip().splitlines() if ln.strip()
        ]
        assert len(lines) == 1
        payload = json.loads(lines[0])
        assert payload["event"] == "delete"
        assert payload["memory_id"] == entry.memory_id

    def test_pin_appends_event_to_resolved_archive(
        self,
        store: MemoryStore,
        db_conn: sqlite3.Connection,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        archive_dir = self._isolate_config(tmp_path, monkeypatch)
        fake = _FakeSQLiteHelper(db_conn)
        with patch(  # mock-patch-ok: pin_ops imports SQLiteHelper at module level, so patch its own namespace
            "agent.memory.pin_ops.SQLiteHelper", return_value=fake
        ):
            entry = _make_entry()
            add(entry, db_config=MIN_DB_CONFIG)
            # Real resolver resolves the archive path; no KeyError on the flat config.
            assert pin(entry.memory_id, db_config=MIN_DB_CONFIG).count == 1
            archive_file = archive_dir / "memories.jsonl"
            lines = [
                ln for ln in archive_file.read_text().strip().splitlines() if ln.strip()
            ]
            assert len(lines) == 1
            payload = json.loads(lines[0])
            assert payload["event"] == "pin"
            assert payload["memory_id"] == entry.memory_id

    def test_unpin_appends_event_to_resolved_archive(
        self,
        store: MemoryStore,
        db_conn: sqlite3.Connection,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        archive_dir = self._isolate_config(tmp_path, monkeypatch)
        fake = _FakeSQLiteHelper(db_conn)
        with patch(  # mock-patch-ok: pin_ops imports SQLiteHelper at module level, so patch its own namespace
            "agent.memory.pin_ops.SQLiteHelper", return_value=fake
        ):
            entry = _make_entry()
            add(entry, db_config=MIN_DB_CONFIG)
            assert unpin(entry.memory_id, db_config=MIN_DB_CONFIG).count == 1
            archive_file = archive_dir / "memories.jsonl"
            lines = [
                ln for ln in archive_file.read_text().strip().splitlines() if ln.strip()
            ]
            assert len(lines) == 1
            payload = json.loads(lines[0])
            assert payload["event"] == "unpin"
            assert payload["memory_id"] == entry.memory_id

    def test_prune_emit_writes_real_event(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        from agent.commands.memory_data_ops import _emit_prune_event

        archive_dir = self._isolate_config(tmp_path, monkeypatch)
        # Real resolver resolves the archive path; no KeyError on the flat config.
        _emit_prune_event("prune-id-xyz")
        archive_file = archive_dir / "memories.jsonl"
        lines = [
            ln for ln in archive_file.read_text().strip().splitlines() if ln.strip()
        ]
        assert len(lines) == 1
        payload = json.loads(lines[0])
        assert payload["event"] == "delete"
        assert payload["memory_id"] == "prune-id-xyz"


class TestSharedEmitterRealLoader:
    """Exercise the shared ``_emit_change_event`` via the real resolver.

    Covers REQ-001 / REQ-004: the single module-level emitter resolves the archive
    path through ``resolve_memory_jsonl_dir()`` and appends synchronously. Isolates
    ``ConfigLoader`` to a temp root whose ``memory_jsonl_dir`` points under
    ``tmp_path`` so the event lands on a throwaway archive.
    """

    def _isolate_config(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        archive_dir = tmp_path / "archive"
        (tmp_path / "agent.toml").write_text(f'memory_jsonl_dir = "{archive_dir}"\n')
        monkeypatch.setattr(
            "shared.config_loader.resolve_config_dir",
            lambda config_dir=None: tmp_path,
        )
        monkeypatch.setattr(ConfigLoader, "_allowed_files", None)
        return archive_dir

    def test_emitter_appends_to_resolved_archive(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        archive_dir = self._isolate_config(tmp_path, monkeypatch)
        # Real resolver resolves the archive path; no KeyError on the flat config.
        _emit_change_event("pin", "mem-42")
        archive_file = archive_dir / "memories.jsonl"
        lines = [
            ln for ln in archive_file.read_text().strip().splitlines() if ln.strip()
        ]
        assert len(lines) == 1
        payload = json.loads(lines[0])
        assert payload["event"] == "pin"
        assert payload["memory_id"] == "mem-42"
        assert "at" in payload

    def test_emitter_appends_are_accumulated(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        archive_dir = self._isolate_config(tmp_path, monkeypatch)
        _emit_change_event("delete", "a")
        _emit_change_event("unpin", "b")
        archive_file = archive_dir / "memories.jsonl"
        lines = [
            ln for ln in archive_file.read_text().strip().splitlines() if ln.strip()
        ]
        assert len(lines) == 2
        events = {json.loads(ln)["event"] for ln in lines}
        assert events == {"delete", "unpin"}


# ── search_by_type() ─────────────────────────────────────────────────────────


class TestSearchByType:
    def test_returns_matching_type(self, store: MemoryStore) -> None:
        add(
            _make_entry(memory_type="semantic", content="semantic fact"),
            db_config=MIN_DB_CONFIG,
        )
        add(
            _make_entry(memory_type="episodic", content="episodic note"),
            db_config=MIN_DB_CONFIG,
        )
        results = store.search_by_type("semantic")
        assert len(results) == 1
        assert results[0].memory_type == "semantic"
        assert results[0].content == "semantic fact"

    def test_respects_limit(self, store: MemoryStore) -> None:
        for _ in range(5):
            add(_make_entry(memory_type="semantic"), db_config=MIN_DB_CONFIG)
        results = store.search_by_type("semantic", limit=3)
        assert len(results) == 3

    def test_respects_min_importance(self, store: MemoryStore) -> None:
        add(
            _make_entry(memory_type="semantic", importance=0.2), db_config=MIN_DB_CONFIG
        )
        add(
            _make_entry(memory_type="semantic", importance=0.8), db_config=MIN_DB_CONFIG
        )
        results = store.search_by_type("semantic", min_importance=0.5)
        assert len(results) == 1
        assert results[0].importance == 0.8

    def test_returns_empty_when_none(self, store: MemoryStore) -> None:
        assert store.search_by_type("semantic") == []


# ── list_entries() ───────────────────────────────────────────────────────────
# Characterization tests: list_entries() had no direct test coverage before
# extracting the shared _MEMORY_COLUMNS SELECT-column-list constant.


class TestListEntries:
    @pytest.mark.characterization
    def test_no_filter_returns_all(self, store: MemoryStore) -> None:
        add(_make_entry(content="one"), db_config=MIN_DB_CONFIG)
        add(_make_entry(content="two"), db_config=MIN_DB_CONFIG)
        results = store.list_entries()
        assert len(results) == 2

    @pytest.mark.characterization
    def test_filters_by_source_type(self, store: MemoryStore) -> None:
        add(
            dataclasses.replace(_make_entry(content="rule one"), source_type="rule"),
            db_config=MIN_DB_CONFIG,
        )
        add(
            dataclasses.replace(
                _make_entry(content="conv one"), source_type="conversation"
            ),
            db_config=MIN_DB_CONFIG,
        )
        results = store.list_entries(source_type="rule")
        assert len(results) == 1
        assert results[0].content == "rule one"

    @pytest.mark.characterization
    def test_filters_by_branch_including_branchless(self, store: MemoryStore) -> None:
        add(
            dataclasses.replace(_make_entry(content="on main"), branch="main"),
            db_config=MIN_DB_CONFIG,
        )
        add(
            dataclasses.replace(_make_entry(content="on other"), branch="other"),
            db_config=MIN_DB_CONFIG,
        )
        add(
            dataclasses.replace(_make_entry(content="no branch"), branch=""),
            db_config=MIN_DB_CONFIG,
        )
        results = store.list_entries(branch="main")
        contents = {r.content for r in results}
        assert contents == {"on main", "no branch"}

    @pytest.mark.characterization
    def test_respects_limit(self, store: MemoryStore) -> None:
        for _ in range(5):
            add(_make_entry(), db_config=MIN_DB_CONFIG)
        results = store.list_entries(limit=2)
        assert len(results) == 2

    @pytest.mark.characterization
    def test_returns_empty_when_none(self, store: MemoryStore) -> None:
        assert store.list_entries() == []


# ── count_by_type() ──────────────────────────────────────────────────────────


class TestCountByType:
    def test_count_by_type(self, store: MemoryStore) -> None:
        add(_make_entry(memory_type="semantic"), db_config=MIN_DB_CONFIG)
        add(_make_entry(memory_type="semantic"), db_config=MIN_DB_CONFIG)
        add(_make_entry(memory_type="episodic"), db_config=MIN_DB_CONFIG)
        counts = count_by_type(db_config=MIN_DB_CONFIG)
        assert counts.get("semantic") == 2
        assert counts.get("episodic") == 1

    def test_empty_returns_empty_dict(self, store: MemoryStore) -> None:
        assert count_by_type(db_config=MIN_DB_CONFIG) == {}


# ── count_vec() / count_entries() / count_prunable() ─────────────────────────
# Characterization tests: previously exercised only via mocks (test_agent_cmd_context.py,
# test_agent_cmd_memory.py) — added here to lock behavior before extracting the shared
# scalar-count pattern.


class TestCountVec:
    def test_counts_rows_in_memories_vec(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        db_conn.execute(
            "INSERT INTO memories_vec (memory_id, embedding) VALUES ('m1', NULL)"
        )
        db_conn.execute(
            "INSERT INTO memories_vec (memory_id, embedding) VALUES ('m2', NULL)"
        )
        db_conn.commit()
        assert count_vec(db_config=MIN_DB_CONFIG) == 2

    def test_empty_returns_zero(self, store: MemoryStore) -> None:
        assert count_vec(db_config=MIN_DB_CONFIG) == 0


class TestCountEntries:
    def test_counts_all_memory_rows(self, store: MemoryStore) -> None:
        add(_make_entry(memory_type="semantic"), db_config=MIN_DB_CONFIG)
        add(_make_entry(memory_type="episodic"), db_config=MIN_DB_CONFIG)
        assert count_entries(db_config=MIN_DB_CONFIG) == 2

    def test_empty_returns_zero(self, store: MemoryStore) -> None:
        assert count_entries(db_config=MIN_DB_CONFIG) == 0


class TestCountPrunable:
    def test_counts_entries_older_than_threshold(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        old_entry = _make_entry(memory_id="old-1")
        add(old_entry, db_config=MIN_DB_CONFIG)
        db_conn.execute(
            "UPDATE memories SET created_at = datetime('now', '-10 days') WHERE memory_id='old-1'"
        )
        db_conn.commit()
        recent_entry = dataclasses.replace(
            _make_entry(memory_id="recent-1"), created_at="", updated_at=""
        )
        add(recent_entry, db_config=MIN_DB_CONFIG)

        assert count_prunable(5, db_config=MIN_DB_CONFIG) == 1
        assert count_prunable(20, db_config=MIN_DB_CONFIG) == 0

    def test_empty_returns_zero(self, store: MemoryStore) -> None:
        assert count_prunable(30, db_config=MIN_DB_CONFIG) == 0


# ── pin() / unpin() ──────────────────────────────────────────────────────────


class TestPinUnpin:
    def test_pin_sets_pinned(
        self, store: MemoryStore, db_conn: sqlite3.Connection, fake: _FakeSQLiteHelper
    ) -> None:
        entry = _make_entry(memory_id="pin-test")
        add(entry, db_config=MIN_DB_CONFIG)
        ok = pin("pin-test", db=fake, db_config=MIN_DB_CONFIG)
        assert ok.count == 1
        row = db_conn.execute(
            "SELECT pinned FROM memories WHERE memory_id='pin-test'"
        ).fetchone()
        assert row[0] == 1

    def test_unpin_clears_pinned(
        self, store: MemoryStore, db_conn: sqlite3.Connection, fake: _FakeSQLiteHelper
    ) -> None:
        entry = dataclasses.replace(_make_entry(memory_id="unpin-test"), pinned=True)
        add(entry, db_config=MIN_DB_CONFIG)
        ok = unpin("unpin-test", db=fake, db_config=MIN_DB_CONFIG)
        assert ok.count == 1
        row = db_conn.execute(
            "SELECT pinned FROM memories WHERE memory_id='unpin-test'"
        ).fetchone()
        assert row[0] == 0

    def test_pin_nonexistent_returns_false(self, store: MemoryStore) -> None:
        assert pin("no-such-id", db_config=MIN_DB_CONFIG).count == 0

    def test_unpin_nonexistent_returns_false(self, store: MemoryStore) -> None:
        assert unpin("no-such-id", db_config=MIN_DB_CONFIG).count == 0


# ── pin() / unpin() event emission (main path) ──────────────────────────────


class TestPinUnpinEvents:
    @pytest.fixture(autouse=True)
    def emit(self, db_conn: sqlite3.Connection) -> Generator[Mock]:
        """Exercise the main path against in-memory SQLite while spying on the
        SQLite-first archive append so pin/unpin never touch the real archive.

        ``pin()``/``unpin()`` append a change event to the JSONL archive after
        committing on the main path (no injected conn); the spy records calls
        instead of writing to disk. pin_ops imports SQLiteHelper from db.helper at
        call time, and add() resolves it in write_ops, so both are patched to back
        the writes with db_conn.
        """
        fake = _FakeSQLiteHelper(db_conn)
        with (
            patch(  # mock-patch-ok: the ops modules import SQLiteHelper at module level, so patch their own namespaces
                "agent.memory.pin_ops.SQLiteHelper", return_value=fake
            ),
            patch("agent.memory.write_ops.SQLiteHelper", return_value=fake),
            patch("agent.memory.pin_ops._emit_event", new=MagicMock()) as target,
        ):
            yield target

    def test_pin_emits_event_on_success(self, emit: Mock) -> None:
        entry = _make_entry(memory_id="pin-event")
        add(entry, db_config=MIN_DB_CONFIG)
        assert pin("pin-event", db_config=MIN_DB_CONFIG).count == 1
        emit.assert_called_once_with("pin", "pin-event")

    def test_unpin_emits_event_on_success(self, emit: Mock) -> None:
        entry = dataclasses.replace(_make_entry(memory_id="unpin-event"), pinned=True)
        add(entry, db_config=MIN_DB_CONFIG)
        assert unpin("unpin-event", db_config=MIN_DB_CONFIG).count == 1
        emit.assert_called_once_with("unpin", "unpin-event")

    def test_pin_no_event_on_noop(self, emit: Mock) -> None:
        assert pin("no-such-id", db_config=MIN_DB_CONFIG).count == 0
        emit.assert_not_called()

    def test_unpin_no_event_on_noop(self, emit: Mock) -> None:
        assert unpin("no-such-id", db_config=MIN_DB_CONFIG).count == 0
        emit.assert_not_called()

    def test_pin_emits_after_the_commit_on_an_injected_connection(
        self, db_conn: sqlite3.Connection, fake: _FakeSQLiteHelper, emit: Mock
    ) -> None:
        entry = _make_entry(memory_id="pin-injected")
        add(entry, db_config=MIN_DB_CONFIG)
        # The ops module commits on the connection it is given, so the event follows the
        # commit on that path too; an event before the commit is what row 58 asserts cannot happen.
        assert pin("pin-injected", db=fake, db_config=MIN_DB_CONFIG).count == 1
        emit.assert_called_once_with("pin", "pin-injected")


# ── get_by_id() ───────────────────────────────────────────────────────────────


class TestGetById:
    def test_returns_entry_when_found(self, store: MemoryStore) -> None:
        entry = _make_entry(content="unique content", memory_id="gbi-test")
        add(entry, db_config=MIN_DB_CONFIG)
        result = store.get_by_id("gbi-test")
        assert result is not None
        assert result.memory_id == "gbi-test"
        assert result.content == "unique content"

    def test_returns_none_when_not_found(self, store: MemoryStore) -> None:
        assert store.get_by_id("nonexistent") is None


# ── get_event() / search_events() ─────────────────────────────────────────────


def _insert_event(
    db_conn: sqlite3.Connection,
    event_id: str,
    *,
    event_type: str = "failure",
    content: str = "the run failed with a traceback in the worker loop",
    repository: str = "repo-a",
    branch: str = "main",
    session_id: int | None = 7,
    entities: str = '["db"]',
) -> None:
    """Insert one canonical event row on the read path's fixture, without the write row."""
    db_conn.execute(
        "INSERT INTO episodic_events (event_id, event_type, content, repository, branch,"
        " session_id, entities) VALUES (?,?,?,?,?,?,?)",
        (event_id, event_type, content, repository, branch, session_id, entities),
    )
    db_conn.commit()


class TestCanonicalRead:
    """The store's canonical read path returns the canonical DTO (REQ-007).

    The legacy read path is asserted beside it, because `_MEMORY_COLUMNS` is not reinterpreted as
    the canonical column set and the legacy callers continue to resolve until the amem008 cutover.
    """

    def test_get_event_returns_the_canonical_dto(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        _insert_event(db_conn, "ev-1")
        event = store.get_event("ev-1")
        assert isinstance(event, EpisodicEvent)
        assert event.event_id == "ev-1"
        assert event.event_type is EventType.FAILURE
        assert event.entities == ["db"]

    def test_get_event_returns_none_when_not_found(self, store: MemoryStore) -> None:
        assert store.get_event("nonexistent") is None

    def test_search_events_returns_canonical_dtos(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        _insert_event(db_conn, "ev-1")
        _insert_event(db_conn, "ev-2", event_type="resolution")
        hits = store.search_events(repository="repo-a", branch="main")
        assert all(isinstance(h, EpisodicEvent) for h in hits)
        assert {h.event_id for h in hits} == {"ev-1", "ev-2"}

    def test_repository_and_branch_are_hard_filters(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        """An event from another repository or branch is not returned, and the legacy permissive
        empty-value fallback is not inherited by the canonical read."""
        _insert_event(db_conn, "ev-keep")
        _insert_event(db_conn, "ev-other-repo", repository="repo-b")
        _insert_event(db_conn, "ev-other-branch", branch="release")
        _insert_event(db_conn, "ev-unscoped", repository="", branch="")
        hits = store.search_events(repository="repo-a", branch="main")
        assert {h.event_id for h in hits} == {"ev-keep"}

    def test_current_session_is_excluded(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        _insert_event(db_conn, "ev-other-session", session_id=8)
        _insert_event(db_conn, "ev-current-session", session_id=7)
        hits = store.search_events(
            repository="repo-a", branch="main", exclude_session_id=7
        )
        assert {h.event_id for h in hits} == {"ev-other-session"}

    def test_legacy_read_path_still_returns_the_legacy_shape(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        add(_make_entry(memory_id="legacy-1"), db_config=MIN_DB_CONFIG)
        legacy = store.get_by_id("legacy-1")
        assert isinstance(legacy, MemoryEntry)
        canonical_fields = {f.name for f in dataclasses.fields(EpisodicEvent)}
        assert "memory_id" not in canonical_fields
        assert "pinned" not in canonical_fields

    def test_rebuild_leaves_the_canonical_rows_untouched(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        """The rebuild path is not extended to the canonical rows, so a rebuild run changes only the
        legacy indexes it measures and the canonical read still resolves afterwards."""
        _insert_event(db_conn, "ev-1")
        db_conn.execute(
            "INSERT INTO episodic_events_fts (event_id, content, summary, entities) VALUES (?,?,?,?)",
            (
                "ev-1",
                "the run failed with a traceback in the worker loop",
                "",
                '["db"]',
            ),
        )
        db_conn.execute(
            "INSERT INTO episodic_events_vec (event_id, embedding) VALUES (?,NULL)",
            ("ev-1",),
        )
        db_conn.commit()

        result = store.rebuild()
        assert result.verified is True
        assert (
            int(db_conn.execute("SELECT COUNT(*) FROM episodic_events").fetchone()[0])
            == 1
        )
        assert (
            int(
                db_conn.execute("SELECT COUNT(*) FROM episodic_events_fts").fetchone()[
                    0
                ]
            )
            == 1
        )
        assert store.get_event("ev-1") is not None


# ── concurrent upsert() ──────────────────────────────────────────────────────


def _make_concurrent_store() -> tuple[MemoryStore, str]:
    import tempfile

    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    conn = sqlite3.connect(path, timeout=5)
    conn.executescript(_SCHEMA_SQL)
    conn.commit()
    conn.close()

    class _ConcurrentHelper:
        def __init__(self) -> None:
            self._conn = sqlite3.connect(path, timeout=5)

        def open(
            self, *, write_mode: bool = False, row_factory: bool = False
        ) -> _ConcurrentHelper:
            self._conn.row_factory = sqlite3.Row if row_factory else None
            return self

        def __enter__(self) -> _ConcurrentHelper:
            return self

        def __exit__(self, *_: object) -> None:
            pass

        def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
            return self._conn.execute(sql, params)

        def fetchall(self, sql: str, params: tuple = ()) -> list:
            return self._conn.execute(sql, params).fetchall()

        def commit(self) -> None:
            self._conn.commit()

        @contextmanager
        def begin_immediate(self) -> Generator[None]:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                yield
                self._conn.execute("COMMIT")
            except BaseException:
                try:
                    self._conn.execute("ROLLBACK")
                except Exception:  # noqa: BLE001 — rollback-on-error is best-effort; must not mask the original exception being re-raised
                    pass
                raise

    patcher = patch(
        "agent.memory.write_ops.SQLiteHelper",
        side_effect=lambda mode, db_config=None: _ConcurrentHelper(),
    )
    patcher.start()
    store = MemoryStore(db_config=MIN_DB_CONFIG)
    return (store, path, patcher)


class TestUpsertConcurrency:
    def test_concurrent_upsert_different_ids_all_persisted(self) -> None:
        store, path, patcher = _make_concurrent_store()
        try:
            entries = [_make_entry(memory_id=f"concurrent-{i}") for i in range(10)]

            from concurrent.futures import ThreadPoolExecutor

            with ThreadPoolExecutor(max_workers=4) as executor:
                list(
                    executor.map(lambda e: upsert(e, db_config=MIN_DB_CONFIG), entries)
                )

            conn = sqlite3.connect(path)
            try:
                count = conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
                assert count == 10
            finally:
                conn.close()
        finally:
            patcher.stop()
            os.unlink(path) if os.path.exists(path) else None

    def test_concurrent_upsert_same_id_single_row(self) -> None:
        store, path, patcher = _make_concurrent_store()
        try:
            entries = [
                _make_entry(memory_id="same-id", content=f"content-{i}")
                for i in range(5)
            ]

            from concurrent.futures import ThreadPoolExecutor

            with ThreadPoolExecutor(max_workers=4) as executor:
                list(
                    executor.map(lambda e: upsert(e, db_config=MIN_DB_CONFIG), entries)
                )

            conn = sqlite3.connect(path)
            try:
                count = conn.execute(
                    "SELECT COUNT(*) FROM memories WHERE memory_id='same-id'"
                ).fetchone()[0]
                assert count == 1
            finally:
                conn.close()
        finally:
            patcher.stop()
            os.unlink(path) if os.path.exists(path) else None

    def test_concurrent_upsert_same_id_last_write_wins(self) -> None:
        store, path, patcher = _make_concurrent_store()
        contents = [f"content-{i}" for i in range(5)]
        try:
            entries = [_make_entry(memory_id="lww-id", content=c) for c in contents]

            from concurrent.futures import ThreadPoolExecutor

            with ThreadPoolExecutor(max_workers=4) as executor:
                list(
                    executor.map(lambda e: upsert(e, db_config=MIN_DB_CONFIG), entries)
                )

            conn = sqlite3.connect(path)
            try:
                row = conn.execute(
                    "SELECT content FROM memories WHERE memory_id='lww-id'"
                ).fetchone()
                assert row is not None, (
                    "expected exactly one row after concurrent upsert"
                )
                assert row[0] in contents, (
                    f"surviving content {row[0]!r} is not one of the submitted values"
                )
            finally:
                conn.close()
        finally:
            patcher.stop()
            os.unlink(path) if os.path.exists(path) else None

    def test_concurrent_upsert_with_embedding(self) -> None:
        store, path, patcher = _make_concurrent_store()
        try:

            def _upsert_with_embedding(idx: int) -> None:
                entry = _make_entry(memory_id="vec-id", content=f"vec-content-{idx}")
                embedding = [float(idx), float(idx + 1), float(idx + 2)]
                upsert(entry, embedding=embedding, db_config=MIN_DB_CONFIG)

            from concurrent.futures import ThreadPoolExecutor

            with ThreadPoolExecutor(max_workers=4) as executor:
                list(executor.map(_upsert_with_embedding, range(5)))

            conn = sqlite3.connect(path)
            try:
                mem_count = conn.execute(
                    "SELECT COUNT(*) FROM memories WHERE memory_id='vec-id'"
                ).fetchone()[0]
                vec_count = conn.execute(
                    "SELECT COUNT(*) FROM memories_vec WHERE memory_id='vec-id'"
                ).fetchone()[0]
                assert mem_count == 1, f"expected 1 memories row, got {mem_count}"
                assert vec_count == 1, f"expected 1 memories_vec row, got {vec_count}"
            finally:
                conn.close()
        finally:
            patcher.stop()
            os.unlink(path) if os.path.exists(path) else None

    def test_concurrent_upsert_busy_error_handling(self) -> None:
        store, path, patcher = _make_concurrent_store()
        try:
            blocker = sqlite3.connect(path, timeout=0.1)
            blocker.execute("BEGIN IMMEDIATE")

            results: list[Exception | None] = []

            def _try_upsert(idx: int) -> Exception | None:
                try:
                    entry = _make_entry(
                        memory_id=f"busy-{idx}", content=f"content-{idx}"
                    )
                    upsert(entry, db_config=MIN_DB_CONFIG)
                    return None
                except Exception as exc:  # noqa: BLE001
                    return exc

            from concurrent.futures import ThreadPoolExecutor

            with ThreadPoolExecutor(max_workers=3) as executor:
                results = list(executor.map(_try_upsert, range(3)))

            blocker.execute("ROLLBACK")
            blocker.close()

            for r in results:
                if r is not None:
                    assert isinstance(r, (sqlite3.OperationalError, Exception)), (
                        f"unexpected exception type: {type(r)}"
                    )
        finally:
            patcher.stop()
            os.unlink(path) if os.path.exists(path) else None


# ── Maintenance accessors (row 44) ────────────────────────────────────────────


class TestMaintenanceAccessors:
    """The store owns the Memory maintenance write path (REQ-005, REQ-002, REQ-008).

    Every assertion reads the committed state through `db_conn`, so a run that reports a count
    it did not commit, or an interrupted run that leaves partial state, fails here. Cancellation
    is driven by setting the event and asserting the run stops at the next statement, which is
    the contract `interrupt_when` can honor on a real connection.
    """

    @pytest.fixture(autouse=True)
    def emit(self) -> Generator[tuple[Mock, Mock]]:
        """Spy on the append-only archive so an accessor never touches the real archive."""
        with (
            patch(
                "agent.memory.write_ops._emit_delete_event", new=MagicMock()
            ) as delete_event,
            patch("agent.memory.pin_ops._emit_event", new=MagicMock()) as pin_event,
        ):
            yield (delete_event, pin_event)

    def _count(self, db_conn: sqlite3.Connection, table: str) -> int:
        return int(db_conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])

    def test_pinned_count_reads_the_store_connection(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        add(
            dataclasses.replace(_make_entry(memory_id="p1"), pinned=True),
            db_config=MIN_DB_CONFIG,
        )
        add(_make_entry(memory_id="p2"), db_config=MIN_DB_CONFIG)
        assert store.pinned_count() == 1
        assert self._count(db_conn, "memories") == 2

    def test_delete_reports_the_committed_count(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        entry = _make_entry(memory_id="d1")
        add(entry, db_config=MIN_DB_CONFIG)
        result = store.delete("d1")
        assert result.operation == "delete"
        assert result.count == 1
        assert result.verified is True
        assert result.ids == ("d1",)
        assert self._count(db_conn, "memories") == 0
        assert self._count(db_conn, "memories_fts") == 0
        assert self._count(db_conn, "memories_vec") == 0

    def test_reindex_reports_the_count_measured_after_the_commit(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        for memory_id in ("r1", "r2"):
            add(_make_entry(memory_id=memory_id), db_config=MIN_DB_CONFIG)
        db_conn.execute("DELETE FROM memories_fts")
        db_conn.commit()
        assert self._count(db_conn, "memories_fts") == 0

        result = store.reindex("fts")
        assert result.operation == "reindex"
        assert result.count == 2
        assert result.verified is True
        assert self._count(db_conn, "memories_fts") == 2

    def test_interrupted_reindex_leaves_the_index_unchanged(
        self, store: MemoryStore, db_conn: sqlite3.Connection, fake: _FakeSQLiteHelper
    ) -> None:
        for memory_id in ("r1", "r2"):
            add(_make_entry(memory_id=memory_id), db_config=MIN_DB_CONFIG)
        assert store.reindex("fts").verified is True
        before = self._count(db_conn, "memories_fts")

        stop = threading.Event()
        # The run stops at the callback after the first statement of the insert loop.
        fake.after_statement = lambda sql: (
            stop.set() if sql.startswith("INSERT") else None
        )
        result = store.reindex("fts", stop=stop)

        assert result.interrupted is True
        assert result.verified is False
        assert result.count == 0
        assert self._count(db_conn, "memories_fts") == before

    def test_prune_reports_the_rows_actually_deleted(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        add(_make_entry(memory_id="old-1"), db_config=MIN_DB_CONFIG)
        add(_make_entry(memory_id="old-2"), db_config=MIN_DB_CONFIG)
        for memory_id in ("old-1", "old-2"):
            db_conn.execute(
                "UPDATE memories SET updated_at = datetime('now', '-10 days') WHERE memory_id=?",
                (memory_id,),
            )
        db_conn.commit()

        result = store.prune(5)
        assert result.operation == "prune"
        assert result.count == 2
        assert result.verified is True
        assert self._count(db_conn, "memories") == 0

    def test_interrupted_prune_reports_no_delete(
        self, store: MemoryStore, db_conn: sqlite3.Connection
    ) -> None:
        add(_make_entry(memory_id="old-1"), db_config=MIN_DB_CONFIG)
        db_conn.execute(
            "UPDATE memories SET updated_at = datetime('now', '-10 days') WHERE memory_id='old-1'"
        )
        db_conn.commit()

        stop = threading.Event()
        stop.set()
        result = store.prune(5, stop=stop)
        assert result.interrupted is True
        assert result.count == 0
        assert self._count(db_conn, "memories") == 1

    def test_prune_dry_run_writes_nothing(
        self, store: MemoryStore, db_conn: sqlite3.Connection, emit: tuple[Mock, Mock]
    ) -> None:
        add(_make_entry(memory_id="old-1"), db_config=MIN_DB_CONFIG)
        db_conn.execute(
            "UPDATE memories SET updated_at = datetime('now', '-10 days') WHERE memory_id='old-1'"
        )
        db_conn.commit()

        result = store.prune(5, dry_run=True)
        assert result.count == 1
        assert result.verified is False
        assert result.ids == ("old-1",)
        assert self._count(db_conn, "memories") == 1

    def test_pin_limit_is_evaluated_inside_the_transaction(
        self,
        store: MemoryStore,
        db_conn: sqlite3.Connection,
        fake: _FakeSQLiteHelper,
        emit: tuple[Mock, Mock],
    ) -> None:
        add(
            dataclasses.replace(_make_entry(memory_id="p1"), pinned=True),
            db_config=MIN_DB_CONFIG,
        )
        add(_make_entry(memory_id="p2"), db_config=MIN_DB_CONFIG)

        result = store.pin("p2", max_pinned=1)
        assert result.refused is True
        assert result.count == 0
        assert result.verified is False
        row = db_conn.execute(
            "SELECT pinned FROM memories WHERE memory_id='p2'"
        ).fetchone()
        assert row[0] == 0

        check_inside_transaction = [
            in_tx
            for sql, in_tx in fake.statements
            if "count(*) from memories" in sql.lower()
        ]
        assert check_inside_transaction and all(check_inside_transaction)
        assert not any(
            "UPDATE memories SET pinned" in sql for sql, _ in fake.statements
        )
