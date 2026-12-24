"""tests/rag/test_pipeline_outcomes.py

Per-run pipeline outcome derivation (AugmentRunResult.outcome).

Covers:
- empty / degraded / failure / success outcomes (REQ-001)
- combined degradation retaining both stage reasons (REQ-002)
- disabled stages excluded from the degradation count (REQ-002)
- a failed stage skipping the later stages (REQ-002)
- DB-open failure raising RagPipelineError (REQ-001)
- the all-legs-failed condition evaluated on its own (REQ-001)
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from rag.exceptions import RagExpansionError, RagPipelineError, RagRerankError
from rag.models_result import SearchDiagnostics
from rag.pipeline import RagPipeline, derive_outcome
from rag.stage import AugmentRunResult
from shared.types import RawHit


def _make_cfg(**overrides: object) -> SimpleNamespace:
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
    return SimpleNamespace(**defaults)


def _make_pipeline(cfg: SimpleNamespace, llm: MagicMock | None = None) -> RagPipeline:
    pipeline = RagPipeline(MagicMock(), cfg)
    if llm is not None:
        pipeline._llm = llm
    return pipeline


def _diagnostics(**overrides: int) -> SearchDiagnostics:
    defaults: dict[str, int] = dict(
        embed_ok=1,
        embed_failed=0,
        fts_errors=0,
        vector_errors=0,
        vector_attempted=1,
        vector_succeeded=1,
        vector_hits=1,
        fts_attempted=1,
        fts_succeeded=1,
        fts_hits=1,
    )
    defaults.update(overrides)
    return SearchDiagnostics(**defaults)


async def _run(
    pipeline: RagPipeline,
    search_results: list[list[RawHit]],
    diagnostics: SearchDiagnostics,
) -> AugmentRunResult:
    """Run augment_run() with the DB and the search repository call stubbed."""
    with (
        patch("rag.pipeline.RagDatabaseConnection", _fake_db),
        patch(
            "rag.stages.search._search_all_queries",
            new_callable=AsyncMock,
            return_value=(search_results, diagnostics),
        ),
    ):
        return await pipeline.augment_run("query")


def _statuses(result: AugmentRunResult) -> dict[str, str]:
    return {r["stage_name"]: r["status"] for r in result.stage_results}


def _reasons(result: AugmentRunResult) -> dict[str, str | None]:
    return {r["stage_name"]: r["fallback_reason"] for r in result.stage_results}


@contextmanager
def _fake_db(*args: object, **kwargs: object):
    """Stand in for RagDatabaseConnection so augment_run() needs no database."""
    yield MagicMock()


class TestPipelineOutcomes:
    @pytest.mark.asyncio
    async def test_zero_hits_with_succeeded_leg_is_empty(self) -> None:
        """No results with a succeeded leg derives the empty outcome."""
        pipeline = _make_pipeline(_make_cfg())
        result = await _run(pipeline, [[]], _diagnostics())
        assert result.outcome == "empty"
        assert _statuses(result)["SearchStage"] == "success"

    @pytest.mark.asyncio
    async def test_one_leg_failed_with_results_is_degraded(self) -> None:
        """A failed leg with usable results derives the degraded outcome."""
        hits = [[RawHit(chunk_id=1, content="a", url="u")]]
        pipeline = _make_pipeline(_make_cfg())
        result = await _run(
            pipeline,
            hits,
            _diagnostics(
                vector_errors=1,
                vector_attempted=2,
                vector_succeeded=1,
                vector_hits=1,
            ),
        )
        assert result.outcome == "degraded"

    @pytest.mark.asyncio
    async def test_every_leg_failed_is_failure(self) -> None:
        """Every attempted leg failed derives the failure outcome."""
        pipeline = _make_pipeline(_make_cfg())
        result = await _run(
            pipeline,
            [],
            _diagnostics(
                embed_ok=0,
                embed_failed=1,
                fts_errors=1,
                vector_errors=1,
                vector_attempted=1,
                vector_succeeded=0,
                vector_hits=0,
                fts_attempted=1,
                fts_succeeded=0,
                fts_hits=0,
            ),
        )
        assert result.outcome == "failure"
        assert _statuses(result)["SearchStage"] == "failure"

    def test_all_legs_failed_without_stage_record_is_failure(self) -> None:
        """The leg condition derives failure independently of the recorded statuses.

        `derive_outcome()` is called with whatever records the run produced, so the
        all-legs-failed rule is evaluated on its own, not through a stage status.
        """
        outcome = derive_outcome(
            (),
            _diagnostics(
                embed_ok=0,
                vector_attempted=1,
                vector_succeeded=0,
                vector_errors=1,
                vector_hits=0,
                fts_attempted=1,
                fts_succeeded=0,
                fts_errors=1,
                fts_hits=0,
            ),
            has_results=False,
        )
        assert outcome == "failure"

    @pytest.mark.asyncio
    async def test_all_success_is_success(self) -> None:
        """A clean run with results derives the success outcome."""
        pipeline = _make_pipeline(_make_cfg())
        result = await _run(
            pipeline, [[RawHit(chunk_id=1, content="a", url="u")]], _diagnostics()
        )
        assert result.outcome == "success"

    @pytest.mark.asyncio
    async def test_combined_degradation_retains_both_reasons(self) -> None:
        """MQE and rerank both degraded: both reasons are retained and counted."""
        llm = MagicMock()
        llm.expand_queries = AsyncMock(side_effect=RagExpansionError("MQE failed"))
        llm.cross_encoder_rerank = AsyncMock(
            side_effect=RagRerankError("rerank failed")
        )
        pipeline = _make_pipeline(_make_cfg(use_mqe=True, use_rerank=True), llm)
        result = await _run(
            pipeline,
            [[RawHit(chunk_id=1, content="a", url="u")]],
            _diagnostics(),
        )

        statuses = _statuses(result)
        assert statuses["MqeStage"] == "degraded"
        assert statuses["RerankStage"] == "degraded"
        assert _reasons(result)["MqeStage"] == "mqe_exception"
        assert _reasons(result)["RerankStage"] == "rerank_exception"
        reasons = [
            r["fallback_reason"]
            for r in result.stage_results
            if r["status"] == "degraded"
        ]
        assert reasons == ["mqe_exception", "rerank_exception"]
        assert result.outcome == "degraded"

    @pytest.mark.asyncio
    async def test_disabled_stages_are_not_counted_as_degraded(self) -> None:
        """Disabled MQE / rerank / RRF report disabled and add no degradation."""
        pipeline = _make_pipeline(
            _make_cfg(use_mqe=False, use_rerank=False, use_rrf=False)
        )
        result = await _run(
            pipeline,
            [[RawHit(chunk_id=1, content="a", url="u")]],
            _diagnostics(),
        )

        statuses = _statuses(result)
        assert statuses["MqeStage"] == "disabled"
        assert statuses["RerankStage"] == "disabled"
        assert statuses["FusionStage"] == "disabled"
        reasons = [
            r["fallback_reason"]
            for r in result.stage_results
            if r["status"] == "degraded"
        ]
        assert reasons == []
        assert result.outcome == "success"

    @pytest.mark.asyncio
    async def test_failed_stage_skips_remaining_stages(self) -> None:
        """A failed stage records the later stages as skipped."""
        llm = MagicMock()
        llm.expand_queries = AsyncMock(side_effect=RuntimeError("boom"))
        pipeline = _make_pipeline(_make_cfg(use_mqe=True), llm)
        result = await _run(
            pipeline,
            [[RawHit(chunk_id=1, content="a", url="u")]],
            _diagnostics(),
        )

        statuses = _statuses(result)
        assert statuses["MqeStage"] == "failure"
        skipped = [name for name, status in statuses.items() if status == "skipped"]
        assert skipped == ["SearchStage", "FusionStage", "RerankStage", "AugmentStage"]
        assert result.outcome == "failure"

    @pytest.mark.asyncio
    async def test_db_open_failure_is_failure_outcome(self) -> None:
        """DB open failure raises RagPipelineError."""
        pipeline = _make_pipeline(_make_cfg())
        with patch(
            "rag.db_connection.SQLiteHelper",
            side_effect=sqlite3.OperationalError("unable to open database"),
        ):
            with pytest.raises(RagPipelineError, match="DB open failed"):
                await pipeline.augment_run("query")
