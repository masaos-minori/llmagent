#!/usr/bin/env python3
"""scripts/agent/memory/retrieval_helpers.py — FTS query builder and rank fusion for retrieval."""

import re
from dataclasses import replace

from shared.memory_defaults import MEMORY_RRF_K

from agent.memory.models import EpisodicHit

# RRF constant
RRF_K = MEMORY_RRF_K

_CANONICAL_FTS_COLUMNS = ("content", "summary")


def build_fts_query(text: str) -> str:
    """Build FTS5 MATCH query with token quoting to escape reserved terms.

    All tokens are double-quoted to escape AND/OR/NOT/NEAR as literals.
    Tokens are matched against the canonical event columns, so the query is scoped to content and
    summary; the canonical FTS table has no tags column. The user text is treated as data, so a token
    that reads as FTS5 syntax cannot change the query structure.
    """
    tokens = re.findall(r"\w+", text)
    if not tokens:
        return '""'
    clauses = [
        f'{column}:"{token}"' for token in tokens for column in _CANONICAL_FTS_COLUMNS
    ]
    return " OR ".join(clauses)


def rrf_merge(
    hit_lists: list[list[EpisodicHit]],
    k: int = RRF_K,
) -> list[EpisodicHit]:
    """Reciprocal Rank Fusion: merge multiple ranked hit lists by rank position.

    Each list contributes 1/(k + rank) to the event_id's final RRF score.
    The canonical hit is frozen, so the score is carried by a new instance rather than assigned in
    place. Returns a deduplicated list sorted by descending RRF score.
    """
    rrf_scores: dict[str, float] = {}
    by_id: dict[str, EpisodicHit] = {}
    for lst in hit_lists:
        for rank, hit in enumerate(lst):
            event_id = hit.event.event_id
            rrf_scores[event_id] = rrf_scores.get(event_id, 0.0) + 1.0 / (k + rank + 1)
            by_id[event_id] = hit
    ordered = sorted(by_id.items(), key=lambda item: rrf_scores[item[0]], reverse=True)
    return [replace(hit, score=rrf_scores[event_id]) for event_id, hit in ordered]
