"""tests/rag/ingestion/test_ingester_entry_capacity.py

Entry-point activation contract for the RAG capacity refusal (REQ-010).

Inverted from the ingestrev006 dormancy tripwire per the capthr001 Plan: `main()` builds a
revalidation tracker by sampling the configured store once and supplies it to `ingest_all`,
and `_process_url_groups` forwards it to `ingest_url_group`. The tests stay contract pins,
not deletions. The refusal itself stays tested in `tests/rag/ingestion/test_rag_ingester.py`
and `tests/rag/ingestion/test_ingestion_summary.py`; the exit-code behavior of `main()` is
owned by `tests/rag/ingestion/test_ingestion_summary.py` (the stand-in pattern precedent,
`_main_exit_code`).

Fixture conventions follow the neighbouring ingestion tests: shared helpers are imported
from `tests.rag.ingestion.test_ingester`.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from unittest.mock import MagicMock, patch

from rag.ingestion.chunk_grouping import ChunkGeneration
from rag.ingestion.document_manager import DocumentManager, DocumentStore
from rag.ingestion.ingester import RAG_STORE_KEY, RagIngester
from rag.ingestion.ingester import main as ingester_main
from shared.capacity_metrics import CapacityLevel, RevalidationTracker

from tests.rag.ingestion.test_ingester import _make_db, _make_ingester


def _seed_store(path: Path) -> None:
    """Create a small valid SQLite store so the startup sample measures a real file."""
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE seed(x)")
    conn.commit()
    conn.close()


def test_main_supplies_a_capacity_tracker_to_ingest_all(tmp_path: Path) -> None:
    """`main()` samples the configured store once and hands the tracker to `ingest_all`."""
    store = tmp_path / "rag.sqlite"
    _seed_store(store)
    instance = MagicMock()
    instance.ingest_all.return_value.exit_code.return_value = 0
    loader = MagicMock()
    loader.load.return_value = {
        "rag_db_path": str(store),
        "sqlite_vec_so": "",
        # Tiny synthetic pair: forces `critical` against the seeded store (Assumptions).
        "db_size_warning_mb": 0,
        "db_size_critical_mb": 0,
    }
    with (
        patch("rag.ingestion.ingester.RagIngester", return_value=instance),
        patch("rag.ingestion.ingester.ConfigLoader", return_value=loader),
        patch("sys.argv", ["ingester.py"]),
    ):
        assert ingester_main() == 0

    assert instance.ingest_all.call_count == 1
    call = instance.ingest_all.call_args
    assert len(call.args) == 1  # the `force` positional argument only
    tracker = call.kwargs.get("capacity")
    assert isinstance(tracker, RevalidationTracker)
    # The supplied tracker carries the level classified from the supplied pair,
    # from a real measurement of the seeded store.
    assert tracker.level(RAG_STORE_KEY) is CapacityLevel.CRITICAL
    instance.close.assert_called_once()


def test_process_url_groups_forwards_capacity(tmp_path: Path) -> None:
    """`_process_url_groups` forwards the tracker to every `ingest_url_group` call."""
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
    tracker = RevalidationTracker()
    spy = MagicMock(return_value=MagicMock())
    with patch.object(RagIngester, "ingest_url_group", spy):
        results = ingester._process_url_groups(
            doc_mgr,
            fake_db,
            doc_store,
            {key: [tmp_path / "chunk" / "c.json"]},
            force=False,
            capacity=tracker,
        )

    assert len(results) == 1
    assert spy.call_count == 1
    call = spy.call_args
    assert len(call.args) == 6  # (doc_mgr, db, doc_store, url, paths, force)
    assert call.kwargs.get("capacity") is tracker
