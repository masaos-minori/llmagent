"""scripts/rag/stages/mqe.py

MQE stage for RAG pipeline."""

import logging

from shared.types import RagConfig

from rag.enums import StageStatus
from rag.exceptions import RagExpansionError
from rag.llm_client import RagLLM
from rag.stage import PipelineContext, PipelineStage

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
