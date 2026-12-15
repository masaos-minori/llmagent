"""tests/test_db_store_impl.py
Unit tests for db/store_impl.py:
SQLiteDocumentStore, SQLiteVectorStore.

The canonical-shape tests build the session fixture from the DDL source with a plain stand-in for
each vec0 table, so they run without the sqlite-vec extension while the names stay the ones the
DDL source declares.
"""

from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from agent.memory.enums import EventType, RelationType, ResolutionState
from agent.memory.exceptions import MemoryStorageError
from agent.memory.mapper import row_to_event
from agent.memory.models import EpisodicEvent
from agent.memory.write_ops import (
    _EPISODIC_FTS_DELETE_SQL,
    _EPISODIC_FTS_INSERT_SQL,
    _EPISODIC_UPSERT_SQL,
    _EPISODIC_VEC_INSERT_SQL,
    _RELATION_INSERT_SQL,
    increment_recurrence,
    save_event,
    write_relation,
)
from db.config import DbConfig
from db.schema_sql import build_session_schema_sql
from db.store_impl import (
    SQLiteDocumentStore,
    SQLiteVectorStore,
)
from db.store_protocols import (
    get_embedding_bytes,
    validate_embedding_blob,
)

# ── Constants ───────────────────────────────────────────────────────────────

_CHUNKING_STRATEGY = "text"
_CHUNKING_STRATEGY_UPDATED = "semantic"

# ── In-memory DB helper ───────────────────────────────────────────────────────

_DOCUMENT_SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    url           TEXT NOT NULL UNIQUE,
    title         TEXT,
    lang          TEXT NOT NULL,
    etag          TEXT,
    last_modified TEXT,
    fetched_at    TEXT NOT NULL,
    chunking_strategy TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
     chunk_id           INTEGER PRIMARY KEY AUTOINCREMENT,
     doc_id             INTEGER NOT NULL REFERENCES documents(doc_id) ON DELETE CASCADE,
     chunk_index        INTEGER,
     content            TEXT NOT NULL,
     normalized_content TEXT,
     chunk_type         TEXT NOT NULL,
     source_file        TEXT NOT NULL
 );
"""


class _FakeDB:
    """Minimal SQLiteHelper drop-in backed by an in-memory SQLite connection."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self.conn.execute(sql, params)

    def fetchall(self, sql: str, params: tuple = ()) -> list:
        return self.conn.execute(sql, params).fetchall()

    def commit(self) -> None:
        self.conn.commit()


def _make_doc_db() -> _FakeDB:
    conn = sqlite3.connect(":memory:")
    conn.executescript(_DOCUMENT_SCHEMA)
    return _FakeDB(conn)


# ── SQLiteDocumentStore ───────────────────────────────────────────────────────


class TestSQLiteDocumentStore:
    def test_doc_get_returns_none_for_nonexistent_url(self) -> None:
        store = SQLiteDocumentStore(_make_doc_db())  # type: ignore[arg-type]
        result = store.doc_get("http://nonexistent.example.com")
        assert result is None

    def test_doc_upsert_new_url_returns_positive_id(self) -> None:
        store = SQLiteDocumentStore(_make_doc_db())  # type: ignore[arg-type]
        doc_id = store.doc_upsert(
            "http://example.com",
            "Title",
            "en",
            None,
            None,
            "2024-01-01T00:00:00Z",
            _CHUNKING_STRATEGY,
        )
        assert isinstance(doc_id, int)
        assert doc_id >= 1

    def test_doc_upsert_and_get_roundtrip(self) -> None:
        store = SQLiteDocumentStore(_make_doc_db())  # type: ignore[arg-type]
        store.doc_upsert(
            "http://example.com",
            "My Title",
            "ja",
            "etag1",
            None,
            "2024-01-01T00:00:00Z",
            _CHUNKING_STRATEGY,
        )
        result = store.doc_get("http://example.com")
        assert result is not None
        assert result.url == "http://example.com"
        assert result.title == "My Title"
        assert result.lang == "ja"
        assert isinstance(result.lang, str)

    def test_doc_get_returns_lang_as_str(self) -> None:
        store = SQLiteDocumentStore(_make_doc_db())  # type: ignore[arg-type]
        store.doc_upsert(
            "http://example.com",
            "My Title",
            "en",
            "etag1",
            None,
            "2024-01-01T00:00:00Z",
            "text",
        )
        result = store.doc_get("http://example.com")
        assert isinstance(result.lang, str)  # type: ignore[union-attr]

    def test_chunk_count_starts_at_zero(self) -> None:
        store = SQLiteDocumentStore(_make_doc_db())  # type: ignore[arg-type]
        assert store.chunk_count() == 0

    def test_chunk_insert_increments_count(self) -> None:
        store = SQLiteDocumentStore(_make_doc_db())  # type: ignore[arg-type]
        doc_id = store.doc_upsert(
            "http://example.com",
            None,
            "en",
            None,
            None,
            "2024-01-01T00:00:00Z",
            _CHUNKING_STRATEGY,
        )
        store.chunk_insert(doc_id, 0, "first chunk content", "", "")
        assert store.chunk_count() == 1
        store.chunk_insert(
            doc_id, 1, "second chunk content", "", "", normalized="normalized"
        )
        assert store.chunk_count() == 2

    def test_chunk_insert_stores_chunk_type_and_source_file(self) -> None:
        store = SQLiteDocumentStore(_make_doc_db())  # type: ignore[arg-type]
        doc_id = store.doc_upsert(
            "http://example.com",
            None,
            "en",
            None,
            None,
            "2024-01-01T00:00:00Z",
            _CHUNKING_STRATEGY,
        )
        chunk_id = store.chunk_insert(
            doc_id, 0, "content", "code", "foo.py", normalized=None
        )
        row = store._db.execute(
            "SELECT chunk_type, source_file FROM chunks WHERE chunk_id = ?", (chunk_id,)
        ).fetchone()
        assert row is not None
        assert row[0] == "code"
        assert row[1] == "foo.py"

    def test_chunk_insert_requires_chunk_type_and_source_file(self) -> None:
        store = SQLiteDocumentStore(_make_doc_db())  # type: ignore[arg-type]
        doc_id = store.doc_upsert(
            "http://example.com",
            None,
            "en",
            None,
            None,
            "2024-01-01T00:00:00Z",
            _CHUNKING_STRATEGY,
        )
        with pytest.raises(TypeError):
            store.chunk_insert(doc_id, 0, "content")  # type: ignore[call-arg]

    def test_doc_delete_removes_document_and_returns_true(self) -> None:
        store = SQLiteDocumentStore(_make_doc_db())  # type: ignore[arg-type]
        store.doc_upsert(
            "http://example.com",
            "Title",
            "en",
            None,
            None,
            "2024-01-01T00:00:00Z",
            "text",
        )
        deleted = store.doc_delete("http://example.com")
        assert deleted is True
        assert store.doc_get("http://example.com") is None

    def test_doc_delete_nonexistent_returns_false(self) -> None:
        store = SQLiteDocumentStore(_make_doc_db())  # type: ignore[arg-type]
        deleted = store.doc_delete("http://nowhere.example.com")
        assert deleted is False

    def test_doc_list_returns_inserted_documents(self) -> None:
        store = SQLiteDocumentStore(_make_doc_db())  # type: ignore[arg-type]
        store.doc_upsert(
            "http://a.com",
            "A",
            "en",
            None,
            None,
            "2024-01-01T00:00:00Z",
            _CHUNKING_STRATEGY,
        )
        store.doc_upsert(
            "http://b.com",
            "B",
            "ja",
            None,
            None,
            "2024-01-01T00:00:00Z",
            _CHUNKING_STRATEGY,
        )
        rows = store.doc_list(lang=None, limit=10)
        assert len(rows) == 2
        urls = {r.url for r in rows}
        assert "http://a.com" in urls
        assert "http://b.com" in urls

    def test_doc_list_filtered_by_lang(self) -> None:
        store = SQLiteDocumentStore(_make_doc_db())  # type: ignore[arg-type]
        store.doc_upsert(
            "http://a.com",
            "A",
            "en",
            None,
            None,
            "2024-01-01T00:00:00Z",
            _CHUNKING_STRATEGY,
        )
        store.doc_upsert(
            "http://b.com",
            "B",
            "ja",
            None,
            None,
            "2024-01-01T00:00:00Z",
            _CHUNKING_STRATEGY,
        )
        rows = store.doc_list(lang="ja", limit=10)
        assert len(rows) == 1
        assert rows[0].url == "http://b.com"

    def test_doc_list_returns_lang_as_str(self) -> None:
        store = SQLiteDocumentStore(_make_doc_db())  # type: ignore[arg-type]
        store.doc_upsert(
            "http://a.com",
            "A",
            "en",
            None,
            None,
            "2024-01-01T00:00:00Z",
            _CHUNKING_STRATEGY,
        )
        store.doc_upsert(
            "http://b.com",
            "B",
            "ja",
            None,
            None,
            "2024-01-01T00:00:00Z",
            _CHUNKING_STRATEGY,
        )
        rows = store.doc_list(lang=None, limit=10)
        assert all(isinstance(r.lang, str) for r in rows)

    def test_doc_upsert_conflict_updates_chunking_strategy_to_supplied_value(
        self,
    ) -> None:
        store = SQLiteDocumentStore(_make_doc_db())  # type: ignore[arg-type]
        store.doc_upsert(
            "http://example.com",
            "Title",
            "en",
            None,
            None,
            "2024-01-01T00:00:00Z",
            _CHUNKING_STRATEGY,
        )
        row = store._db.execute(
            "SELECT chunking_strategy FROM documents WHERE url = ?",
            ("http://example.com",),
        ).fetchone()
        assert row is not None
        assert row[0] == _CHUNKING_STRATEGY
        store.doc_upsert(
            "http://example.com",
            "Updated Title",
            "en",
            None,
            None,
            "2024-01-01T00:00:00Z",
            _CHUNKING_STRATEGY_UPDATED,
        )
        row = store._db.execute(
            "SELECT chunking_strategy FROM documents WHERE url = ?",
            ("http://example.com",),
        ).fetchone()
        assert row is not None
        assert row[0] == _CHUNKING_STRATEGY_UPDATED


class TestSQLiteVectorStore:
    def test_vec_count_delegates_to_db(self) -> None:
        mock_db = MagicMock()
        mock_db.fetchall.return_value = [(7,)]
        store = SQLiteVectorStore(mock_db)
        assert store.vec_count() == 7

    def test_vec_count_empty_result_returns_zero(self) -> None:
        mock_db = MagicMock()
        mock_db.fetchall.return_value = []
        store = SQLiteVectorStore(mock_db)
        assert store.vec_count() == 0

    def test_vec_delete_calls_execute_with_chunk_id(self) -> None:
        mock_db = MagicMock()
        store = SQLiteVectorStore(mock_db)
        store.vec_delete(42)
        mock_db.execute.assert_called_once_with(
            "DELETE FROM chunks_vec WHERE chunk_id = ?", (42,)
        )

    def test_vec_insert_raises_type_error_for_non_bytes(self) -> None:
        mock_db = MagicMock()
        store = SQLiteVectorStore(mock_db)
        with pytest.raises(TypeError):
            store.vec_insert(1, "not bytes")  # type: ignore[arg-type]

    def test_vec_insert_rejects_zero_byte_blob(self) -> None:
        mock_db = MagicMock()
        store = SQLiteVectorStore(mock_db)
        with pytest.raises(ValueError, match="got 0"):
            store.vec_insert(1, b"")
        mock_db.execute.assert_not_called()

    def test_vec_insert_rejects_blob_that_is_not_a_multiple_of_four(self) -> None:
        mock_db = MagicMock()
        store = SQLiteVectorStore(mock_db)
        blob = b"\x00" * (get_embedding_bytes() - 1)
        with pytest.raises(ValueError, match="float32 dims"):
            store.vec_insert(1, blob)
        mock_db.execute.assert_not_called()

    def test_vec_insert_rejects_unexpected_length_blob(self) -> None:
        mock_db = MagicMock()
        store = SQLiteVectorStore(mock_db)
        with pytest.raises(ValueError, match="float32 dims"):
            store.vec_insert(1, b"\x00" * (384 * 4))
        mock_db.execute.assert_not_called()

    def test_vec_search_rejects_zero_byte_blob(self) -> None:
        mock_db = MagicMock()
        store = SQLiteVectorStore(mock_db)
        with pytest.raises(ValueError, match="got 0"):
            store.vec_search(b"", k=5)

    def test_validate_embedding_blob_accepts_the_configured_size(self) -> None:
        validate_embedding_blob(b"\x00" * get_embedding_bytes())

    def test_vec_insert_with_valid_blob_delegates_to_execute(self) -> None:
        mock_db = MagicMock()
        store = SQLiteVectorStore(mock_db)
        blob = b"\x00" * (384 * 4)
        with patch("db.store_impl.validate_embedding_blob"):
            store.vec_insert(1, blob)
        mock_db.execute.assert_called_once()

    def test_vec_search_with_valid_blob_returns_pairs(self) -> None:
        mock_db = MagicMock()
        mock_db.fetchall.return_value = [(1, 0.5), (2, 0.8)]
        store = SQLiteVectorStore(mock_db)
        blob = b"\x00" * (384 * 4)
        with patch("db.store_impl.validate_embedding_blob"):
            results = store.vec_search(blob, k=5)
        assert results == [(1, 0.5), (2, 0.8)]

    def test_vec_search_raises_type_error_for_non_bytes(self) -> None:
        mock_db = MagicMock()
        store = SQLiteVectorStore(mock_db)
        with pytest.raises(TypeError):
            store.vec_search("not bytes", k=5)  # type: ignore[arg-type]

    def test_vec_search_k_zero_raises_value_error(self) -> None:
        mock_db = MagicMock()
        store = SQLiteVectorStore(mock_db)
        blob = b"\x00" * (384 * 4)
        with patch("db.store_impl.validate_embedding_blob"):
            with pytest.raises(ValueError, match="k"):
                store.vec_search(blob, k=0)
        mock_db.fetchall.assert_not_called()

    def test_vec_search_k_negative_raises_value_error(self) -> None:
        mock_db = MagicMock()
        store = SQLiteVectorStore(mock_db)
        blob = b"\x00" * (384 * 4)
        with patch("db.store_impl.validate_embedding_blob"):
            with pytest.raises(ValueError, match="k"):
                store.vec_search(blob, k=-1)
        mock_db.fetchall.assert_not_called()

    def test_vec_search_bool_k_raises_value_error(self) -> None:
        mock_db = MagicMock()
        store = SQLiteVectorStore(mock_db)
        blob = b"\x00" * (384 * 4)
        k_value: bool = True
        with patch("db.store_impl.validate_embedding_blob"):
            with pytest.raises(ValueError, match="k"):
                store.vec_search(blob, k=k_value)
        mock_db.fetchall.assert_not_called()

    def test_vec_search_valid_k_delegates_to_db(self) -> None:
        mock_db = MagicMock()
        mock_db.fetchall.return_value = [(3, 0.3)]
        store = SQLiteVectorStore(mock_db)
        blob = b"\x00" * (384 * 4)
        with patch("db.store_impl.validate_embedding_blob"):
            results = store.vec_search(blob, k=1)
        assert results == [(3, 0.3)]
        mock_db.fetchall.assert_called_once()


class _RealTransactionDB(_FakeDB):
    """_FakeDB plus the ``begin_immediate`` context manager the canonical write path uses."""

    @contextmanager
    def begin_immediate(self):
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            yield self.conn
        except BaseException:
            self.conn.rollback()
            raise
        else:
            self.conn.commit()


# ── Canonical shape (episodic_events) ─────────────────────────────────────────

# Fixture dimension for the DDL text the canonical fixture is built from. The plain stand-in
# tables carry no vec0 dimension, so this value never reaches a compared shape.
_EMBED_DIM = 1024

_VEC0_PLAIN_SUBSTITUTES: dict[str, str] = {
    # Canonical Vector stand-in. The shape gate compares a vec0 table by name only, so the
    # stand-in keeps the DDL's name and a plain BLOB column is enough for the write path.
    "episodic_events_vec": (
        "CREATE TABLE episodic_events_vec (event_id TEXT PRIMARY KEY, embedding BLOB)"
    ),
}

_VEC0_STMT_RE = re.compile(
    r"CREATE VIRTUAL TABLE IF NOT EXISTS (\w+) USING vec0\(.*?\n    \)",
    re.DOTALL,
)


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


def _fts5_table_names(ddl: str) -> set[str]:
    """fts5 tables a DDL text declares, so the shadow names follow from them."""
    return {
        match.group(1)
        for match in re.finditer(
            r"CREATE VIRTUAL TABLE IF NOT EXISTS (\w+) USING fts5", ddl
        )
    }


def _statement_table_names(statements: list[str]) -> set[str]:
    """Table names the statement constants resolve against."""
    return {
        match.group(1)
        for statement in statements
        for match in re.finditer(r"(?:INTO|FROM)\s+(\w+)", statement)
    }


def _canonical_session_ddl() -> str:
    """The session DDL read from the DDL source, with each vec0 table replaced by a stand-in.

    The names the fixture creates are therefore the names the DDL source declares, so a rename
    there is visible in this file.
    """

    def sub(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in _VEC0_PLAIN_SUBSTITUTES:
            raise AssertionError(f"no plain stand-in defined for vec0 table {name!r}")
        return _VEC0_PLAIN_SUBSTITUTES[name]

    return _VEC0_STMT_RE.sub(sub, build_session_schema_sql(_EMBED_DIM))


def _make_canonical_db() -> _FakeDB:
    """Build the session shape in memory from the DDL source, with plain stand-ins for the vec0 tables."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(_canonical_session_ddl())
    return _FakeDB(conn)


def _canonical_db_config(tmp_path: Path) -> DbConfig:
    """DbConfig for the write path's own-connection branch; only the directory has to exist."""
    return DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=str(tmp_path / "session.sqlite"),
    )


def _canonical_event(event_id: str = "e1") -> EpisodicEvent:
    """One canonical event as the write path receives it."""
    return EpisodicEvent(
        event_id=event_id,
        event_type=EventType.FAILURE,
        content="the cache lookup failed on the first attempt",
        entities=["cache"],
        summary="cache lookup failure",
        importance=0.7,
    )


class _PostconditionMismatchDB(_FakeDB):
    """_FakeDB that reports no canonical row for the postcondition count the write path measures."""

    def fetchall(self, sql: str, params: tuple = ()) -> list:
        if "COUNT(*) FROM episodic_events WHERE event_id" in sql:
            return [(0,)]
        return super().fetchall(sql, params)


class _FakeHelper:
    """SQLiteHelper drop-in whose open() yields the caller's fixture connection."""

    def __init__(self, db: _FakeDB) -> None:
        self._db = db

    @contextmanager
    def open(self, write_mode: bool = False):
        yield self._db


class TestCanonicalShape:
    def test_canonical_fixture_names_come_from_the_ddl_source(self) -> None:
        """The fixture is the shape the DDL source declares, so the assertions run against that
        shape rather than against names this file picks."""
        ddl = build_session_schema_sql(_EMBED_DIM)
        db = _make_canonical_db()
        names = {
            row[0]
            for row in db.conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        declared = _ddl_table_names(ddl)
        assert names == declared | _SQLITE_MANAGED_TABLES | {
            f"{table}{suffix}"
            for table in _fts5_table_names(ddl)
            for suffix in _FTS5_SHADOW_SUFFIXES
        }

    def test_canonical_statements_resolve_against_the_ddl_shape(self) -> None:
        """The statement constants name tables the DDL declares, so a rename in either source is
        visible here. The retired memory statement set is not part of the shape anymore, so the
        cross-set assertion is gone with it."""
        declared = _ddl_table_names(build_session_schema_sql(_EMBED_DIM))
        canonical_used = _statement_table_names(
            [
                _EPISODIC_UPSERT_SQL,
                _EPISODIC_FTS_DELETE_SQL,
                _EPISODIC_FTS_INSERT_SQL,
                _EPISODIC_VEC_INSERT_SQL,
                _RELATION_INSERT_SQL,
            ]
        )
        assert canonical_used <= declared


class TestCanonicalWritePath:
    def test_save_event_writes_the_event_fts_and_vector_entries(
        self, tmp_path: Path
    ) -> None:
        """Every canonical entry the write path sends lands on the fixture built from the DDL."""
        db = _make_canonical_db()
        save_event(
            _canonical_event(),
            embedding=[0.1, 0.2],
            embed_dim=2,
            db_config=_canonical_db_config(tmp_path),
            db=db,
        )
        conn = db.conn
        assert conn.execute(
            "SELECT event_id, event_type, resolution_state FROM episodic_events"
        ).fetchall() == [("e1", "failure", "unresolved")]
        assert conn.execute(
            "SELECT event_id, content, summary, entities FROM episodic_events_fts"
        ).fetchall() == [
            (
                "e1",
                "the cache lookup failed on the first attempt",
                "cache lookup failure",
                '["cache"]',
            )
        ]
        assert conn.execute(
            "SELECT event_id FROM episodic_events_fts WHERE episodic_events_fts MATCH 'cache'"
        ).fetchall() == [("e1",)]
        assert conn.execute("SELECT event_id FROM episodic_events_vec").fetchall() == [
            ("e1",)
        ]

    def test_save_event_without_an_embedding_keeps_the_fts_only_event(
        self, tmp_path: Path
    ) -> None:
        """The Vector entry is optional, so an event saved with no embedding still stands in the
        event table and its required FTS entry."""
        db = _make_canonical_db()
        save_event(
            _canonical_event(),
            db_config=_canonical_db_config(tmp_path),
            db=db,
        )
        conn = db.conn
        assert conn.execute("SELECT event_id FROM episodic_events").fetchall() == [
            ("e1",)
        ]
        assert conn.execute("SELECT event_id FROM episodic_events_fts").fetchall() == [
            ("e1",)
        ]
        assert conn.execute("SELECT event_id FROM episodic_events_vec").fetchall() == []

    def test_save_event_uses_its_own_connection_when_the_caller_owns_no_transaction(
        self, tmp_path: Path
    ) -> None:
        """Without a caller-supplied connection the write path opens its own transaction and the
        canonical entries land on that connection."""
        db = _RealTransactionDB(sqlite3.connect(":memory:"))
        db.conn.executescript(_canonical_session_ddl())
        with patch(
            "agent.memory.write_ops.SQLiteHelper",
            lambda *args, **kwargs: _FakeHelper(db),
        ):
            save_event(_canonical_event(), db_config=_canonical_db_config(tmp_path))
        conn = db.conn
        assert conn.execute("SELECT event_id FROM episodic_events").fetchall() == [
            ("e1",)
        ]
        assert conn.execute("SELECT event_id FROM episodic_events_fts").fetchall() == [
            ("e1",)
        ]

    def test_save_event_reports_a_postcondition_failure_after_the_write(
        self, tmp_path: Path
    ) -> None:
        """A write whose measured committed state does not hold the row it reported is refused as a
        write failure rather than reported as saved."""
        db = _PostconditionMismatchDB(sqlite3.connect(":memory:"))
        db.conn.executescript(_canonical_session_ddl())
        with pytest.raises(
            MemoryStorageError,
            match="event e1 is not in episodic_events after the write",
        ):
            save_event(
                _canonical_event(),
                db_config=_canonical_db_config(tmp_path),
                db=db,
            )

    def test_relation_write_records_the_pair_and_the_kind(self, tmp_path: Path) -> None:
        """The relation statement lands on the canonical relation table with the decided kind."""
        db = _make_canonical_db()
        write_relation(
            "e1",
            "e2",
            RelationType.DUPLICATE_OF,
            db_config=_canonical_db_config(tmp_path),
            db=db,
        )
        row = db.conn.execute(
            "SELECT source_event_id, target_event_id, relation_type FROM episodic_relations"
        ).fetchone()
        assert row == ("e1", "e2", "duplicate_of")

    def test_relation_write_failure_is_reported_as_a_relation_failure(
        self, tmp_path: Path
    ) -> None:
        """A relation failure names the kind and the pair, and the event row is not part of that
        transaction, so the saved event stands."""
        db = _make_canonical_db()
        save_event(
            _canonical_event(),
            db_config=_canonical_db_config(tmp_path),
            db=db,
        )
        db.conn.execute("DROP TABLE episodic_relations")
        with pytest.raises(
            MemoryStorageError,
            match=r"relation write failed \(duplicate_of\): e1 -> e2",
        ):
            write_relation(
                "e1",
                "e2",
                RelationType.DUPLICATE_OF,
                db_config=_canonical_db_config(tmp_path),
                db=db,
            )
        assert db.conn.execute("SELECT event_id FROM episodic_events").fetchall() == [
            ("e1",)
        ]

    def test_relation_write_uses_its_own_connection_when_the_caller_owns_no_transaction(
        self, tmp_path: Path
    ) -> None:
        """Without a caller-supplied connection the relation statement runs on the connection the
        function opens itself."""
        db = _RealTransactionDB(sqlite3.connect(":memory:"))
        db.conn.executescript(_canonical_session_ddl())
        with patch(
            "agent.memory.write_ops.SQLiteHelper",
            lambda *args, **kwargs: _FakeHelper(db),
        ):
            write_relation(
                "e1",
                "e2",
                RelationType.EVIDENCE_OF,
                db_config=_canonical_db_config(tmp_path),
            )
        assert db.conn.execute(
            "SELECT source_event_id, target_event_id, relation_type FROM episodic_relations"
        ).fetchall() == [("e1", "e2", "evidence_of")]

    def test_increment_recurrence_updates_the_canonical_row(
        self, tmp_path: Path
    ) -> None:
        """The recurrence counter is read and written on the canonical event row."""
        db = _make_canonical_db()
        save_event(
            _canonical_event(),
            db_config=_canonical_db_config(tmp_path),
            db=db,
        )
        increment_recurrence("e1", db_config=_canonical_db_config(tmp_path), db=db)
        assert db.conn.execute(
            "SELECT recurrence FROM episodic_events WHERE event_id = 'e1'"
        ).fetchone() == (2,)

    def test_canonical_read_maps_the_fixture_row_to_the_canonical_dto(
        self, tmp_path: Path
    ) -> None:
        """A fixture row read from the canonical table maps to the canonical DTO, with the DDL
        defaults and no legacy pinned column. Column-name access is the shape the store read path
        reads with."""
        db = _make_canonical_db()
        db.conn.row_factory = sqlite3.Row
        save_event(
            _canonical_event(),
            db_config=_canonical_db_config(tmp_path),
            db=db,
        )
        row = db.conn.execute(
            "SELECT * FROM episodic_events WHERE event_id = 'e1'"
        ).fetchone()
        event = row_to_event(row)
        assert isinstance(event, EpisodicEvent)
        assert event.event_id == "e1"
        assert event.event_type is EventType.FAILURE
        assert event.resolution_state is ResolutionState.UNRESOLVED
        assert event.entities == ["cache"]
        assert event.recurrence == 1
        assert event.importance == 0.7
        assert "pinned" not in dict(row)
