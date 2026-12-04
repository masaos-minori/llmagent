"""tests/agent/test_context_budget.py

Unit tests for agent/context_budget.py: the category set, the deterministic reduction
order, the protected set, the fail-closed conditions, and the aggregate-only shape of
the model (amem007 REQ-001, REQ-002, REQ-003, REQ-010).
"""

from __future__ import annotations

import dataclasses

import pytest
from agent.context_budget import (
    FAIL_CLOSED_REASONS,
    PARTIALLY_PROTECTED_CATEGORIES,
    PROTECTED_CATEGORIES,
    REASON_FITS,
    REASON_INCONSISTENT_CALCULATION,
    REASON_IRREDUCIBLE_OVERFLOW,
    REASON_MODEL_LIMIT_FAILURE,
    REASON_TOKENIZER_FAILURE,
    REDUCTION_ORDER,
    BudgetCategory,
    BudgetCounts,
    BudgetResult,
    ReductionStage,
    StageReduction,
    evaluate_budget,
)

pytestmark = pytest.mark.contract

# Small effective values keep the arithmetic readable: the limit is 640 tokens.
WINDOW = 1024
RESERVE = 256
MARGIN = 128
LIMIT = WINDOW - RESERVE - MARGIN

# A payload that fits, with one protected and three reducible categories.
FITTING_COUNTS = BudgetCounts(
    counts={
        BudgetCategory.SYSTEM: 200,
        BudgetCategory.REPOSITORY_CONTEXT: 150,
        BudgetCategory.EPISODIC_MEMORY: 120,
        BudgetCategory.CONVERSATION_HISTORY: 170,
    }
)

# The same categories, 580 tokens over the limit.
OVERFLOW_COUNTS = BudgetCounts(
    counts={
        BudgetCategory.SYSTEM: 200,
        BudgetCategory.REPOSITORY_CONTEXT: 300,
        BudgetCategory.EPISODIC_MEMORY: 240,
        BudgetCategory.CONVERSATION_HISTORY: 480,
    }
)


def _evaluate(counts: BudgetCounts, **kwargs) -> BudgetResult:
    """Evaluate against the recorded effective values, so each case differs by input only."""
    return evaluate_budget(
        window=kwargs.get("window", WINDOW),
        reserve=RESERVE,
        margin=MARGIN,
        counts=counts,
        tokenizer_failed=kwargs.get("tokenizer_failed", False),
        model_limit_failed=kwargs.get("model_limit_failed", False),
    )


class TestCategories:
    def test_the_recorded_set_is_the_plan_list(self) -> None:
        assert {category.value for category in BudgetCategory} == {
            "system",
            "developer",
            "current_user_input",
            "tool_schemas",
            "tool_results",
            "repository_context",
            "episodic_memory",
            "conversation_history",
            "response_reserve",
            "safety_margin",
        }

    def test_the_protected_set_covers_the_plan_list(self) -> None:
        assert set(PROTECTED_CATEGORIES) == {
            BudgetCategory.SYSTEM,
            BudgetCategory.DEVELOPER,
            BudgetCategory.CURRENT_USER_INPUT,
            BudgetCategory.TOOL_SCHEMAS,
            BudgetCategory.RESPONSE_RESERVE,
            BudgetCategory.SAFETY_MARGIN,
        }
        assert set(PARTIALLY_PROTECTED_CATEGORIES) == {
            BudgetCategory.REPOSITORY_CONTEXT
        }

    def test_the_effective_limit_is_the_window_minus_reserve_and_margin(self) -> None:
        result = _evaluate(FITTING_COUNTS)
        assert result.effective_limit == LIMIT
        assert result.fits

    def test_a_fitting_payload_records_no_reduction(self) -> None:
        result = _evaluate(FITTING_COUNTS)
        assert sum(step.tokens_reduced for step in result.reductions) == 0
        assert {step.stage for step in result.reductions} == {
            entry.stage for entry in REDUCTION_ORDER
        }


class TestReductionOrder:
    def test_the_order_is_the_plan_order(self) -> None:
        assert [entry.stage for entry in REDUCTION_ORDER] == [
            "low_ranked_episodic_memory",
            "low_ranked_repository_context",
            "old_conversation_history",
            "non_required_tool_result_details",
        ]

    def test_no_stage_targets_a_fully_protected_category(self) -> None:
        for entry in REDUCTION_ORDER:
            if entry.category in PARTIALLY_PROTECTED_CATEGORIES:
                continue
            assert entry.category not in PROTECTED_CATEGORIES, entry.stage

    @pytest.mark.parametrize(
        "entry", REDUCTION_ORDER, ids=[entry.stage for entry in REDUCTION_ORDER]
    )
    def test_each_stage_reduces_only_its_own_category(
        self, entry: ReductionStage
    ) -> None:
        # Only this stage's category is present, so it is the sole contributor and the
        # other stages stay in the order with nothing reduced.
        counts = BudgetCounts(counts={entry.category: LIMIT + 360})
        result = _evaluate(counts)
        assert [step.stage for step in result.reductions] == [
            e.stage for e in REDUCTION_ORDER
        ]
        for step in result.reductions:
            expected = 360 if step.stage == entry.stage else 0
            assert step.tokens_reduced == expected, step.stage
        assert result.reason == REASON_FITS

    def test_stages_are_applied_in_order_until_the_payload_fits(self) -> None:
        result = _evaluate(OVERFLOW_COUNTS)
        # The 580-token overflow is covered in order: Episodic Memory (240), then the
        # whole reducible part of Repository Context (300), then 40 tokens of history.
        reduced = {step.stage: step.tokens_reduced for step in result.reductions}
        assert reduced == {
            "low_ranked_episodic_memory": 240,
            "low_ranked_repository_context": 300,
            "old_conversation_history": 40,
            "non_required_tool_result_details": 0,
        }
        assert result.reason == REASON_FITS
        assert result.counts == OVERFLOW_COUNTS.counts

    def test_the_mandatory_part_of_a_partially_protected_category_is_never_reduced(
        self,
    ) -> None:
        counts = BudgetCounts(
            counts={BudgetCategory.REPOSITORY_CONTEXT: 1000},
            mandatory_parts={BudgetCategory.REPOSITORY_CONTEXT: 700},
        )
        result = _evaluate(counts)
        stage = next(
            step
            for step in result.reductions
            if step.stage == "low_ranked_repository_context"
        )
        assert counts.reducible_of(BudgetCategory.REPOSITORY_CONTEXT) == 300
        # The stage takes the whole reducible part and still cannot cover the 360-token
        # overflow, so the mandatory part stays intact and the payload is refused.
        assert stage.tokens_reduced == 300
        assert result.reason == REASON_IRREDUCIBLE_OVERFLOW

    def test_a_fully_protected_category_is_protected_in_full(self) -> None:
        # A protected category has no reducible part at all, so its whole count is protected.
        counts = BudgetCounts(counts={BudgetCategory.SYSTEM: 200})
        assert counts.protected_of(BudgetCategory.SYSTEM) == 200
        assert counts.reducible_of(BudgetCategory.SYSTEM) == 0

    def test_protected_total_covers_both_protection_shapes(self) -> None:
        # The fully protected count and the mandatory sub-count of a partially protected
        # category are both protected, so the protected total sums the two shapes.
        counts = BudgetCounts(
            counts={
                BudgetCategory.SYSTEM: 200,
                BudgetCategory.REPOSITORY_CONTEXT: 150,
            },
            mandatory_parts={BudgetCategory.REPOSITORY_CONTEXT: 100},
        )
        assert counts.protected_total() == 300


class TestFailClosed:
    def test_protected_content_alone_over_the_limit_is_irreducible_overflow(
        self,
    ) -> None:
        # Protected categories are larger than the limit, so no stage can fix it: the
        # payload is refused rather than trimmed silently (REQ-002).
        counts = BudgetCounts(counts={BudgetCategory.SYSTEM: LIMIT + 200})
        result = _evaluate(counts)
        assert result.reason == REASON_IRREDUCIBLE_OVERFLOW
        assert result.fail_closed
        assert not result.fits
        # No stage can reduce a protected category, so every stage contributes nothing.
        assert all(step.tokens_reduced == 0 for step in result.reductions)

    def test_overflow_left_after_the_whole_order_is_irreducible(self) -> None:
        counts = BudgetCounts(
            counts={
                BudgetCategory.SYSTEM: 800,
                BudgetCategory.EPISODIC_MEMORY: 100,
            }
        )
        result = _evaluate(counts)
        assert result.reason == REASON_IRREDUCIBLE_OVERFLOW
        # The 100 reducible tokens are not enough for the 260-token overflow, so the
        # remaining 160 belong to protected content and the payload is refused.
        assert sum(step.tokens_reduced for step in result.reductions) == 100

    def test_tokenizer_failure_fails_closed(self) -> None:
        result = _evaluate(FITTING_COUNTS, tokenizer_failed=True)
        assert result.reason == REASON_TOKENIZER_FAILURE
        assert result.fail_closed

    def test_model_limit_failure_fails_closed(self) -> None:
        result = _evaluate(FITTING_COUNTS, model_limit_failed=True)
        assert result.reason == REASON_MODEL_LIMIT_FAILURE

    def test_an_unresolved_window_fails_closed_as_a_model_limit_failure(self) -> None:
        # No ceiling exists to enforce, so the evaluation does not invent one.
        result = _evaluate(FITTING_COUNTS, window=None)
        assert result.reason == REASON_MODEL_LIMIT_FAILURE
        assert result.effective_limit is None

    def test_a_protected_sub_count_larger_than_its_category_is_inconsistent(
        self,
    ) -> None:
        counts = BudgetCounts(
            counts={BudgetCategory.REPOSITORY_CONTEXT: 100},
            mandatory_parts={BudgetCategory.REPOSITORY_CONTEXT: 150},
        )
        result = _evaluate(counts)
        assert result.reason == REASON_INCONSISTENT_CALCULATION

    def test_a_negative_count_is_inconsistent(self) -> None:
        result = _evaluate(BudgetCounts(counts={BudgetCategory.EPISODIC_MEMORY: -1}))
        assert result.reason == REASON_INCONSISTENT_CALCULATION

    def test_a_negative_mandatory_sub_count_is_inconsistent(self) -> None:
        counts = BudgetCounts(
            counts={BudgetCategory.REPOSITORY_CONTEXT: 100},
            mandatory_parts={BudgetCategory.REPOSITORY_CONTEXT: -1},
        )
        result = _evaluate(counts)
        assert result.reason == REASON_INCONSISTENT_CALCULATION

    def test_a_reserve_or_margin_reported_as_content_is_inconsistent(self) -> None:
        # The reserve and the margin are effective values already accounted for by the
        # effective limit, so reporting them as content would double-count them.
        result = _evaluate(BudgetCounts(counts={BudgetCategory.SAFETY_MARGIN: 512}))
        assert result.reason == REASON_INCONSISTENT_CALCULATION

    def test_every_fail_closed_reason_is_reachable(self) -> None:
        assert set(FAIL_CLOSED_REASONS) == {
            REASON_IRREDUCIBLE_OVERFLOW,
            REASON_TOKENIZER_FAILURE,
            REASON_MODEL_LIMIT_FAILURE,
            REASON_INCONSISTENT_CALCULATION,
        }


class TestAggregateOnlyShape:
    def test_the_model_exposes_no_content_field(self) -> None:
        # Every field is an aggregate count, a stage name, or a reason code, so repository
        # text, Episodic contents, secrets, personal data and raw tool results cannot
        # enter the model (REQ-010).
        name_fields = {"stage", "reason"}
        allowed = {
            "int",
            "int | None",
            "BudgetCategory",
            "Mapping[BudgetCategory, int]",
            "tuple[StageReduction, ...]",
        }
        for cls in (BudgetCounts, ReductionStage, StageReduction, BudgetResult):
            for field in dataclasses.fields(cls):
                if field.name in name_fields:
                    assert field.type == "str", field.name
                    continue
                assert field.type in allowed, field

    def test_a_reason_code_is_a_constant_not_an_excerpt(self) -> None:
        counts = BudgetCounts(counts={BudgetCategory.SYSTEM: LIMIT + 200})
        result = _evaluate(counts)
        assert result.reason in FAIL_CLOSED_REASONS
        assert all(
            step.stage in {entry.stage for entry in REDUCTION_ORDER}
            for step in result.reductions
        )

    def test_evaluation_is_deterministic(self) -> None:
        assert _evaluate(OVERFLOW_COUNTS) == _evaluate(OVERFLOW_COUNTS)

    def test_a_frozen_result_cannot_be_mutated(self) -> None:
        result = _evaluate(FITTING_COUNTS)
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(result, "reason", REASON_IRREDUCIBLE_OVERFLOW)
