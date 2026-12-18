"""tests/rag/ingestion/test_ingester_entry_capacity.py

Entry-point dormancy tripwire for the RAG capacity refusal (REQ-004).

Pins the deployed call shape the plan states: `main()` passes no revalidation
tracker to `ingest_all`, and `_process_url_groups` forwards none to
`ingest_url_group`, so the critical-level refusal cannot fire in a deployed
run. The refusal itself stays tested in `tests/rag/ingestion/test_rag_ingester.py`
and `tests/rag/ingestion/test_ingestion_summary.py`; the exit-code behavior of
`main()` is owned by `tests/rag/ingestion/test_ingestion_summary.py` (the
stand-in pattern precedent, `_main_exit_code`).

Fixture conventions follow the neighbouring ingestion tests: shared helpers are
imported from `tests.rag.ingestion.test_ingester`.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from rag.ingestion.chunk_grouping import ChunkGeneration
from rag.ingestion.document_manager import DocumentManager
from rag.ingestion.document_persistence import DocumentStore
from rag.ingestion.ingester import RagIngester
from rag.ingestion.ingester import main as ingester_main

from tests.rag.ingestion.test_ingester import _make_db, _make_ingester


def test_main_passes_no_capacity_tracker_to_ingest_all() -> None:
    """`main()` calls `ingest_all` with only the force argument and closes the ingester."""
    instance = MagicMock()
    instance.ingest_all.return_value.exit_code.return_value = 0
    with (
        patch("rag.ingestion.ingester.RagIngester", return_value=instance),
        patch("sys.argv", ["ingester.py"]),
    ):
        assert ingester_main() == 0

    assert instance.ingest_all.call_count == 1
    call = instance.ingest_all.call_args
    assert len(call.args) == 1  # the `force` positional argument only
    # Absence of a tracker value, not exact call syntax: an explicit
    # `capacity=None` call stays the same pinned state.
    assert call.kwargs.get("capacity") is None
    instance.close.assert_called_once()


def test_process_url_groups_forwards_no_capacity(tmp_path: Path) -> None:
    """`_process_url_groups` calls `ingest_url_group` without any capacity argument."""
    ingester = _make_ingester(tmp_path)
    _conn, fake_db = _make_db()
    doc_mgr = DocumentManager(fake_db)
    doc_store = DocumentStore(fake_db, doc_mgr)
    key = ChunkGeneration(
        url="https://example.com/doc",
        title="Test Doc",
        lang="ja",
        fetched_at="2024-01-01T00:00:00Z",
        etag=None,
        last_modified=None,
        source_file="chunk.json",
        chunking_strategy="text",
        generation_id="0123456789abcdef",
    )
    spy = MagicMock(return_value=MagicMock())
    with patch.object(RagIngester, "ingest_url_group", spy):
        results = ingester._process_url_groups(
            doc_mgr,
            fake_db,
            doc_store,
            {key: [tmp_path / "chunk" / "c.json"]},
            force=False,
        )

    assert len(results) == 1
    assert spy.call_count == 1
    call = spy.call_args
    assert len(call.args) == 6  # (doc_mgr, db, doc_store, url, paths, force)
    assert "capacity" not in call.kwargs
