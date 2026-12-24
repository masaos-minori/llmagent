"""tests/agent/test_history_selection_policy.py

Turn-unit grouping and the token-protected tail.
"""

from __future__ import annotations

from agent.history_selection_policy import group_turn_messages, reducible_units
from shared.types import LLMMessage


def _history() -> list[LLMMessage]:
    return [
        {"role": "tool", "tool_call_id": "x", "content": "orphan"},
        {"role": "user", "content": "u1"},
        {"role": "assistant", "content": "a1"},
        {"role": "user", "content": "u2"},
    ]


def test_units_open_at_user_messages_and_reproduce_the_input() -> None:
    units = group_turn_messages(_history())

    assert [len(u) for u in units] == [1, 2, 1]
    assert [m for u in units for m in u] == _history()


def test_newest_units_within_the_protected_tokens_are_kept() -> None:
    units = group_turn_messages(_history())

    assert reducible_units(units, [10, 10, 10], 20) == units[:1]
    assert reducible_units(units, [10, 10, 10], 0) == units
    assert reducible_units(units, [10, 10, 10], 30) == []


def test_an_oversized_newest_unit_is_not_protected() -> None:
    units = group_turn_messages(_history())

    assert reducible_units(units, [1, 1, 100], 20) == units


def test_selection_stops_at_a_pinned_unit() -> None:
    history = _history()
    history[1] = {"role": "user", "content": "u1", "pinned": True}
    units = group_turn_messages(history)

    assert reducible_units(units, [1, 1, 1], 0) == units[:1]
