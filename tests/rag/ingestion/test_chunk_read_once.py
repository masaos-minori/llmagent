"""tests/rag/ingestion/test_chunk_read_once.py

Counting regression tests for the one-parse-per-file guarantee (REQ-006, AC-1, AC-2).

One ingest_all run parses each chunk file at most once through the run's
ChunkReadCache: grouping, the group check, embedding, and the error sidecar all
observe the memoized result. An edited file is re-read because the memo key is
the file identity, and clear() forces a re-parse with unchanged content.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import orjson
import pytest
from rag.enums import IngestionFailureReason
from rag.ingestion import pipeline_utils
from rag.ingestion.embedding import EmbeddingService
from rag.ingestion.pipeline_utils import ChunkReadCache
from rag.models_data import ChunkDocument
from shared.vector_validation import get_embedding_dims

from tests.rag.ingestion import test_rag_ingester as _ingester
from tests.rag.ingestion import test_rag_ingestion_pipeline as _pipeline


def _counting_reader(monkeypatch: pytest.MonkeyPatch, counter: list[int]) -> None:
    """Patch the strict reader with a delegate that counts every parse."""
    real = pipeline_utils.read_chunk_json

    def read(path: Path) -> ChunkDocument:
        counter[0] += 1
        return real(path)

    monkeypatch.setattr(pipeline_utils, "read_chunk_json", read)


def _patch_run_environment(conn) -> tuple:
    """Return the patch context for one ingest_all run without network or real DB."""
    mock_report = MagicMock()
    mock_report.issues = []
    return (
        patch(
            "rag.ingestion.ingester.SQLiteHelper",
            return_value=_pipeline._make_fake_sqlite_helper(conn),
        ),
        patch(
            "rag.ingestion.document_manager.check_rag_consistency",
            return_value=mock_report,
        ),
        patch.object(
            EmbeddingService,
            "get_embedding",
            return_value=[0.1] * get_embedding_dims(),
        ),
    )


def test_each_chunk_file_parsed_once_per_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two valid chunk files in one URL group are parsed exactly twice in total."""
    conn = _pipeline._make_rag_db(tmp_path)
    chunk_dir = tmp_path / "chunk"
    chunk_dir.mkdir(exist_ok=True)
    first = chunk_dir / "page-a.json"
    first.write_bytes(
        orjson.dumps(_ingester._make_chunk_json(content="alpha content", chunk_index=0))
    )
    second = chunk_dir / "page-b.json"
    second.write_bytes(
        orjson.dumps(
            _ingester._make_chunk_json(
                content="beta content that differs", chunk_index=1
            )
        )
    )

    ingester = _ingester._make_ingester(tmp_path)
    counter = [0]
    _counting_reader(monkeypatch, counter)
    patches = _patch_run_environment(conn)
    with patches[0], patches[1], patches[2]:
        summary = ingester.ingest_all()

    # Grouping parses each file once; group check, embedding, and routing all
    # hit the memo, so the count equals the file count.
    assert counter[0] == 2
    assert summary.chunks_succeeded == 2


def test_rejected_file_parsed_once_for_sidecar(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A malformed file is parsed once although grouping and the sidecar read it."""
    conn = _pipeline._make_rag_db(tmp_path)
    chunk_dir = tmp_path / "chunk"
    chunk_dir.mkdir(exist_ok=True)
    bad = chunk_dir / "broken-a.json"
    bad.write_bytes(orjson.dumps({"foo": "bar"}))

    ingester = _ingester._make_ingester(tmp_path)
    counter = [0]
    _counting_reader(monkeypatch, counter)
    patches = _patch_run_environment(conn)
    with patches[0], patches[1], patches[2]:
        summary = ingester.ingest_all()

    # Grouping parses once and memoizes the ChunkFormatError; the sidecar
    # writer re-raises the remembered error instead of parsing again.
    assert counter[0] == 1
    assert len(summary.rejected_files) == 1
    assert summary.rejected_files[0].file == str(bad)
    assert summary.rejected_files[0].reason == IngestionFailureReason.PARSE_FAILED
    assert (tmp_path / "failed" / "broken-a.error.json").exists()


def test_edited_file_is_reread(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The memo key is the file identity: an edit re-parses, clear() re-parses too."""
    path = tmp_path / "page-c.json"
    path.write_bytes(orjson.dumps(_ingester._make_chunk_json(content="first content")))
    counter = [0]
    _counting_reader(monkeypatch, counter)
    cache = ChunkReadCache()

    first = cache(path)
    again = cache(path)
    assert counter[0] == 1
    assert first is again

    path.write_bytes(
        orjson.dumps(_ingester._make_chunk_json(content="a longer second content"))
    )
    edited = cache(path)
    assert counter[0] == 2
    assert edited.content == "a longer second content"

    cache.clear()
    cache(path)
    assert counter[0] == 3
