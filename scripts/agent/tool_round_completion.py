"""scripts/agent/tool_round_completion.py — completion step of one tool round: every declared tool_call id is answered.

RoundState is the round's own record of what exists; complete_round() writes
the real results, the denials, and one synthesized row per declared id that
still has no answer, through the existing history and the turn boundary's grouped write.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from agent.tool_enums import ToolCallStopReason
from agent.tool_models import ToolExecutionResult
from agent.tool_result_pairing import build_denied_messages, pair_round_results

if TYPE_CHECKING:
    from agent.context import AgentContext
    from agent.turn_persistence import TurnPersistence


@dataclass
class RoundState:
    """What one round has produced so far, keyed by tool_call_id where it matters."""

    declared_ids: list[str]
    collected: dict[str, ToolExecutionResult] = field(default_factory=dict)
    prep_failures: list[ToolExecutionResult] = field(default_factory=list)
    denied_ids: list[str] = field(default_factory=list)
    # Written by tool_runner.py::_recorded_call (added before each transport await,
    # discarded when the result row exists); read by complete_round's partition below.
    dispatched_ids: set[str] = field(default_factory=set)


def _merge_in_declared_order(
    tool_calls: list[dict],
    results: list[ToolExecutionResult],
) -> list[ToolExecutionResult]:
    """Merge collected results and preparation failures into declared batch order.

    Each entry of `tool_calls` consumes, in order, the earliest not-yet-consumed
    result whose `tool_call_id` equals the entry's id; an absent or empty id is
    treated as `""`. Results consumed by no entry are appended last, in their
    original relative order. Ids are never indexed strictly.
    """
    remaining = list(results)
    merged: list[ToolExecutionResult] = []
    for tc in tool_calls:
        tc_id = tc.get("id") or ""
        for i, r in enumerate(remaining):
            if r.tc_id == tc_id:
                merged.append(r)
                del remaining[i]
                break
    merged.extend(remaining)
    return merged


def _synthesize_cancelled_rows(
    declared_ids: list[str],
    answered: set[str],
    collected: dict[str, ToolExecutionResult],
    dispatched_ids: set[str],
    reason: ToolCallStopReason,
) -> tuple[list[Any], list[tuple[str, str, None, str]]]:
    """Answer a cancelled round's unanswered ids by dispatch state.

    Dispatched-but-unanswered ids get the outcome-unknown text (their transport
    state is not observable here); never-dispatched ids get the not-executed
    text. The partitions are disjoint, so each id is synthesized exactly once,
    and the merged rows keep declared order (AC-003).
    """
    unanswered = [
        call_id
        for call_id in dict.fromkeys(declared_ids)
        if call_id not in answered and call_id not in collected
    ]
    history: list[Any] = []
    rows: list[tuple[str, str, None, str]] = []
    for call_id in unanswered:
        call_reason = (
            ToolCallStopReason.ROUND_INFLIGHT if call_id in dispatched_ids else reason
        )
        call_history, call_rows = pair_round_results([call_id], set(), {}, call_reason)
        history.extend(call_history)
        rows.extend(call_rows)
    return history, rows


async def complete_round(
    ctx: AgentContext,
    state: RoundState,
    tool_calls: list[dict],
    turn: int,
    out_failed_keys: set[str] | None,
    reason: ToolCallStopReason,
    collect: Callable[
        ..., Awaitable[list[tuple[str, str | None, list | None, str | None]]]
    ],
    *,
    boundary: TurnPersistence,
) -> None:
    """Persist every row the round owes and answer each unanswered declared id.

    Synthesized rows bypass stats, out_failed_keys and the empty-result guard:
    only real results go through *collect*. Rows keep the original batch order.
    """
    results = _merge_in_declared_order(
        tool_calls, [*state.collected.values(), *state.prep_failures]
    )
    tool_msgs = await collect(ctx, results, turn, out_failed_keys)
    denied_history, denied_msgs = build_denied_messages(state.denied_ids)
    answered = {*(r.tc_id for r in state.prep_failures), *state.denied_ids}
    if reason is ToolCallStopReason.ROUND_NOT_COMPLETED:
        # A cancelled round answers in-flight ids (dispatched, no result) with the
        # outcome-unknown text and never-dispatched ids with the not-executed text
        # via the dispatch-state partition.
        pair_history, pair_msgs = _synthesize_cancelled_rows(
            state.declared_ids,
            answered,
            state.collected,
            state.dispatched_ids,
            reason,
        )
    else:
        pair_history, pair_msgs = pair_round_results(
            state.declared_ids, answered, state.collected, reason
        )
    await ctx.conv.extend_messages([*denied_history, *pair_history])
    tool_msgs.extend([*denied_msgs, *pair_msgs])
    # Persist the round's tool-result rows through the turn's atomic boundary
    # (SEQ-08) in one begin_immediate transaction; a mid-round failure is then
    # compensated atomically with every other turn write (AC-001, AC-005).
    await boundary.save_phase_grouped(tool_msgs)
