"""tests/mcp_servers/mdq/test_mdq_read_consistency_metadata.py

Metadata-only tests for the consistency state each MDQ read path reports (`REQ-003`, `REQ-004`,
`AC-4`, `AC-5`).

Only metadata is asserted here, so the module cannot pass by matching display wording; the
display-wording case lives in `tests/mcp_servers/mdq/test_mdq_index_serialization.py` (row 10).

The state is read during the real transition: an `index_paths()` call is held open and the test
yields once, so the lock is acquired and `_is_indexing` is True. Setting the flag by hand would
pass even if a read path computed the state separately from the lock, so the cases read the state
the read is actually looking at, which is the generation the last completed run recorded.
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from tempfile import mkstemp
from typing import Any

import pytest
from mcp_servers.mdq.mdq_models import (
    GetChunkRequest,
    GrepDocsRequest,
    IndexPathsRequest,
    OutlineRequest,
    RefreshIndexRequest,
    SearchDocsRequest,
    StatsRequest,
)
from mcp_servers.mdq.mdq_service import MdqService

from tests.mcp_servers.mdq._startup import make_startup

pytestmark = pytest.mark.contract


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


@pytest.fixture
def md_file(tmp_path: Path) -> Path:
    """A temporary Markdown file."""
    f = tmp_path / "test.md"
    f.write_text("# Title\n\nContent here.", encoding="utf-8")
    return f


async def _hold_refresh_open(
    service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
) -> asyncio.Task[object]:
    """Run one completed refresh, then hold a second one open inside the lock."""
    import mcp_servers.mdq.mdq_service as service_module

    original_index_paths = service_module._index_paths

    async def slow_index_paths(svc: MdqService, req: IndexPathsRequest) -> object:
        await asyncio.sleep(0.05)
        return await original_index_paths(svc, req)

    monkeypatch.setattr(service_module, "_index_paths", slow_index_paths)

    # The generation the read reports is the one the completed run recorded, not the one the
    # in-flight run is writing.
    await service.index_paths(IndexPathsRequest(paths=[str(md_file)]))

    task = asyncio.create_task(
        service.index_paths(IndexPathsRequest(paths=[str(md_file)]))
    )
    await asyncio.sleep(0)  # let index_paths acquire the lock and set _is_indexing
    return task


@pytest.mark.asyncio
async def test_search_docs_reports_state_during_refresh(
    service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """search_docs() reports the state as metadata while a refresh is in flight (AC-4)."""
    task = await _hold_refresh_open(service, md_file, monkeypatch)

    _text, metadata = await service.search_docs(SearchDocsRequest(query="Title"))

    assert metadata["refresh_in_progress"] is True
    assert metadata["index_generation"] == 1

    await task


@pytest.mark.asyncio
async def test_outline_reports_state_during_refresh(
    service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """outline() reports the state as metadata while a refresh is in flight (AC-4)."""
    task = await _hold_refresh_open(service, md_file, monkeypatch)

    _text, metadata = await service.outline(OutlineRequest(path=str(md_file)))

    assert metadata["refresh_in_progress"] is True
    assert metadata["index_generation"] == 1

    await task


@pytest.mark.asyncio
async def test_get_chunk_reports_state_during_refresh(
    service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """get_chunk() reports the state as metadata while a refresh is in flight (AC-4)."""
    task = await _hold_refresh_open(service, md_file, monkeypatch)

    conn = service._get_db_connection()
    try:
        row = conn.execute("SELECT chunk_id FROM chunks LIMIT 1").fetchone()
        assert row is not None
        chunk_id = str(row["chunk_id"])
    finally:
        conn.close()

    _text, metadata = await service.get_chunk(GetChunkRequest(chunk_id=chunk_id))

    assert metadata["refresh_in_progress"] is True
    assert metadata["index_generation"] == 1

    await task


@pytest.mark.asyncio
async def test_grep_docs_reports_state_during_refresh(
    service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """grep_docs() reports the state as metadata while a refresh is in flight (AC-4)."""
    task = await _hold_refresh_open(service, md_file, monkeypatch)

    _text, metadata = await service.grep_docs(GrepDocsRequest(pattern="Content"))

    assert metadata["refresh_in_progress"] is True
    assert metadata["index_generation"] == 1

    await task


@pytest.mark.asyncio
async def test_grep_docs_reports_the_read_time_state_when_matching_is_slow(
    service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A refresh that finishes while the pattern is matched does not change the state."""
    import mcp_servers.mdq.mdq_service as service_module

    original_grep = service_module.grep_docs_bounded
    task = await _hold_refresh_open(service, md_file, monkeypatch)

    async def slow_grep(*args: Any, **kwargs: Any) -> Any:
        await task
        return await original_grep(*args, **kwargs)

    monkeypatch.setattr(service_module, "grep_docs_bounded", slow_grep)

    _text, metadata = await service.grep_docs(GrepDocsRequest(pattern="Content"))

    assert metadata["refresh_in_progress"] is True
    assert metadata["index_generation"] == 1


@pytest.mark.asyncio
async def test_stats_reports_state_during_refresh(
    service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """stats() reports the state as metadata while a refresh is in flight (AC-4)."""
    task = await _hold_refresh_open(service, md_file, monkeypatch)

    _text, metadata = await service.stats(StatsRequest())

    assert metadata["refresh_in_progress"] is True
    assert metadata["index_generation"] == 1

    await task


@pytest.mark.asyncio
async def test_state_reports_the_completed_run_after_refresh(
    service: MdqService, md_file: Path
) -> None:
    """After a completed run the lock is released and the generation it recorded is reported."""
    await service.index_paths(IndexPathsRequest(paths=[str(md_file)]))

    _text, metadata = await service.search_docs(SearchDocsRequest(query="Title"))

    assert metadata["refresh_in_progress"] is False
    assert metadata["index_generation"] == 1

    await service.refresh_index(RefreshIndexRequest(paths=[str(md_file)]))

    _text, metadata = await service.search_docs(SearchDocsRequest(query="Title"))

    assert metadata["refresh_in_progress"] is False
    assert metadata["index_generation"] == 2


@pytest.mark.asyncio
async def test_get_chunk_reports_truncation_in_metadata(
    service: MdqService, md_file: Path
) -> None:
    """The truncation decision is metadata, so it is readable without the display marker (AC-4)."""
    await service.index_paths(IndexPathsRequest(paths=[str(md_file)]))
    service.max_chars_per_chunk = 10

    conn = service._get_db_connection()
    try:
        row = conn.execute("SELECT chunk_id, content FROM chunks LIMIT 1").fetchone()
        assert row is not None
        chunk_id = str(row["chunk_id"])
        stored_chars = len(str(row["content"]))
    finally:
        conn.close()

    _text, metadata = await service.get_chunk(GetChunkRequest(chunk_id=chunk_id))

    assert stored_chars > metadata["truncation_char_count"]
    assert metadata["truncated"] is True
    assert metadata["truncation_char_count"] == 10
    assert metadata["char_count"] == stored_chars
    assert metadata["refresh_in_progress"] is False
