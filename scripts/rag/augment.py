"""scripts/rag/augment.py

Refiner concern for RAG pipeline.

Encapsulates context refinement logic extracted from RagPipeline. Uses
constructor injection for dependency management.

Module layout:
  rag/pipeline_refiner.py — RefineResult, refine_reranked_chunks
  rag/augment.py        — AugmentRefiner (this file)
"""

from __future__ import annotations

import dataclasses
import logging
import time
from collections.abc import Callable

from shared.types import RagConfig, RagHit

from rag.enums import RefinerStageName, StageStatus
from rag.llm_client import RagLLM
from rag.pipeline_refiner import RefineResult, refine_reranked_chunks
from rag.stage import StageResult

logger = logging.getLogger(__name__)


@dataclasses.dataclass(frozen=True)
class RefinerRun:
    """One run_refiner() call: the refine result and its own stage record."""

    refined: RefineResult
    stage_result: StageResult


class AugmentRefiner:
    """Owns context refinement related state and behavior.

    Constructor injection of config, status callback, and RagLLM.
    Follows same pattern as other stage modules being created.
    """

    def __init__(
        self,
        cfg: RagConfig,
        *,
        on_status: Callable[[str], None] | None = None,
        llm: RagLLM | None = None,
    ) -> None:
        """Initialize with required dependencies."""
        self._cfg = cfg
        self._on_status = on_status or (lambda _: None)
        self._llm = llm

    async def run_refiner(
        self,
        reranked: list[RagHit],
        query: str,
    ) -> RefinerRun:
        """Run refiner and return its result with its own stage record.

        The refiner holds no per-request state, so overlapping requests on a shared
        pipeline cannot see each other's record.
        """
        if self._llm is None:
            raise ValueError("RagLLM dependency not injected")
        t0 = time.perf_counter()
        refined = await refine_reranked_chunks(
            self._llm,
            self._on_status,
            reranked,
            query,
            max_tokens=self._cfg.refiner_max_tokens,
            per_chunk_chars=self._cfg.refiner_max_chars_per_chunk,
            timeout=self._cfg.refiner_timeout,
        )
        elapsed = time.perf_counter() - t0
        refiner_status = (
            StageStatus.SUCCESS if refined.text is not None else StageStatus.DEGRADED
        )
        stage_result = StageResult(
            stage_name=RefinerStageName.REFINER.value,
            status=refiner_status,
            elapsed_seconds=elapsed,
            fallback_reason=refined.reason,
        )
        if refined.text is None:
            logger.info(
                "augment: refiner fallback (reason=%s); using raw chunks",
                refined.reason,
            )
        return RefinerRun(refined=refined, stage_result=stage_result)
