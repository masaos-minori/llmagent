#!/usr/bin/env python3
"""tests/mcp_servers/mdq/test_mdq_health_stale.py

Unit tests for mdq-mcp's stale-state counts. `stale_document_count` keeps its meaning as the count
of documents in the `stale` state, and the per-state block is additive to it. Covers the canonical
documents/chunks shape; see also tests/mcp_servers/mdq/test_mdq_health_endpoint.py.

Requirement source: `issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md` (REQ-004).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from mcp_servers.mdq.db_schema import create_production_tables
from mcp_servers.mdq.health_check import _check_stale_documents, _collect_index_stats
from mcp_servers.mdq.mdq_models import STALE_STATES

pytestmark = pytest.mark.characterization

# A stored row whose fields cannot be compared is the unknown state, so an empty hash field is what
# separates it from the stale state even when the timestamp comparison would say stale.
BASE_INDEXED_AT = 1000.0
STALE_MTIME_NS = int(1001.0 * 1e9)
FRESH_MTIME_NS = int(999.0 * 1e9)


def _connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


class TestStaleDocumentCountNewSchema:
    """Verify the per-state counts and the preserved `stale_document_count` key."""

    def _create_db(self, tmp_path: Path) -> str:
        """Create a test database with the canonical documents/chunks shape."""
        path = str(tmp_path / "mdq_test_new.sqlite")
        conn = sqlite3.connect(path)
        try:
            create_production_tables(conn, path, 5000)
        finally:
            conn.close()
        return path

    def _insert_documents(
        self,
        db_path: str,
        rows: list[tuple[str, str, int, float, str, str]],
    ) -> None:
        """Insert document rows with the persisted fingerprint fields (REQ-002)."""
        conn = sqlite3.connect(db_path)
        try:
            for (
                doc_id,
                source_path,
                mtime_ns,
                indexed_at,
                fingerprint,
                source_hash,
            ) in rows:
                conn.execute(
                    "INSERT INTO documents (doc_id, source_path, mtime_ns, size_bytes, "
                    "path_mtime_fingerprint, source_content_hash, indexed_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        doc_id,
                        source_path,
                        mtime_ns,
                        1024,
                        fingerprint,
                        source_hash,
                        indexed_at,
                    ),
                )
            conn.commit()
        finally:
            conn.close()

    def _insert_chunk_without_document_row(self, db_path: str, chunk_id: str) -> None:
        """Store an orphan chunk: with foreign keys on this shape cannot be inserted, so the row
        stands for a record that predates FK enforcement."""
        conn = sqlite3.connect(db_path)
        try:
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute(
                "INSERT INTO chunks (chunk_id, doc_id, source_path, heading, content, "
                "start_line, end_line, section_content_hash, content_hash, indexed_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    chunk_id,
                    "no-such-doc",
                    "/test/orphan.md",
                    "Heading",
                    "content",
                    1,
                    2,
                    "abc123",
                    "abc123",
                    BASE_INDEXED_AT,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def test_stale_count_zero_when_fresh(self, tmp_path: Path) -> None:
        """When mtime_ns <= indexed_at * 1e9, the stale count stays 0."""
        db_path = self._create_db(tmp_path)
        self._insert_documents(
            db_path,
            [("doc1", "/test/file1.md", FRESH_MTIME_NS, BASE_INDEXED_AT, "fp", "h")],
        )
        conn = _connect(db_path)
        try:
            counts = _check_stale_documents(conn)
        finally:
            conn.close()
        assert counts is not None
        assert counts["stale"] == 0
        assert counts["fresh"] == 1

    def test_stale_count_positive_when_outdated(self, tmp_path: Path) -> None:
        """When mtime_ns > indexed_at * 1e9, the stale count is the state count."""
        db_path = self._create_db(tmp_path)
        self._insert_documents(
            db_path,
            [("doc1", "/test/file1.md", STALE_MTIME_NS, BASE_INDEXED_AT, "fp", "h")],
        )
        conn = _connect(db_path)
        try:
            counts = _check_stale_documents(conn)
        finally:
            conn.close()
        assert counts is not None
        assert counts["stale"] == 1
        assert counts["fresh"] == 0

    def test_stale_count_mixed(self, tmp_path: Path) -> None:
        """When some docs are fresh and some are stale, the per-state counts separate them."""
        db_path = self._create_db(tmp_path)
        self._insert_documents(
            db_path,
            [
                ("doc1", "/test/file1.md", STALE_MTIME_NS, BASE_INDEXED_AT, "fp", "h"),
                ("doc2", "/test/file2.md", FRESH_MTIME_NS, BASE_INDEXED_AT, "fp", "h"),
            ],
        )
        conn = _connect(db_path)
        try:
            counts = _check_stale_documents(conn)
        finally:
            conn.close()
        assert counts is not None
        assert counts["stale"] == 1
        assert counts["fresh"] == 1

    def test_incomparable_row_is_the_unknown_state_not_stale(
        self, tmp_path: Path
    ) -> None:
        """A row whose stored hash fields are empty is `unknown`, so it is not counted as stale even
        though its timestamps would satisfy the stale comparison."""
        db_path = self._create_db(tmp_path)
        self._insert_documents(
            db_path,
            [("doc1", "/test/file1.md", STALE_MTIME_NS, BASE_INDEXED_AT, "", "")],
        )
        conn = _connect(db_path)
        try:
            counts = _check_stale_documents(conn)
        finally:
            conn.close()
        assert counts is not None
        assert counts["unknown"] == 1
        assert counts["stale"] == 0

    def test_orphan_chunk_is_the_inconsistent_state(self, tmp_path: Path) -> None:
        """A chunk with no document row is counted under `inconsistent`, the state the documents
        table cannot show on its own."""
        db_path = self._create_db(tmp_path)
        self._insert_documents(
            db_path,
            [("doc1", "/test/file1.md", FRESH_MTIME_NS, BASE_INDEXED_AT, "fp", "h")],
        )
        self._insert_chunk_without_document_row(db_path, "chunk1")
        conn = _connect(db_path)
        try:
            counts = _check_stale_documents(conn)
        finally:
            conn.close()
        assert counts is not None
        assert counts["inconsistent"] == 1

    def test_state_counts_cover_every_row(self, tmp_path: Path) -> None:
        """The sum of the state counts equals the number of document rows plus the orphan-chunk
        count, and the map carries exactly the closed vocabulary."""
        db_path = self._create_db(tmp_path)
        self._insert_documents(
            db_path,
            [
                ("doc1", "/test/file1.md", STALE_MTIME_NS, BASE_INDEXED_AT, "fp", "h"),
                ("doc2", "/test/file2.md", FRESH_MTIME_NS, BASE_INDEXED_AT, "fp", "h"),
                ("doc3", "/test/file3.md", STALE_MTIME_NS, BASE_INDEXED_AT, "", ""),
            ],
        )
        self._insert_chunk_without_document_row(db_path, "chunk1")
        conn = _connect(db_path)
        try:
            counts = _check_stale_documents(conn)
            doc_rows = conn.execute("SELECT COUNT(*) AS cnt FROM documents").fetchone()[
                "cnt"
            ]
            orphan_rows = conn.execute(
                "SELECT COUNT(*) AS cnt FROM chunks WHERE NOT EXISTS "
                "(SELECT 1 FROM documents WHERE documents.doc_id = chunks.doc_id)"
            ).fetchone()["cnt"]
        finally:
            conn.close()
        assert counts is not None
        assert set(counts) == set(STALE_STATES)
        assert sum(counts.values()) == doc_rows + orphan_rows

    def test_preserved_key_equals_the_stale_state_count(self, tmp_path: Path) -> None:
        """`stale_document_count` keeps its meaning through the shared definition (REQ-004)."""
        db_path = self._create_db(tmp_path)
        self._insert_documents(
            db_path,
            [("doc1", "/test/file1.md", STALE_MTIME_NS, BASE_INDEXED_AT, "fp", "h")],
        )
        conn = _connect(db_path)
        try:
            stats = _collect_index_stats(conn)
        finally:
            conn.close()
        assert stats["stale_document_count"] == 1
        assert stats["stale_state_counts"] == {
            "fresh": 0,
            "stale": 1,
            "missing": 0,
            "unknown": 0,
            "inconsistent": 0,
        }

    def test_stale_count_with_corrupt_db(self, tmp_path: Path) -> None:
        """A fixture that is not the canonical shape keeps its `None` expectation."""
        conn = sqlite3.connect(str(tmp_path / "mdq_test_corrupt.sqlite"))
        try:
            assert _check_stale_documents(conn) is None
        finally:
            conn.close()


class TestStaleDocumentCountNoDocumentsTable:
    """Verify `_check_stale_documents()` returns None when the documents table is missing."""

    def test_returns_none_when_no_documents_table(self, tmp_path: Path) -> None:
        """When the documents table does not exist, the state counts are None (not raised), so the
        schema-error path and the key-presence behavior stay unchanged. The chunks table is present,
        so the `inconsistent` count cannot be reached before the documents query fails."""
        path = str(tmp_path / "mdq_test_no_docs.sqlite")
        conn = sqlite3.connect(path)
        try:
            conn.execute(
                """
                CREATE TABLE chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chunk_id TEXT UNIQUE NOT NULL,
                    doc_id TEXT NOT NULL,
                    source_path TEXT NOT NULL,
                    heading TEXT NOT NULL,
                    content TEXT NOT NULL,
                    indexed_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE VIRTUAL TABLE chunks_fts USING fts5(
                    normalized_content, source_path, heading, heading_path, content_hash, content
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

        conn = _connect(path)
        try:
            assert _check_stale_documents(conn) is None
        finally:
            conn.close()
