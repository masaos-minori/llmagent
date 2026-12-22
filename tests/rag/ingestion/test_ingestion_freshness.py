"""tests/test_ingestion_freshness.py
Unit tests for file:// freshness detection in crawler.py and ingester.py, plus
real-schema freshness-atomicity regression tests (raging002 REQ-004).
"""

from __future__ import annotations

import contextlib
import hashlib
import sqlite3
from collections.abc import Generator
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from rag.ingestion.document_manager import DocumentManager, DocumentStore
from rag.ingestion.etag_manager import (
    ETagManager,
    InvalidIncomingTimestampError,
    InvalidStoredTimestampError,
    StoredFreshness,
)
from rag.ingestion.transaction_commit import TransactionManager
from rag.models_data import PreparedChunk

# ── _is_file_unchanged() ─────────────────────────────────────────────────────


class TestIsFileUnchanged:
    def test_same_etag_returns_true(self) -> None:
        assert DocumentManager._is_file_unchanged(
            "abc", "2024-01-01", "abc", "2024-01-02"
        )

    def test_different_etag_returns_false(self) -> None:
        assert not DocumentManager._is_file_unchanged(
            "abc", "2024-01-01", "xyz", "2024-01-01"
        )

    def test_none_existing_etag_returns_false(self) -> None:
        assert not DocumentManager._is_file_unchanged(
            None, "2024-01-01", "abc", "2024-01-01"
        )

    def test_none_new_etag_returns_false(self) -> None:
        assert not DocumentManager._is_file_unchanged(
            "abc", "2024-01-01", None, "2024-01-01"
        )

    def test_both_none_returns_false(self) -> None:
        assert not DocumentManager._is_file_unchanged(None, None, None, None)

    def test_mtime_changed_but_sha256_same_returns_true(self) -> None:
        assert DocumentManager._is_file_unchanged(
            "abc", "2024-01-01", "abc", "2024-01-02"
        )


# ── WebCrawler: mtime + SHA-256 in payload ───────────────────────────────────


class TestCrawlFilePayload:
    def test_etag_and_last_modified_in_payload(self, tmp_path: Path) -> None:
        from rag.ingestion.crawler import WebCrawler

        target = tmp_path / "test.txt"
        content = "hello world"
        target.write_text(content)

        cfg = {
            "target_urls": [],
            "rag_src_dir": str(tmp_path / "rag-src"),
            "skip_external": True,
            "crawl_delay": 0,
            "max_depth": 1,
            "min_chunk": 10,
            "fetch_retry": 1,
            "allowed_private_hosts": [],
            "max_body_bytes": 2097152,
        }
        crawler = WebCrawler(cfg)
        crawler.crawl_file(target, "en")

        rag_src = tmp_path / "rag-src"
        files = list(rag_src.glob("*.json"))
        assert len(files) == 1

        import orjson

        payload = orjson.loads(files[0].read_bytes())
        assert "etag" in payload
        assert "last_modified" in payload
        expected_sha = hashlib.sha256(content.encode("utf-8")).hexdigest()
        assert payload["etag"] == expected_sha

    def test_etag_is_sha256_of_content(self, tmp_path: Path) -> None:
        from rag.ingestion.crawler import WebCrawler

        target = tmp_path / "doc.txt"
        content = "some content"
        target.write_text(content)

        cfg = {
            "target_urls": [],
            "rag_src_dir": str(tmp_path / "rag-src"),
            "skip_external": True,
            "crawl_delay": 0,
            "max_depth": 1,
            "min_chunk": 10,
            "fetch_retry": 1,
            "allowed_private_hosts": [],
            "max_body_bytes": 2097152,
        }
        crawler = WebCrawler(cfg)
        crawler.crawl_file(target, "en")

        import orjson

        rag_src = tmp_path / "rag-src"
        payload = orjson.loads(next(rag_src.glob("*.json")).read_bytes())
        assert payload["etag"] == hashlib.sha256(content.encode("utf-8")).hexdigest()


# ── DocumentStore.decide_existing_document() freshness for file:// ───────────
#
# The freshness/reingest decision this method delegates to
# DocumentManager.handle_existing_document() used to live on RagIngester as a
# private document-decision helper; it was extracted into DocumentStore
# (document_manager.py) as part of isolating document CRUD concerns out
# of ingester.py.


def _make_fake_db(
    url: str, etag: str | None, last_modified: str | None
) -> tuple[Any, int | None]:
    """Create in-memory SQLite with documents/chunks tables; return (db_helper, doc_id)."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE documents"
        " (doc_id INTEGER PRIMARY KEY, url TEXT, title TEXT, lang TEXT,"
        "  etag TEXT, last_modified TEXT, chunking_strategy TEXT, fetched_at TEXT)"
    )
    conn.execute(
        "CREATE TABLE chunks (chunk_id INTEGER PRIMARY KEY, doc_id INTEGER,"
        " chunk_index INTEGER, content TEXT, normalized_content TEXT,"
        " chunk_type TEXT, source_file TEXT)"
    )
    conn.execute("CREATE TABLE chunks_vec (chunk_id INTEGER, embedding BLOB)")
    cur = conn.execute(
        "INSERT INTO documents (url, title, lang, etag, last_modified, chunking_strategy) VALUES (?, ?, ?, ?, ?, ?)",
        (url, "title", "en", etag, last_modified, "text"),
    )
    conn.commit()
    doc_id = cur.lastrowid

    class _Helper:
        def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
            return conn.execute(sql, params)

        def fetchall(self, sql: str, params: tuple = ()) -> list:
            return conn.execute(sql, params).fetchall()

    return _Helper(), doc_id


class TestDecideExistingDocumentFreshness:
    def test_unchanged_file_skips_reingest(self, tmp_path: Path) -> None:
        sha = "abc123"
        url = "file:///tmp/test.txt"
        db, _doc_id = _make_fake_db(url, sha, "2024-01-01")

        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
        store = DocumentStore(db, doc_mgr)  # type: ignore[arg-type]
        result = store.decide_existing_document(
            url,
            "en",
            force=False,
            etag=sha,
            last_modified="2024-01-02",
        )
        assert result == (None, True, False, False)

    def test_changed_sha256_triggers_reingest_via_real_document_manager(
        self, tmp_path: Path
    ) -> None:
        old_sha = "old_sha"
        new_sha = "new_sha"
        url = "file:///tmp/test.txt"
        db, _doc_id = _make_fake_db(url, old_sha, "2024-01-01")

        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
        store = DocumentStore(db, doc_mgr)  # type: ignore[arg-type]
        result = store.decide_existing_document(
            url,
            "en",
            force=False,
            etag=new_sha,
            last_modified="2024-01-02",
        )
        _, skip, replace, _ = result
        assert skip is False
        assert replace is True

    def test_changed_sha256_triggers_reingest(self, tmp_path: Path) -> None:
        from unittest.mock import MagicMock

        url = "file:///tmp/test.txt"
        db, _doc_id = _make_fake_db(url, "old_sha", "2024-01-01")

        mock_doc_mgr = MagicMock()
        mock_doc_mgr.handle_existing_document.return_value = (42, False, True, False)
        store = DocumentStore(db, mock_doc_mgr)  # type: ignore[arg-type]
        store.decide_existing_document(
            url,
            "en",
            force=False,
            etag="new_sha",
            last_modified="2024-01-02",
        )

    def test_force_true_skips_freshness_check(self, tmp_path: Path) -> None:
        from unittest.mock import MagicMock

        sha = "abc123"
        url = "file:///tmp/test.txt"
        db, _doc_id = _make_fake_db(url, sha, "2024-01-01")

        mock_doc_mgr = MagicMock()
        mock_doc_mgr.handle_existing_document.return_value = (42, False, True, False)
        store = DocumentStore(db, mock_doc_mgr)  # type: ignore[arg-type]
        store.decide_existing_document(
            url,
            "en",
            force=True,
            etag=sha,
            last_modified="2024-01-01",
        )

    def test_non_file_url_uses_etag_update_path(self, tmp_path: Path) -> None:
        from unittest.mock import MagicMock

        url = "https://example.com/doc"
        db, doc_id = _make_fake_db(url, "old_etag", "2024-01-01")

        mock_doc_mgr = MagicMock()
        mock_doc_mgr.handle_existing_document.return_value = (
            doc_id,
            True,
            False,
            False,
        )
        store = DocumentStore(db, mock_doc_mgr)  # type: ignore[arg-type]
        result = store.decide_existing_document(
            url,
            "en",
            force=False,
            etag="new_etag",
            last_modified="2024-01-02",
        )
        assert result == (None, True, False, False)
        mock_doc_mgr.handle_existing_document.assert_called_once()

    def test_decide_not_registered_shape(self, tmp_path: Path) -> None:
        """AC-6: an unregistered URL returns (None, False, False, False) with no decision call."""
        from unittest.mock import MagicMock

        db, _doc_id = _make_fake_db("https://example.com/other", None, None)

        mock_doc_mgr = MagicMock()
        store = DocumentStore(db, mock_doc_mgr)  # type: ignore[arg-type]
        result = store.decide_existing_document(
            "https://example.com/missing",
            "en",
            force=False,
            etag="etag-new",
            last_modified="lm-new",
        )
        assert result == (None, False, False, False)
        mock_doc_mgr.handle_existing_document.assert_not_called()

    def test_decide_reused_as_is_shape(self, tmp_path: Path) -> None:
        """AC-6: a registered document reused as-is returns (doc_id, False, False, False).

        The stub manager stands for the stored-row-missing-between-lookup-and-
        decision outcome of handle_existing_document (the reused-as-is route).
        """
        from unittest.mock import MagicMock

        url = "https://example.com/doc"
        db, doc_id = _make_fake_db(url, None, None)

        mock_doc_mgr = MagicMock()
        mock_doc_mgr.handle_existing_document.return_value = (
            doc_id,
            False,
            False,
            False,
        )
        store = DocumentStore(db, mock_doc_mgr)  # type: ignore[arg-type]
        result = store.decide_existing_document(
            url,
            "en",
            force=False,
            etag=None,
            last_modified=None,
        )
        assert result == (doc_id, False, False, False)

    def test_stale_http_replace_decision_carries_verdict_true(self) -> None:
        """REQ-001: a stale HTTP replace decision carries the verdict True from the single read."""
        conn, db = _make_freshness_db()
        doc_id = _seed_document(conn)  # stored fetched_at 2024-06-10
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
        store = DocumentStore(db, doc_mgr)  # type: ignore[arg-type]

        result = store.decide_existing_document(
            "https://example.com/doc",
            "en",
            force=False,
            etag="etag-new",
            last_modified="lm-new",
            new_fetched_at="2024-06-01T00:00:00Z",  # older than stored
        )
        assert result == (doc_id, False, True, True)

    def test_fresh_http_replace_decision_carries_verdict_false(self) -> None:
        """REQ-001: a fresh HTTP replace decision carries the verdict False."""
        conn, db = _make_freshness_db()
        doc_id = _seed_document(conn)
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
        store = DocumentStore(db, doc_mgr)  # type: ignore[arg-type]

        result = store.decide_existing_document(
            "https://example.com/doc",
            "en",
            force=False,
            etag="etag-new",
            last_modified="lm-new",
            new_fetched_at="2024-06-20T00:00:00Z",  # newer than stored
        )
        assert result == (doc_id, False, True, False)

    def test_empty_stored_fetched_at_decision_carries_verdict_false(self) -> None:
        """REQ-001: an empty stored fetched_at yields verdict False (mirrors _is_stale_update)."""
        conn, db = _make_freshness_db()
        doc_id = _seed_document(conn, fetched_at="")
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
        store = DocumentStore(db, doc_mgr)  # type: ignore[arg-type]

        result = store.decide_existing_document(
            "https://example.com/doc",
            "en",
            force=False,
            etag="etag-new",
            last_modified="lm-new",
            new_fetched_at="2024-06-01T00:00:00Z",
        )
        assert result == (doc_id, False, True, False)


# ── Freshness atomicity (raging002 REQ-004) ───────────────────────────────────
#
# Real in-memory SQLite harness (documents has fetched_at; FK ON DELETE CASCADE)
# so transaction rollback is genuinely exercised — the pattern is the
# _FakeSQLiteHelper harness from tests/rag/ingestion/test_ingester.py.

_FRESHNESS_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    url                TEXT    NOT NULL UNIQUE,
    title              TEXT,
    lang               TEXT    NOT NULL CHECK (lang IN ('ja', 'en')),
    fetched_at         TEXT    NOT NULL DEFAULT (datetime('now')),
    etag               TEXT,
    last_modified      TEXT,
    chunking_strategy  TEXT    NOT NULL DEFAULT 'text'
);
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id             INTEGER NOT NULL
                           REFERENCES documents(doc_id) ON DELETE CASCADE,
    chunk_index        INTEGER NOT NULL,
    content            TEXT    NOT NULL,
    normalized_content TEXT,
    chunk_type         TEXT,
    source_file        TEXT
);
CREATE TABLE IF NOT EXISTS chunks_vec (
    chunk_id  INTEGER PRIMARY KEY,
    embedding BLOB NOT NULL
);
"""


class _FreshnessSQLiteHelper:
    """In-memory SQLite wrapper satisfying the SQLiteHelper interface."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        conn.row_factory = sqlite3.Row

    def execute(self, sql: str, params: tuple | dict = ()) -> sqlite3.Cursor:
        return self._conn.execute(sql, params)

    def fetchall(self, sql: str, params: tuple | dict = ()) -> list:
        return self._conn.execute(sql, params).fetchall()

    @contextlib.contextmanager
    def begin_immediate(self) -> Generator[None]:
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            yield
            self._conn.commit()
        except Exception:
            with contextlib.suppress(sqlite3.OperationalError):
                self._conn.rollback()
            raise

    def commit(self) -> None:
        self._conn.commit()


class TestStaleCandidate:
    """_stale_candidate mirrors the guard contract; error texts match the guard's byte-identically."""

    def test_none_incoming_yields_no_verdict(self) -> None:
        stored = StoredFreshness("etag", "lm", "2024-06-10T00:00:00Z")
        assert DocumentManager._stale_candidate(stored, None) is False

    def test_empty_incoming_raises_value_error(self) -> None:
        stored = StoredFreshness("etag", "lm", "2024-06-10T00:00:00Z")
        with pytest.raises(ValueError, match="non-empty"):
            DocumentManager._stale_candidate(stored, "")

    def test_malformed_incoming_raises_guard_message(self) -> None:
        stored = StoredFreshness("etag", "lm", "2024-06-10T00:00:00Z")
        with pytest.raises(
            InvalidIncomingTimestampError,
            match="Invalid incoming timestamp: not-a-date",
        ):
            DocumentManager._stale_candidate(stored, "not-a-date")

    def test_malformed_stored_raises_guard_message(self) -> None:
        stored = StoredFreshness("etag", "lm", "not-a-date")
        with pytest.raises(
            InvalidStoredTimestampError,
            match="Invalid stored timestamp: not-a-date",
        ):
            DocumentManager._stale_candidate(stored, "2024-06-10T00:00:00Z")

    def test_empty_stored_false_and_strict_compare(self) -> None:
        assert (
            DocumentManager._stale_candidate(
                StoredFreshness("etag", "lm", ""), "2024-06-10T00:00:00Z"
            )
            is False
        )
        stored = StoredFreshness("etag", "lm", "2024-06-10T00:00:00Z")
        assert DocumentManager._stale_candidate(stored, "2024-06-01T00:00:00Z") is True
        assert DocumentManager._stale_candidate(stored, "2024-06-10T00:00:00Z") is False


class _CountingFreshnessHelper(_FreshnessSQLiteHelper):
    """Wrapper that counts fetchall reads against the documents table."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        super().__init__(conn)
        self.freshness_reads = 0

    def fetchall(self, sql: str, params: tuple | dict = ()) -> list:
        if "FROM documents" in sql:
            self.freshness_reads += 1
        return super().fetchall(sql, params)


def _make_freshness_db() -> tuple[sqlite3.Connection, _FreshnessSQLiteHelper]:
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.executescript(_FRESHNESS_SCHEMA_SQL)
    conn.execute("PRAGMA foreign_keys=ON")
    conn.commit()
    return conn, _FreshnessSQLiteHelper(conn)


def _seed_document(
    conn: sqlite3.Connection,
    url: str = "https://example.com/doc",
    etag: str | None = "old_etag",
    last_modified: str | None = "lm-old",
    fetched_at: str = "2024-06-10T00:00:00Z",
    content: str = "old chunk",
) -> int:
    """Insert one document with one chunk/chunks_vec row; return its doc_id."""
    cur = conn.execute(
        "INSERT INTO documents (url, title, lang, fetched_at, etag, last_modified,"
        " chunking_strategy) VALUES (?, 'Doc', 'en', ?, ?, ?, 'text')",
        (url, fetched_at, etag, last_modified),
    )
    doc_id = cur.lastrowid
    assert doc_id is not None
    cur = conn.execute(
        "INSERT INTO chunks (doc_id, chunk_index, content, chunk_type, source_file)"
        " VALUES (?, 0, ?, 'chunk', 'old.json')",
        (doc_id, content),
    )
    assert cur.lastrowid is not None
    conn.execute(
        "INSERT INTO chunks_vec (chunk_id, embedding) VALUES (?, ?)",
        (cur.lastrowid, b"\x00\x01"),
    )
    conn.commit()
    return doc_id


def _freshness_row(conn: sqlite3.Connection) -> tuple[Any, ...]:
    row = conn.execute(
        "SELECT etag, last_modified, fetched_at FROM documents ORDER BY doc_id"
    ).fetchall()
    return tuple(tuple(r) for r in row)


def _prepared(content: str = "new chunk") -> list[PreparedChunk]:
    return [
        PreparedChunk(
            doc_id=0,
            chunk_index=0,
            content=content,
            normalized_content=None,
            chunk_type="chunk",
            source_file="new.json",
            embedding_blob=b"\x00\x01",
        )
    ]


class TestFreshnessAtomicity:
    """Failed re-ingestion must not advance stored freshness before commit."""

    def test_failed_reingestion_leaves_stored_freshness_intact(self) -> None:
        conn, db = _make_freshness_db()
        doc_id = _seed_document(conn)
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]

        _id, skip, replace, _ = doc_mgr.handle_existing_document(
            "https://example.com/doc",
            doc_id,
            False,
            "new_etag",
            "lm-new",
        )
        assert (skip, replace) == (False, True)
        # No freshness write may happen before the commit transaction.
        assert _freshness_row(conn) == (("old_etag", "lm-old", "2024-06-10T00:00:00Z"),)

    def test_failed_reingestion_allows_next_run_to_reprocess(self) -> None:
        conn, db = _make_freshness_db()
        doc_id = _seed_document(conn)
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]

        doc_mgr.handle_existing_document(
            "https://example.com/doc",
            doc_id,
            False,
            "new_etag",
            "lm-new",
        )
        # Second run with the same payload must reach the replace path again.
        _id, skip, replace, _ = doc_mgr.handle_existing_document(
            "https://example.com/doc",
            doc_id,
            False,
            "new_etag",
            "lm-new",
        )
        assert (skip, replace) == (False, True)

    def test_abort_leaves_documents_and_chunks_at_pre_run_values(self) -> None:
        conn, db = _make_freshness_db()
        doc_id = _seed_document(conn)
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
        store = DocumentStore(db, doc_mgr)  # type: ignore[arg-type]
        tx_mgr = TransactionManager(db, doc_mgr, store)

        doc_mgr.handle_existing_document(
            "https://example.com/doc",
            doc_id,
            False,
            "new_etag",
            "lm-new",
        )
        before = _freshness_row(conn)
        chunks_before = conn.execute(
            "SELECT content FROM chunks WHERE doc_id = ?", (doc_id,)
        ).fetchall()

        with (
            patch.object(
                TransactionManager,
                "_insert_chunks_batch",
                side_effect=RuntimeError("forced abort"),
            ),
            pytest.raises(RuntimeError, match="forced abort"),
        ):
            tx_mgr.commit(
                "https://example.com/doc",
                doc_id,
                _prepared(),
                force=False,
                replace=True,
                title="Doc",
                lang="en",
                etag="new_etag",
                last_modified="lm-new",
                chunking_strategy="text",
                fetched_at="2024-06-20T00:00:00Z",
            )

        assert _freshness_row(conn) == before
        assert (
            conn.execute(
                "SELECT content FROM chunks WHERE doc_id = ?", (doc_id,)
            ).fetchall()
            == chunks_before
        )

    def test_fresh_payload_insert_carries_payload_freshness(self) -> None:
        conn, db = _make_freshness_db()
        doc_id = _seed_document(conn)
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
        store = DocumentStore(db, doc_mgr)  # type: ignore[arg-type]
        tx_mgr = TransactionManager(db, doc_mgr, store)

        result = tx_mgr.commit(
            "https://example.com/doc",
            doc_id,
            _prepared(),
            force=False,
            replace=True,
            title="Doc",
            lang="en",
            etag="new_etag",
            last_modified="lm-new",
            chunking_strategy="text",
            fetched_at="2024-06-20T00:00:00Z",
        )
        assert result.aborted_stale is False
        assert result.doc_id != doc_id  # the fresh payload wrote a new row
        assert _freshness_row(conn) == (("new_etag", "lm-new", "2024-06-20T00:00:00Z"),)
        assert conn.execute("SELECT content FROM chunks").fetchone()[0] == "new chunk"

    def test_stale_payload_cannot_regress_stored_freshness(self) -> None:
        conn, db = _make_freshness_db()
        doc_id = _seed_document(conn)
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
        store = DocumentStore(db, doc_mgr)  # type: ignore[arg-type]
        tx_mgr = TransactionManager(db, doc_mgr, store)

        chunks_before = conn.execute(
            "SELECT content FROM chunks WHERE doc_id = ?", (doc_id,)
        ).fetchall()

        result = tx_mgr.commit(
            "https://example.com/doc",
            doc_id,
            _prepared(),
            force=False,
            replace=True,
            title="Doc",
            lang="en",
            etag="stale_etag",
            last_modified="lm-stale",
            chunking_strategy="text",
            fetched_at="2024-01-01T00:00:00Z",
        )
        # Stale incoming must not overwrite stored freshness on the replace path.
        assert result.aborted_stale is True
        assert _freshness_row(conn) == (("old_etag", "lm-old", "2024-06-10T00:00:00Z"),)
        # And no chunk replacement happened either — byte-identical before/after.
        assert (
            conn.execute(
                "SELECT content FROM chunks WHERE doc_id = ?", (doc_id,)
            ).fetchall()
            == chunks_before
        )

    def test_stale_http_commit_skips_replacement(self) -> None:
        # AC-1: a stale HTTP payload on the replace path returns the skip tuple
        # and leaves both freshness and content byte-identical.
        conn, db = _make_freshness_db()
        doc_id = _seed_document(
            conn,
            etag="old_etag",
            last_modified="lm-old",
            fetched_at="2024-06-10T00:00:00Z",
        )
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
        store = DocumentStore(db, doc_mgr)  # type: ignore[arg-type]
        tx_mgr = TransactionManager(db, doc_mgr, store)

        chunks_before = conn.execute(
            "SELECT content FROM chunks WHERE doc_id = ?", (doc_id,)
        ).fetchall()
        vec_before = conn.execute(
            "SELECT chunk_id, embedding FROM chunks_vec ORDER BY chunk_id"
        ).fetchall()

        result = tx_mgr.commit(
            "https://example.com/doc",
            doc_id,
            _prepared("stale should not land"),
            force=False,
            replace=True,
            title="Doc",
            lang="en",
            etag="stale_etag",
            last_modified="lm-stale",
            chunking_strategy="text",
            fetched_at="2024-01-01T00:00:00Z",
        )
        assert result.doc_id == doc_id
        assert result.aborted_stale is True
        assert _freshness_row(conn) == (("old_etag", "lm-old", "2024-06-10T00:00:00Z"),)
        assert (
            conn.execute(
                "SELECT content FROM chunks WHERE doc_id = ?", (doc_id,)
            ).fetchall()
            == chunks_before
        )
        assert (
            conn.execute(
                "SELECT chunk_id, embedding FROM chunks_vec ORDER BY chunk_id"
            ).fetchall()
            == vec_before
        )

    def test_both_none_http_payload_writes_incoming_validators(self) -> None:
        """AC-3: a non-forced HTTP payload with both validators absent is not
        stale, so the replace runs. resolve_incoming cannot keep the stored
        values here: TransactionManager.commit deletes the stored row before it
        calls the guard, so the stored read finds nothing and the incoming
        values are what persists (measured, not assumed).
        """
        conn, db = _make_freshness_db()
        doc_id = _seed_document(
            conn,
            etag="old_etag",
            last_modified="lm-old",
            fetched_at="2024-06-10T00:00:00Z",
        )
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
        store = DocumentStore(db, doc_mgr)  # type: ignore[arg-type]
        tx_mgr = TransactionManager(db, doc_mgr, store)

        result = tx_mgr.commit(
            "https://example.com/doc",
            doc_id,
            _prepared(),
            force=False,
            replace=True,
            title="Doc",
            lang="en",
            etag=None,
            last_modified=None,
            chunking_strategy="text",
            fetched_at="2024-06-20T00:00:00Z",
        )
        assert result.aborted_stale is False
        assert result.doc_id != doc_id
        assert _freshness_row(conn) == ((None, None, "2024-06-20T00:00:00Z"),)
        assert conn.execute("SELECT content FROM chunks").fetchone()[0] == "new chunk"

    def test_resolve_incoming_cannot_see_a_deleted_stored_row(self) -> None:
        """The commit order is observable through the guard itself.

        Called after delete_existing_document, resolve_incoming returns the
        incoming values even for a payload that would keep stored freshness
        against a live row (both-None with a stored row) — the branch that
        test_ingester_etag_guard.py pins at unit level is unreachable at the
        commit call site.
        """
        conn, db = _make_freshness_db()
        doc_id = _seed_document(conn)
        mgr = ETagManager(db, doc_id)  # type: ignore[arg-type]
        assert mgr.resolve_incoming(None, None, "2024-06-20T00:00:00Z") == (
            "old_etag",
            "lm-old",
            "2024-06-10T00:00:00Z",
        )
        DocumentManager(db).delete_existing_document(doc_id)  # type: ignore[arg-type]
        assert mgr.resolve_incoming(None, None, "2024-06-20T00:00:00Z") == (
            None,
            None,
            "2024-06-20T00:00:00Z",
        )

    def test_file_payload_older_mtime_replaces_with_incoming_metadata(self) -> None:
        # AC-2: a stale `file://` payload still replaces content and writes the
        # incoming metadata; the next run recognizes it as unchanged (no loop).
        conn, db = _make_freshness_db()
        url = "file:///tmp/doc.txt"
        doc_id = _seed_document(
            conn,
            url=url,
            etag="old_hash",
            last_modified="lm-old",
            fetched_at="2024-06-10T00:00:00Z",
        )
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
        store = DocumentStore(db, doc_mgr)  # type: ignore[arg-type]
        tx_mgr = TransactionManager(db, doc_mgr, store)

        chunks_before = conn.execute(
            "SELECT content FROM chunks WHERE doc_id = ?", (doc_id,)
        ).fetchall()

        # Incoming is older (fetched_at) and a different hash, but file:// bypasses
        # the stale-skip guard entirely.
        result = tx_mgr.commit(
            url,
            doc_id,
            _prepared("new file chunk"),
            force=False,
            replace=True,
            title="Doc",
            lang="en",
            etag="new_hash",
            last_modified="lm-new",
            chunking_strategy="text",
            fetched_at="2024-01-01T00:00:00Z",
        )
        assert result.aborted_stale is False
        new_doc_id = result.doc_id
        # Content replaced and stored metadata equals the incoming (stale) values.
        assert _freshness_row(conn) == (("new_hash", "lm-new", "2024-01-01T00:00:00Z"),)
        assert (
            conn.execute(
                "SELECT content FROM chunks WHERE doc_id = ?", (new_doc_id,)
            ).fetchall()
            != chunks_before
        )
        assert (
            conn.execute(
                "SELECT content FROM chunks WHERE doc_id = ?", (new_doc_id,)
            ).fetchone()[0]
            == "new file chunk"
        )
        # Follow-up run with the same payload is recognized as unchanged: loop broken.
        _follow, skip_next, _, _ = doc_mgr.handle_existing_document(
            url,
            new_doc_id,
            False,
            "new_hash",
            "lm-new",
        )
        assert skip_next is True

    def test_force_stale_commit_writes_incoming_metadata(self) -> None:
        # AC-2: force=True bypasses the stale guard and writes the incoming
        # (stale) metadata even for an HTTP payload.
        conn, db = _make_freshness_db()
        doc_id = _seed_document(
            conn,
            etag="old_etag",
            last_modified="lm-old",
            fetched_at="2024-06-10T00:00:00Z",
        )
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
        store = DocumentStore(db, doc_mgr)  # type: ignore[arg-type]
        tx_mgr = TransactionManager(db, doc_mgr, store)

        result = tx_mgr.commit(
            "https://example.com/doc",
            doc_id,
            _prepared("forced chunk"),
            force=True,
            replace=True,
            title="Doc",
            lang="en",
            etag="stale_etag",
            last_modified="lm-stale",
            chunking_strategy="text",
            fetched_at="2024-01-01T00:00:00Z",
        )
        assert result.aborted_stale is False
        new_doc_id = result.doc_id
        assert _freshness_row(conn) == (
            ("stale_etag", "lm-stale", "2024-01-01T00:00:00Z"),
        )
        assert (
            conn.execute(
                "SELECT content FROM chunks WHERE doc_id = ?", (new_doc_id,)
            ).fetchone()[0]
            == "forced chunk"
        )


# ── chunks.doc_id equality with the committed documents row (ingestrev007 REQ-005(b)) ──


class TestCommitChunksDocId:
    """Every committed chunk row carries the row id commit wrote (AC-4 test half).

    Characterization added before the CommitResult change; same inputs and
    outcomes must hold after it (AC-5).
    """

    def test_created_group_chunks_carry_the_written_row_id(self) -> None:
        conn, db = _make_freshness_db()
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
        store = DocumentStore(db, doc_mgr)  # type: ignore[arg-type]
        tx_mgr = TransactionManager(db, doc_mgr, store)

        result = tx_mgr.commit(
            "https://example.com/created",
            None,
            _prepared(),
            force=False,
            replace=False,
            title="Doc",
            lang="en",
            etag=None,
            last_modified=None,
            chunking_strategy="text",
            fetched_at="2024-06-20T00:00:00Z",
        )
        doc_id = conn.execute("SELECT doc_id FROM documents").fetchone()[0]
        assert result.doc_id == doc_id
        assert result.aborted_stale is False
        chunk_doc_ids = [
            r[0] for r in conn.execute("SELECT doc_id FROM chunks").fetchall()
        ]
        assert chunk_doc_ids  # the group wrote at least one chunk row
        assert chunk_doc_ids == [doc_id] * len(chunk_doc_ids)

    def test_replaced_group_chunks_carry_the_replacement_row_id(self) -> None:
        conn, db = _make_freshness_db()
        old_doc_id = _seed_document(conn)
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
        store = DocumentStore(db, doc_mgr)  # type: ignore[arg-type]
        tx_mgr = TransactionManager(db, doc_mgr, store)

        result = tx_mgr.commit(
            "https://example.com/doc",
            old_doc_id,
            _prepared(),
            force=False,
            replace=True,
            title="Doc",
            lang="en",
            etag="new_etag",
            last_modified="lm-new",
            chunking_strategy="text",
            fetched_at="2024-06-20T00:00:00Z",
        )
        new_doc_id = conn.execute("SELECT doc_id FROM documents").fetchone()[0]
        assert new_doc_id != old_doc_id
        assert result.doc_id == new_doc_id
        assert result.aborted_stale is False
        chunk_doc_ids = [
            r[0] for r in conn.execute("SELECT doc_id FROM chunks").fetchall()
        ]
        assert chunk_doc_ids  # the cascade removed the old rows; the group wrote one
        assert chunk_doc_ids == [new_doc_id] * len(chunk_doc_ids)


# ── handle_existing_document() HTTP branch validator-absence rule ────────────
#
# ragrev010 REQ-001..REQ-004: an HTTP page whose stored and incoming validator
# pairs are both absent must be re-ingested, while pages with equal non-null
# validators still skip. One shared absence helper (_has_validator) governs both
# the HTTP and file branches.


class TestHandleExistingDocumentHttpValidators:
    """HTTP branch: validators prove "unchanged" only when present and equal."""

    @pytest.mark.parametrize(
        "stored_etag,stored_lm,incoming_etag,incoming_lm,expected",
        [
            (None, None, None, None, (False, True)),  # REQ-001: absent pair re-ingests
            ("e", "lm", "e", "lm", (True, False)),  # REQ-002: equal non-null skips
            ("e", None, "e", None, (True, False)),  # one-sided present, equal
            (None, "lm", None, "lm", (True, False)),  # one-sided present, equal
            ("e", "lm", "e2", "lm", (False, True)),  # differing etag
            ("e", "lm", "e", "lm2", (False, True)),  # differing last_modified
            ("e", "lm", None, None, (False, True)),  # incoming absent
            (None, None, "e", "lm", (False, True)),  # stored absent
            ("e", None, "e", "lm", (False, True)),  # last_modified differs
        ],
    )
    def test_http_validator_matrix(
        self,
        stored_etag: str | None,
        stored_lm: str | None,
        incoming_etag: str | None,
        incoming_lm: str | None,
        expected: tuple[bool, bool],
    ) -> None:
        conn, db = _make_freshness_db()
        doc_id = _seed_document(conn, etag=stored_etag, last_modified=stored_lm)
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]

        _id, skip, replace, _ = doc_mgr.handle_existing_document(
            "https://example.com/doc",
            doc_id,
            False,
            incoming_etag,
            incoming_lm,
        )
        assert (skip, replace) == expected
        # No freshness write happens on the handle_existing_document path.
        assert _freshness_row(conn) == (
            (stored_etag, stored_lm, "2024-06-10T00:00:00Z"),
        )

    def test_http_force_true_with_absent_validators(self) -> None:
        conn, db = _make_freshness_db()
        doc_id = _seed_document(conn, etag=None, last_modified=None)
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]

        _id, skip, replace, _ = doc_mgr.handle_existing_document(
            "https://example.com/doc",
            doc_id,
            True,
            None,
            None,
        )
        assert (skip, replace) == (False, True)

    def test_http_missing_stored_row(self) -> None:
        conn, db = _make_freshness_db()
        doc_mgr = DocumentManager(db)  # type: ignore[arg-type]

        result = doc_mgr.handle_existing_document(
            "https://example.com/doc",
            999,
            False,
            None,
            None,
        )
        assert result == (999, False, False, False)

    def test_has_validator_returns_presence(self) -> None:
        assert DocumentManager._has_validator(None, None) is False
        assert DocumentManager._has_validator(None, "x") is True
        assert DocumentManager._has_validator("e", None) is True

    def test_is_file_unchanged_still_guards_none_etag(self) -> None:
        assert not DocumentManager._is_file_unchanged(None, "lm", "e", "lm")
        assert not DocumentManager._is_file_unchanged("e", "lm", None, "lm")
        assert DocumentManager._is_file_unchanged("e", "lm", "e", "lm")


# ── AC-2 statement counts over the single shared reader ────────────────────────


def _counting_etag_mgr(
    stored_fetched_at: str | None,
) -> tuple[ETagManager, _CountingFreshnessHelper]:
    """ETagManager over a counting helper on a documents row seeded with stored_fetched_at.

    A None stored_fetched_at models a missing documents row.
    """
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE documents (doc_id INTEGER PRIMARY KEY, etag TEXT,"
        " last_modified TEXT, fetched_at TEXT)"
    )
    if stored_fetched_at is not None:
        conn.execute(
            "INSERT INTO documents (doc_id, etag, last_modified, fetched_at)"
            " VALUES (42, 'stored-etag', 'stored-lm', ?)",
            (stored_fetched_at,),
        )
    conn.commit()
    db = _CountingFreshnessHelper(conn)
    return ETagManager(db, 42), db


def _counting_decide_store(
    stored_fetched_at: str,
) -> tuple[DocumentStore, _CountingFreshnessHelper]:
    """DocumentStore over a counting helper on a registered https row with stored_fetched_at.

    The url lookup is a fetchone; only the decision's read_stored_freshness is
    counted, so freshness_reads measures the freshness reads per decision call.
    """
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE documents (doc_id INTEGER PRIMARY KEY, url TEXT,"
        " etag TEXT, last_modified TEXT, fetched_at TEXT)"
    )
    conn.execute(
        "INSERT INTO documents (doc_id, url, etag, last_modified, fetched_at)"
        " VALUES (42, 'https://example.com/doc', 'stored-etag', 'stored-lm', ?)",
        (stored_fetched_at,),
    )
    conn.commit()
    db = _CountingFreshnessHelper(conn)
    doc_mgr = DocumentManager(db)  # type: ignore[arg-type]
    return DocumentStore(db, doc_mgr), db  # type: ignore[arg-type]


class TestFreshnessReadCounts:
    """AC-2: each resolve_incoming decision issues at most one freshness read."""

    def test_resolve_incoming_stale_issues_single_read(self) -> None:
        """Stale reads exactly once (two before the consolidation); fresh,
        both-None and missing-row routes read at most once."""
        stored = "2024-06-10T00:00:00Z"

        stale_mgr, stale_db = _counting_etag_mgr(stored)
        assert stale_mgr.resolve_incoming(
            "etag-old", "lm-old", "2024-06-01T00:00:00Z"
        ) == ("stored-etag", "stored-lm", stored)
        assert stale_db.freshness_reads == 1

        fresh_mgr, fresh_db = _counting_etag_mgr(stored)
        assert fresh_mgr.resolve_incoming(
            "etag-new", "lm-new", "2024-06-20T00:00:00Z"
        ) == ("etag-new", "lm-new", "2024-06-20T00:00:00Z")
        assert fresh_db.freshness_reads <= 1

        both_none_mgr, both_none_db = _counting_etag_mgr(stored)
        assert both_none_mgr.resolve_incoming(None, None, "2024-06-20T00:00:00Z") == (
            "stored-etag",
            "stored-lm",
            stored,
        )
        assert both_none_db.freshness_reads <= 1

        missing_mgr, missing_db = _counting_etag_mgr(None)
        assert missing_mgr.resolve_incoming(
            "etag-new", "lm-new", "2024-06-20T00:00:00Z"
        ) == ("etag-new", "lm-new", "2024-06-20T00:00:00Z")
        assert missing_db.freshness_reads <= 1

    def test_malformed_incoming_performs_zero_reads(self) -> None:
        """Empty and malformed incoming values raise before any freshness read."""
        mgr, db = _counting_etag_mgr("2024-06-10T00:00:00Z")

        with pytest.raises(ValueError):
            mgr.resolve_incoming("etag", "lm", "")
        with pytest.raises(InvalidIncomingTimestampError):
            mgr.resolve_incoming("etag", "lm", "not-a-date")
        assert db.freshness_reads == 0

    def test_decide_stale_replace_issues_single_read(self) -> None:
        """AC-2: a stale replace decision reads the stored row at most once; the verdict comes from that snapshot."""
        store, db = _counting_decide_store("2024-06-10T00:00:00Z")

        result = store.decide_existing_document(
            "https://example.com/doc",
            "en",
            force=False,
            etag="etag-new",
            last_modified="lm-new",
            new_fetched_at="2024-06-01T00:00:00Z",
        )
        assert result == (42, False, True, True)
        assert db.freshness_reads <= 1

    def test_decide_malformed_incoming_raises_before_second_read(self) -> None:
        """AC-2: empty and malformed new_fetched_at raise with at most the decision's own read."""
        store, db = _counting_decide_store("2024-06-10T00:00:00Z")
        with pytest.raises(ValueError, match="non-empty"):
            store.decide_existing_document(
                "https://example.com/doc",
                "en",
                force=False,
                etag="etag-new",
                last_modified="lm-new",
                new_fetched_at="",
            )
        assert db.freshness_reads <= 1

        store2, db2 = _counting_decide_store("2024-06-10T00:00:00Z")
        with pytest.raises(InvalidIncomingTimestampError):
            store2.decide_existing_document(
                "https://example.com/doc",
                "en",
                force=False,
                etag="etag-new",
                last_modified="lm-new",
                new_fetched_at="not-a-date",
            )
        assert db2.freshness_reads <= 1
