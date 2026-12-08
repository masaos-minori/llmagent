"""scripts/rag/enums.py

StrEnum definitions for the RAG and ingestion layer.
"""

from __future__ import annotations

from enum import StrEnum


class PipelineStageName(StrEnum):
    """Names of stages in the RAG pipeline execution flow."""

    MQE = "mqe"
    SEARCH = "search"
    FUSION = "fusion"
    RERANK = "rerank"
    AUGMENT = "augment"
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


class HitKind(StrEnum):
    """Classification of how a search hit was produced."""

    VECTOR = "vector"
    FTS = "fts"
    MERGED = "merged"
    RANKED = "ranked"


class SearchBackend(StrEnum):
    """Search backend type used for retrieval."""

    VECTOR = "vector"
    FTS = "fts"
    HYBRID = "hybrid"


class MqeStatus(StrEnum):
    """Status of the MQE (query expansion) phase."""

    EXPANDED = "expanded"
    DISABLED = "disabled"
    FAILED = "failed"
