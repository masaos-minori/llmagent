"""scripts/rag/stage.py

PipelineStage Protocol and shared PipelineContext dataclass.
"""

from __future__ import annotations

import dataclasses
from typing import Any, Protocol, TypedDict

from shared.types import (
    RagHit,  # noqa: F401 — imported for use in this module
    RawHit,
)

from rag.enums import StageStatus
from rag.models_result import SearchDiagnostics

__all__ = [
    "PipelineContext",
    "PipelineStage",
    "RagHit",
    "StageResult",
    "StageStatus",
]


class StageResult(TypedDict):
    """Per-stage outcome recorded by RagPipeline.run().

    Recorded once per stage per run and never mutated after recording.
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


class PipelineStage(Protocol):
    """Synchronous or async pipeline stage — run modifies ctx in-place."""

    async def run(self, ctx: PipelineContext, **kwargs: Any) -> None:
        """Execute this pipeline stage, modifying context in-place."""
        ...

    def get_status(self, ctx: PipelineContext) -> tuple[StageStatus, str | None]:
        """Return the canonical execution status of this stage with an optional reason."""
        ...
