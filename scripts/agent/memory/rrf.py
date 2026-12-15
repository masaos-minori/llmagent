#!/usr/bin/env python3
"""scripts/agent/memory/rrf.py — Reciprocal Rank Fusion merge over the canonical hit shape."""

from dataclasses import replace

from shared.memory_defaults import MEMORY_RRF_K

from agent.memory.models import EpisodicHit

# RRF constant
RRF_K = MEMORY_RRF_K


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
