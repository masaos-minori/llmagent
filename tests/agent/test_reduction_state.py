"""tests/agent/test_reduction_state.py

The reduction state and its `system` row encoding (ADR-021 DD-09).

Source: docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md
"""

from __future__ import annotations

import pytest
from agent.reduction_state import (
    INTERRUPTED_TOOL_CALL_MARKER,
    ReductionState,
    covered_length,
    decode_state,
    encode_state_row,
    rows_to_persist,
    summary_content,
)
from shared.types import LLMMessage

pytestmark = pytest.mark.contract


def _state() -> ReductionState:
    return ReductionState(
        covered_rows=4,
        summary=summary_content("goal: x"),
        placeholder_ids=frozenset({"b", "a"}),
    )


def test_appended_rows_rebuild_the_state() -> None:
    state = _state()

    rows = rows_to_persist(ReductionState(), state)

    assert [r["role"] for r in rows] == ["system", "system"]
    assert decode_state(rows) == state


def test_latest_row_of_each_kind_wins() -> None:
    newer = ReductionState(covered_rows=6, summary=summary_content("newer"))

    rows = [
        *rows_to_persist(ReductionState(), _state()),
        *rows_to_persist(_state(), newer),
    ]

    assert decode_state(rows) == newer


def test_placeholder_only_change_appends_one_state_row() -> None:
    before = _state()
    after = ReductionState(
        covered_rows=4,
        summary=before.summary,
        placeholder_ids=frozenset({"a", "b", "c"}),
    )

    assert rows_to_persist(before, after) == [encode_state_row(after)]
    assert rows_to_persist(after, after) == []


def test_persisted_count_includes_rows_hidden_from_memory() -> None:
    state = ReductionState(covered_rows=2, hidden_rows=5)

    assert decode_state([encode_state_row(state)]).covered_rows == 7


def test_summary_row_without_a_state_row_covers_nothing() -> None:
    row: LLMMessage = {"role": "system", "content": summary_content("old release")}

    assert decode_state([row]) == ReductionState(summary=str(row["content"]))


def test_unreadable_state_row_is_ignored() -> None:
    row: LLMMessage = {"role": "system", "content": "[Reduction state]\nnot json"}

    assert decode_state([row]) == ReductionState()


def test_synthesized_rows_do_not_consume_the_covered_count() -> None:
    rows: list[LLMMessage] = [
        {"role": "user", "content": "u"},
        {"role": "assistant", "content": ""},
        {"role": "tool", "content": INTERRUPTED_TOOL_CALL_MARKER},
        {"role": "user", "content": "v"},
    ]

    assert covered_length(rows, 2) == 3
    assert covered_length(rows, 3) == 4
    assert covered_length(rows, 0) == 0
