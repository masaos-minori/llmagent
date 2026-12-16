#!/usr/bin/env python3
"""scripts/rag/pipeline.py

RAG pipeline orchestration: MQE → vector/FTS search → RRF → Cross-Encoder rerank.

Pipeline order:
  [1] MQE     — RagLLM.expand_queries
  [2] Search  — get_embedding / RagRepository.vector_search / .fts_search
  [3] RRF     — RagScorer.rrf_merge
  [4] Rerank  — RagLLM.cross_encoder_rerank

Module layout:
   rag/repository.py      — RagRepository, RagScorer, FTS helpers
   rag/llm_client.py      — RagLLM, get_embedding, summarize_tool_result
   rag/pipeline_refiner.py — Context refiner (chunk compression)
   rag/config_resolution.py — resolve_rag_config() config resolution delegate
   rag/diagnostics.py       — PipelineDiagnostics structured diagnostics
   rag/db_connection.py     — RagDatabaseConnection context-manager DB wrapper
   rag/stage_lifecycle.py   — RagPipelineStageLifecycle run() lifecycle delegate
   rag/pipeline.py          — RagPipeline core orchestration (this file)
"""

import logging
from collections.abc import Callable
from typing import cast

import httpx
from db.helper import SQLiteHelper
from shared.llm_client import build_embed_url, build_llm_url
from shared.types import RagConfig

from rag.augment import AugmentRefiner
from rag.config_resolution import resolve_rag_config
from rag.db_connection import RagDatabaseConnection
from rag.diagnostics import PipelineDiagnostics
from rag.enums import PipelineOutcome, StageStatus
from rag.exceptions import RagPipelineError
from rag.llm_client import RagLLM
from rag.models_config import RagConfigImpl
from rag.models_data import TwoStageFetchResult
from rag.models_result import SearchDiagnostics
from rag.stage import StageResult
from rag.stage_lifecycle import RagPipelineStageLifecycle
from rag.types import PipelineRunResult

logger = logging.getLogger(__name__)


def derive_outcome(
    stage_results: tuple[StageResult, ...],
    diagnostics: SearchDiagnostics,
    has_results: bool,
) -> PipelineOutcome:
    """Derive the per-run outcome from recorded stage results and diagnostics.

    Rules (Plan D4):
      - `failure`: any stage failed, or every attempted retrieval leg failed.
      - `empty`: no results and at least one leg succeeded.
      - `degraded`: a non-disabled stage is degraded and results are usable.
      - `success`: otherwise.
    """
    attempted = diagnostics.vector_attempted + diagnostics.fts_attempted
    leg_errors = diagnostics.vector_errors + diagnostics.fts_errors
    if any(r["status"] == StageStatus.FAILURE for r in stage_results):
        return PipelineOutcome.FAILURE
    if attempted > 0 and leg_errors == attempted:
        return PipelineOutcome.FAILURE
    if not has_results:
        if attempted > leg_errors:
            return PipelineOutcome.EMPTY
    elif any(r["status"] == StageStatus.DEGRADED for r in stage_results):
        return PipelineOutcome.DEGRADED
    return PipelineOutcome.SUCCESS


class RagPipeline:
    """Orchestrates MQE → KNN+BM25 search → RRF → Cross-Encoder rerank.

    Wraps RagLLM, RagRepository, and RagScorer into a single runnable unit.
    on_status / on_clear callbacks decouple progress display from pipeline logic.
    """

    def __init__(
        self,
        http: httpx.AsyncClient,
        cfg: RagConfig,
        *,
        module_cfg: dict | None = None,
        on_status: Callable[[str], None] | None = None,
        on_clear: Callable[[], None] | None = None,
        augment_refiner: AugmentRefiner | None = None,
    ) -> None:
        """Initialize with HTTP client, config, and optional status/clear callbacks."""
        self._http = http
        self._on_status = on_status or (lambda _: None)
        self._on_clear = on_clear or (lambda: None)
        # Populated after each run(); enables two-stage fetch by callers
        self.last_fetch_result: TwoStageFetchResult | None = None
        # Per-step wall-clock seconds from the most recent run() call
        self.last_timings: dict[str, float] = {}
        # Per-stage outcomes from the most recent run() call
        self.last_stage_results: tuple[StageResult, ...] = ()
        # Derived per-run outcome from the most recent run() / augment() call
        self.last_outcome: PipelineOutcome = PipelineOutcome.SUCCESS
        # Search diagnostics from the most recent run() call
        self.last_search_diagnostics: SearchDiagnostics = SearchDiagnostics()
        # Cumulative search failure counters across all run() calls on this instance
        self.stat_search_embed_failed: int = 0
        self.stat_search_fts_errors: int = 0

        # Resolve configuration via delegate
        self._cfg = resolve_rag_config(cfg, module_cfg=module_cfg)
        self._llm = RagLLM(
            self._http,
            build_llm_url(self._cfg.llm_url),
            cfg=self._cfg,
        )
        self._embed_url: str = build_embed_url(self._cfg.embed_url)
        # DB settings stored for augment(); used when db_path is provided explicitly.
        self._rag_db_path: str = self._cfg.rag_db_path
        self._sqlite_vec_so: str = self._cfg.sqlite_vec_so
        self._sqlite_timeout: int = self._cfg.sqlite_timeout
        self._sqlite_busy_timeout_ms: int = self._cfg.sqlite_busy_timeout_ms

        # AugmentRefiner: refiner concern
        if augment_refiner is not None:
            self._augment_refiner = augment_refiner
        else:
            self._augment_refiner = AugmentRefiner(
                cfg=self._cfg,
                on_status=self._on_status,
                search_diagnostics=self.last_search_diagnostics,
                llm=self._llm,
            )

        logger.info(
            "RagPipeline init: use_rrf=%s rrf_k=%d",
            self._cfg.use_rrf,
            self._cfg.rrf_k,
        )
        if not self._cfg.use_rrf:
            logger.warning(
                "use_rrf=False: RRF fusion disabled — retrieval quality degraded; "
                "use only for diagnostics or single-query testing"
            )

    async def run(
        self,
        query: str,
        db: SQLiteHelper,
        history_context: str = "",
    ) -> PipelineRunResult:
        """Execute MQE→search→RRF→rerank on an open DB; returns PipelineRunResult; on_clear() called on exit."""
        lifecycle = RagPipelineStageLifecycle(
            cast(RagConfigImpl, self._cfg),
            cast(Callable[..., object], self._llm),
            self._http,
            self._embed_url,
        )
        try:
            result = await lifecycle.run(query, db, history_context=history_context)
            self.last_timings = lifecycle.last_timings
            self.last_stage_results = tuple(lifecycle.last_stage_results)
            self.last_fetch_result = lifecycle.last_fetch_result
            if lifecycle.last_search_diagnostics is not None:
                self.last_search_diagnostics = lifecycle.last_search_diagnostics
                self.stat_search_embed_failed += lifecycle.stat_search_embed_failed
                self.stat_search_fts_errors += lifecycle.stat_search_fts_errors
            self.last_outcome = derive_outcome(
                self.last_stage_results,
                self.last_search_diagnostics,
                has_results=any(bool(hits) for hits in result.search_results),
            )
            return result
        finally:
            self._on_clear()

    async def augment(
        self,
        query: str,
        debug_fn: Callable[..., None] | None = None,
        history_context: str = "",
    ) -> str:
        """Run full pipeline and return a context block; '' when disabled or no results.

        Return values:
            - ``str`` (non-empty): Augmented context from one of the pipeline stages
            - ``""`` (empty string): Pipeline disabled (``use_search=False``), no cache
              hit, no search results, or all stages produced empty output

        Fallback chain (each step produces the final result unless it returns None):
            1. Search pipeline: semantic + FTS5 + RRF merge + rerank → reranked hits
            2. Refiner: ``refine_context()`` → refined text (final) or None (fallback)
            3. Raw chunks: the block the augment stage produced and carried as
               ``PipelineRunResult.augment_result`` (final)

        Raw-chunk fallback conditions (step 3 is reached when):
            - ``use_refiner=False`` (config disabled) → skip refiner, go to raw chunks
            - Refiner returned ``None`` (empty LLM output or error) → use raw reranked hits

        Raw-chunk format:
            The augment-stage formatter wraps reranked hits in
            ``[RAG_CONTEXT_START]...[RAG_CONTEXT_END]`` markers with chunk content and
            metadata (title, URL, score); ``augment()`` reads that block from
            ``PipelineRunResult.augment_result``.

        Side effects:
            - Updates ``self.last_stage_results`` with per-stage status

        Raises:
            RagPipelineError: If the underlying database connection fails.
        """
        if not self._cfg.use_search:
            return ""
        # Reset per-request refiner state so a long-lived pipeline never accumulates
        # stage records or carries stale diagnostics.
        self._augment_refiner.reset_request_state()
        try:
            with RagDatabaseConnection(
                rag_db_path=self._rag_db_path,
                sqlite_vec_so=self._sqlite_vec_so,
                sqlite_timeout=self._sqlite_timeout,
                sqlite_busy_timeout_ms=self._sqlite_busy_timeout_ms,
            ) as db:
                pipeline_result = await self.run(
                    query,
                    db,
                    history_context=history_context,
                )
        except RuntimeError as e:
            self.last_outcome = PipelineOutcome.FAILURE
            raise RagPipelineError(f"DB open failed (RAG unavailable): {e}") from e
        # run() already calls on_clear() in its finally block
        if debug_fn is not None:
            debug_fn(
                pipeline_result.queries,
                pipeline_result.search_results,
                pipeline_result.merged,
                pipeline_result.reranked,
                rrf_config={
                    "use_rrf": self._cfg.use_rrf,
                    "rrf_k": self._cfg.rrf_k,
                },
            )
        if not pipeline_result.reranked:
            return ""
        # Refiner: compress chunks to query-relevant key points before injection
        if self._cfg.use_refiner:
            refined = await self._augment_refiner.run_refiner(
                pipeline_result.reranked, query
            )
            # The refiner result joins the same collection, then the outcome is
            # derived once from the merged stage records.
            self.last_stage_results = self.last_stage_results + tuple(
                self._augment_refiner.last_stage_results
            )
            self.last_outcome = derive_outcome(
                self.last_stage_results,
                self.last_search_diagnostics,
                has_results=any(bool(hits) for hits in pipeline_result.search_results),
            )
            if refined.text is not None:
                refined_text: str = refined.text
                return refined_text
        context_block: str = pipeline_result.augment_result
        return context_block

    def get_diagnostics(self) -> dict:
        """Return structured diagnostics for the last pipeline execution.

        Safe to call before ``run()`` / ``augment()`` — returns empty/zero values.
        Callers should serialize with ``orjson.dumps(pipeline.get_diagnostics())``.
        """
        return PipelineDiagnostics.to_dict(
            PipelineDiagnostics(
                search_diagnostics=self.last_search_diagnostics,
                stage_results=self.last_stage_results,
                timings=self.last_timings,
                fetch_result=self.last_fetch_result,
                use_rrf=self._cfg.use_rrf,
            )
        )
