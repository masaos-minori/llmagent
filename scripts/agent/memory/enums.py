"""scripts/agent/memory/enums.py

Domain enums for the persistent memory layer.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class MemoryType(StrEnum):
    """Types of persistent memory supported by the agent."""

    SEMANTIC = "semantic"
    EPISODIC = "episodic"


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


class ExtractionDecision(StrEnum):
    """Decisions made during memory extraction."""

    ACCEPT = "accept"
    REJECT_TOO_SHORT = "reject_too_short"
    REJECT_NO_KEYWORDS = "reject_no_keywords"
    REJECT_DEDUP = "reject_dedup"


class DedupAction(StrEnum):
    """Actions taken when a near-duplicate is detected."""

    SKIP_NEW = "skip_new"  # skip new entry when a near-duplicate already exists


@dataclass
class DedupPolicy:
    """Configuration for deduplication behavior."""

    action: DedupAction = DedupAction.SKIP_NEW
    threshold: float = 0.3


DEDUP_THRESHOLDS: dict[str, float] = {
    "RULE": 0.98,
    "DECISION": 0.98,
    "FAILURE": 0.90,
    "CONVERSATION": 0.85,
}
