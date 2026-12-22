"""scripts/agent/memory/enums.py

Domain enums for the persistent memory layer.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from shared.episodic_values import (
    EVENT_TYPE_DECISION_HISTORY,
    EVENT_TYPE_FAILURE,
    EVENT_TYPE_INVESTIGATION_RESULT,
    EVENT_TYPE_RESOLUTION,
    EVENT_TYPE_REVIEW_FINDING,
    EVENT_TYPE_WORK_RESULT,
    RELATION_TYPE_DUPLICATE_OF,
    RELATION_TYPE_EVIDENCE_OF,
    RELATION_TYPE_RESOLUTION_OF,
    RESOLUTION_STATE_RESOLVED,
    RESOLUTION_STATE_UNRESOLVED,
    RESOLUTION_STATE_VERIFIED,
)


class RetrievalMode(StrEnum):
    """Modes for retrieving memory entries."""

    FTS = "fts"
    KNN = "knn"
    HYBRID = "hybrid"


class EventType(StrEnum):
    """Canonical episodic event types."""

    FAILURE = EVENT_TYPE_FAILURE
    RESOLUTION = EVENT_TYPE_RESOLUTION
    REVIEW_FINDING = EVENT_TYPE_REVIEW_FINDING
    INVESTIGATION_RESULT = EVENT_TYPE_INVESTIGATION_RESULT
    WORK_RESULT = EVENT_TYPE_WORK_RESULT
    DECISION_HISTORY = EVENT_TYPE_DECISION_HISTORY


class ResolutionState(StrEnum):
    """Canonical episodic resolution states."""

    UNRESOLVED = RESOLUTION_STATE_UNRESOLVED
    RESOLVED = RESOLUTION_STATE_RESOLVED
    VERIFIED = RESOLUTION_STATE_VERIFIED


class RelationType(StrEnum):
    """Canonical episodic relation types."""

    DUPLICATE_OF = RELATION_TYPE_DUPLICATE_OF
    RESOLUTION_OF = RELATION_TYPE_RESOLUTION_OF
    EVIDENCE_OF = RELATION_TYPE_EVIDENCE_OF


@dataclass
class DedupPolicy:
    """Configuration for deduplication behavior."""

    threshold: float = 0.3
