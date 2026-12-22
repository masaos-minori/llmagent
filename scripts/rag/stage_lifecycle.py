"""scripts/rag/stage_lifecycle.py — Provides RagPipelineStageLifecycle class that encapsulates the entire
stage execution loop including stage creation, execution, status tracking,
and canonical stage-status recording.
"""

import logging
import sqlite3
import time

import httpx
from db.helper import SQLiteHelper

from rag.enums import StageStatus
from rag.llm_client import RagLLM
from rag.models_data import RagConfigImpl, TwoStageFetchResult
from rag.models_result import SearchDiagnostics
from rag.stage import PipelineContext, PipelineRunResult, PipelineStage, StageResult
from rag.stages.augment import AugmentStage
from rag.stages.fusion import FusionStage
from rag.stages.mqe import MqeStage
from rag.stages.rerank import RerankStage
from rag.stages.search import SearchStage

logger = logging.getLogger(__name__)


class RagPipelineStageLifecycle:
    """Encapsulates the RAG pipeline stage execution loop.

    Accepts the concrete RagConfigImpl (not RagConfig) because resolve_rag_config()
    returns that type, and a RagLLM instance because the MQE and rerank stages
    construct with it and call its methods.
    """

    def __init__(
        self,
        cfg: RagConfigImpl,
        llm: RagLLM,
        http_client: httpx.AsyncClient,
        embed_url: str | None,
    ) -> None:
        self._cfg = cfg
        self._llm = llm
        self._http = http_client
        self._embed_url = embed_url
        self.last_timings: dict[str, float] = {}
        self.last_stage_results: tuple[StageResult, ...] = ()
        self.last_fetch_result: TwoStageFetchResult | None = None
        self.last_search_diagnostics: SearchDiagnostics | None = None

    def _get_stage_status(
        self, stage: PipelineStage, ctx: PipelineContext
    ) -> tuple[StageStatus, str | None]:
        """Return the canonical execution status of a pipeline stage with an optional reason."""
        if hasattr(stage, "get_status"):
            return stage.get_status(ctx)
        return StageStatus.SUCCESS, None

    def _record(
        self,
        stage: PipelineStage,
        ctx: PipelineContext,
        status: StageStatus,
        reason: str | None,
        elapsed: float,
    ) -> None:
        """Record one immutable StageResult for a stage."""
        self.last_timings[stage.__class__.__name__] = elapsed
        ctx.stage_results.append(
            StageResult(
                stage_name=stage.__class__.__name__,
                status=status,
                elapsed_seconds=elapsed,
                fallback_reason=reason,
            )
        )

    async def _run_stage(
        self, stage: PipelineStage, ctx: PipelineContext, db: SQLiteHelper
    ) -> StageStatus:
        """Run a single pipeline stage, record its result, and return its status."""
        t0 = time.perf_counter()
        exc_msg: str | None = None
        try:
            await stage.run(ctx, db=db)
        except (
            RuntimeError,
            sqlite3.OperationalError,
            httpx.HTTPStatusError,
            httpx.RequestError,
            TimeoutError,
        ) as e:
            exc_msg = str(e)
            logger.warning("Stage %s failed: %s", stage.__class__.__name__, e)
        elapsed = time.perf_counter() - t0
        stage_status: StageStatus
        stage_reason: str | None
        if exc_msg is not None:
            stage_status, stage_reason = StageStatus.FAILURE, exc_msg
        else:
            stage_status, stage_reason = self._get_stage_status(stage, ctx)
        self._record(stage, ctx, stage_status, stage_reason, elapsed)
        return stage_status

    async def run(
        self,
        query: str,
        db: SQLiteHelper,
        history_context: str = "",
    ) -> PipelineRunResult:
        """Execute MQE→search→RRF→rerank→augment on an open DB; returns PipelineRunResult."""
        ctx = PipelineContext(query=query, history_context=history_context)
        self.last_timings = {}
        stages: list = [
            MqeStage(self._cfg, self._llm),
            SearchStage(self._cfg, self._http, self._embed_url or ""),
            FusionStage(use_rrf=self._cfg.use_rrf, rrf_k=self._cfg.rrf_k),
            RerankStage(self._cfg, self._llm),
            AugmentStage(),
        ]
        dependency_failed: str | None = None
        for stage in stages:
            if dependency_failed is not None:
                self._record(
                    stage,
                    ctx,
                    StageStatus.SKIPPED,
                    f"dependency_failed:{dependency_failed}",
                    0.0,
                )
                continue
            status = await self._run_stage(stage, ctx, db)
            if status == StageStatus.FAILURE:
                dependency_failed = stage.__class__.__name__

        # Store for two-stage fetch callers: RagPipeline.run() copies this, get_diagnostics()
        # exports it as fetch_result, and the rag-pipeline MCP service reads its hits.
        fetch_result = TwoStageFetchResult(
            hits=ctx.reranked,
            min_score_applied=ctx.min_score_applied,
            max_chunks_per_doc=self._cfg.max_chunks_per_doc,
        )
        self.last_fetch_result = fetch_result
        self.last_stage_results = tuple(ctx.stage_results)
        # Save this run's search diagnostics
        self.last_search_diagnostics = ctx.search_diagnostics
        degraded = [r for r in ctx.stage_results if r["status"] == StageStatus.DEGRADED]
        if degraded:
            logger.info(
                "Pipeline degraded stages: %s",
                ", ".join(
                    f"{r['stage_name']}({r['fallback_reason']})" for r in degraded
                ),
            )

        return PipelineRunResult(
            queries=ctx.queries,
            search_results=ctx.search_results,
            merged=ctx.merged,
            reranked=ctx.reranked,
            augment_result=ctx.augment_result,
            stage_results=list(ctx.stage_results),
            diagnostics=ctx.search_diagnostics,
            fetch_result=fetch_result,
            timings=dict(self.last_timings),
        )
