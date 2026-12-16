"""tests/rag/test_removed_pipeline_counters.py

Reintroduction guard for the cumulative search-failure counters named by
REQ-006 of plans/20261215-101408_piprev008_unread-cross-run-counters.md:
stat_search_embed_failed and stat_search_fts_errors on RagPipeline and on
RagPipelineStageLifecycle, and their absence from the RagPipeline
get_diagnostics() payload. Per-run search-failure counts are carried only by
SearchDiagnostics in the search_diagnostics sub-dict.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from rag.models_config import RagConfigImpl
from rag.pipeline import RagPipeline
from rag.stage_lifecycle import RagPipelineStageLifecycle

pytestmark = pytest.mark.contract

_GUARDED_NAMES = ("stat_search_embed_failed", "stat_search_fts_errors")


def _make_pipeline() -> RagPipeline:
    """Return a RagPipeline built through __init__ with a stub config."""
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
    return RagPipeline(MagicMock(), SimpleNamespace(**defaults))


def _make_cfg() -> RagConfigImpl:
    """Return a minimal real RagConfigImpl for the lifecycle case."""
    return RagConfigImpl(
        use_mqe=True,
        top_k_search=5,
        use_rerank=False,
        rag_top_k=3,
        max_chunks_per_doc=5,
        top_k_rerank=10,
        rag_min_score=0.0,
        use_rrf=True,
        rrf_k=60,
        use_search=True,
        use_refiner=False,
        refiner_max_tokens=512,
        refiner_max_chars_per_chunk=800,
        refiner_timeout=30.0,
        llm_url="",
        embed_url="",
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


def test_pipeline_has_no_cumulative_search_counters() -> None:
    """REQ-006: a constructed RagPipeline has no cumulative search counters."""
    pipeline = _make_pipeline()
    assert not hasattr(pipeline, "stat_search_embed_failed")
    assert not hasattr(pipeline, "stat_search_fts_errors")


def test_stage_lifecycle_has_no_cumulative_search_counters() -> None:
    """REQ-006: a constructed RagPipelineStageLifecycle has no cumulative counters."""
    lifecycle = RagPipelineStageLifecycle(
        cfg=_make_cfg(),
        llm=MagicMock(),
        http_client=MagicMock(spec=["aclose"]),
        embed_url="",
    )
    assert not hasattr(lifecycle, "stat_search_embed_failed")
    assert not hasattr(lifecycle, "stat_search_fts_errors")


def test_get_diagnostics_payload_has_no_cumulative_keys() -> None:
    """REQ-006: the get_diagnostics payload carries no cumulative counter keys."""
    payload = _make_pipeline().get_diagnostics()
    for name in _GUARDED_NAMES:
        assert name not in payload
        assert name not in payload["search_diagnostics"]
