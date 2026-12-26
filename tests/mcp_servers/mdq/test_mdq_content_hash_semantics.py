#!/usr/bin/env python3
"""tests/mcp_servers/mdq/test_mdq_content_hash_semantics.py

Production-writer hash semantics for `scripts/mcp_servers/mdq/index_write.py`
(REQ-001, REQ-002; source issue
`issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md`).

Every case writes a real file and reads the stored row back, so a stored value that was
not computed from what the writer actually wrote is visible: the source hash must follow
the bytes, the path/mtime fingerprint must follow the timestamp, and the two chunk hashes
must differ exactly when truncation happened.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import sqlite3
from pathlib import Path
from typing import cast

import pytest
from mcp_servers.mdq.index_write import write_document_chunks
from mcp_servers.mdq.indexer import index_paths
from mcp_servers.mdq.mdq_models import IndexPathsRequest, ParseMarkdownRequest
from mcp_servers.mdq.mdq_service import MdqService
from mcp_servers.mdq.parser import parse_markdown

from tests.mcp_servers.mdq._startup import make_startup

pytestmark = pytest.mark.contract


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@pytest.fixture()
def md_file(tmp_path: Path) -> Path:
    """A real file on disk, so the writer reads bytes rather than a fixture value."""
    f = tmp_path / "test.md"
    f.write_text("# Hello\n\nWorld")
    return f


class TestSourceHashFromBytes:
    """REQ-001: the source hash follows the bytes, the fingerprint follows the mtime."""

    @pytest.fixture()
    def service(self, tmp_path: Path) -> MdqService:
        svc = MdqService(make_startup(str(tmp_path / "mdq.sqlite")))
        svc._allowed_dirs = [str(tmp_path)]
        return svc

    def _doc_row(self, service: MdqService, path: Path) -> sqlite3.Row:
        conn = service._get_db_connection()
        try:
            row = conn.execute(
                "SELECT * FROM documents WHERE source_path = ?", (str(path),)
            ).fetchone()
        finally:
            conn.close()
        assert row is not None
        return cast(sqlite3.Row, row)

    def test_stored_source_hash_is_the_hash_of_the_file_bytes(
        self, service: MdqService, md_file: Path
    ) -> None:
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(md_file)])))
        row = self._doc_row(service, md_file)
        assert row["source_content_hash"] == _sha256(md_file.read_bytes())

    def test_same_mtime_with_different_content_changes_only_the_source_hash(
        self, service: MdqService, md_file: Path
    ) -> None:
        """A content change at an unchanged mtime is visible in the hash, not the fingerprint."""
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(md_file)])))
        first = self._doc_row(service, md_file)
        stored_mtime_ns = first["mtime_ns"]
        first_fingerprint = first["path_mtime_fingerprint"]
        first_source_hash = first["source_content_hash"]

        md_file.write_text("# Hello\n\nWorld changed")
        # Restore the original mtime so the only observable difference is the content.
        atime_ns = md_file.stat().st_atime_ns
        os.utime(md_file, ns=(atime_ns, stored_mtime_ns))

        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(md_file)])))
        second = self._doc_row(service, md_file)
        assert second["mtime_ns"] == stored_mtime_ns
        assert second["path_mtime_fingerprint"] == first_fingerprint
        assert second["source_content_hash"] != first_source_hash
        assert second["source_content_hash"] == _sha256(md_file.read_bytes())

    def test_mtime_rollback_with_changed_content_still_changes_the_source_hash(
        self, service: MdqService, md_file: Path
    ) -> None:
        """Rolling the timestamp back cannot hide a content change from the stored hash."""
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(md_file)])))
        first = self._doc_row(service, md_file)
        earlier_mtime_ns = first["mtime_ns"]
        md_file.write_text("# Hello\n\nWorld rewritten")
        os.utime(md_file, ns=(md_file.stat().st_atime_ns, earlier_mtime_ns - 1000))

        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(md_file)])))
        second = self._doc_row(service, md_file)
        assert second["mtime_ns"] == earlier_mtime_ns - 1000
        assert second["source_content_hash"] == _sha256(md_file.read_bytes())
        assert second["source_content_hash"] != first["source_content_hash"]

    def test_fingerprint_and_source_hash_are_distinct_values(
        self, service: MdqService, md_file: Path
    ) -> None:
        """No single column holds both identities, so the two stored values differ."""
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(md_file)])))
        row = self._doc_row(service, md_file)
        assert row["path_mtime_fingerprint"] != row["source_content_hash"]

    def test_deleted_file_makes_the_writer_read_fail(
        self, service: MdqService, md_file: Path
    ) -> None:
        """The writer reads the bytes it hashes, so a file removed after parsing is an error."""
        sections, tags, _ = asyncio.run(
            parse_markdown(service, ParseMarkdownRequest(path=str(md_file)))
        )
        md_file.unlink()
        conn = service._get_db_connection()
        try:
            with pytest.raises(FileNotFoundError):
                write_document_chunks(conn, service, md_file, sections, "{}")
        finally:
            conn.close()


class TestSectionHashAndTruncationMetadata:
    """REQ-002: the section hash is the pre-truncation hash; the flag and counts record it."""

    @pytest.fixture()
    def service(self, tmp_path: Path) -> MdqService:
        svc = MdqService(make_startup(str(tmp_path / "mdq.sqlite"), max_chunk_chars=20))
        svc._allowed_dirs = [str(tmp_path)]
        return svc

    def _chunk_row(self, service: MdqService, path: Path) -> sqlite3.Row:
        conn = service._get_db_connection()
        try:
            row = conn.execute(
                "SELECT * FROM chunks WHERE source_path = ?", (str(path),)
            ).fetchone()
        finally:
            conn.close()
        assert row is not None
        return cast(sqlite3.Row, row)

    def test_truncated_chunk_stores_both_hashes_counts_and_flag(
        self, service: MdqService, md_file: Path
    ) -> None:
        original = "# Hello\n\n" + "a" * 40
        md_file.write_text(original)
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(md_file)])))
        row = self._chunk_row(service, md_file)
        section_text = original.split("\n\n", 1)[1]
        assert row["is_truncated"] == 1
        assert row["original_char_count"] == len(section_text)
        assert row["char_count"] == service.max_chunk_chars
        assert row["section_content_hash"] == _sha256(section_text.encode())
        assert row["content_hash"] == _sha256(
            section_text[: service.max_chunk_chars].encode()
        )
        assert row["section_content_hash"] != row["content_hash"]

    def test_untruncated_chunk_keeps_the_two_hashes_equal(
        self, service: MdqService, md_file: Path
    ) -> None:
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(md_file)])))
        row = self._chunk_row(service, md_file)
        assert row["is_truncated"] == 0
        assert row["original_char_count"] == row["char_count"] == len(row["content"])
        assert row["section_content_hash"] == row["content_hash"]

    def test_change_after_the_stored_truncation_boundary_changes_only_the_section_hash(
        self, service: MdqService, md_file: Path
    ) -> None:
        """A change past the stored prefix leaves the stored hash identical and the section hash different."""
        original = "# Hello\n\n" + "a" * 40
        md_file.write_text(original)
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(md_file)])))
        first = self._chunk_row(service, md_file)

        changed = "# Hello\n\n" + "a" * 40 + "b"
        md_file.write_text(changed)
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(md_file)])))
        second = self._chunk_row(service, md_file)

        assert second["content"] == first["content"]
        assert second["content_hash"] == first["content_hash"]
        assert second["section_content_hash"] != first["section_content_hash"]
        assert second["original_char_count"] > first["original_char_count"]
        assert second["is_truncated"] == 1
