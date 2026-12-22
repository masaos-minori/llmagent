"""scripts/rag/stage.py

PipelineStage Protocol, the shared PipelineContext dataclass, and the
PipelineRunResult type RagPipeline.run() returns.
"""

from __future__ import annotations

import dataclasses
from typing import Any, Protocol, TypedDict

from shared.types import (
    RagHit,
    RawHit,
)

from rag.enums import StageStatus
from rag.models_result import SearchDiagnostics

__all__ = [
    "PipelineContext",
    "PipelineRunResult",
    "PipelineStage",
    "StageResult",
]


class StageResult(TypedDict):
    """Per-stage outcome appended by RagPipelineStageLifecycle.run() during its stage
    loop, and by AugmentRefiner for the refiner record.

    Recorded once per stage per run, copied and merged by RagPipeline, and never
    mutated after recording.
    """

    stage_name: str
    status: StageStatus
    elapsed_seconds: float
    fallback_reason: str | None


@dataclasses.dataclass
class PipelineContext:
    """Mutable state passed between pipeline stages."""

    query: str
    history_context: str = ""
    queries: list[str] = dataclasses.field(default_factory=list)
    search_results: list[list[RawHit]] = dataclasses.field(default_factory=list)
    merged: list[RagHit] = dataclasses.field(default_factory=list)
    # Never None — always a list, possibly empty; no identity check applies to this field.
    reranked: list[RagHit] = dataclasses.field(default_factory=list)
    augment_result: str = ""
    stage_results: list[StageResult] = dataclasses.field(default_factory=list)
    search_diagnostics: SearchDiagnostics = dataclasses.field(
        default_factory=SearchDiagnostics
    )
    # Score threshold the rerank stage applied; 0.0 means no score filter ran.
    min_score_applied: float = 0.0


class PipelineStage(Protocol):
    """Synchronous or async pipeline stage — run modifies ctx in-place."""

    async def run(self, ctx: PipelineContext, **kwargs: Any) -> None:
        """Execute this pipeline stage, modifying context in-place."""
        ...

    def get_status(self, ctx: PipelineContext) -> tuple[StageStatus, str | None]:
        """Return the canonical execution status of this stage with an optional reason."""
        ...


@dataclasses.dataclass
class PipelineRunResult:
    """Typed result from RagPipeline.run()."""

    queries: list[str]
    search_results: list[list[RawHit]]
    merged: list[RagHit]
    reranked: list[RagHit]
    # Raw-chunk block the augment stage produced for this run.
    augment_result: str
    stage_results: list[StageResult]
    diagnostics: SearchDiagnostics
