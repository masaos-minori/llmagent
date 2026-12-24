#!/usr/bin/env python3
"""scripts/agent/history_selection_policy.py — Whole-turn-unit selection.

Whole-turn-unit selection for reduction and compression (ADR-021 DD-07).

Turn units open at each user message and absorb the following assistant and tool
rows; a unit is never split, so a tool call and its result stay together.
"""

from __future__ import annotations

from collections.abc import Sequence

from shared.types import LLMMessage


def group_turn_messages(turn_msgs: Sequence[LLMMessage]) -> list[list[LLMMessage]]:
    """Split turn messages into chronological turn units.

    Messages before the first user message form the leading unit, so an orphan tool
    row is a unit of its own. Concatenating the units reproduces turn_msgs exactly.
    """
    units: list[list[LLMMessage]] = []
    for msg in turn_msgs:
        if msg.get("role") == "user" or not units:
            units.append([msg])
        else:
            units[-1].append(msg)
    return units


def reducible_units(
    units: Sequence[list[LLMMessage]],
    unit_tokens: Sequence[int],
    protected_tokens: int,
) -> list[list[LLMMessage]]:
    """Units older than the protected tail, stopping at a pinned message.

    The tail holds the newest units that fit entirely within ``protected_tokens``,
    so a single oversized turn never makes a payload irreducible.
    """
    keep_from = len(units)
    used = 0
    while keep_from > 0:
        used += unit_tokens[keep_from - 1]
        if used > protected_tokens:
            break
        keep_from -= 1
    candidates: list[list[LLMMessage]] = []
    for unit in units[:keep_from]:
        if any(m.get("pinned") for m in unit):
            break
        candidates.append(unit)
    return candidates
