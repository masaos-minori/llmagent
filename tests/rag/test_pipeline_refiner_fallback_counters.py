"""tests/rag/test_pipeline_refiner_fallback_counters.py

Pipeline-level behavior of the refiner record.

test_pipeline_refiner_fallback.py asserts on RefineResult directly; these tests
assert on the refiner record joining the request's stage results.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import cast
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from rag.models_result import SearchDiagnostics
from rag.pipeline import RagPipeline
from rag.pipeline_refiner import RefineResult
from rag.stage import AugmentRunResult
from rag.stage_lifecycle import _format_chunks
from shared.types import MergedHit, RankedHit, RawHit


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
        mqe_prompt_template="Expand query: {query}",
        mqe_n_queries=3,
        rerank_prompt_template="Rerank results for: {query}",
    )
    defaults.update(overrides)
    cfg = SimpleNamespace(**defaults)
    return RagPipeline(MagicMock(), cfg)


@contextmanager
def _fake_db(*args: object, **kwargs: object):
    """Stand in for RagDatabaseConnection so augment_run() reaches the refiner path."""
    yield MagicMock()


async def _augment_with_refiner(
    pipeline: RagPipeline, refined: RefineResult
) -> AugmentRunResult:
    """Run the whole augment_run() path with the real refiner record."""
    hits = [RawHit(chunk_id=1, content="a", url="u")]
    with (
        patch("rag.pipeline.RagDatabaseConnection", _fake_db),
        patch(
            "rag.stages.search._search_all_queries",
            new_callable=AsyncMock,
            return_value=([hits], SearchDiagnostics()),
        ),
        patch(
            "rag.augment.refine_reranked_chunks",
            new_callable=AsyncMock,
            return_value=refined,
        ),
    ):
        return await pipeline.augment_run("query")


@pytest.mark.asyncio
async def test_refiner_success_record_merges_and_derives_outcome() -> None:
    """The refiner record joins the stage collection before the outcome is derived."""
    pipeline = _make_pipeline(use_refiner=True)
    result = await _augment_with_refiner(
        pipeline, RefineResult(text="refined context", reason=None)
    )

    assert result.text == "refined context"
    records = [r for r in result.stage_results if r["stage_name"] == "refiner"]
    assert len(records) == 1
    assert records[0]["status"] == "success"
    assert records[0]["fallback_reason"] is None
    assert result.outcome == "success"


@pytest.mark.asyncio
async def test_refiner_handover_record_merges_and_derives_degraded_outcome() -> None:
    """A refiner that hands over to raw chunks records degraded and is counted."""
    pipeline = _make_pipeline(use_refiner=True)
    result = await _augment_with_refiner(
        pipeline, RefineResult(text=None, reason="refiner_returned_empty")
    )

    assert result.text.startswith("[RAG_CONTEXT_START]")
    records = [r for r in result.stage_results if r["stage_name"] == "refiner"]
    assert len(records) == 1
    assert records[0]["status"] == "degraded"
    assert records[0]["fallback_reason"] == "refiner_returned_empty"
    assert result.outcome == "degraded"


@pytest.mark.asyncio
async def test_raw_chunk_fallback_matches_stage_block() -> None:
    """REQ-005/AC-3: the refiner-fallback return equals the block the real
    AugmentStage produced for the same reranked hits, byte for byte.

    The stage loop runs for real (search and refiner are patched); the reranked
    hits are captured through augment_run()'s debug_fn and re-formatted with
    rag.stage_lifecycle._format_chunks to build the expected value.
    """
    pipeline = _make_pipeline(use_refiner=True)
    hits = [RawHit(chunk_id=1, content="parity body", url="u")]
    captured_reranked: list[RawHit | MergedHit | RankedHit] = []

    def debug_fn(queries, search_results, merged, reranked, **kwargs):
        captured_reranked.clear()
        captured_reranked.extend(reranked)

    with (
        patch("rag.pipeline.RagDatabaseConnection", _fake_db),
        patch(
            "rag.stages.search._search_all_queries",
            new_callable=AsyncMock,
            return_value=([hits], SearchDiagnostics()),
        ),
        patch(
            "rag.augment.refine_reranked_chunks",
            new_callable=AsyncMock,
            return_value=RefineResult(text=None, reason="refiner_returned_empty"),
        ),
    ):
        text = (await pipeline.augment_run("query", debug_fn=debug_fn)).text

    assert text.startswith("[RAG_CONTEXT_START]")
    assert text == _format_chunks(captured_reranked)


@pytest.mark.asyncio
async def test_raw_chunk_block_is_per_request_fresh() -> None:
    """REQ-005: two augment_run() calls on one long-lived pipeline never carry a
    stale block — the second call returns only the second request's content."""
    pipeline = _make_pipeline()
    hits_1 = [RawHit(chunk_id=1, content="first request body", url="u1")]
    hits_2 = [RawHit(chunk_id=2, content="second request body", url="u2")]
    captured_reranked: list[RawHit | MergedHit | RankedHit] = []

    def debug_fn(queries, search_results, merged, reranked, **kwargs):
        captured_reranked.clear()
        captured_reranked.extend(reranked)

    with (
        patch("rag.pipeline.RagDatabaseConnection", _fake_db),
        patch(
            "rag.stages.search._search_all_queries",
            new_callable=AsyncMock,
            side_effect=[
                ([hits_1], SearchDiagnostics()),
                ([hits_2], SearchDiagnostics()),
            ],
        ),
    ):
        first = (await pipeline.augment_run("q1", debug_fn=debug_fn)).text
        second = (await pipeline.augment_run("q2", debug_fn=debug_fn)).text

    assert "first request body" in first
    assert "second request body" in second
    assert "first request body" not in second
    assert second == _format_chunks(captured_reranked)


@pytest.mark.asyncio
async def test_refiner_records_of_two_requests_are_independent() -> None:
    """The refiner holds no cross-request state: the stage records the first request
    saw are untouched by a second request on the same long-lived pipeline, and each
    request's refiner record is its own (scripts/rag/augment.py).
    """
    pipeline = _make_pipeline(use_refiner=True)
    first_result = await _augment_with_refiner(
        pipeline, RefineResult(text="first request refined", reason=None)
    )
    held_records = first_result.stage_results
    held_refiner_records = [
        dict(record) for record in held_records if record["stage_name"] == "refiner"
    ]

    second_result = await _augment_with_refiner(
        pipeline, RefineResult(text=None, reason="refiner_returned_empty")
    )

    assert len(held_refiner_records) == 1
    assert held_refiner_records[0]["status"] == "success"
    assert held_refiner_records[0]["fallback_reason"] is None
    # The records held by the first request are unchanged by the second request.
    assert held_refiner_records == [
        dict(record) for record in held_records if record["stage_name"] == "refiner"
    ]
    # The second request's result has exactly one refiner record, its own.
    second = [r for r in second_result.stage_results if r["stage_name"] == "refiner"]
    assert len(second) == 1
    assert second[0]["status"] == "degraded"
    assert second[0]["fallback_reason"] == "refiner_returned_empty"
    assert not hasattr(pipeline._augment_refiner, "last_stage_results")


@pytest.mark.asyncio
async def test_refiner_exception_through_real_policy_layer_counts_once() -> None:
    """REQ-008/AC-4: with only the RagLLM transport mocked, the real policy layer
    converts httpx.RequestError into a refiner_exception record under the refiner
    stage name."""
    pipeline = _make_pipeline(use_refiner=True)
    setattr(
        pipeline._llm,
        "refine_context",
        AsyncMock(side_effect=httpx.RequestError("conn down")),
    )
    hits = [RawHit(chunk_id=1, content="a", url="u")]
    with (
        patch("rag.pipeline.RagDatabaseConnection", _fake_db),
        patch(
            "rag.stages.search._search_all_queries",
            new_callable=AsyncMock,
            return_value=([hits], SearchDiagnostics()),
        ),
    ):
        result = await pipeline.augment_run("query")

    assert result.text.startswith("[RAG_CONTEXT_START]")  # raw-chunk fallback
    records = [r for r in result.stage_results if r["stage_name"] == "refiner"]
    assert len(records) == 1
    assert records[0]["status"] == "degraded"
    assert cast("str", records[0]["fallback_reason"]).startswith("refiner_exception:")
