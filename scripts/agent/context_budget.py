#!/usr/bin/env python3
"""scripts/agent/context_budget.py — Data-only context-budget model.

Category definitions, the deterministic reduction order, the protected set, the
fail-closed reason codes, and the pure evaluation over them.

Holds the final-payload budget contract as data: the category definitions, the
deterministic reduction order, the protected set, the fail-closed reason codes, and
the pure evaluation that turns effective values plus per-category counts into a
frozen result.

No field holds content text: every value in this module is an aggregate count or a
short reason code, so repository text, Episodic contents, secrets, personal data and
raw tool results cannot enter the model. The module reads no configuration
and calls no tokenizer; the enforcement point (`agent.context_budget_gate`) passes the
values in. The reason codes, category names and the evaluation function are the
vocabulary the agent package shares; `rg -nF "from agent.context_budget import" scripts/`
lists the importing modules.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Final


# Budget categories of the final payload (REQ-001). The set is the plan's list; the
# maintainer has not confirmed it as a contract yet (UNK-01), so this module is where
# a confirmed set is recorded. The response reserve and the safety margin are part of
# the contract as effective values, so they are never reported as content counts.
class BudgetCategory(StrEnum):
    """One aggregate-count category of the final payload."""

    SYSTEM = "system"
    """System instructions."""
    DEVELOPER = "developer"
    """Developer instructions."""
    CURRENT_USER_INPUT = "current_user_input"
    """The input of the turn being sent."""
    TOOL_SCHEMAS = "tool_schemas"
    """Tool schemas carried with the request."""
    TOOL_RESULTS = "tool_results"
    """Tool results already in the payload."""
    REPOSITORY_CONTEXT = "repository_context"
    """Repository Context block, including its mandatory canonical part."""
    EPISODIC_MEMORY = "episodic_memory"
    """Episodic Memory block."""
    CONVERSATION_HISTORY = "conversation_history"
    """Earlier conversation turns."""
    RESPONSE_RESERVE = "response_reserve"
    """Tokens held back for the model response."""
    SAFETY_MARGIN = "safety_margin"
    """Tokens held back as measurement headroom."""


# Categories no reduction stage may touch (REQ-002).
PROTECTED_CATEGORIES: Final[tuple[BudgetCategory, ...]] = (
    BudgetCategory.SYSTEM,
    BudgetCategory.DEVELOPER,
    BudgetCategory.CURRENT_USER_INPUT,
    BudgetCategory.TOOL_SCHEMAS,
    BudgetCategory.RESPONSE_RESERVE,
    BudgetCategory.SAFETY_MARGIN,
)

# Categories whose mandatory part is protected while their ranked part may be reduced
# (REQ-002: "mandatory canonical context"). The model cannot see which entries are
# mandatory, so the caller supplies that part as a protected sub-count.
PARTIALLY_PROTECTED_CATEGORIES: Final[tuple[BudgetCategory, ...]] = (
    BudgetCategory.REPOSITORY_CONTEXT,
)


@dataclass(frozen=True)
class ReductionStage:
    """One step of the deterministic reduction order."""

    stage: str
    """Stage name shown by the diagnostics display."""
    category: BudgetCategory
    """The category this stage reduces."""


# The reduction order, in plan order (REQ-002): low-ranked Episodic Memory, low-ranked
# Repository Context, old conversation history, non-required tool result details. Both
# the enforcement point and the verbose diagnostics view read this same order, so a stage
# never reduces a protected category.
REDUCTION_ORDER: Final[tuple[ReductionStage, ...]] = (
    ReductionStage(
        stage="low_ranked_episodic_memory", category=BudgetCategory.EPISODIC_MEMORY
    ),
    ReductionStage(
        stage="low_ranked_repository_context",
        category=BudgetCategory.REPOSITORY_CONTEXT,
    ),
    ReductionStage(
        stage="old_conversation_history", category=BudgetCategory.CONVERSATION_HISTORY
    ),
    ReductionStage(
        stage="non_required_tool_result_details", category=BudgetCategory.TOOL_RESULTS
    ),
)

# Fail-closed reason codes (REQ-003). Short constants, never an excerpt of content.
REASON_FITS: Final = "fits"
REASON_IRREDUCIBLE_OVERFLOW: Final = "irreducible_mandatory_overflow"
REASON_TOKENIZER_FAILURE: Final = "tokenizer_failure"
REASON_MODEL_LIMIT_FAILURE: Final = "model_limit_failure"
REASON_INCONSISTENT_CALCULATION: Final = "inconsistent_calculation"

FAIL_CLOSED_REASONS: Final[tuple[str, ...]] = (
    REASON_IRREDUCIBLE_OVERFLOW,
    REASON_TOKENIZER_FAILURE,
    REASON_MODEL_LIMIT_FAILURE,
    REASON_INCONSISTENT_CALCULATION,
)


@dataclass(frozen=True)
class BudgetCounts:
    """Per-category aggregate counts, plus the protected sub-counts the caller knows.

    `mandatory_parts` applies only to `PARTIALLY_PROTECTED_CATEGORIES`; a protected
    sub-count larger than its category count is an inconsistent calculation.
    """

    counts: Mapping[BudgetCategory, int] = field(default_factory=dict)
    mandatory_parts: Mapping[BudgetCategory, int] = field(default_factory=dict)

    def count_of(self, category: BudgetCategory) -> int:
        """Return the aggregate count for *category*, or 0 when it is not reported."""
        return self.counts.get(category, 0)

    def protected_of(self, category: BudgetCategory) -> int:
        """Return the protected part of *category*.

        A fully protected category is protected in full; a partially protected one is
        protected only by the supplied mandatory sub-count.
        """
        if category in PROTECTED_CATEGORIES:
            return self.count_of(category)
        return self.mandatory_parts.get(category, 0)

    def reducible_of(self, category: BudgetCategory) -> int:
        """Return the part of *category* a reduction stage may remove."""
        return self.count_of(category) - self.protected_of(category)

    def total(self) -> int:
        """Return the sum of every reported category count."""
        return sum(self.counts.values())

    def protected_total(self) -> int:
        """Return the sum of protected content, which no stage may reduce."""
        categories = set(self.counts) | set(self.mandatory_parts)
        return sum(self.protected_of(category) for category in categories)


@dataclass(frozen=True)
class StageReduction:
    """What one stage contributed to fitting the payload."""

    stage: str
    """Stage name, from `REDUCTION_ORDER`."""
    tokens_reduced: int
    """Tokens removed by this stage; 0 when the stage had nothing reducible."""


@dataclass(frozen=True)
class BudgetResult:
    """Aggregate outcome of one budget evaluation. No content field."""

    window: int | None
    """Effective model context window."""
    reserve: int
    """Effective response reserve."""
    margin: int
    """Effective safety margin."""
    effective_limit: int | None
    """Window minus reserve and margin; None when the window was not resolved."""
    counts: Mapping[BudgetCategory, int]
    """Per-category aggregate counts."""
    reductions: tuple[StageReduction, ...]
    """Reductions applied per stage, in `REDUCTION_ORDER` order."""
    reason: str
    """`REASON_FITS` or one of `FAIL_CLOSED_REASONS`."""

    @property
    def fits(self) -> bool:
        """Whether the payload fits the effective limit."""
        return self.reason == REASON_FITS

    @property
    def fail_closed(self) -> bool:
        """Whether the evaluation refused to send the payload."""
        return self.reason in FAIL_CLOSED_REASONS


def _inconsistent_calculation(counts: BudgetCounts) -> bool:
    """Whether the reported counts cannot describe a real payload.

    Three conditions: a negative count, a mandatory sub-count larger than its category
    count, or a content count reported for the reserve or the margin, which are
    effective values that the effective limit already accounts for.
    """
    if any(value < 0 for value in counts.counts.values()):
        return True
    if any(value < 0 for value in counts.mandatory_parts.values()):
        return True
    for category, part in counts.mandatory_parts.items():
        if part > counts.count_of(category):
            return True
    for category in (BudgetCategory.RESPONSE_RESERVE, BudgetCategory.SAFETY_MARGIN):
        if category in counts.counts:
            return True
    return False


def evaluate_budget(
    *,
    window: int | None,
    reserve: int,
    margin: int,
    counts: BudgetCounts,
    tokenizer_failed: bool = False,
    model_limit_failed: bool = False,
) -> BudgetResult:
    """Evaluate the final payload against the effective budget.

    Pure: the same input always produces the same result, so the recalculation on retry
    can be compared with the first evaluation.

    Args:
        window: Effective model context window, or None when it was not resolved.
        reserve: Effective response reserve.
        margin: Effective safety margin.
        counts: Per-category aggregate counts and mandatory sub-counts.
        tokenizer_failed: Set when the tokenizer could not measure the payload; the
            evaluation fails closed because a count cannot be trusted.
        model_limit_failed: Set when the model's own limit was rejected at selection.
    """
    if tokenizer_failed:
        return _fail_closed(window, reserve, margin, counts, REASON_TOKENIZER_FAILURE)
    if model_limit_failed:
        return _fail_closed(window, reserve, margin, counts, REASON_MODEL_LIMIT_FAILURE)
    if _inconsistent_calculation(counts):
        return _fail_closed(
            window, reserve, margin, counts, REASON_INCONSISTENT_CALCULATION
        )
    # An unresolved window means there is no ceiling to enforce, so the evaluation
    # fails closed rather than inventing one.
    if window is None or window <= 0:
        return _fail_closed(window, reserve, margin, counts, REASON_MODEL_LIMIT_FAILURE)

    effective_limit = window - reserve - margin
    overflow = counts.total() - effective_limit
    if overflow <= 0:
        return BudgetResult(
            window=window,
            reserve=reserve,
            margin=margin,
            effective_limit=effective_limit,
            counts=counts.counts,
            reductions=tuple(
                StageReduction(stage=entry.stage, tokens_reduced=0)
                for entry in REDUCTION_ORDER
            ),
            reason=REASON_FITS,
        )

    reductions: list[StageReduction] = []
    remaining = overflow
    for entry in REDUCTION_ORDER:
        take = min(counts.reducible_of(entry.category), remaining)
        reductions.append(StageReduction(stage=entry.stage, tokens_reduced=take))
        remaining -= take
    if remaining > 0:
        # Protected content cannot be removed (REQ-002), so a payload that still does
        # not fit after the whole order is refused rather than trimmed silently.
        return BudgetResult(
            window=window,
            reserve=reserve,
            margin=margin,
            effective_limit=effective_limit,
            counts=counts.counts,
            reductions=tuple(reductions),
            reason=REASON_IRREDUCIBLE_OVERFLOW,
        )
    return BudgetResult(
        window=window,
        reserve=reserve,
        margin=margin,
        effective_limit=effective_limit,
        counts=counts.counts,
        reductions=tuple(reductions),
        reason=REASON_FITS,
    )


def _fail_closed(
    window: int | None,
    reserve: int,
    margin: int,
    counts: BudgetCounts,
    reason: str,
) -> BudgetResult:
    """Build a fail-closed result: no reductions, aggregate counts and a reason only."""
    return BudgetResult(
        window=window,
        reserve=reserve,
        margin=margin,
        effective_limit=None if window is None else window - reserve - margin,
        counts=counts.counts,
        reductions=(),
        reason=reason,
    )
