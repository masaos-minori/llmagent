"""scripts/rag/enums.py

StrEnum definitions for the RAG pipeline layer: `RefinerStageName`,
`PipelineOutcome`, and `StageStatus`. Lifecycle stage records are named by the
stage class name (`rag/stage_lifecycle.py` records `stage.__class__.__name__`);
only the refiner record is named by `RefinerStageName`.
"""

from __future__ import annotations

from enum import StrEnum


class RefinerStageName(StrEnum):
    """Declared name of the refiner record, the one stage record not named by class."""

    REFINER = "refiner"


class PipelineOutcome(StrEnum):
    """Outcome of one pipeline run, derived once in rag/pipeline.py."""

    SUCCESS = "success"
    EMPTY = "empty"
    DEGRADED = "degraded"
    FAILURE = "failure"


class StageStatus(StrEnum):
    """Canonical status of one recorded stage result."""

    SUCCESS = "success"
    DEGRADED = "degraded"
    SKIPPED = "skipped"
    DISABLED = "disabled"
    FAILURE = "failure"
