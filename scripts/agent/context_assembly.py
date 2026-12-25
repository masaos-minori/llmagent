"""scripts/agent/context_assembly.py — Single assembly of the LLM payload.

The single assembly function for every LLM payload (ADR-021).

``assemble_context`` builds the messages for one call from the conversation record,
the reduction state, and the turn's inputs, in the payload order of ADR-021 DD-03,
and reduces the variable content in the stages of DD-06. Apart from calling the
tokenizer it has no side effect: the record is never edited, and the new state is
returned for the caller to store. Creating a summary is the caller's step; the
function only names the rows to summarize.

Reduction selects whole turn units (ADR-021 DD-07): a unit opens at each user message
and absorbs the following assistant and tool rows; a unit is never split, so a tool
call and its result stay together.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import Any, cast

from shared.json_utils import dumps
from shared.types import LLMMessage

from agent.memory.snippet_filter import build_memory_block
from agent.message_schema import is_ephemeral_message
from agent.reduction_state import (
    ReductionState,
    covered_length,
    is_conversation_summary,
    is_reduction_state_row,
    stored_row_count,
)

_PLACEHOLDER_ARGS_MAX_CHARS = 200

# Stage names, in the order of ADR-021 DD-06.
STAGE_EARLIER_TOOL_RESULTS = "earlier_tool_results"
STAGE_MEMORY = "memory_entries"
STAGE_REPOSITORY = "repository_sections"
STAGE_SUMMARY = "summarized_rows"
STAGE_DROP = "dropped_rows"
STAGE_CURRENT_TOOL_RESULTS = "current_tool_results"


class SummaryStep(StrEnum):
    """What the caller can still do about a summary."""

    REQUEST = "request"  # a summary may be requested
    DONE = "done"  # one was produced for this call
    FAILED = "failed"  # none can be produced


@dataclass(frozen=True)
class TokenCounter:
    """Exact token counts: of one whole request, and of a list of messages."""

    request: Callable[[list[LLMMessage], list[dict[str, Any]]], Awaitable[int]]
    messages: Callable[[list[LLMMessage]], Awaitable[int]]


@dataclass(frozen=True)
class AssemblyLimits:
    """Token budget of one call."""

    input_limit: int
    high_watermark: float
    low_watermark: float
    protected_tokens: int
    summary_reserve: int


@dataclass(frozen=True)
class AssemblyInputs:
    """Everything a payload is built from."""

    history: Sequence[LLMMessage]
    state: ReductionState = field(default_factory=ReductionState)
    memory_entries: Sequence[str] = ()
    reference_sections: Sequence[str] = ()
    control_entry: LLMMessage | None = None
    tool_defs: list[dict[str, Any]] = field(default_factory=list)
    memory_dropped: int = 0
    sections_dropped: int = 0


@dataclass(frozen=True)
class AssemblyReport:
    """Token counts per section and removals per stage; holds no content."""

    section_tokens: dict[str, int]
    removed: dict[str, int]
    total_tokens: int
    variable_tokens: int
    variable_budget: int
    covered_rows: int
    placeholders: int


@dataclass(frozen=True)
class AssemblyResult:
    """The payload, the state it was built with, and what the caller must do next."""

    messages: list[LLMMessage]
    state: ReductionState
    memory_dropped: int
    sections_dropped: int
    rows_to_summarize: list[LLMMessage]
    report: AssemblyReport


@dataclass
class _Layout:
    """The record split into the parts of the payload order."""

    system: list[LLMMessage]
    earlier: list[LLMMessage]
    hints: list[LLMMessage]
    current_input: list[LLMMessage]
    older_rounds: list[LLMMessage]
    latest_round: list[LLMMessage]
    control: list[LLMMessage]


def _split(history: Sequence[LLMMessage], covered_rows: int) -> _Layout:
    rows: list[LLMMessage] = []
    system: list[LLMMessage] = []
    ephemeral: list[tuple[int, LLMMessage]] = []
    for message in history:
        if is_ephemeral_message(message):
            ephemeral.append((len(rows), message))
        elif message.get("role") != "system":
            rows.append(message)
        elif not (is_conversation_summary(message) or is_reduction_state_row(message)):
            system.append(message)
    current = next(
        (i for i in range(len(rows) - 1, -1, -1) if rows[i].get("role") == "user"),
        len(rows),
    )
    covered = min(covered_length(rows, covered_rows), current)
    rounds = rows[current + 1 :]
    latest_at = next(
        (
            i
            for i in range(len(rounds) - 1, -1, -1)
            if rounds[i].get("role") == "assistant" and rounds[i].get("tool_calls")
        ),
        0,
    )
    return _Layout(
        system=system,
        earlier=rows[covered:current],
        hints=[m for position, m in ephemeral if position <= current],
        current_input=rows[current : current + 1],
        older_rounds=rounds[:latest_at],
        latest_round=rounds[latest_at:],
        control=[m for position, m in ephemeral if position > current],
    )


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


def _call_index(rows: Sequence[LLMMessage]) -> dict[str, tuple[str, str]]:
    """Map each tool call id to the tool name and arguments that produced it."""
    calls: dict[str, tuple[str, str]] = {}
    for row in rows:
        for call in row.get("tool_calls") or []:
            function = cast("dict[str, Any]", call).get("function") or {}
            calls[str(call.get("id"))] = (
                str(function.get("name", "unknown")),
                str(function.get("arguments", "")),
            )
    return calls


def _placeholder(row: LLMMessage, calls: dict[str, tuple[str, str]]) -> LLMMessage:
    name, args = calls.get(str(row.get("tool_call_id")), ("unknown", ""))
    if len(args) > _PLACEHOLDER_ARGS_MAX_CHARS:
        args = args[:_PLACEHOLDER_ARGS_MAX_CHARS] + "..."
    size = len(str(row.get("content") or ""))
    content = (
        f"[tool result omitted] {name}({args}) returned {size} characters;"
        " call the tool again to fetch it."
    )
    return cast(LLMMessage, {**row, "content": content})


def _replaceable(
    rows: Sequence[LLMMessage],
    calls: dict[str, tuple[str, str]],
    placeholder_ids: frozenset[str],
) -> list[str]:
    """Ids of tool results, oldest first, that a placeholder would make shorter."""
    return [
        str(row.get("tool_call_id"))
        for row in rows
        if row.get("role") == "tool"
        and str(row.get("tool_call_id")) not in placeholder_ids
        and len(str(_placeholder(row, calls).get("content")))
        < len(str(row.get("content") or ""))
    ]


async def _unprotected_units(
    rows: Sequence[LLMMessage], protected_tokens: int, counter: TokenCounter
) -> list[list[LLMMessage]]:
    """Turn units of *rows* that are older than the protected tail."""
    units = group_turn_messages(rows)
    tokens = [await counter.messages(unit) for unit in units]
    return reducible_units(units, tokens, protected_tokens)


async def compactable_rows(
    history: Sequence[LLMMessage],
    state: ReductionState,
    protected_tokens: int,
    counter: TokenCounter,
) -> list[LLMMessage]:
    """Return the rows ``/compact`` moves into the summary, between turns."""
    rows = [m for m in history if m.get("role") != "system"]
    rows = rows[covered_length(rows, state.covered_rows) :]
    units = await _unprotected_units(rows, protected_tokens, counter)
    return [m for unit in units for m in unit]


class _Assembly:
    """One assembly in progress."""

    def __init__(self, inputs: AssemblyInputs, counter: TokenCounter) -> None:
        self.inputs = inputs
        self.counter = counter
        self.state = inputs.state
        self.memory_dropped = inputs.memory_dropped
        self.sections_dropped = inputs.sections_dropped
        self.layout = _split(inputs.history, inputs.state.covered_rows)
        self.calls = _call_index(
            [
                *self.layout.earlier,
                *self.layout.older_rounds,
                *self.layout.latest_round,
            ]
        )
        self.removed: dict[str, int] = {}

    def _apply(self, rows: Sequence[LLMMessage]) -> list[LLMMessage]:
        ids = self.state.placeholder_ids
        return [
            _placeholder(row, self.calls)
            if row.get("role") == "tool" and str(row.get("tool_call_id")) in ids
            else row
            for row in rows
        ]

    def _memory_messages(self) -> list[LLMMessage]:
        entries = list(self.inputs.memory_entries)
        entries = entries[: max(len(entries) - self.memory_dropped, 0)]
        block = build_memory_block(entries) if entries else ""
        return [_injected(block)] if block else []

    def _section_messages(self) -> list[LLMMessage]:
        sections = list(self.inputs.reference_sections)
        sections = sections[: max(len(sections) - self.sections_dropped, 0)]
        return [_injected("\n".join(sections))] if sections else []

    def sections(self) -> dict[str, list[LLMMessage]]:
        """Return the payload parts in the order of ADR-021 DD-03."""
        layout = self.layout
        summary = self.state.summary_message()
        control = list(layout.control)
        if self.inputs.control_entry is not None:
            control.append(self.inputs.control_entry)
        return {
            "system": layout.system,
            "summary": [summary] if summary else [],
            "earlier_turns": self._apply(layout.earlier),
            "reference": [
                *self._memory_messages(),
                *self._section_messages(),
                *layout.hints,
            ],
            "current_input": layout.current_input,
            "tool_rounds": [
                *self._apply(layout.older_rounds),
                *self._apply(layout.latest_round),
            ],
            "control": control,
        }

    def payload(self) -> list[LLMMessage]:
        return [m for part in self.sections().values() for m in part]

    def protected(self) -> list[LLMMessage]:
        """The content no stage changes (ADR-021 DD-07)."""
        parts = self.sections()
        return [
            *parts["system"],
            *parts["current_input"],
            *self._apply(self.layout.latest_round),
            *parts["control"],
        ]

    async def total(self) -> int:
        return await self.counter.request(self.payload(), self.inputs.tool_defs)

    def count_removed(self, stage: str, items: int = 1) -> None:
        self.removed[stage] = self.removed.get(stage, 0) + items

    async def replace_results(
        self, rows: Sequence[LLMMessage], stage: str, target: float
    ) -> int:
        """Replace tool results oldest first until the total is at or below target."""
        total = await self.total()
        for call_id in _replaceable(rows, self.calls, self.state.placeholder_ids):
            if total <= target:
                break
            self.state = replace(
                self.state,
                placeholder_ids=self.state.placeholder_ids | {call_id},
            )
            self.count_removed(stage)
            total = await self.total()
        return total

    async def drop_inputs(self, target: float) -> int:
        """Drop memory entries, then reference sections, lowest ranked first."""
        total = await self.total()
        while total > target and self.memory_dropped < len(self.inputs.memory_entries):
            self.memory_dropped += 1
            self.count_removed(STAGE_MEMORY)
            total = await self.total()
        while total > target and self.sections_dropped < len(
            self.inputs.reference_sections
        ):
            self.sections_dropped += 1
            self.count_removed(STAGE_REPOSITORY)
            total = await self.total()
        return total

    def cover(self, unit: Sequence[LLMMessage]) -> None:
        """Advance the coverage past the oldest earlier unit without summarizing it."""
        self.state = replace(
            self.state,
            covered_rows=self.state.covered_rows + stored_row_count(unit),
        )
        del self.layout.earlier[: len(unit)]
        self.count_removed(STAGE_DROP, len(unit))


def _injected(content: str) -> LLMMessage:
    return cast(
        LLMMessage, {"role": "system", "content": content, "_memory_injected": True}
    )


async def assemble_context(
    inputs: AssemblyInputs,
    limits: AssemblyLimits,
    counter: TokenCounter,
    summary_step: SummaryStep = SummaryStep.REQUEST,
) -> AssemblyResult:
    """Build one payload, reducing its variable content between the watermarks.

    When the summary stage is reached and ``summary_step`` is ``REQUEST``, the result
    names the rows to summarize; the caller stores a summary (or passes ``FAILED``)
    and assembles again. A payload that stays over budget is returned as it is, for
    the budget check to refuse.
    """
    work = _Assembly(inputs, counter)
    protected = await counter.request(work.protected(), inputs.tool_defs)
    budget = limits.input_limit - protected
    low = protected + limits.low_watermark * budget
    total = await work.total()
    rows_to_summarize: list[LLMMessage] = []
    if budget > 0 and total > protected + limits.high_watermark * budget:
        units = await _unprotected_units(
            work.layout.earlier, limits.protected_tokens, counter
        )
        total = await work.replace_results(
            [m for unit in units for m in unit], STAGE_EARLIER_TOOL_RESULTS, low
        )
        if total > low:
            total = await work.drop_inputs(low)
        if total > low and units and summary_step is SummaryStep.REQUEST:
            remaining = total + limits.summary_reserve
            for unit in units:
                if remaining <= low:
                    break
                rows_to_summarize.extend(unit)
                remaining -= await counter.messages(work._apply(unit))
        elif total > low:
            # A turn is dropped without a summary only when none can be produced,
            # or when the payload would otherwise be refused.
            floor = low if summary_step is SummaryStep.FAILED else limits.input_limit
            for unit in units:
                if total <= floor:
                    break
                work.cover(unit)
                total = await work.total()
        if total > low and not rows_to_summarize:
            total = await work.replace_results(
                work.layout.older_rounds, STAGE_CURRENT_TOOL_RESULTS, low
            )
    parts = work.sections()
    section_tokens = {
        name: await counter.messages(messages) if messages else 0
        for name, messages in parts.items()
    }
    if inputs.tool_defs:
        section_tokens["tools"] = await counter.messages(
            [{"role": "system", "content": dumps(inputs.tool_defs)}]
        )
    report = AssemblyReport(
        section_tokens=section_tokens,
        removed=work.removed,
        total_tokens=total,
        variable_tokens=total - protected,
        variable_budget=budget,
        covered_rows=work.state.covered_rows,
        placeholders=len(work.state.placeholder_ids),
    )
    return AssemblyResult(
        messages=work.payload(),
        state=work.state,
        memory_dropped=work.memory_dropped,
        sections_dropped=work.sections_dropped,
        rows_to_summarize=rows_to_summarize,
        report=report,
    )
