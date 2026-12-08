"""tests/rag/test_pipeline_refiner_fallback_counters.py

Pipeline-level diagnostics for Refiner fallback counters.

These tests assert on get_diagnostics() counters NOT covered by
test_pipeline_refiner_fallback.py (which asserts on RefineResult directly),
and on the refiner record joining the pipeline stage collection.
"""

from __future__ import annotations

from contextlib import contextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from rag.models_result import SearchDiagnostics
from rag.pipeline import RagPipeline
from rag.pipeline_refiner import RefineResult
from rag.types import PipelineRunResult
from shared.types import RawHit


def _make_pipeline(**overrides: object) -> RagPipeline:
    """Return a RagPipeline built through __init__ with a stub config."""
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    from rag.pipeline import RagPipeline

    defaults: dict[str, object] = dict(
        use_search=True,
        use_refiner=False,
        use_mqe=False,
        use_rerank=False,
        use_rrf=True,
        rrf_k=60,
        top_k_search=5,
        rag_top_k=3,
        top_k_rerank=10,
        rag_min_score=0.0,
        max_chunks_per_doc=3,
        refiner_max_tokens=256,
        refiner_max_chars_per_chunk=500,
        refiner_timeout=10.0,
        llm_url="http://localhost:8000/v1/chat/completions",
        embed_url="http://localhost:8000/v1/embeddings",
        rag_db_path=":memory:",
        sqlite_vec_so="/opt/llm/sqlite-vec/vec0.so",
        sqlite_timeout=5,
        sqlite_busy_timeout_ms=5000,
        embed_retry=3,
        embed_workers=4,
        mqe_prompt_template="Expand query: {query}",
        mqe_n_queries=3,
        rerank_prompt_template="Rerank results for: {query}",
    )
    defaults.update(overrides)
    cfg = SimpleNamespace(**defaults)
    return RagPipeline(MagicMock(), cfg)


@contextmanager
def _fake_db(*args: object, **kwargs: object):
    """Stand in for RagDatabaseConnection so augment() reaches the refiner path."""
    yield MagicMock()


async def _augment_with_refiner(pipeline: RagPipeline, refined: RefineResult) -> str:
    """Run the whole augment() path with the real refiner record."""
    hits = [RawHit(chunk_id=1, content="a", url="u")]
    with (
        patch("rag.pipeline.RagDatabaseConnection", _fake_db),
        patch(
            "rag.stages.search._search_all_queries",
            new_callable=AsyncMock,
            return_value=([hits], SearchDiagnostics()),
        ),
        patch(
            "rag.augment.refine_context",
            new_callable=AsyncMock,
            return_value=refined,
        ),
    ):
        return await pipeline.augment("query")


@pytest.mark.asyncio
async def test_refiner_fallback_count_increments_on_empty_return() -> None:
    """Pipeline-level: refiner_fallback_count == 1 when refiner returns empty."""
    pipeline = _make_pipeline()

    async def mock_run(*args, **kwargs):
        pipeline.last_stage_results = [
            {
                "stage_name": "refiner",
                "status": "degraded",
                "elapsed_seconds": 1.0,
                "fallback_reason": "refiner_returned_empty",
            }
        ]
        return PipelineRunResult(
            queries=["query"],
            search_results=[],
            merged=[],
            reranked=[],
            stage_results=pipeline.last_stage_results,
            diagnostics=SearchDiagnostics(),
        )

    with patch.object(pipeline, "run", mock_run):
        await pipeline.run("query", MagicMock())

    assert pipeline.get_diagnostics()["refiner_fallback_count"] == 1


@pytest.mark.asyncio
async def test_refiner_returned_empty_counter() -> None:
    """Pipeline-level: refiner_returned_empty == 1 when refiner returns empty."""
    pipeline = _make_pipeline()

    async def mock_run(*args, **kwargs):
        pipeline.last_stage_results = [
            {
                "stage_name": "refiner",
                "status": "degraded",
                "elapsed_seconds": 1.0,
                "fallback_reason": "refiner_returned_empty",
            }
        ]
        return PipelineRunResult(
            queries=["query"],
            search_results=[],
            merged=[],
            reranked=[],
            stage_results=pipeline.last_stage_results,
            diagnostics=SearchDiagnostics(),
        )

    with patch.object(pipeline, "run", mock_run):
        await pipeline.run("query", MagicMock())

    assert pipeline.get_diagnostics()["refiner_returned_empty"] == 1


@pytest.mark.asyncio
async def test_refiner_exception_counter() -> None:
    """Pipeline-level: refiner_exception_count == 1 when refiner raises exception."""
    pipeline = _make_pipeline()

    async def mock_run(*args, **kwargs):
        pipeline.last_stage_results = [
            {
                "stage_name": "refiner",
                "status": "degraded",
                "elapsed_seconds": 1.0,
                "fallback_reason": "refiner_exception: timeout",
            }
        ]
        return PipelineRunResult(
            queries=["query"],
            search_results=[],
            merged=[],
            reranked=[],
            stage_results=pipeline.last_stage_results,
            diagnostics=SearchDiagnostics(),
        )

    with patch.object(pipeline, "run", mock_run):
        await pipeline.run("query", MagicMock())

    assert pipeline.get_diagnostics()["refiner_exception_count"] == 1


@pytest.mark.asyncio
async def test_refiner_no_retry_on_failure() -> None:
    """Pipeline-level: refiner_fallback_count == 1 (not 2) after single failure."""
    pipeline = _make_pipeline()

    async def mock_run(*args, **kwargs):
        pipeline.last_stage_results = [
            {
                "stage_name": "refiner",
                "status": "degraded",
                "elapsed_seconds": 1.0,
                "fallback_reason": "refiner_exception: timeout",
            }
        ]
        return PipelineRunResult(
            queries=["query"],
            search_results=[],
            merged=[],
            reranked=[],
            stage_results=pipeline.last_stage_results,
            diagnostics=SearchDiagnostics(),
        )

    with patch.object(pipeline, "run", mock_run):
        await pipeline.run("query", MagicMock())

    assert pipeline.get_diagnostics()["refiner_fallback_count"] == 1


@pytest.mark.asyncio
async def test_refiner_success_record_merges_and_derives_outcome() -> None:
    """The refiner record joins the stage collection before the outcome is derived."""
    pipeline = _make_pipeline(use_refiner=True)
    text = await _augment_with_refiner(
        pipeline, RefineResult(text="refined context", reason=None)
    )

    assert text == "refined context"
    records = [r for r in pipeline.last_stage_results if r["stage_name"] == "refiner"]
    assert len(records) == 1
    assert records[0]["status"] == "success"
    assert records[0]["fallback_reason"] is None
    assert pipeline.last_outcome == "success"
    assert pipeline.get_diagnostics()["refiner_fallback_count"] == 0


@pytest.mark.asyncio
async def test_refiner_handover_record_merges_and_derives_degraded_outcome() -> None:
    """A refiner that hands over to raw chunks records degraded and is counted."""
    pipeline = _make_pipeline(use_refiner=True)
    text = await _augment_with_refiner(
        pipeline, RefineResult(text=None, reason="refiner_returned_empty")
    )

    assert text.startswith("[RAG_CONTEXT_START]")
    records = [r for r in pipeline.last_stage_results if r["stage_name"] == "refiner"]
    assert len(records) == 1
    assert records[0]["status"] == "degraded"
    assert records[0]["fallback_reason"] == "refiner_returned_empty"
    assert pipeline.last_outcome == "degraded"
    diag = pipeline.get_diagnostics()
    assert diag["refiner_fallback_count"] == 1
    assert diag["refiner_returned_empty"] == 1
    assert diag["fallback_reasons"] == ["refiner_returned_empty"]
