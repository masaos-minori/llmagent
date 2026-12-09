"""tests/test_stage_observability.py
Tests for RagPipeline stage-level observability (last_stage_results).
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import orjson
import pytest
from db.store_protocols import get_embedding_dims
from rag.pipeline import RagPipeline
from rag.stage import StageResult  # noqa: F401 — imported to verify public symbol


def _make_cfg(**overrides: object) -> SimpleNamespace:
    defaults: dict[str, object] = dict(
        use_mqe=False,
        use_rrf=True,
        use_rerank=False,
        use_refiner=False,
        use_search=True,
        rrf_k=60,
        top_k_search=5,
        top_k_rerank=10,
        rag_top_k=3,
        rag_min_score=0.0,
        max_chunks_per_doc=3,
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
        refiner_max_tokens=512,
        refiner_max_chars_per_chunk=800,
        refiner_timeout=30.0,
    )
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


def _make_pipeline(cfg: SimpleNamespace) -> RagPipeline:
    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.content = orjson.dumps({"embedding": [0.1] * get_embedding_dims()})
    http = AsyncMock()
    http.post = AsyncMock(return_value=mock_resp)
    return RagPipeline(http, cfg)


class TestStageObservability:
    @pytest.mark.asyncio
    async def test_mqe_disabled_produces_disabled_status(self) -> None:
        """MqeStage records disabled when use_mqe=False."""
        cfg = _make_cfg(use_mqe=False)
        pipeline = _make_pipeline(cfg)
        db = MagicMock()
        await pipeline.run("test query", db)
        statuses = {r["stage_name"]: r["status"] for r in pipeline.last_stage_results}
        reasons = {
            r["stage_name"]: r["fallback_reason"] for r in pipeline.last_stage_results
        }
        assert statuses["MqeStage"] == "disabled"
        assert reasons["MqeStage"] == "use_mqe=False"

    @pytest.mark.asyncio
    async def test_empty_search_produces_success_status(self) -> None:
        """SearchStage records success for zero hits with succeeded legs (empty outcome is pipeline-level)."""
        cfg = _make_cfg(use_mqe=True)
        pipeline = _make_pipeline(cfg)
        pipeline._llm = MagicMock()
        pipeline._llm.expand_queries = AsyncMock(return_value=["test query"])
        db = MagicMock()
        await pipeline.run("test query", db)
        statuses = {r["stage_name"]: r["status"] for r in pipeline.last_stage_results}
        reasons = {
            r["stage_name"]: r["fallback_reason"] for r in pipeline.last_stage_results
        }
        assert statuses["SearchStage"] == "success"
        assert reasons["SearchStage"] is None

    @pytest.mark.asyncio
    async def test_rerank_disabled_produces_disabled_status(self) -> None:
        """RerankStage records disabled when use_rerank=False."""
        cfg = _make_cfg(use_rerank=False)
        pipeline = _make_pipeline(cfg)
        db = MagicMock()
        await pipeline.run("test query", db)
        statuses = {r["stage_name"]: r["status"] for r in pipeline.last_stage_results}
        reasons = {
            r["stage_name"]: r["fallback_reason"] for r in pipeline.last_stage_results
        }
        assert statuses["RerankStage"] == "disabled"
        assert reasons["RerankStage"] == "use_rerank=False"

    @pytest.mark.asyncio
    async def test_all_stages_recorded_with_elapsed(self) -> None:
        """Every pre-augment stage and AugmentStage appear in last_stage_results with non-negative elapsed."""
        cfg = _make_cfg(use_mqe=False, use_rrf=True, use_rerank=False)
        pipeline = _make_pipeline(cfg)
        db = MagicMock()
        await pipeline.run("test query", db)
        names = [r["stage_name"] for r in pipeline.last_stage_results]
        assert "MqeStage" in names
        assert "SearchStage" in names
        assert "FusionStage" in names
        assert "RerankStage" in names
        assert "AugmentStage" in names
        for r in pipeline.last_stage_results:
            assert r["elapsed_seconds"] >= 0.0
