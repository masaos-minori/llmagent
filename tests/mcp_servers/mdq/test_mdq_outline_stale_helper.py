#!/usr/bin/env python3
"""tests/mcp_servers/mdq/test_mdq_outline_stale_helper.py

Characterization test for MdqService._check_stale_document(), extracted from
outline() during refactoring. Locks the "no matching documents row" branch,
which existing stale-detection tests do not exercise (they only cover: fresh
index / genuinely stale). Note: mtime_ns/indexed_at are NOT NULL columns in
the documents table (see db_schema.py), so the "row present but a field is
NULL" half of the guard is unreachable via the production schema — only the
"no row at all" half is reachable in practice.

The two states this file makes explicit are `inconsistent` (no document row) and `missing`
(path no longer exists), from the shared vocabulary in `scripts/mcp_servers/mdq/mdq_models.py`
(REQ-004; source issue `issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md`).
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from tempfile import mkstemp

import pytest
from mcp_servers.mdq.indexer import index_paths
from mcp_servers.mdq.mdq_models import IndexPathsRequest, OutlineRequest
from mcp_servers.mdq.mdq_service import MdqService

from tests.mcp_servers.mdq._startup import make_startup

pytestmark = pytest.mark.characterization


@pytest.fixture
def service(tmp_path: Path) -> MdqService:
    """MdqService with a temp DB path and tmp_path in allowed_dirs."""
    fd, db = mkstemp(suffix=".db", dir=str(tmp_path))
    try:
        svc = MdqService(make_startup(db))
        svc._allowed_dirs = [str(tmp_path)]
        return svc
    finally:
        os.close(fd)


def test_outline_reports_the_inconsistent_state_when_document_row_missing(
    service: MdqService, tmp_path: Path
) -> None:
    """If chunks exist for a path but the documents row is absent, outline()
    must not raise and must report the inconsistent state as metadata.

    The pre-refactor guard silently skipped staleness evaluation; the state it now reports is the
    metadata field, so the case is asserted without reading display wording (REQ-004, AC-5).
    """
    f = tmp_path / "doc.md"
    f.write_text("# Title\n\nContent here.", encoding="utf-8")
    asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(f)])))

    conn = service._get_db_connection()
    try:
        # Simulate a legacy/external orphan (a pre-FK manual delete that left the
        # chunks behind): production connections enforce FK and cascade, so the
        # orphan state this guard covers can only predate FK enforcement.
        conn.execute("PRAGMA foreign_keys=OFF")
        conn.execute(
            "DELETE FROM documents WHERE source_path = ?",
            (str(f),),
        )
        conn.commit()
    finally:
        conn.close()

    text, metadata = asyncio.run(service.outline(OutlineRequest(path=str(f))))
    # The former silent skip is now the explicit inconsistent state (REQ-004), reported as the
    # metadata field rather than read out of the display wording (AC-5).
    assert metadata["stale"] is True
    # The heading text is display output, so it stays asserted on the text element.
    assert "Title" in text


def test_deleted_file_reports_the_missing_state(
    service: MdqService, tmp_path: Path
) -> None:
    """A stored row whose path no longer exists is the missing state.

    `outline()` refuses a path that does not exist before it reaches the helper, so the state is
    read through the helper with the same connection outline uses.
    """
    f = tmp_path / "doc.md"
    f.write_text("# Title\n\nContent here.", encoding="utf-8")
    asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(f)])))

    f.unlink()
    conn = service._get_db_connection()
    try:
        assert service._check_stale_document(conn, f) == "missing"
    finally:
        conn.close()


def test_fresh_file_reports_no_state(service: MdqService, tmp_path: Path) -> None:
    """The helper returns None for a file the stored row still describes, so the outline output
    keeps the shape existing consumers read."""
    f = tmp_path / "doc.md"
    f.write_text("# Title\n\nContent here.", encoding="utf-8")
    asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(f)])))

    conn = service._get_db_connection()
    try:
        assert service._check_stale_document(conn, f) is None
    finally:
        conn.close()
