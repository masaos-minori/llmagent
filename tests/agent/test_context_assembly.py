"""tests/agent/test_context_assembly.py

The assembly function: payload order, reduction stages, and invariants (ADR-021).
Token counts are characters of content, so every budget below is in characters.

Source: docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md
"""

from __future__ import annotations

from typing import Any

import pytest
from agent.context_assembly import (
    STAGE_CURRENT_TOOL_RESULTS,
    STAGE_DROP,
    STAGE_EARLIER_TOOL_RESULTS,
    STAGE_MEMORY,
    STAGE_REPOSITORY,
    AssemblyInputs,
    AssemblyLimits,
    AssemblyResult,
    SummaryStep,
    TokenCounter,
    assemble_context,
    compactable_rows,
)
from agent.reduction_state import ReductionState, summary_content
from shared.types import LLMMessage

pytestmark = pytest.mark.contract


def _size(messages: list[LLMMessage]) -> int:
    return sum(len(str(m.get("content") or "")) for m in messages)


async def _count_request(
    messages: list[LLMMessage], tools: list[dict[str, Any]]
) -> int:
    return _size(messages) + 10 * len(tools)


async def _count_messages(messages: list[LLMMessage]) -> int:
    return _size(messages)


COUNTER = TokenCounter(request=_count_request, messages=_count_messages)


def _limits(input_limit: int, protected_tokens: int = 0) -> AssemblyLimits:
    return AssemblyLimits(
        input_limit=input_limit,
        high_watermark=0.8,
        low_watermark=0.6,
        protected_tokens=protected_tokens,
        summary_reserve=10,
    )


def _round(call_id: str, result_chars: int) -> list[LLMMessage]:
    return [
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "id": call_id,
                    "type": "function",
                    "function": {"name": "read_file", "arguments": '{"p":"a"}'},
                }
            ],
        },
        {"role": "tool", "tool_call_id": call_id, "content": "r" * result_chars},
    ]


def _history(earlier_chars: int = 500, current_chars: int = 20) -> list[LLMMessage]:
    return [
        {"role": "system", "content": "rules"},
        {"role": "user", "content": "first"},
        *_round("old", earlier_chars),
        {"role": "assistant", "content": "done"},
        {"role": "user", "content": "now"},
        *_round("cur1", current_chars),
        *_round("cur2", current_chars),
    ]


async def _assemble(
    limits: AssemblyLimits,
    step: SummaryStep = SummaryStep.REQUEST,
    **kwargs: Any,
) -> AssemblyResult:
    kwargs.setdefault("history", _history())
    return await assemble_context(AssemblyInputs(**kwargs), limits, COUNTER, step)


def _contents(result: AssemblyResult) -> list[str]:
    return [str(m.get("content") or "") for m in result.messages]


async def test_payload_follows_the_decision_order() -> None:
    history = _history(5, 5)
    history.insert(5, {"role": "system", "content": "hint", "_ephemeral": True})
    history.append({"role": "system", "content": "final answer", "_ephemeral": True})

    result = await _assemble(
        _limits(100_000),
        history=history,
        state=ReductionState(summary=summary_content("s")),
        memory_entries=["remembered"],
        reference_sections=["repo section"],
        control_entry={"role": "system", "content": "replay"},
    )

    text = _contents(result)
    order = [
        next(i for i, c in enumerate(text) if needle in c)
        for needle in (
            "rules",
            "[Conversation summary]",
            "first",
            "remembered",
            "repo section",
            "hint",
            "now",
            "final answer",
            "replay",
        )
    ]
    assert order == sorted(order)
    assert text[-1] == "replay"


async def test_nothing_is_reduced_below_the_high_watermark() -> None:
    result = await _assemble(_limits(100_000), memory_entries=["m"])

    assert result.state == ReductionState()
    assert result.report.removed == {}


async def test_record_is_not_edited() -> None:
    history = _history()
    before = [dict(m) for m in history]

    await _assemble(_limits(300), history=history)

    assert history == before


async def test_earlier_tool_results_are_replaced_first() -> None:
    result = await _assemble(_limits(600), memory_entries=["m" * 30])

    assert result.state.placeholder_ids == frozenset({"old"})
    assert result.report.removed == {STAGE_EARLIER_TOOL_RESULTS: 1}
    placeholder = next(c for c in _contents(result) if c.startswith("[tool result"))
    assert 'read_file({"p":"a"}) returned 500 characters' in placeholder
    assert result.memory_dropped == 0


async def test_memory_then_sections_are_dropped_lowest_ranked_first() -> None:
    result = await _assemble(
        _limits(200),
        history=_history(10, 5),
        memory_entries=["a" * 100, "b" * 100],
        reference_sections=["c" * 100],
    )

    assert result.memory_dropped == 2
    assert result.report.removed[STAGE_MEMORY] == 2
    assert result.sections_dropped == 1
    assert result.report.removed[STAGE_REPOSITORY] == 1


async def test_summary_is_requested_for_the_oldest_turns() -> None:
    history = _history(10, 5)
    history[1] = {"role": "user", "content": "u" * 500}

    result = await _assemble(_limits(300), history=history)

    assert result.rows_to_summarize == history[1:5]
    assert result.state.covered_rows == 0


async def test_turns_are_dropped_when_no_summary_can_be_produced() -> None:
    history = _history(10, 5)
    history[1] = {"role": "user", "content": "u" * 500}

    result = await _assemble(_limits(300), SummaryStep.FAILED, history=history)

    assert result.state.covered_rows == 4
    assert result.report.removed[STAGE_DROP] == 4
    assert not any("uuu" in c for c in _contents(result))


async def test_covered_rows_leave_the_payload() -> None:
    result = await _assemble(
        _limits(100_000),
        state=ReductionState(covered_rows=4, summary=summary_content("s")),
    )

    assert "first" not in _contents(result)
    assert "now" in _contents(result)


async def test_current_older_results_are_replaced_and_latest_round_is_kept() -> None:
    result = await _assemble(_limits(700), SummaryStep.DONE, history=_history(10, 300))

    assert "cur2" not in result.state.placeholder_ids
    assert result.report.removed[STAGE_CURRENT_TOOL_RESULTS] == 1
    assert "r" * 300 in _contents(result)


async def test_recent_turns_within_the_protected_tokens_are_kept() -> None:
    result = await _assemble(_limits(400, protected_tokens=10_000), SummaryStep.FAILED)

    assert result.state.placeholder_ids == frozenset()
    assert result.state.covered_rows == 0


async def test_reduction_is_monotonic_and_deterministic() -> None:
    first = await _assemble(_limits(400))
    again = await _assemble(_limits(100_000), state=first.state)

    assert again.state == first.state
    assert again.messages == first.messages


async def test_over_budget_payload_is_returned_for_the_gate_to_refuse() -> None:
    history: list[LLMMessage] = [
        {"role": "system", "content": "s" * 500},
        {"role": "user", "content": "now"},
    ]

    result = await _assemble(_limits(100), history=history)

    assert result.messages == history


@pytest.mark.parametrize("input_limit", [800, 600, 400, 200, 100])
@pytest.mark.parametrize("step", [SummaryStep.DONE, SummaryStep.FAILED])
async def test_every_reduction_keeps_calls_with_their_results(
    input_limit: int, step: SummaryStep
) -> None:
    result = await _assemble(
        _limits(input_limit), step, history=_history(500, 300), memory_entries=["m"]
    )

    calls = [
        str(call["id"])  # type: ignore[index] — tool calls are dicts
        for m in result.messages
        for call in m.get("tool_calls") or []
    ]
    results = [m["tool_call_id"] for m in result.messages if m.get("role") == "tool"]
    assert calls == results
    assert {"rules", "now", "r" * 300} <= set(_contents(result))


async def test_tool_definitions_are_never_reduced() -> None:
    tools = [{"name": "a"}, {"name": "b"}]

    first = await _assemble(_limits(300), tool_defs=tools)
    second = await _assemble(_limits(100_000), state=first.state, tool_defs=tools)

    assert tools == [{"name": "a"}, {"name": "b"}]
    assert first.report.section_tokens["tools"] == second.report.section_tokens["tools"]


async def test_report_holds_counts_only() -> None:
    result = await _assemble(_limits(400))

    values = [*result.report.section_tokens.values(), *result.report.removed.values()]
    assert values
    assert all(isinstance(v, int) for v in values)


async def test_compactable_rows_stop_before_a_pinned_turn() -> None:
    history: list[LLMMessage] = [
        {"role": "user", "content": "a"},
        {"role": "assistant", "content": "b"},
        {"role": "user", "content": "c", "pinned": True},
        {"role": "user", "content": "d"},
    ]

    rows = await compactable_rows(history, ReductionState(), 0, COUNTER)

    assert rows == history[:2]
