"""tests/rag/test_pipeline_concurrency.py

Overlapping requests on one shared RagPipeline (the rag-pipeline MCP service builds a
single instance for every request). Each request must return its own text, hits, stage
records, outcome, and timings; none of them may come from another request's run or from
the shared ``last_*`` snapshot.
"""

from __future__ import annotations

import asyncio
from contextlib import contextmanager
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from rag.enums import PipelineOutcome
from rag.models_result import SearchDiagnostics
from rag.pipeline import RagPipeline
from rag.pipeline_refiner import RefineResult
from rag.stage import AugmentRunResult
from shared.types import RawHit


def _make_pipeline() -> RagPipeline:
    """Return a real RagPipeline with MQE and rerank off and the refiner on."""
    cfg = SimpleNamespace(
        use_search=True,
        use_refiner=True,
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
        mqe_prompt_template="Expand query: {query}",
        mqe_n_queries=3,
        rerank_prompt_template="Rerank results for: {query}",
    )
    return RagPipeline(MagicMock(), cfg)


@contextmanager
def _fake_db(*args: object, **kwargs: object):
    """Stand in for RagDatabaseConnection so augment_run() reaches the refiner path."""
    yield MagicMock()


_HITS = {
    "A": [RawHit(chunk_id=1, content="content A", url="http://a")],
    "B": [RawHit(chunk_id=2, content="content B", url="http://b")],
}


async def _run_overlapping(
    pipeline: RagPipeline,
) -> tuple[AugmentRunResult, AugmentRunResult]:
    """Run requests A and B so that B completes while A waits inside its refiner."""
    a_in_refiner = asyncio.Event()
    release_a = asyncio.Event()

    async def search(
        queries: list[str], *args: Any, **kwargs: Any
    ) -> tuple[list[list[RawHit]], SearchDiagnostics]:
        return [_HITS[queries[0]]], SearchDiagnostics()

    async def refine(llm: Any, on_status: Any, reranked: Any, query: str, **kw: Any):
        if query == "A":
            a_in_refiner.set()
            await release_a.wait()
            return RefineResult(text=None, reason="refiner_returned_empty")
        return RefineResult(text="refined B", reason=None)

    with (
        patch("rag.pipeline.RagDatabaseConnection", _fake_db),
        patch("rag.stages.search._search_all_queries", AsyncMock(side_effect=search)),
        patch("rag.augment.refine_reranked_chunks", AsyncMock(side_effect=refine)),
    ):
        task_a = asyncio.create_task(pipeline.augment_run("A"))
        await a_in_refiner.wait()
        result_b = await pipeline.augment_run("B")
        release_a.set()
        result_a = await task_a
    return result_a, result_b


@pytest.mark.asyncio
async def test_overlapping_requests_do_not_mix_results() -> None:
    pipeline = _make_pipeline()

    result_a, result_b = await _run_overlapping(pipeline)

    # Text: A fell back to its own raw chunks, B kept its own refined text.
    assert "content A" in result_a.text
    assert "content B" not in result_a.text
    assert result_b.text == "refined B"
    # Hits: each request reports the hits of its own run.
    assert result_a.fetch_result is not None and result_b.fetch_result is not None
    assert [h.chunk_id for h in result_a.fetch_result.hits] == [1]
    assert [h.chunk_id for h in result_b.fetch_result.hits] == [2]
    # Stage records: each holds exactly one refiner record, its own.
    refiner_a = [r for r in result_a.stage_results if r["stage_name"] == "refiner"]
    refiner_b = [r for r in result_b.stage_results if r["stage_name"] == "refiner"]
    assert [(r["status"], r["fallback_reason"]) for r in refiner_a] == [
        ("degraded", "refiner_returned_empty")
    ]
    assert [(r["status"], r["fallback_reason"]) for r in refiner_b] == [
        ("success", None)
    ]
    # Outcomes follow each request's own records.
    assert result_a.outcome is PipelineOutcome.DEGRADED
    assert result_b.outcome is PipelineOutcome.SUCCESS
    # Timings: independent dictionaries covering the run's stages.
    assert result_a.timings is not result_b.timings
    assert "RerankStage" in result_a.timings and "RerankStage" in result_b.timings


@pytest.mark.asyncio
async def test_last_snapshot_holds_a_finished_run() -> None:
    pipeline = _make_pipeline()

    result_a, result_b = await _run_overlapping(pipeline)

    # The shared snapshot is the latest completed run, not request-scoped: it equals
    # one of the two finished results.
    assert pipeline.last_outcome in (result_a.outcome, result_b.outcome)
    assert pipeline.last_stage_results in (
        result_a.stage_results,
        result_b.stage_results,
    )


@pytest.mark.asyncio
async def test_disabled_search_returns_an_empty_result_and_keeps_the_snapshot() -> None:
    pipeline = _make_pipeline()
    pipeline._cfg.use_search = False
    pipeline.last_outcome = PipelineOutcome.DEGRADED

    result = await pipeline.augment_run("A")

    assert result == AugmentRunResult()
    assert pipeline.last_outcome is PipelineOutcome.DEGRADED
