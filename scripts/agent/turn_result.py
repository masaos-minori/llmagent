"""scripts/agent/turn_result.py

TurnResult frozen dataclass for LLM turn lifecycle.

Defined separately from orchestrator.py so that llm_turn_runner.py
can import TurnResult without creating a circular dependency.

Also owns the context-budget domain exception: agent.context_budget_gate raises it,
agent.llm_turn_executor maps it to a turn outcome, and TurnResult.exception carries it.
Its fields are aggregate-only: a reason code, a count, or a stage name, so no content,
path or secret can be carried.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from typing import TYPE_CHECKING, Final, Literal

from agent.context_budget import BudgetCategory
from agent.turn_persistence import CompensationStatus

if TYPE_CHECKING:
    from shared.llm_exceptions import LLMTransportError

# The documented error_kind value for the budget outcome (amem007 REQ-003). The
# executor sets it; the orchestrator keeps reporting `exc.__class__.__name__`, so no
# new orchestrator branch is needed for a domain exception.
ERROR_KIND_CONTEXT_BUDGET_EXCEEDED: Final = "context_budget_exceeded"


class ContextBudgetExceededError(RuntimeError):
    """Domain exception for a final payload that does not fit the context budget.

    Aggregate-only by shape: every attribute is a reason code, a count, or a stage name.
    or a stage name, so repository text, Episodic contents, secrets, personal data and
    raw tool results cannot enter it. The message is built from field-path names and
    counts, never from content.
    """

    def __init__(
        self,
        reason: str,
        *,
        window: int | None = None,
        effective_limit: int | None = None,
        counts: Mapping[BudgetCategory, int] | None = None,
        stages: tuple[tuple[str, int], ...] = (),
    ) -> None:
        """Initialize with the aggregate outcome of one budget evaluation.

        Args:
            reason: One of the fail-closed reason codes defined by `agent.context_budget`.
            window: Effective model context window, or None when it was not resolved.
            effective_limit: Window minus reserve and margin.
            counts: Per-category aggregate counts.
            stages: `(stage name, tokens reduced)` pairs in reduction order.
        """
        self.reason = reason
        self.window = window
        self.effective_limit = effective_limit
        self.counts: dict[BudgetCategory, int] = dict(counts or {})
        self.stages: tuple[tuple[str, int], ...] = tuple(stages)
        super().__init__(self._aggregate_message())

    def _aggregate_message(self) -> str:
        """Build the message from field-path names and counts only."""
        parts = [
            f"context budget exceeded: reason={self.reason}",
            f"window={self.window if self.window is not None else 'unresolved'}",
            f"limit={self.effective_limit if self.effective_limit is not None else 'unresolved'}",
        ]
        for category in sorted(self.counts, key=lambda item: item.value):
            parts.append(f"{category.value}={self.counts[category]}")
        for stage, tokens in self.stages:
            parts.append(f"{stage}={tokens}")
        return " ".join(parts)


@dataclasses.dataclass(frozen=True)
class TurnResult:
    """Typed result of one LLM turn."""

    action: Literal["continue", "fail"]
    answer: str = ""
    error_kind: str | None = None
    reason: str = ""
    exception: LLMTransportError | ContextBudgetExceededError | None = (
        dataclasses.field(default=None, compare=False)
    )
    # When False, the answer should NOT be persisted as a normal assistant message.
    # Used for LLM transport errors to avoid polluting conversation history.
    persist_as_assistant: bool = True
    # Compensation outcome of the turn (REQ-003, AC-2): the status is carried on the
    # persistence error; no production path sets or reads this result field.
    # Defaulted, so existing construction sites are unchanged.
    compensation: CompensationStatus = CompensationStatus.NOT_NEEDED
