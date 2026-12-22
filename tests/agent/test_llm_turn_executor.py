"""tests/agent/test_llm_turn_executor.py

Tests for scripts/agent/llm_turn_executor.py callback invocation.
"""

from __future__ import annotations

import dataclasses
import inspect
from collections.abc import Callable
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.context_budget import (
    REASON_INCONSISTENT_CALCULATION,
    REASON_IRREDUCIBLE_OVERFLOW,
    REASON_MODEL_LIMIT_FAILURE,
    REASON_TOKENIZER_FAILURE,
    BudgetCategory,
)
from agent.llm_turn_executor import LlmTurnExecutor
from agent.turn_persistence import CompensationStatus
from agent.turn_result import (
    ERROR_KIND_CONTEXT_BUDGET_EXCEEDED,
    ContextBudgetExceededError,
    TurnResult,
)


def _make_executor(
    on_llm_wait_start: Callable[[str], Any] | None = None,
) -> LlmTurnExecutor:
    return LlmTurnExecutor(MagicMock(), on_llm_wait_start=on_llm_wait_start)


# Stand-in TurnPersistence. Every handle_llm_turn() call below passes it, and
# TestBoundaryForwarding asserts the executor carries it unchanged to runner.run().
_BOUNDARY = MagicMock(name="turn-boundary")


async def _run_turn(executor: LlmTurnExecutor) -> TurnResult:
    runner = AsyncMock()
    runner.run.return_value = TurnResult(action="continue", answer="ok")
    with (
        patch("agent.llm_turn_executor.LLMTurnRunner", return_value=runner),
        patch("agent.llm_turn_executor.ToolLoopGuard"),
    ):
        return await executor.handle_llm_turn("http://llm.invalid", boundary=_BOUNDARY)


class TestWaitStartCallback:
    @pytest.mark.asyncio
    async def test_async_callback_body_runs_before_turn(self) -> None:
        calls: list[str] = []

        async def on_llm_wait_start(msg: str) -> None:
            calls.append(msg)

        await _run_turn(_make_executor(on_llm_wait_start=on_llm_wait_start))

        assert calls == ["Thinking"]

    @pytest.mark.asyncio
    async def test_sync_callback_still_invoked(self) -> None:
        on_llm_wait_start = MagicMock()

        await _run_turn(_make_executor(on_llm_wait_start=on_llm_wait_start))

        on_llm_wait_start.assert_called_once_with("Thinking")


class TestGuardDeferralWiring:
    """blockio001 AC-2: handle_llm_turn must build the guard with deferral on."""

    @pytest.mark.asyncio
    async def test_handle_llm_turn_builds_guard_with_defer_hints(self) -> None:
        executor = _make_executor()
        runner = AsyncMock()
        runner.run.return_value = TurnResult(action="continue", answer="ok")
        guard_cls = MagicMock()
        with (
            patch("agent.llm_turn_executor.LLMTurnRunner", return_value=runner),
            patch("agent.llm_turn_executor.ToolLoopGuard", guard_cls),
        ):
            await executor.handle_llm_turn("http://llm.invalid", boundary=_BOUNDARY)

        guard_cls.assert_called_once()
        assert guard_cls.call_args.kwargs.get("defer_hints") is True


class TestBoundaryForwarding:
    """replrev004 REQ-002: handle_llm_turn takes the turn boundary and forwards it."""

    @pytest.mark.asyncio
    async def test_handle_llm_turn_forwards_the_boundary_to_the_runner(self) -> None:
        executor = _make_executor()
        runner = AsyncMock()
        runner.run.return_value = TurnResult(action="continue", answer="ok")
        with (
            patch("agent.llm_turn_executor.LLMTurnRunner", return_value=runner),
            patch("agent.llm_turn_executor.ToolLoopGuard"),
        ):
            await executor.handle_llm_turn("http://llm.invalid", boundary=_BOUNDARY)

        assert runner.run.call_args.kwargs["boundary"] is _BOUNDARY


class TestTurnResultCompensationField:
    """cliplc010 REQ-003 (AC-2): the additive compensation field on TurnResult."""

    def test_default_is_not_needed(self) -> None:
        assert (
            TurnResult(action="continue", answer="ok").compensation
            is CompensationStatus.NOT_NEEDED
        )

    def test_recorded_status_survives_the_turn(self) -> None:
        result = TurnResult(
            action="fail",
            error_kind="persistence",
            compensation=CompensationStatus.FAILED,
        )
        assert result.compensation is CompensationStatus.FAILED

    def test_defaulted_field_keeps_construction_equality(self) -> None:
        # Existing construction sites use defaults, so pinned equality stays valid.
        assert TurnResult(action="continue", answer="ok") == TurnResult(
            action="continue", answer="ok"
        )


class TestContextBudgetDomainException:
    """amem007 REQ-003, REQ-010 (AC-3): the domain exception and its aggregate-only payload."""

    def _exception(self) -> ContextBudgetExceededError:
        return ContextBudgetExceededError(
            REASON_IRREDUCIBLE_OVERFLOW,
            window=1024,
            effective_limit=640,
            counts={BudgetCategory.SYSTEM: 200, BudgetCategory.EPISODIC_MEMORY: 100},
            stages=(("low_ranked_episodic_memory", 100),),
        )

    def test_the_exception_carries_the_aggregate_fields(self) -> None:
        exc = self._exception()
        assert exc.reason == REASON_IRREDUCIBLE_OVERFLOW
        assert exc.window == 1024
        assert exc.effective_limit == 640
        assert exc.counts == {
            BudgetCategory.SYSTEM: 200,
            BudgetCategory.EPISODIC_MEMORY: 100,
        }
        assert exc.stages == (("low_ranked_episodic_memory", 100),)

    def test_the_message_is_field_names_and_counts_only(self) -> None:
        # Nothing in the message comes from a category's content: only the field-path
        # names and the counts the caller passed in.
        assert str(self._exception()) == (
            "context budget exceeded: reason=irreducible_mandatory_overflow "
            "window=1024 limit=640 episodic_memory=100 system=200 "
            "low_ranked_episodic_memory=100"
        )

    def test_no_constructor_parameter_can_hold_content(self) -> None:
        params = set(inspect.signature(ContextBudgetExceededError.__init__).parameters)
        assert not params & {"content", "text", "excerpt", "preview", "path", "secret"}

    def test_an_unresolved_value_is_named_as_unresolved_not_invented(self) -> None:
        exc = ContextBudgetExceededError(REASON_MODEL_LIMIT_FAILURE)
        assert exc.window is None
        assert str(exc) == (
            "context budget exceeded: reason=model_limit_failure window=unresolved limit=unresolved"
        )

    def test_the_outcome_travels_on_the_existing_fields(self) -> None:
        # No new TurnResult field: the exception and error_kind carry it. The field count
        # is pinned so an added field is caught here.
        assert len(dataclasses.fields(TurnResult)) == 7
        exc = self._exception()
        result = TurnResult(
            action="fail", error_kind=ERROR_KIND_CONTEXT_BUDGET_EXCEEDED, exception=exc
        )
        assert result.exception is exc
        assert result.error_kind == "context_budget_exceeded"

    def test_process_turn_result_reports_the_documented_kind_with_no_partial_text(
        self,
    ) -> None:
        # Only an LLMTransportError carries partial text, so the domain exception yields
        # is_partial False (llm_turn_executor.py:122).
        executor = _make_executor()
        answer, error_kind, is_partial = executor.process_turn_result(
            TurnResult(
                action="fail",
                error_kind=ERROR_KIND_CONTEXT_BUDGET_EXCEEDED,
                exception=self._exception(),
            )
        )
        assert answer == ""
        assert error_kind == "context_budget_exceeded"
        assert is_partial is False


class TestBudgetOutcomeMapping:
    """amem007 REQ-003, REQ-007 (AC-3): the executor maps the enforcement outcome."""

    async def _run_raising(
        self,
        exc: ContextBudgetExceededError,
        on_error: Callable[[Exception], None] | None,
    ) -> TurnResult:
        runner = AsyncMock()
        runner.run.side_effect = exc
        executor = LlmTurnExecutor(MagicMock(), on_error=on_error)
        with (
            patch("agent.llm_turn_executor.LLMTurnRunner", return_value=runner),
            patch("agent.llm_turn_executor.ToolLoopGuard"),
        ):
            return await executor.handle_llm_turn(
                "http://llm.invalid", boundary=_BOUNDARY
            )

    @pytest.mark.asyncio
    async def test_the_branch_builds_a_fail_result_with_the_documented_kind(
        self,
    ) -> None:
        exc = ContextBudgetExceededError(
            REASON_IRREDUCIBLE_OVERFLOW, window=1024, effective_limit=640
        )
        result = await self._run_raising(exc, None)
        assert result.action == "fail"
        assert result.answer == ""
        assert result.error_kind == ERROR_KIND_CONTEXT_BUDGET_EXCEEDED
        assert result.reason == REASON_IRREDUCIBLE_OVERFLOW
        assert result.exception is exc

    @pytest.mark.asyncio
    async def test_the_error_callback_receives_the_same_exception(self) -> None:
        exc = ContextBudgetExceededError(REASON_TOKENIZER_FAILURE)
        seen: list[Exception] = []
        result = await self._run_raising(exc, seen.append)
        assert seen == [exc]
        assert result.exception is exc

    @pytest.mark.asyncio
    async def test_only_aggregate_values_are_string_fields(self) -> None:
        # No payload text can appear in the result: the string fields hold the reason code
        # and the documented error kind only, and the answer stays empty.
        exc = ContextBudgetExceededError(REASON_INCONSISTENT_CALCULATION)
        result = await self._run_raising(exc, None)
        assert result.answer == ""
        assert result.reason == REASON_INCONSISTENT_CALCULATION
        assert result.error_kind == ERROR_KIND_CONTEXT_BUDGET_EXCEEDED
        assert isinstance(result.exception, ContextBudgetExceededError)

    @pytest.mark.asyncio
    async def test_the_wait_end_callback_still_runs_after_the_branch(self) -> None:
        calls: list[str] = []
        exc = ContextBudgetExceededError(REASON_TOKENIZER_FAILURE)
        executor = LlmTurnExecutor(
            MagicMock(),
            on_llm_wait_start=lambda msg: calls.append(msg),
            on_llm_wait_end=lambda: calls.append("end"),
        )
        runner = AsyncMock()
        runner.run.side_effect = exc
        with (
            patch("agent.llm_turn_executor.LLMTurnRunner", return_value=runner),
            patch("agent.llm_turn_executor.ToolLoopGuard"),
        ):
            await executor.handle_llm_turn("http://llm.invalid", boundary=_BOUNDARY)
        assert calls == ["Thinking", "end"]
