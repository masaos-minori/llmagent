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
      score = -bm25_rank            # relevance: BM25 from FTS5 (negative = higher is better)
            + resolution_factor     # 0.15 when resolved or verified, and when an unresolved failure
                                    # is relevant to the query
            + recurrence_factor     # 0.05 per occurrence, capped at 0.2
            + recency_factor        # 0.0–0.2 based on event_time age (newer = higher)
            + context_factor        # 0.1 for repository match, 0.15 when the branch also matches

    The canonical context factor reads repository and branch. An empty event_time contributes
    no recency factor rather than raising, because the recency helper keeps its unchanged contract.
    """
    return -bm25_rank + event_factors(hit, repo, recency_days, branch, query)


def event_factors(
    hit: EpisodicHit,
    repo: str,
    recency_days: float = MEMORY_RECENCY_DAYS,
    branch: str = "",
    query: str = "",
) -> float:
    """Sum of the resolution, recurrence, recency, and repository and branch factors."""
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

    return resolution + recurrence + recency + context
