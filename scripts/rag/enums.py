"""scripts/rag/enums.py

StrEnum definitions for the RAG pipeline and ingestion layers:
`RefinerStageName`, `PipelineOutcome`, `StageStatus`, and
`IngestionFailureReason`. Lifecycle stage records are named by the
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


class IngestionFailureReason(StrEnum):
    """Reason why a chunk ingestion failed."""

    PARSE_FAILED = "parse_failed"
    VALIDATION_FAILED = "validation_failed"
    EMBEDDING_FAILED = "embedding_failed"
    STORAGE_FAILED = "storage_failed"
    UNEXPECTED_FAILURE = "unexpected_failure"
    GROUP_VALIDATION_FAILED = "group_validation_failed"
    EMBEDDING_PARTIAL_FAILURE = "embedding_partial_failure"
