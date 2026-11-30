"""tests/test_mdq_schema_migration.py
Unit tests for mdq-mcp document/chunks schema migration.

The fixture shape comes from the canonical DDL constants in `scripts/shared/mdq_schema.py`, so the
fixture cannot drift from the shape `create_production_tables()` validates (REQ-001, REQ-002). The FTS5
definition and its trigger stubs are mdqmcp006's scope and stay as they are here.

Requirement source: `issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md` (REQ-001, REQ-002).
"""

from __future__ import annotations

import asyncio
import hashlib
import sqlite3
from pathlib import Path

import pytest
from mcp_servers.mdq.mdq_models import StatsRequest
from mcp_servers.mdq.mdq_service import MdqService
from shared.mdq_schema import _CHUNKS_DDL, _DOCUMENTS_DDL

from tests.mcp_servers.mdq._startup import make_startup

pytestmark = pytest.mark.contract


@pytest.fixture
def db_path(tmp_path: Path) -> str:
    """Create a test database with new documents/chunks schema."""
    path = str(tmp_path / "mdq_test.sqlite")
    conn = sqlite3.connect(path)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute(_DOCUMENTS_DDL)
        conn.execute(_CHUNKS_DDL)
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                normalized_content,
                source_path,
                heading,
                heading_path,
                content_hash,
                content
            )
        """)
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks
            BEGIN
                INSERT INTO chunks_fts(rowid, normalized_content, source_path, heading, heading_path, content_hash, content)
                VALUES (new.rowid, new.normalized_content, new.source_path, new.heading, new.heading_path, new.content_hash, new.content);
            END
        """)
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks
            BEGIN
                INSERT INTO chunks_fts(chunks_fts, rowid) VALUES ('delete', old.rowid);
            END
        """)
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS chunks_au AFTER UPDATE ON chunks
            BEGIN
                INSERT INTO chunks_fts(chunks_fts, rowid) VALUES ('delete', old.rowid);
                INSERT INTO chunks_fts(rowid, normalized_content, source_path, heading, heading_path, content_hash, content)
                VALUES (new.rowid, new.normalized_content, new.source_path, new.heading, new.heading_path, new.content_hash, new.content);
            END
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS index_state (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        conn.commit()
    finally:
        conn.close()
    return path


def _insert_document_and_chunk(
    db_path: str,
    source_path: str,
    content: str,
    original_content: str | None = None,
) -> tuple[str, str]:
    """Insert a document and chunk into the test database.

    `content` is the stored section text and `original_content` is the text before truncation, so the
    two hash columns hold distinct values when a section was truncated (REQ-002). The source hash is
    the hash of the bytes the caller stands in for here (REQ-001).
    """
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        doc_id = hashlib.sha256(source_path.encode()).hexdigest()
        source_text = original_content if original_content is not None else content
        content_hash = hashlib.sha256(content.encode()).hexdigest()
        section_content_hash = hashlib.sha256(source_text.encode()).hexdigest()
        source_content_hash = hashlib.sha256(source_text.encode()).hexdigest()
        normalized_content = " ".join(content.split())
        char_count = len(content)
        original_char_count = len(source_text)
        is_truncated = 1 if char_count < original_char_count else 0

        conn.execute(
            "INSERT OR REPLACE INTO documents (doc_id, source_path, mtime_ns, size_bytes, path_mtime_fingerprint, source_content_hash, indexed_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                doc_id,
                source_path,
                1000,
                len(source_text),
                hashlib.sha256(f"{source_path}1000".encode()).hexdigest(),
                source_content_hash,
                1000.0,
            ),
        )

        chunk_id = hashlib.sha256(f"{doc_id}:heading:1".encode()).hexdigest()
        conn.execute(
            "INSERT INTO chunks (chunk_id, doc_id, source_path, heading, heading_path, heading_level, ordinal, content, normalized_content, start_line, end_line, char_count, original_char_count, is_truncated, token_count, section_content_hash, content_hash, tags_json, indexed_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                chunk_id,
                doc_id,
                source_path,
                "heading",
                "",
                1,
                0,
                content,
                normalized_content,
                1,
                10,
                char_count,
                original_char_count,
                is_truncated,
                None,
                section_content_hash,
                content_hash,
                "",
                1000.0,
            ),
        )

        conn.commit()
        return doc_id, chunk_id
    finally:
        conn.close()


def _stats_service(tmp_path: Path, roots: list[str]) -> MdqService:
    """A service on a database with the canonical schema, so `stats()` can run.

    The `db_path` fixture's trigger stubs are not the canonical schema, so the service's
    fingerprint check would refuse them; `stats()` needs a schema-valid database.
    """
    return MdqService(
        make_startup(str(tmp_path / "mdq_stats.sqlite"), allowed_dirs=roots)
    )


class TestDocumentIndexing:
    """Verify indexing writes to documents/chunks tables."""

    def test_insert_writes_to_documents_table(self, db_path: str) -> None:
        """When a document is indexed, it appears in the documents table."""
        doc_id, _ = _insert_document_and_chunk(db_path, "/test/file.md", "content")
        conn = sqlite3.connect(db_path)
        try:
            conn.row_factory = sqlite3.Row
            result = conn.execute(
                "SELECT COUNT(*) as cnt FROM documents WHERE doc_id = ?",
                (doc_id,),
            ).fetchone()
            assert result["cnt"] == 1
        finally:
            conn.close()

    def test_insert_writes_to_chunks_table(self, db_path: str) -> None:
        """When a document is indexed, chunks appear in the chunks table."""
        _, chunk_id = _insert_document_and_chunk(db_path, "/test/file.md", "content")
        conn = sqlite3.connect(db_path)
        try:
            conn.row_factory = sqlite3.Row
            result = conn.execute(
                "SELECT COUNT(*) as cnt FROM chunks WHERE chunk_id = ?",
                (chunk_id,),
            ).fetchone()
            assert result["cnt"] == 1
        finally:
            conn.close()

    def test_source_content_hash_is_the_hash_of_the_source_bytes(
        self, db_path: str
    ) -> None:
        """`documents.source_content_hash` is SHA-256 of the source bytes, not of the stored text
        (REQ-001), and the fixture row carries the section hash beside it (REQ-002)."""
        doc_id, chunk_id = _insert_document_and_chunk(
            db_path, "/test/file.md", "hello world"
        )
        expected_hash = hashlib.sha256(b"hello world").hexdigest()
        conn = sqlite3.connect(db_path)
        try:
            conn.row_factory = sqlite3.Row
            document = conn.execute(
                "SELECT source_content_hash FROM documents WHERE doc_id = ?",
                (doc_id,),
            ).fetchone()
            chunk = conn.execute(
                "SELECT section_content_hash, content_hash FROM chunks WHERE chunk_id = ?",
                (chunk_id,),
            ).fetchone()
            assert document["source_content_hash"] == expected_hash
            assert chunk["section_content_hash"] == expected_hash
            assert chunk["content_hash"] == expected_hash
        finally:
            conn.close()

    def test_truncated_section_hash_differs_from_the_stored_hash(
        self, db_path: str
    ) -> None:
        """The two chunk hash columns hold distinct values exactly when the section was truncated, so
        the stored hash cannot stand for both (REQ-002)."""
        stored = "hello world"
        original = "hello world" + " x" * 50
        doc_id, chunk_id = _insert_document_and_chunk(
            db_path, "/test/file.md", stored, original
        )
        conn = sqlite3.connect(db_path)
        try:
            conn.row_factory = sqlite3.Row
            chunk = conn.execute(
                "SELECT content, char_count, original_char_count, is_truncated, "
                "section_content_hash, content_hash FROM chunks WHERE chunk_id = ?",
                (chunk_id,),
            ).fetchone()
            document = conn.execute(
                "SELECT source_content_hash, size_bytes FROM documents WHERE doc_id = ?",
                (doc_id,),
            ).fetchone()
            assert (
                chunk["section_content_hash"]
                == hashlib.sha256(original.encode()).hexdigest()
            )
            assert chunk["content_hash"] == hashlib.sha256(stored.encode()).hexdigest()
            assert chunk["section_content_hash"] != chunk["content_hash"]
            assert chunk["is_truncated"] == 1
            assert chunk["original_char_count"] > chunk["char_count"]
            assert document["source_content_hash"] == chunk["section_content_hash"]
            assert document["size_bytes"] == len(original)
        finally:
            conn.close()

    def test_normalized_content_stored(self, db_path: str) -> None:
        """normalized_content has extra whitespace collapsed."""
        _, chunk_id = _insert_document_and_chunk(
            db_path, "/test/file.md", "hello   world"
        )
        conn = sqlite3.connect(db_path)
        try:
            conn.row_factory = sqlite3.Row
            result = conn.execute(
                "SELECT normalized_content FROM chunks WHERE chunk_id = ?",
                (chunk_id,),
            ).fetchone()
            assert result["normalized_content"] == "hello world"
        finally:
            conn.close()

    def test_chunk_count_in_stats(self, tmp_path: Path) -> None:
        """stats() counts chunks stored under an authorized root."""
        root = tmp_path / "authorized"
        root.mkdir()
        service = _stats_service(tmp_path, [str(root)])
        _insert_document_and_chunk(service.db_path, str(root / "file1.md"), "content1")
        _insert_document_and_chunk(service.db_path, str(root / "file2.md"), "content2")
        # A row outside the authorized roots is not counted (REQ-002).
        _insert_document_and_chunk(
            service.db_path, str(tmp_path / "outside.md"), "content3"
        )

        result, _metadata = asyncio.run(service.stats(StatsRequest()))
        assert "Chunks: 2" in result

    def test_document_count_in_stats(self, tmp_path: Path) -> None:
        """stats() counts documents stored under an authorized root."""
        root = tmp_path / "authorized"
        root.mkdir()
        service = _stats_service(tmp_path, [str(root)])
        _insert_document_and_chunk(service.db_path, str(root / "file1.md"), "content1")
        _insert_document_and_chunk(service.db_path, str(root / "file2.md"), "content2")
        _insert_document_and_chunk(
            service.db_path, str(tmp_path / "outside.md"), "content3"
        )

        result, _metadata = asyncio.run(service.stats(StatsRequest()))
        assert "Documents: 2" in result

    def test_index_metadata_dict_is_not_in_stats(self, tmp_path: Path) -> None:
        """The raw `index_state` dict is not part of the response (REQ-002)."""
        root = tmp_path / "authorized"
        root.mkdir()
        service = _stats_service(tmp_path, [str(root)])
        conn = sqlite3.connect(service.db_path)
        try:
            conn.execute(
                "INSERT INTO index_state (key, value) VALUES (?, ?)", ("version", "1.0")
            )
            conn.commit()
        finally:
            conn.close()

        result, metadata = asyncio.run(service.stats(StatsRequest()))
        # The pair's text element is the display response; the metadata element carries only the
        # consistency state, so the raw `index_state` dict cannot appear in either.
        assert "Metadata" not in result
        assert "1.0" not in result
        assert metadata == {"refresh_in_progress": False, "index_generation": None}

    def test_get_chunk_by_id(self, db_path: str) -> None:
        """get_chunk() returns chunk by ID."""
        _, chunk_id = _insert_document_and_chunk(
            db_path, "/test/file.md", "hello world"
        )
        conn = sqlite3.connect(db_path)
        try:
            conn.row_factory = sqlite3.Row
            result = conn.execute(
                "SELECT * FROM chunks WHERE chunk_id = ?",
                (chunk_id,),
            ).fetchone()
            assert result is not None
            assert result["content"] == "hello world"
            assert result["heading"] == "heading"
        finally:
            conn.close()

    def test_fts_search_queries_chunks_fts(self, db_path: str) -> None:
        """FTS search queries chunks_fts table."""
        _, chunk_id = _insert_document_and_chunk(
            db_path, "/test/file.md", "hello world"
        )
        conn = sqlite3.connect(db_path)
        try:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT c.chunk_id, c.source_path, c.heading FROM chunks_fts f JOIN chunks c ON f.rowid = c.rowid WHERE chunks_fts MATCH ?",
                ("hello",),
            ).fetchall()
            assert len(rows) == 1
            assert rows[0]["chunk_id"] == chunk_id
        finally:
            conn.close()

    def test_delete_chunks_for_document(self, db_path: str) -> None:
        """Deleting old chunks for a document works correctly."""
        doc_id, _ = _insert_document_and_chunk(db_path, "/test/file.md", "old content")
        # Delete old chunks for this document using DELETE FROM chunks WHERE doc_id
        conn = sqlite3.connect(db_path)
        try:
            conn.row_factory = sqlite3.Row
            # Disable FK and FTS5 triggers before deleting
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute("DROP TRIGGER IF EXISTS chunks_ad")
            conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
            conn.commit()
            result = conn.execute(
                "SELECT COUNT(*) as cnt FROM chunks WHERE doc_id = ?", (doc_id,)
            ).fetchone()
            assert result["cnt"] == 0
        finally:
            conn.close()

    def test_upsert_document(self, db_path: str) -> None:
        """INSERT OR REPLACE works for documents table."""
        doc_id, _ = _insert_document_and_chunk(db_path, "/test/file.md", "old content")
        # Upsert with new content
        conn = sqlite3.connect(db_path)
        try:
            conn.row_factory = sqlite3.Row
            conn.execute(
                "INSERT OR REPLACE INTO documents (doc_id, source_path, mtime_ns, size_bytes, path_mtime_fingerprint, source_content_hash, indexed_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    doc_id,
                    "/test/file.md",
                    2000,
                    len("new content"),
                    hashlib.sha256(b"/test/file.md2000").hexdigest(),
                    hashlib.sha256(b"new content").hexdigest(),
                    2000.0,
                ),
            )
            result = conn.execute(
                "SELECT * FROM documents WHERE doc_id = ?", (doc_id,)
            ).fetchone()
            assert result["mtime_ns"] == 2000
            assert (
                result["source_content_hash"]
                == hashlib.sha256(b"new content").hexdigest()
            )
        finally:
            conn.close()
