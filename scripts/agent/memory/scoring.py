"""scripts/agent/memory/scoring.py — Canonical event scoring functions for FTS5 search results."""

from __future__ import annotations

import datetime
import re

from shared.memory_defaults import MEMORY_RECENCY_DAYS

from agent.memory.enums import EventType, ResolutionState
from agent.memory.exceptions import MemorySchemaError
from agent.memory.models import EpisodicHit

# Boost amounts
_RESOLUTION_BOOST = 0.15
_RECURRENCE_BOOST = 0.05
_RECENCY_MAX_BOOST = 0.2  # bounds the recency factor only (entries within the window)
_RECURRENCE_MAX_BOOST = 0.2  # caps the recurrence factor
_CONTEXT_MATCH_BOOST = 0.1
_BRANCH_MATCH_BOOST = _CONTEXT_MATCH_BOOST + 0.05  # repository match plus branch match

# All factors together raise a relevance score by at most this fraction, so they only reorder
# near-equal matches. Each factor keeps its share of the largest raw sum.
_MAX_TOTAL_BOOST = 0.05
_MAX_RAW_SUM = (
    _RESOLUTION_BOOST + _RECURRENCE_MAX_BOOST + _RECENCY_MAX_BOOST + _BRANCH_MATCH_BOOST
)

# Seconds per day
_SECS_PER_DAY = 86_400.0

# Query terms that make an unresolved failure relevant to the current query. The ASCII terms are
# matched at word boundaries; the Japanese terms are matched as substrings, which is the same rule the
# extraction row records for its evidence groups.
_QUERY_INTENT_PATTERN = re.compile(
    r"\b(?:failure|failed|error|bug|broke|traceback|resolution|resolved|fix|fixed|workaround)\b"
    r"|失敗|不具合|エラー|解決|修正",
    re.IGNORECASE,
)


def recency_boost(created_at: str, recency_days: float = MEMORY_RECENCY_DAYS) -> float:
    """Return 0.0–_RECENCY_MAX_BOOST based on age in days (newer = higher)."""
    try:
        dt = datetime.datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        now = datetime.datetime.now(datetime.UTC)
        age_days = (now - dt).total_seconds() / _SECS_PER_DAY
        if age_days >= recency_days:
            return 0.0
        return _RECENCY_MAX_BOOST * (1.0 - age_days / recency_days)
    except (ValueError, OverflowError) as e:
        raise MemorySchemaError(
            f"recency_boost: invalid created_at {created_at!r}: {e}"
        ) from e


def score(
    bm25_rank: float,
    hit: EpisodicHit,
    repo: str,
    recency_days: float = MEMORY_RECENCY_DAYS,
    branch: str = "",
    query: str = "",
) -> float:
    """Combined score for one canonical event; higher is better.

    Scoring formula:
      score = -bm25_rank * (1 + event_factors(...))

    ``-bm25_rank`` is the FTS5 BM25 relevance (positive for a match). The factors add at most
    5 percent to it, the same rule the hybrid path applies to its rank-fusion score.
    """
    return -bm25_rank * (1.0 + event_factors(hit, repo, recency_days, branch, query))


def event_factors(
    hit: EpisodicHit,
    repo: str,
    recency_days: float = MEMORY_RECENCY_DAYS,
    branch: str = "",
    query: str = "",
) -> float:
    """Bounded boost (0.0 to 0.05) from the event's factors.

    The raw factors are resolution (0.15 when resolved or verified, and when an unresolved
    failure is relevant to the query), recurrence (0.05 per occurrence, capped at 0.2), recency
    (0.0 to 0.2 by event_time age; an empty event_time contributes none), and context (0.1 for a
    repository match, 0.15 when the branch also matches). Their sum is scaled to the maximum.
    """
    event = hit.event

    resolution = 0.0
    if event.resolution_state in (
        ResolutionState.RESOLVED,
        ResolutionState.VERIFIED,
    ) or (
        event.event_type == EventType.FAILURE
        and event.resolution_state == ResolutionState.UNRESOLVED
        and _QUERY_INTENT_PATTERN.search(query)
    ):
        resolution = _RESOLUTION_BOOST

    recurrence = min(event.recurrence * _RECURRENCE_BOOST, _RECURRENCE_MAX_BOOST)

    context = 0.0
    if event.repository == repo:
        if branch and event.branch == branch:
            context = _BRANCH_MATCH_BOOST
        elif repo:
            context = _CONTEXT_MATCH_BOOST

    recency = recency_boost(event.event_time, recency_days) if event.event_time else 0.0

    raw = resolution + recurrence + recency + context
    return min(raw, _MAX_RAW_SUM) * _MAX_TOTAL_BOOST / _MAX_RAW_SUM
