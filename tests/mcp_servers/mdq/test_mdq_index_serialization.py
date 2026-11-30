"""tests/test_mdq_index_serialization.py

Proof that MdqService._index_lock serializes overlapping index/refresh
operations — index_paths and refresh_index must not run concurrently.
"""

from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path
from tempfile import mkstemp

import mcp_servers.mdq.index_decision as index_decision
import pytest
from mcp_servers.mdq.index_counters import RefreshSummary
from mcp_servers.mdq.mdq_models import (
    IndexPathsRequest,
    MdqServiceError,
    RefreshIndexRequest,
    SearchDocsRequest,
)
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
        import os

        os.close(fd)


@pytest.fixture
def md_file(tmp_path: Path) -> Path:
    """A temporary Markdown file."""
    f = tmp_path / "test.md"
    f.write_text("# Title\n\nContent here.", encoding="utf-8")
    return f


def test_concurrent_refresh_calls_are_serialized(
    service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two overlapping refresh_index calls must not interleave their critical sections."""
    order: list[str] = []

    async def tracked_refresh() -> str:
        text, _metadata = await service.refresh_index(
            RefreshIndexRequest(paths=[str(md_file.parent)])
        )
        return text

    # Record start/end only inside the section actually protected by
    # _index_lock (the call into _refresh_paths), and force a scheduling
    # yield there — if the lock did not serialize the two calls, the second
    # call's "start" would be recorded before the first call's "end".
    import mcp_servers.mdq.mdq_service as service_module

    original_refresh_paths = service_module._refresh_paths

    async def slow_refresh_paths(svc: MdqService, req: RefreshIndexRequest) -> object:
        order.append("start")
        try:
            await asyncio.sleep(0.05)
            return await original_refresh_paths(svc, req)
        finally:
            order.append("end")

    monkeypatch.setattr(service_module, "_refresh_paths", slow_refresh_paths)

    async def _run_both() -> None:
        await asyncio.gather(tracked_refresh(), tracked_refresh())

    asyncio.run(_run_both())

    assert order == ["start", "end", "start", "end"]


def test_concurrent_index_paths_calls_are_serialized(
    service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two overlapping index_paths calls must not interleave their critical sections."""
    order: list[str] = []

    async def tracked_index() -> str:
        text, _metadata = await service.index_paths(
            IndexPathsRequest(paths=[str(md_file.parent)])
        )
        return text

    import mcp_servers.mdq.mdq_service as service_module

    original_index_paths = service_module._index_paths

    async def slow_index_paths(svc: MdqService, req: IndexPathsRequest) -> object:
        order.append("start")
        try:
            await asyncio.sleep(0.05)
            return await original_index_paths(svc, req)
        finally:
            order.append("end")

    monkeypatch.setattr(service_module, "_index_paths", slow_index_paths)

    async def _run_both() -> None:
        await asyncio.gather(tracked_index(), tracked_index())

    asyncio.run(_run_both())

    assert order == ["start", "end", "start", "end"]


def test_index_paths_and_refresh_index_are_serialized(
    service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A mixed index_paths/refresh_index pair must not interleave, regardless of which
    side wins the race to acquire the lock first."""
    order: list[str] = []

    import mcp_servers.mdq.mdq_service as service_module

    original_index_paths = service_module._index_paths
    original_refresh_paths = service_module._refresh_paths

    async def slow_index_paths(svc: MdqService, req: IndexPathsRequest) -> object:
        order.append("start")
        try:
            await asyncio.sleep(0.05)
            return await original_index_paths(svc, req)
        finally:
            order.append("end")

    async def slow_refresh_paths(svc: MdqService, req: RefreshIndexRequest) -> object:
        order.append("start")
        try:
            await asyncio.sleep(0.05)
            return await original_refresh_paths(svc, req)
        finally:
            order.append("end")

    monkeypatch.setattr(service_module, "_index_paths", slow_index_paths)
    monkeypatch.setattr(service_module, "_refresh_paths", slow_refresh_paths)

    async def tracked_index() -> str:
        text, _metadata = await service.index_paths(
            IndexPathsRequest(paths=[str(md_file.parent)])
        )
        return text

    async def tracked_refresh() -> str:
        text, _metadata = await service.refresh_index(
            RefreshIndexRequest(paths=[str(md_file.parent)])
        )
        return text

    async def _run_both() -> None:
        await asyncio.gather(tracked_index(), tracked_refresh())

    asyncio.run(_run_both())

    # Either operation may legitimately run first; what matters is that they
    # never interleave — each "start" is immediately followed by its own "end".
    assert order.count("start") == 2
    assert order.count("end") == 2
    assert order[0] == "start"
    assert order[1] == "end"
    assert order[2] == "start"
    assert order[3] == "end"


def _row_counts(service: MdqService, md_file: Path) -> tuple[int, int, int, int]:
    """(documents, chunks, FTS5, index_state) rows for one file, read on a separate connection."""
    conn = sqlite3.connect(service.db_path)
    try:
        conn.execute("PRAGMA busy_timeout=5000")
        source = str(md_file)
        return (
            int(
                conn.execute(
                    "SELECT COUNT(*) FROM documents WHERE source_path = ?", (source,)
                ).fetchone()[0]
            ),
            int(
                conn.execute(
                    "SELECT COUNT(*) FROM chunks WHERE source_path = ?", (source,)
                ).fetchone()[0]
            ),
            int(
                conn.execute(
                    "SELECT COUNT(*) FROM chunks_fts f JOIN chunks c ON c.rowid = f.rowid "
                    "WHERE c.source_path = ?",
                    (source,),
                ).fetchone()[0]
            ),
            int(
                conn.execute(
                    "SELECT COUNT(*) FROM index_state WHERE key = ?",
                    (f"mtime:{source}",),
                ).fetchone()[0]
            ),
        )
    finally:
        conn.close()


def test_failed_first_call_leaves_no_partial_state_for_the_second_call(
    service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A first call that fails inside its transaction must leave nothing for the second call.

    The lock serializes the pair, so the second call's first read is the state the first call
    left behind: the rows its transaction rolled back are not part of it (REQ-001, AC-1).
    """
    import mcp_servers.mdq.indexer as indexer
    import mcp_servers.mdq.mdq_service as service_module

    original_refresh_paths = service_module._refresh_paths
    original_postconditions = indexer._postconditions_ok
    original_snapshot = index_decision.stored_document_snapshot

    order: list[str] = []
    summaries: list[RefreshSummary] = []
    failures: list[str] = []
    calls: list[str] = []
    seen_by_second_call: list[tuple[int, int, int, int]] = []

    def failing_first_call(
        conn: sqlite3.Connection, doc_id: str, state_key: str | None
    ) -> bool:
        """Fail the first call at the point where its rows are still uncommitted."""
        if not calls:
            calls.append("first")
            return False
        return original_postconditions(conn, doc_id, state_key)

    def recorded_second_call_view(
        conn: sqlite3.Connection, file_path: Path
    ) -> tuple[int, str] | None:
        """Record the rows the second call sees before it writes any of its own."""
        result = original_snapshot(conn, file_path)
        if len(calls) == 1:
            seen_by_second_call.append(_row_counts(service, md_file))
        return result

    async def slow_refresh_paths(svc: MdqService, req: RefreshIndexRequest) -> object:
        order.append("start")
        try:
            await asyncio.sleep(0.05)
            return await original_refresh_paths(svc, req)
        finally:
            order.append("end")

    async def tracked_refresh() -> None:
        try:
            _, summary = await service.refresh_index(
                RefreshIndexRequest(paths=[str(md_file.parent)])
            )
            summaries.append(summary)
        except MdqServiceError as e:
            failures.append(str(e))

    monkeypatch.setattr(service_module, "_refresh_paths", slow_refresh_paths)
    monkeypatch.setattr(indexer, "_postconditions_ok", failing_first_call)
    # The snapshot read happens at decision time, in the module that owns the decision.
    monkeypatch.setattr(
        index_decision, "stored_document_snapshot", recorded_second_call_view
    )

    async def _run_both() -> None:
        await asyncio.gather(tracked_refresh(), tracked_refresh())

    asyncio.run(_run_both())

    assert order == ["start", "end", "start", "end"]

    # The first call reports its failure as a structured failure and commits nothing.
    assert failures == ["Indexing failed: 1 of 1 discovered files failed"]
    assert len(summaries) == 1
    second = summaries[0]

    # Nothing the first call wrote survived its rollback, so the second call sees the
    # pre-operation state and indexes the file rather than reporting it unchanged.
    assert seen_by_second_call == [(0, 0, 0, 0)]
    assert (second["committed_file_count"], second["unchanged_file_count"]) == (1, 0)
    assert _row_counts(service, md_file) == (1, 1, 1, 1)


async def _index_in_flight(
    service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
) -> asyncio.Task[object]:
    """Start an index_paths call that is still inside the lock once the caller yields.

    The yield after create_task is what makes the state real rather than simulated: the lock
    is held by the running task, so `service._is_indexing` is True at the read.
    """
    import mcp_servers.mdq.mdq_service as service_module

    original_index_paths = service_module._index_paths

    async def slow_index_paths(svc: MdqService, req: IndexPathsRequest) -> object:
        await asyncio.sleep(0.05)
        return await original_index_paths(svc, req)

    monkeypatch.setattr(service_module, "_index_paths", slow_index_paths)

    task = asyncio.create_task(
        service.index_paths(IndexPathsRequest(paths=[str(md_file.parent)]))
    )
    await asyncio.sleep(0)  # let index_paths acquire the lock and set _is_indexing
    return task


@pytest.mark.asyncio
async def test_is_indexing_state_reported_as_metadata_during_active_index(
    service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The consistency state during an active index is read from metadata, not from wording (AC-4)."""
    task = await _index_in_flight(service, md_file, monkeypatch)

    _text, metadata = await service.search_docs(SearchDocsRequest(query="Title"))

    assert metadata["refresh_in_progress"] is True

    await task


@pytest.mark.asyncio
async def test_is_indexing_warning_visible_during_active_index(
    service: MdqService, md_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The display warning suffix is still printed while an index_paths call is in flight.

    Kept separate from the state test so a wording change cannot satisfy AC-5.
    """
    task = await _index_in_flight(service, md_file, monkeypatch)

    text, _metadata = await service.search_docs(SearchDocsRequest(query="Title"))

    assert "[WARNING: Index is being updated" in text

    await task
