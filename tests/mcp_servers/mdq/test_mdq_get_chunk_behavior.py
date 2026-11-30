"""tests/test_mdq_get_chunk_behavior.py

Regression coverage for get_chunk() after the summary-cache stub removal.
Replaces the deleted tests/test_mdq_summary_cache.py.

The `use_summary` field is gone from `GetChunkRequest`, and an undeclared field is now
rejected rather than silently ignored (`extra="forbid"`, AC-1). The truncation state is
read from the returned metadata pair, so no assertion here depends on the display marker
wording (AC-4, AC-5).
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from tempfile import mkstemp

import pytest
from mcp_servers.mdq.indexer import index_paths
from mcp_servers.mdq.mdq_models import (
    GetChunkRequest,
    IndexPathsRequest,
    MdqNotFoundError,
)
from mcp_servers.mdq.mdq_service import MdqService
from pydantic import ValidationError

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
        import os

        os.close(fd)


class TestGetChunkNormalBehavior:
    def test_get_chunk_returns_raw_content(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        f = tmp_path / "test.md"
        f.write_text("# Title\n\nContent here.", encoding="utf-8")
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(f)])))
        conn = service._get_db_connection()
        try:
            row = conn.execute("SELECT chunk_id FROM chunks LIMIT 1").fetchone()
            assert row is not None
            chunk_id = row["chunk_id"]
        finally:
            conn.close()
        text, metadata = asyncio.run(
            service.get_chunk(GetChunkRequest(chunk_id=chunk_id))
        )
        assert "Content here." in text
        assert "[Summary" not in text
        assert metadata["truncated"] is False

    def test_get_chunk_truncates_large_content(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        f = tmp_path / "big.md"
        f.write_text("# Big\n\n" + "X" * 2000, encoding="utf-8")
        asyncio.run(index_paths(service, IndexPathsRequest(paths=[str(f)])))
        service.max_chars_per_chunk = 100
        conn = service._get_db_connection()
        try:
            row = conn.execute("SELECT chunk_id FROM chunks LIMIT 1").fetchone()
            assert row is not None
            chunk_id = row["chunk_id"]
        finally:
            conn.close()
        text, metadata = asyncio.run(
            service.get_chunk(GetChunkRequest(chunk_id=chunk_id))
        )
        assert metadata["truncated"] is True
        # The effective cap is the service cap here, since the request declares no limit.
        assert metadata["truncation_char_count"] == 100
        assert metadata["char_count"] == 2000

    def test_get_chunk_raises_not_found(self, service: MdqService) -> None:
        with pytest.raises(MdqNotFoundError):
            asyncio.run(service.get_chunk(GetChunkRequest(chunk_id="nonexistent")))


class TestUseSummaryFieldRemoved:
    def test_use_summary_field_is_rejected(self) -> None:
        """use_summary was removed; an undeclared field is rejected, not ignored (AC-1)."""
        with pytest.raises(ValidationError):
            # Step 4 justification: the call is the test. Passing the removed field is what
            # pins the runtime rejection, so the static contract error is expected here and
            # must not be rewritten into a valid call.
            GetChunkRequest(chunk_id="x", use_summary=True)  # type: ignore[call-arg] — the call is the test, so the contract error is expected and must not be rewritten
