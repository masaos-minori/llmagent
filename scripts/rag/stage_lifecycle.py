"""scripts/rag/stage_lifecycle.py — Provides RagPipelineStageLifecycle class that encapsulates the entire
stage execution loop including stage creation, execution, status tracking,
and canonical stage-status recording. The MQE, fusion, and augment stages are defined here; the
search and rerank stages live in rag/stages/.
"""

import logging
import sqlite3
import time

import httpx
from db.helper import SQLiteHelper
from shared.types import RagConfig, RagHit

from rag.enums import StageStatus
from rag.exceptions import RagExpansionError
from rag.llm_client import RagLLM
from rag.models_data import RagConfigImpl, TwoStageFetchResult
from rag.models_result import SearchDiagnostics
from rag.repository import RagScorer, _dedup_hits
from rag.stage import PipelineContext, PipelineRunResult, PipelineStage, StageResult
from rag.stages.rerank import RerankStage
from rag.stages.search import SearchStage
from rag.utils import (
    RAG_BLOCK_END,
    RAG_BLOCK_START,
    chunk_label,
    format_chunk_content,
)

logger = logging.getLogger(__name__)


async def _run_mqe(
    query: str, cfg: RagConfig, llm: RagLLM, context: str = ""
) -> list[str]:
    """Run MQE query expansion.

    ``context`` is the request's history context; it is forwarded to the expansion
    prompt, which prepends it only when non-empty.

    Raises RagExpansionError on LLM failure.
    Returns [query] when MQE is disabled.
    """
    if not cfg.use_mqe:
        return [query]
    queries: list[str] = await llm.expand_queries(query, context=context)
    return queries


class MqeStage(PipelineStage):
    """Multi-query expansion stage that generates alternative queries via LLM."""

    def __init__(self, cfg: RagConfig, llm: RagLLM) -> None:
        """Initialize with RAG configuration and LLM client."""
        self._cfg = cfg
        self._llm = llm
        self._reason: str | None = None

    def get_status(self, ctx: PipelineContext) -> tuple[StageStatus, str | None]:
        """Return the canonical execution status of this stage with an optional reason."""
        if not self._cfg.use_mqe:
            return StageStatus.DISABLED, "use_mqe=False"
        if self._reason:
            return StageStatus.DEGRADED, self._reason
        return StageStatus.SUCCESS, None

    async def run(self, ctx: PipelineContext, **kwargs: object) -> None:
        """Execute multi-query expansion and store results in context."""
        try:
            ctx.queries = await _run_mqe(
                ctx.query, self._cfg, self._llm, ctx.history_context
            )
        except RagExpansionError:
            ctx.queries = [ctx.query]
            self._reason = "mqe_exception"
            logger.info("MQE failed, using original query as fallback")


class FusionStage(PipelineStage):
    """Reciprocal Rank Fusion (RRF) stage for merging search results from multiple queries."""

    def __init__(self, *, rrf_k: int, use_rrf: bool = True) -> None:
        """Initialize with RRF constant k and whether to apply RRF scoring."""
        self._rrf_k = rrf_k
        self._use_rrf = use_rrf

    def get_status(self, ctx: PipelineContext) -> tuple[StageStatus, str | None]:
        """Return the canonical execution status of this stage with an optional reason."""
        if not self._use_rrf:
            return StageStatus.DISABLED, "use_rrf=False"
        return StageStatus.SUCCESS, None

    async def run(self, ctx: PipelineContext, **kwargs: object) -> None:
        """Merge search results using RRF or dedup-only mode based on configuration."""
        if not self._use_rrf:
            logger.info(
                "FusionStage: dedup-only mode (use_rrf=False) — rank signal disabled, MQE provides no ranking benefit"
            )
            ctx.merged = _dedup_hits(ctx.search_results)
            return
        ctx.merged = RagScorer.rrf_merge(ctx.search_results, rrf_k=self._rrf_k)


def _format_chunks(reranked: list[RagHit]) -> str:
    """Format reranked hits with sanitization and boundary markers.

    Title and url are sanitized to a single line so a crawled title cannot
    start a new line that mimics a header or a boundary marker.
    """
    if not reranked:
        return f"{RAG_BLOCK_START}\n\n{RAG_BLOCK_END}"
    blocks = []
    for c in reranked:
        label, url = chunk_label(c.title or "", c.url or "")
        blocks.append(f"[Source: {label} | {url}]\n{format_chunk_content(c.content)}")
    content = "\n\n---\n\n".join(blocks)
    return f"{RAG_BLOCK_START}\n{content}\n{RAG_BLOCK_END}"


class AugmentStage(PipelineStage):
    """Text augmentation stage that formats reranked chunks into RAG context blocks."""

    def __init__(self) -> None:
        """Initialize with the produced-block flag used by get_status."""
        self._produced = False

    def get_status(self, ctx: PipelineContext) -> tuple[StageStatus, str | None]:
        """Return the canonical execution status of this stage with an optional reason."""
        if self._produced:
            return StageStatus.SUCCESS, None
        return StageStatus.DEGRADED, "no reranked results"

    async def run(self, ctx: PipelineContext, **kwargs: object) -> None:
        """Format reranked chunks into a RAG context block and store in context."""
        ctx.augment_result = _format_chunks(ctx.reranked)
        self._produced = bool(ctx.reranked)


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

        # The rag-pipeline MCP service reads the fetch result's hits.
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
