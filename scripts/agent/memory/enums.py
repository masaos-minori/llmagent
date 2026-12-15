"""scripts/agent/memory/enums.py

Domain enums for the persistent memory layer.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class RetrievalMode(StrEnum):
    """Modes for retrieving memory entries."""

    FTS = "fts"
    KNN = "knn"
    HYBRID = "hybrid"


class EventType(StrEnum):
    """Canonical episodic event types."""

    FAILURE = "failure"
    RESOLUTION = "resolution"
    REVIEW_FINDING = "review_finding"
    INVESTIGATION_RESULT = "investigation_result"
    WORK_RESULT = "work_result"
    DECISION_HISTORY = "decision_history"


class ResolutionState(StrEnum):
    """Canonical episodic resolution states."""

    UNRESOLVED = "unresolved"
    RESOLVED = "resolved"
    VERIFIED = "verified"


class RelationType(StrEnum):
    """Canonical episodic relation types."""

    DUPLICATE_OF = "duplicate_of"
    RESOLUTION_OF = "resolution_of"
    EVIDENCE_OF = "evidence_of"


@dataclass
class DedupPolicy:
    """Configuration for deduplication behavior."""

    threshold: float = 0.3
