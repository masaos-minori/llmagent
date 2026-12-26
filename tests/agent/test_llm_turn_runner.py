"""
tests/test_llm_turn_runner.py
Direct unit tests for LLMTurnRunner.

Tests the inner LLM streaming + tool-call loop in isolation.
"""

from __future__ import annotations

import asyncio
import logging
import sqlite3
import threading
import time
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.context import ConversationState, TurnState
from agent.context_budget import (
    REASON_IRREDUCIBLE_OVERFLOW,
    REASON_MODEL_LIMIT_FAILURE,
    REASON_TOKENIZER_FAILURE,
    REDUCTION_ORDER,
    BudgetCategory,
)
from agent.context_budget_gate import check_final_payload_budget
from agent.llm_turn_runner import LLMTurnRunner
from agent.memory.snippet_filter import MEMORY_BLOCK_HEADER, build_memory_block
from agent.repository_context import BLOCK_END, BLOCK_START
from agent.session import AgentSession
from agent.session_message_repo import SessionMessageRepository
from agent.tool_loop_guard import ToolLoopGuard
from agent.turn_persistence import ConversationPersistenceError
from agent.turn_result import ContextBudgetExceededError
from shared.json_utils import dumps
from shared.llm_exceptions import LLMTransportError
from shared.mcp_health import McpServerHealthState
from shared.token_counter import TokenizerUnavailableError
from shared.token_estimation import RATIO_TEXT, estimate_tokens
from shared.transport_dto import DynamicAvailabilityHint, ToolCallResult
from shared.types import LLMMessage, LLMResponse

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import FakeSQLiteHelper as _FakeSQLiteHelper
from tests.agent._session_test_store import session_ddl


def _make_ctx() -> MagicMock:
    ctx = MagicMock()
    ctx.cfg.tool.max_tool_turns = 5
    ctx.cfg.tool.tool_dedup_max_repeats = 3
    ctx.cfg.tool.tool_error_retry_max = 0
    ctx.cfg.tool.tool_cycle_detect_window = 0
    ctx.cfg.tool.tool_error_max_consecutive = 3
    ctx.conv = ConversationState()
    ctx.turn = TurnState()
    ctx.cfg.llm.context_high_watermark = 0.8
    ctx.cfg.llm.context_low_watermark = 0.6
    ctx.cfg.llm.context_protected_tokens = 4000
    ctx.cfg.llm.llm_compress_max_tokens = 300
    ctx.stats.stat_tool_errors = 0
    ctx.services_required.llm = AsyncMock()
    ctx.services_required.llm.stream = AsyncMock()
    # The enforcement point reads the effective budget at every llm.stream() call. The
    # streaming tests below are not budget decisions, so the fixture gives it a resolved
    # budget and the length-based stub from the autouse `exact_token_counts` fixture.
    ctx.cfg.llm.llm_context_window_tokens = 8192
    ctx.cfg.llm.llm_response_reserve_tokens = 1638
    ctx.cfg.llm.llm_safety_margin_tokens = 410
    ctx.cfg.llm.tokenize_url = "http://tokenizer.invalid/tokenize"
    ctx.services_required.http = AsyncMock()
    # The enforcement point serializes the tool definitions it is given, so the default
    # registry stub returns a JSON-serializable list; tests that check the shape set their own.
    ctx.services_required.runtime_tools.llm_tool_definitions.return_value = []
    # Per-round assistant persist routes through the turn's atomic boundary (SEQ-07);
    # this test-only handle is the boundary every runner.run() call passes.
    ctx.boundary = _persistence_boundary_mock()
    return ctx


def _make_runner(ctx: MagicMock, guard: Any) -> LLMTurnRunner:
    """A runner bound to the context's boundary, as run() binds it."""
    runner = LLMTurnRunner(ctx, guard)
    runner._boundary = ctx.boundary
    return runner


def _ctx(runner: LLMTurnRunner) -> Any:
    """The runner's MagicMock-backed context as an untyped handle."""
    return runner._ctx


def _guard(runner: LLMTurnRunner) -> Any:
    """The runner's guard as an untyped handle (MagicMock in most tests)."""
    return runner._guard


def _persistence_boundary_mock() -> MagicMock:
    """A stand-in TurnPersistence with awaitable write methods.

    Passed as ``boundary=`` to LLMTurnRunner.run(), which routes its per-round
    assistant persist (SEQ-07) and complete_round's round persist (SEQ-08)
    through it without a real session/DB.
    """
    boundary = MagicMock()
    boundary.save = AsyncMock(return_value=None)
    boundary.save_phase_grouped = AsyncMock(return_value=None)
    boundary.save_reduction = AsyncMock(return_value=None)
    boundary.turn_start_message_id = 0
    return boundary


def _make_guard() -> MagicMock:
    guard = MagicMock()
    guard.check_all.return_value = None
    guard.check_error_limit.return_value = None
    guard.update_errors.return_value = 0
    # blockio001 REQ-002: run() awaits flush_guard_hints() after each guard check.
    guard.flush_guard_hints = AsyncMock(return_value=None)
    return guard


def _measured_length(payload: list[LLMMessage] | str) -> int:
    """The stub tokenizer's count: the length of what the enforcement point serialized."""
    if isinstance(payload, str):
        return len(payload)
    total = 0
    for message in payload:
        content = message.get("content")
        total += len(content) if isinstance(content, str) else 0
        total += sum(
            len(str(tool_call)) for tool_call in message.get("tool_calls") or []
        )
    return total


@pytest.fixture(autouse=True)
def exact_token_counts():
    """Stub the exact tokenizer for the tests that are not about the budget decision.

    The stub keeps the deterministic shape of the real function, so a test can read the
    per-call payloads it received. A budget test replaces it when it needs a failure.
    """

    calls: list[list[LLMMessage] | str] = []

    async def _count(
        payload: list[LLMMessage] | str,
        tokenize_url: str,
        http: Any,
        timeout: float = 3.0,
        *,
        reason: str,
        category_count: int | None = None,
    ) -> int:
        calls.append(payload)
        return _measured_length(payload)

    with (
        patch(
            "agent.context_budget_gate.get_exact_request_token_count", return_value=0
        ),
        patch(
            "agent.context_budget_gate.get_exact_token_count", side_effect=_count
        ) as mock,
    ):
        mock.calls = calls
        yield mock


@pytest.fixture
def runner() -> LLMTurnRunner:
    ctx = _make_ctx()
    guard = _make_guard()
    return _make_runner(ctx, guard)


class TestStreamLlm:
    @pytest.mark.asyncio
    async def test_returns_response(self, runner: LLMTurnRunner) -> None:
        expected = {"id": "resp_1"}
        _ctx(runner).services_required.llm.stream = AsyncMock(return_value=expected)

        result = await runner._stream_llm("http://llm", 0)

        assert result == expected
        _ctx(runner).services_required.llm.stream.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_propagates_transport_error(self, runner: LLMTurnRunner) -> None:
        _ctx(runner).services_required.llm.stream = AsyncMock(
            side_effect=LLMTransportError("CONNECT_ERROR", "pre_stream", "http://llm"),
        )

        with pytest.raises(LLMTransportError):
            await runner._stream_llm("http://llm", 0)


class TestStreamLlmFinalAnswer:
    @pytest.mark.asyncio
    async def test_streams_without_tool_defs(self, runner: LLMTurnRunner) -> None:
        expected = LLMResponse(
            message={"role": "assistant", "content": "Final answer"},
            finish_reason="stop",
        )
        _ctx(runner).services_required.llm.stream = AsyncMock(return_value=expected)
        runner.llm_url = "http://llm"

        response = await runner._stream_llm_final_answer()

        assert response == expected
        _ctx(runner).services_required.llm.stream.assert_awaited_once_with(
            runner.llm_url,
            _ctx(runner).conv.history,
            [],
        )

    @pytest.mark.asyncio
    async def test_streams_final_answer_to_configured_url(
        self,
        runner: LLMTurnRunner,
    ) -> None:
        runner.llm_url = "http://llm"
        expected = LLMResponse(
            message={"role": "assistant", "content": "Final answer"},
            finish_reason="stop",
        )
        _ctx(runner).services_required.llm.stream = AsyncMock(return_value=expected)

        response = await runner._stream_llm_final_answer()

        assert response == expected
        _ctx(runner).services_required.llm.stream.assert_awaited_once_with(
            "http://llm",
            _ctx(runner).conv.history,
            [],
        )

    @pytest.mark.asyncio
    async def test_propagates_transport_error(self, runner: LLMTurnRunner) -> None:
        err = LLMTransportError("CONNECT_ERROR", "pre_stream", "http://llm")
        _ctx(runner).services_required.llm.stream = AsyncMock(side_effect=err)

        with pytest.raises(LLMTransportError):
            await runner._stream_llm_final_answer()


class TestFinalizeAfterGuard:
    @pytest.mark.asyncio
    async def test_success_returns_continue_with_answer(
        self, runner: LLMTurnRunner
    ) -> None:
        final_response = LLMResponse(
            message={"role": "assistant", "content": "Final answer"},
            finish_reason="stop",
        )
        _guard(runner).check_all.return_value = "Blocked by guard"

        with patch.object(
            runner, "_stream_llm_final_answer", AsyncMock(return_value=final_response)
        ):
            result = await runner._finalize_after_guard()

        assert result.action == "continue"
        assert result.answer == "Final answer"
        assert result.reason != "tool_loop_guard"

    @pytest.mark.asyncio
    async def test_fails_when_llm_returns_tool_calls(
        self, runner: LLMTurnRunner
    ) -> None:
        final_response = LLMResponse(
            message={
                "role": "assistant",
                "content": "",
                "tool_calls": cast("Any", [{"id": "c1"}]),
            },
            finish_reason="tool_calls",
        )
        runner.llm_url = "http://llm"

        with patch.object(
            runner, "_stream_llm_final_answer", AsyncMock(return_value=final_response)
        ):
            result = await runner._finalize_after_guard()

        assert result.action == "fail"
        assert result.reason == "tool_loop_guard"

    @pytest.mark.asyncio
    async def test_fails_when_validation_fails(self, runner: LLMTurnRunner) -> None:
        def _mock_validate(msg: dict) -> MagicMock:
            mock_result = MagicMock()
            mock_result.success = False
            mock_result.reason = "Validation failed"
            return mock_result

        runner.llm_url = "http://llm"

        with patch(  # mock-patch-ok: _finalize_after_guard imports validate_message inside the function
            "agent.message_schema.validate_message", side_effect=_mock_validate
        ):
            result = await runner._finalize_after_guard()

        assert result.action == "fail"
        assert result.reason == "tool_loop_guard"

    @pytest.mark.asyncio
    async def test_ephemeral_message_injected_on_success(
        self, runner: LLMTurnRunner
    ) -> None:
        final_response = LLMResponse(
            message={"role": "assistant", "content": "Final answer"},
            finish_reason="stop",
        )
        runner.llm_url = "http://llm"

        with patch.object(
            runner, "_stream_llm_final_answer", AsyncMock(return_value=final_response)
        ):
            await runner._finalize_after_guard()

        ephemeral_msgs = [
            m for m in _ctx(runner).conv.history if m.get("_ephemeral") is True
        ]
        assert len(ephemeral_msgs) == 1
        assert ephemeral_msgs[0]["source"] == "loop_guard"

    @pytest.mark.asyncio
    async def test_history_not_modified_before_guard_check(
        self, runner: LLMTurnRunner
    ) -> None:
        """History must not be modified before the guard check in run()."""
        tool_calls: list[Any] = [{"id": "c1"}]
        tool_response = LLMResponse(
            message={"role": "assistant", "content": "", "tool_calls": tool_calls},
            finish_reason="tool_calls",
        )
        final_response = LLMResponse(
            message={"role": "assistant", "content": "Final answer"},
            finish_reason="stop",
        )

        history_len_before = len(_ctx(runner).conv.history)

        with (
            patch.object(runner, "_stream_llm", AsyncMock(return_value=tool_response)),
            patch.object(
                runner,
                "_stream_llm_final_answer",
                AsyncMock(return_value=final_response),
            ),
        ):
            _guard(runner).check_all.return_value = "Blocked by guard"
            result = await runner.run(
                "http://llm", **WF_CTX, boundary=_ctx(runner).boundary
            )

        assert result.action == "continue"
        assert "Final answer" in result.answer
        assert (
            len(_ctx(runner).conv.history) == history_len_before + 2
        )  # ephemeral msg + final answer message added


class TestFinalizeAnswer:
    @pytest.mark.asyncio
    async def test_appends_to_history(self, runner: LLMTurnRunner) -> None:
        message: LLMMessage = {"role": "assistant", "content": "Hello"}

        result = await runner._finalize_answer_text(message)

        assert result == "Hello"
        assert _ctx(runner).conv.history == [message]

    @pytest.mark.asyncio
    async def test_returns_empty_string_for_no_content(
        self, runner: LLMTurnRunner
    ) -> None:
        message: LLMMessage = {"role": "assistant"}

        result = await runner._finalize_answer_text(message)

        assert result == ""


class TestStreamLlmToolDefs:
    """REQ-008: _stream_llm() treats the runtime ToolRegistry as the sole authority
    for LLM-facing tool definitions and raises (fail-closed) when the registry is
    None; there is no config-driven fallback. These cases assert on the tool_defs
    argument _stream_llm() passes to llm.stream(), rather than calling the removed
    _filter_disabled_tool_definitions() directly."""

    @pytest.mark.asyncio
    async def test_registry_not_none_returns_from_registry(
        self, runner: LLMTurnRunner
    ) -> None:
        """When registry exists, _stream_llm uses registry.llm_tool_definitions()."""
        mock_registry = MagicMock()
        mock_registry.llm_tool_definitions.return_value = [
            {"name": "tool_a", "description": "desc_a", "parameters": {}},
            {"name": "tool_b", "description": "desc_b", "parameters": {}},
        ]
        _ctx(runner).services_required.runtime_tools = mock_registry

        await runner._stream_llm("http://llm", 0)

        tool_defs = _ctx(runner).services_required.llm.stream.call_args.args[2]
        assert len(tool_defs) == 2
        assert tool_defs[0]["name"] == "tool_a"
        assert tool_defs[1]["name"] == "tool_b"
        mock_registry.llm_tool_definitions.assert_called_once()

    @pytest.mark.asyncio
    async def test_registry_not_none_includes_live_registered_tool_absent_from_static_config(
        self, runner: LLMTurnRunner
    ) -> None:
        """Regression: tool present in RuntimeToolRegistry is still offered to
        the LLM; the registry is the sole authority regardless of any static
        config."""
        mock_registry = MagicMock()
        live_tool_def = {
            "name": "live_tool",
            "description": "discovered at runtime",
            "parameters": {},
        }
        mock_registry.llm_tool_definitions.return_value = [live_tool_def]
        _ctx(runner).services_required.runtime_tools = mock_registry

        await runner._stream_llm("http://llm", 0)

        tool_defs = _ctx(runner).services_required.llm.stream.call_args.args[2]
        assert len(tool_defs) == 1
        assert tool_defs[0]["name"] == "live_tool"

    @pytest.mark.asyncio
    async def test_registry_is_none_raises_no_static_fallback(
        self, runner: LLMTurnRunner
    ) -> None:
        """When registry is None, _stream_llm raises (fail-closed) citing the
        runtime registry as the sole source of LLM-facing tool definitions
        (no config-driven fallback)."""
        _ctx(runner).services_required.runtime_tools = None

        with pytest.raises(RuntimeError):
            await runner._stream_llm("http://llm", 0)

    @pytest.mark.asyncio
    async def test_registry_not_none_correct_shape(self, runner: LLMTurnRunner) -> None:
        """tool_defs entries carry name/description/parameters keys, unmodified
        from registry.llm_tool_definitions()'s own shape."""
        mock_registry = MagicMock()
        mock_registry.llm_tool_definitions.return_value = [
            {"name": "t1", "description": "d1", "parameters": {"type": "object"}},
        ]
        _ctx(runner).services_required.runtime_tools = mock_registry

        await runner._stream_llm("http://llm", 0)

        tool_defs = _ctx(runner).services_required.llm.stream.call_args.args[2]
        assert isinstance(tool_defs, list)
        assert len(tool_defs) == 1
        assert "name" in tool_defs[0]
        assert "description" in tool_defs[0]
        assert "parameters" in tool_defs[0]


class TestHandleLlmError:
    @pytest.mark.asyncio
    async def test_stores_in_diagnostic_and_returns_fail(
        self, runner: LLMTurnRunner
    ) -> None:
        """Mid-turn LLM error is stored in diagnostic channel; returns fail TurnResult."""
        error = LLMTransportError("CONNECT_ERROR", "pre_stream", "http://llm")

        result = await runner._handle_llm_error(error, 0)

        assert result.action == "fail"
        assert "CONNECT_ERROR" in result.answer
        assert result.exception is error
        _ctx(runner).diagnostics.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_handle_llm_error_does_not_propagate_on_sensitive_refusal(
        self, runner: LLMTurnRunner, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A DiagnosticStore save() sensitive-pattern refusal must not escape _handle_llm_error."""
        _ctx(runner).diagnostics.save.side_effect = RuntimeError(
            "Sensitive information detected in diagnostic content without encryption enabled."
        )
        _ctx(runner).diagnostics.save_partial_completion.side_effect = RuntimeError(
            "Sensitive information detected in diagnostic content without encryption enabled."
        )
        error = LLMTransportError(
            cast("Any", "STREAMING_FAILED"),
            "in_stream",
            "http://llm",
            partial_text="leaked token abc",
            detail="boom",
        )

        with caplog.at_level(logging.WARNING, logger="agent.llm_turn_runner"):
            result = await runner._handle_llm_error(error, 1)

        # REQ-001: no exception propagated; a fail TurnResult is still returned
        assert result.action == "fail"
        assert result.exception is error
        # REQ-002: a warning was logged for the swallowed save failure
        assert "kind=llm_transport_error" in caplog.text

    @pytest.mark.asyncio
    async def test_handle_llm_error_does_not_propagate_midturn_refusal(
        self, runner: LLMTurnRunner, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A mid-turn save() refusal must not escape _handle_llm_error."""
        _ctx(runner).diagnostics.save.side_effect = RuntimeError(
            "Sensitive information detected in diagnostic content without encryption enabled."
        )
        error = LLMTransportError("CONNECT_ERROR", "pre_stream", "http://llm")

        with caplog.at_level(logging.WARNING, logger="agent.llm_turn_runner"):
            result = await runner._handle_llm_error(error, 2)

        assert result.action == "fail"
        assert result.exception is error
        assert "kind=mid_turn_error" in caplog.text


WF_CTX = dict(
    workflow_id="wf-test-1",
    task_id="task-test-1",
    stage_id="execute",
    attempt_id="att-test-1",
)


class TestRun:
    @pytest.mark.asyncio
    async def test_returns_answer_on_stop(self, runner: LLMTurnRunner) -> None:
        stop_response = LLMResponse(
            message={"role": "assistant", "content": "Hello"},
            finish_reason="stop",
        )
        with patch.object(runner, "_stream_llm", AsyncMock(return_value=stop_response)):
            result = await runner.run(
                "http://llm", **WF_CTX, boundary=_ctx(runner).boundary
            )

        assert result.answer == "Hello"

    @pytest.mark.asyncio
    async def test_executes_tool_calls_then_returns(
        self, runner: LLMTurnRunner
    ) -> None:
        tool_calls: list[Any] = [{"id": "c1", "function": {"name": "read_file"}}]
        tool_response = LLMResponse(
            message={"role": "assistant", "content": "", "tool_calls": tool_calls},
            finish_reason="tool_calls",
        )
        final_response = LLMResponse(
            message={"role": "assistant", "content": "Done"},
            finish_reason="stop",
        )

        with (
            patch.object(
                runner,
                "_stream_llm",
                AsyncMock(side_effect=[tool_response, final_response]),
            ),
            patch(
                "agent.llm_turn_runner.execute_all_tool_calls",
            ) as mock_exec,
        ):
            _guard(runner).check_all.return_value = None
            _guard(runner).check_empty_result_repeat.return_value = None
            _guard(runner).check_unavailable_repeat.return_value = None
            result = await runner.run(
                "http://llm", **WF_CTX, boundary=_ctx(runner).boundary
            )

        assert result.answer == "Done"
        mock_exec.assert_awaited_once()
        assert len(_ctx(runner).conv.history) == 2
        assert _ctx(runner).conv.history[0]["tool_calls"] is not None
        # SEQ-07: assistant tool-call row persists through the turn boundary,
        # not a standalone session.save.
        _ctx(runner).boundary.save.assert_awaited_once_with(
            "assistant",
            "",
            tool_calls=tool_calls,
        )

    @pytest.mark.asyncio
    async def test_handles_transport_error(self, runner: LLMTurnRunner) -> None:
        """LLMTransportError during run() returns fail TurnResult with error detail."""
        err = LLMTransportError("CONNECT_ERROR", "pre_stream", "http://llm")
        with patch.object(runner, "_stream_llm", AsyncMock(side_effect=err)):
            result = await runner.run(
                "http://llm", **WF_CTX, boundary=_ctx(runner).boundary
            )

        assert "CONNECT_ERROR" in result.answer
        assert result.action == "fail"
        _ctx(runner).diagnostics.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_reaches_max_tool_turns(self, runner: LLMTurnRunner) -> None:
        tool_calls: list[Any] = [{"id": "c1"}]
        tool_response = LLMResponse(
            message={"role": "assistant", "content": "", "tool_calls": tool_calls},
            finish_reason="tool_calls",
        )

        with (
            patch.object(
                runner,
                "_stream_llm",
                AsyncMock(return_value=tool_response),
            ),
            patch(
                "agent.llm_turn_runner.execute_all_tool_calls",
            ),
        ):
            _guard(runner).check_all.return_value = None
            _guard(runner).check_empty_result_repeat.return_value = None
            _guard(runner).check_unavailable_repeat.return_value = None
            _ctx(runner).cfg.tool.max_tool_turns = 2

            result = await runner.run(
                "http://llm", **WF_CTX, boundary=_ctx(runner).boundary
            )

        assert "Maximum tool turns reached" in result.answer

    @pytest.mark.asyncio
    async def test_guard_fallback_transport_error_fails_the_turn(
        self, runner: LLMTurnRunner
    ) -> None:
        tool_calls: list[Any] = [{"id": "c1"}]
        tool_response = LLMResponse(
            message={"role": "assistant", "content": "", "tool_calls": tool_calls},
            finish_reason="tool_calls",
        )
        err = LLMTransportError(
            "CONNECT_ERROR", "in_stream", "http://llm", partial_text="half"
        )
        _guard(runner).check_all.return_value = "Blocked by guard"

        with (
            patch.object(runner, "_stream_llm", AsyncMock(return_value=tool_response)),
            patch.object(
                runner, "_stream_llm_final_answer", AsyncMock(side_effect=err)
            ),
        ):
            result = await runner.run(
                "http://llm", **WF_CTX, boundary=_ctx(runner).boundary
            )

        assert result.action == "fail"
        assert result.error_kind == "CONNECT_ERROR"
        assert result.reason == "llm_transport_error"
        assert result.exception is err
        _ctx(runner).diagnostics.save_partial_completion.assert_called_once()

    @pytest.mark.asyncio
    async def test_guard_check_all_blocks(self, runner: LLMTurnRunner) -> None:
        tool_calls: list[Any] = [{"id": "c1"}]
        tool_response = LLMResponse(
            message={"role": "assistant", "content": "", "tool_calls": tool_calls},
            finish_reason="tool_calls",
        )
        final_response = LLMResponse(
            message={"role": "assistant", "content": "Final answer"},
            finish_reason="stop",
        )

        with (
            patch.object(runner, "_stream_llm", AsyncMock(return_value=tool_response)),
            patch.object(
                runner,
                "_stream_llm_final_answer",
                AsyncMock(return_value=final_response),
            ),
        ):
            _guard(runner).check_all.return_value = "Blocked by guard"

            result = await runner.run(
                "http://llm", **WF_CTX, boundary=_ctx(runner).boundary
            )

        assert result.action == "continue"
        assert "Final answer" in result.answer

    @pytest.mark.asyncio
    async def test_check_error_limit_triggers(self, runner: LLMTurnRunner) -> None:
        tool_calls: list[Any] = [{"id": "c1"}]
        tool_response = LLMResponse(
            message={"role": "assistant", "content": "", "tool_calls": tool_calls},
            finish_reason="tool_calls",
        )

        with (
            patch.object(runner, "_stream_llm", AsyncMock(return_value=tool_response)),
            patch(
                "agent.llm_turn_runner.execute_all_tool_calls",
            ),
        ):
            _guard(runner).check_all.return_value = None
            _guard(runner).check_empty_result_repeat.return_value = None
            _guard(runner).check_unavailable_repeat.return_value = None
            _guard(runner).check_error_limit.return_value = "Error limit reached"

            result = await runner.run(
                "http://llm", **WF_CTX, boundary=_ctx(runner).boundary
            )

        assert "Error limit reached" in result.answer

    @pytest.mark.asyncio
    async def test_mid_turn_transport_error_not_persisted_as_assistant(
        self, runner: LLMTurnRunner
    ) -> None:
        """Mid-turn LLM transport error must not be persisted as assistant message."""
        tool_calls: list[Any] = [{"id": "c1", "function": {"name": "read_file"}}]
        tool_response = LLMResponse(
            message={"role": "assistant", "content": "", "tool_calls": tool_calls},
            finish_reason="tool_calls",
        )

        with (
            patch.object(
                runner,
                "_stream_llm",
                AsyncMock(
                    side_effect=[
                        tool_response,
                        LLMTransportError("CONNECT_ERROR", "in_stream", "http://llm"),
                    ]
                ),
            ),
            patch("agent.llm_turn_runner.execute_all_tool_calls", AsyncMock()),
        ):
            _guard(runner).check_all.return_value = None
            _guard(runner).check_empty_result_repeat.return_value = None
            _guard(runner).check_unavailable_repeat.return_value = None
            result = await runner.run(
                "http://llm", **WF_CTX, boundary=_ctx(runner).boundary
            )

        assert result.action == "fail"
        _ctx(runner).diagnostics.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_run_raises_without_workflow_context(
        self, runner: LLMTurnRunner
    ) -> None:
        """run() must raise RuntimeError when workflow context params are empty."""
        with pytest.raises(RuntimeError, match="requires non-empty workflow context"):
            await runner.run(
                "http://llm",
                workflow_id="",
                task_id="task-test-1",
                stage_id="execute",
                attempt_id="att-test-1",
                boundary=_ctx(runner).boundary,
            )


class TestHistoryConstructionRoutedThroughAppendMessage:
    """Regression coverage for plans/20260726-093008_plan.md: the two
    history-construction call sites in llm_turn_runner.py -- the tool-call
    branch in run()'s main loop and _finalize_answer_text() -- route through
    ConversationState.append_message() instead of raw
    ctx.conv.history.append() calls, and produce the same message content as
    before for well-formed input.
    """

    @pytest.mark.asyncio
    async def test_finalize_answer_text_appends_unchanged_via_append_message(
        self, runner: LLMTurnRunner
    ) -> None:
        message: LLMMessage = {"role": "assistant", "content": "Done"}

        result = await runner._finalize_answer_text(message)

        assert result == "Done"
        assert _ctx(runner).conv.history == [message]

    @pytest.mark.asyncio
    async def test_tool_call_branch_appends_unchanged_via_append_message(
        self, runner: LLMTurnRunner
    ) -> None:
        tool_calls: list[Any] = [{"id": "c1", "function": {"name": "read_file"}}]
        tool_response = LLMResponse(
            message={"role": "assistant", "content": "", "tool_calls": tool_calls},
            finish_reason="tool_calls",
        )
        final_response = LLMResponse(
            message={"role": "assistant", "content": "Done"},
            finish_reason="stop",
        )

        with (
            patch.object(
                runner,
                "_stream_llm",
                AsyncMock(side_effect=[tool_response, final_response]),
            ),
            patch("agent.llm_turn_runner.execute_all_tool_calls"),
        ):
            _guard(runner).check_all.return_value = None
            _guard(runner).check_empty_result_repeat.return_value = None
            _guard(runner).check_unavailable_repeat.return_value = None
            await runner.run("http://llm", **WF_CTX, boundary=_ctx(runner).boundary)

        assert _ctx(runner).conv.history[0] == {
            "role": "assistant",
            "content": "",
            "tool_calls": tool_calls,
        }


class TestAllFailingRoundGuardReachable:
    """Pin the real ToolLoopGuard consecutive-error counting path (REQ-009 / AC-7).

    The shared `runner` fixture uses a MagicMock guard, so these cases build a
    runner with a real ToolLoopGuard(ctx) and drive run() through multiple
    tool-call rounds. execute_all_tool_calls is replaced with an AsyncMock whose
    side_effect advances ctx.stats.stat_tool_errors, so update_errors and
    check_error_limit run for real while the preparation/registry path stays
    out of the way.
    """

    def _guarded_runner(self) -> tuple[LLMTurnRunner, MagicMock]:
        ctx = _make_ctx()
        # The guard compares several thresholds with `<= 0`; an unset MagicMock
        # attribute raises TypeError on comparison, so pin the ones this test
        # does not otherwise configure.
        ctx.cfg.tool.progress_stagnation_window = 0
        ctx.cfg.tool.tool_empty_result_max_repeats = 0
        ctx.cfg.tool.tool_unavailable_repeat_max_repeats = 0
        guard = ToolLoopGuard(ctx)
        return _make_runner(ctx, guard), ctx

    @pytest.mark.asyncio
    async def test_full_failure_stops_turn_at_error_limit(self) -> None:
        runner, ctx = self._guarded_runner()
        # Distinct tool name per round so the real dedup guard never fires
        # before the consecutive-error limit is reached.
        rounds: list[list[Any]] = [
            [{"id": "c1", "function": {"name": "read_file"}}],
            [{"id": "c2", "function": {"name": "write_file"}}],
            [{"id": "c3", "function": {"name": "delete_file"}}],
        ]
        responses = [
            LLMResponse(
                message={"role": "assistant", "content": "", "tool_calls": calls},
                finish_reason="tool_calls",
            )
            for calls in rounds
        ]

        async def _record_all_fail(_ctx, calls, *_a, **_k) -> None:
            # Every call failed: record one error per call in the round.
            _ctx.stats.stat_tool_errors += len(calls)

        with (
            patch.object(
                runner,
                "_stream_llm",
                AsyncMock(side_effect=responses),
            ),
            patch(
                "agent.llm_turn_runner.execute_all_tool_calls",
                AsyncMock(side_effect=_record_all_fail),
            ),
        ):
            result = await runner.run(
                "http://llm", **WF_CTX, boundary=_ctx(runner).boundary
            )

        assert result.action == "fail"
        assert result.reason == "error_limit"

    @pytest.mark.asyncio
    async def test_partial_failure_maintains_consecutive_count(self) -> None:
        runner, ctx = self._guarded_runner()
        # Dedup raised so the two tools can repeat across the three partial
        # rounds below (progress stagnation is disabled in the helper).
        ctx.cfg.tool.tool_dedup_max_repeats = 100

        partial = LLMResponse(
            message={
                "role": "assistant",
                "content": "",
                "tool_calls": cast(
                    "Any",
                    [
                        {"id": "c1", "function": {"name": "read_file"}},
                        {"id": "c2", "function": {"name": "write_file"}},
                    ],
                ),
            },
            finish_reason="tool_calls",
        )
        stop_response = LLMResponse(
            message={"role": "assistant", "content": "done"},
            finish_reason="stop",
        )

        async def _record_one_fail(_ctx, calls, *_a, **_k) -> None:
            # Only one of the two calls in the round failed.
            _ctx.stats.stat_tool_errors += 1

        with (
            patch.object(
                runner,
                "_stream_llm",
                AsyncMock(side_effect=[partial, partial, partial, stop_response]),
            ),
            patch(
                "agent.llm_turn_runner.execute_all_tool_calls",
                AsyncMock(side_effect=_record_one_fail),
            ),
        ):
            result = await runner.run(
                "http://llm", **WF_CTX, boundary=_ctx(runner).boundary
            )

        # Three partial rounds keep consecutive_errors below the limit, so the
        # turn continues. Had update_errors incremented on partial failure, the
        # third round would have hit error_limit instead.
        assert result.action == "continue"


# ── Round atomicity (AC-002) ────────────────────────────────────────────────

_SCHEMA_SQL = session_ddl()


class TestRunRoundAtomicity:
    """A persistence failure in a later tool round rolls back every earlier
    round's assistant row through the turn boundary (AC-002)."""

    @pytest.mark.asyncio
    async def test_failed_later_round_leaves_no_partial_rows(self) -> None:
        conn = sqlite3.connect(":memory:")
        conn.executescript(_SCHEMA_SQL)
        conn.execute("INSERT INTO sessions (session_id) VALUES (1)")
        conn.commit()
        fake = _FakeSQLiteHelper(conn)
        with (
            patch("agent.session_store_repo.SQLiteHelper", return_value=fake),
            patch("agent.session_message_repo.SQLiteHelper", return_value=fake),
        ):
            session = AgentSession(db_config=MIN_DB_CONFIG)
            session.session_id = 1
            session._message_repo = SessionMessageRepository(db_config=MIN_DB_CONFIG)

            # Pre-turn user row (id 1); the boundary marker is captured after it.
            user_msg: LLMMessage = {"role": "user", "content": "q"}
            session.save(user_msg["role"], user_msg["content"])
            conv = ConversationState()
            conv.history = [user_msg]
            boundary = await session.turn_boundary(conv)

            guard = MagicMock()
            guard.check_all.return_value = None
            guard.check_error_limit.return_value = None
            guard.check_empty_result_repeat.return_value = None
            guard.check_unavailable_repeat.return_value = None
            guard.update_errors.return_value = 0
            guard.flush_guard_hints = AsyncMock(return_value=None)
            ctx = MagicMock()
            ctx.conv = conv
            ctx.stats.stat_tool_errors = 0
            ctx.cfg.tool.max_tool_turns = 5
            runner = _make_runner(ctx, guard)

            tool_calls: list[Any] = [{"id": "c1", "function": {"name": "read_file"}}]
            tool_response = LLMResponse(
                message={
                    "role": "assistant",
                    "content": "",
                    "tool_calls": tool_calls,
                },
                finish_reason="tool_calls",
            )

            real_save = session._message_repo.save  # bound to the repo instance
            calls = {"n": 0}

            def _counting_save(
                session_id: int | None,
                role: str,
                content: str,
                tool_calls: list[dict] | None = None,
                tool_call_id: str | None = None,
            ) -> None:
                # 1st call = round-1 assistant row (persists); the 2nd
                # (round-2 assistant) fails and the boundary compensates every
                # row after the turn-start marker.
                calls["n"] += 1
                if calls["n"] >= 2:
                    raise sqlite3.OperationalError("injected disk failure")
                real_save(session_id, role, content, tool_calls, tool_call_id)

            with (
                patch.object(
                    runner,
                    "_stream_llm",
                    AsyncMock(side_effect=[tool_response, tool_response]),
                ),
                patch("agent.llm_turn_runner.execute_all_tool_calls", AsyncMock()),
            ):
                with patch.object(
                    SessionMessageRepository, "save", side_effect=_counting_save
                ):
                    with pytest.raises(ConversationPersistenceError):
                        await runner.run("http://llm", **WF_CTX, boundary=boundary)

            # Round 2's failure compensated round 1's assistant row; only the
            # pre-turn user row remains. No partial round rows survive (AC-002).
            rows = conn.execute(
                "SELECT role FROM messages WHERE session_id = 1 ORDER BY message_id"
            ).fetchall()
            assert [r[0] for r in rows] == ["user"]


# ── Unavailable-repeat bound integration (toolhint001 AC-2 / AC-1 / AC-5) ────

_UNAVAILABLE_OUTPUT = "MCP server 'srv' is currently unavailable (health check failed)"
_BOUND_SUMMARY = "Repeated unavailability from server 'srv' detected."


def _hinted_unavailable_result() -> ToolCallResult:
    return ToolCallResult(
        output=_UNAVAILABLE_OUTPUT,
        is_error=True,
        request_id="",
        server_key="srv",
        source="mcp",
        error_type="tool",
        availability_hint=DynamicAvailabilityHint(
            reason="server_unavailable",
            circuit_state=McpServerHealthState.UNAVAILABLE,
            retry_after_seconds=7,
        ),
    )


class TestUnavailableRepeatBoundIntegration:
    """End-to-end runner bound: hinted results observed through the real
    ToolLoopGuard stop the turn before max_tool_turns, and the tool-definitions
    block at the LLM request boundary is identical across every round (AC-1/AC-2)."""

    _TOOL_DEFS = [
        {"name": "mcp_read", "description": "read", "parameters": {"type": "object"}},
        {"name": "mcp_write", "description": "write", "parameters": {"type": "object"}},
    ]

    def _real_guard_runner(
        self, limit: int, responses: list[LLMResponse]
    ) -> tuple[LLMTurnRunner, MagicMock, Any]:
        ctx = _make_ctx()
        ctx.cfg.tool.tool_unavailable_repeat_max_repeats = limit
        # Distinct tool names per round already avoid dedup; raise the window so
        # only the unavailable-repeat bound can end this turn. Pin the stagnation
        # dial the real guard compares with `<= 0`.
        ctx.cfg.tool.tool_dedup_max_repeats = 100
        ctx.cfg.tool.progress_stagnation_window = 0
        # The empty-result guard keeps its own knob; pin it off (unset MagicMock
        # attributes raise TypeError on `<= 0` comparison).
        ctx.cfg.tool.tool_empty_result_max_repeats = 0
        guard = ToolLoopGuard(ctx)
        registry = MagicMock()
        registry.llm_tool_definitions.return_value = [dict(d) for d in self._TOOL_DEFS]
        ctx.services_required.runtime_tools = registry
        ctx.services_required.llm.stream = AsyncMock(side_effect=responses)
        return _make_runner(ctx, guard), ctx, guard

    @staticmethod
    def _tool_response(round_idx: int) -> LLMResponse:
        return LLMResponse(
            message={
                "role": "assistant",
                "content": "",
                "tool_calls": cast(
                    "Any",
                    [
                        {
                            "id": f"c{round_idx}",
                            "function": {"name": f"mcp_read_{round_idx}"},
                        }
                    ],
                ),
            },
            finish_reason="tool_calls",
        )

    @pytest.mark.asyncio
    async def test_bound_terminates_turn_before_max_tool_turns(self) -> None:
        responses = [
            self._tool_response(1),
            self._tool_response(2),
            self._tool_response(3),
        ]
        runner, ctx, guard = self._real_guard_runner(2, responses)

        async def _observe_hook(*_a: object, **_k: object) -> None:
            # Mirrors scripts/agent/tool_runner.py: every executed result is
            # offered to the guard's availability observer.
            guard.observe_availability(_hinted_unavailable_result())

        with patch(
            "agent.llm_turn_runner.execute_all_tool_calls",
            AsyncMock(side_effect=_observe_hook),
        ):
            result = await runner.run(
                "http://llm", **WF_CTX, boundary=_ctx(runner).boundary
            )

        assert result.action == "fail"
        assert result.reason == "unavailable_repeat"
        # Fixed guard summary, not server free text (security boundary).
        assert result.answer == _BOUND_SUMMARY
        # Bounded at 2 rounds, strictly before max_tool_turns=5 exhaustion.
        assert ctx.services_required.llm.stream.await_count == 2
        assert guard.scan_unavailable_repeat() == ("srv", 2)

    @pytest.mark.asyncio
    async def test_llm_tool_definitions_identical_across_turns(self) -> None:
        responses = [
            self._tool_response(1),
            self._tool_response(2),
            self._tool_response(3),
        ]
        runner, ctx, guard = self._real_guard_runner(2, responses)

        async def _observe_hook(*_a: object, **_k: object) -> None:
            guard.observe_availability(_hinted_unavailable_result())

        with patch(
            "agent.llm_turn_runner.execute_all_tool_calls",
            AsyncMock(side_effect=_observe_hook),
        ):
            await runner.run("http://llm", **WF_CTX, boundary=_ctx(runner).boundary)

        captured = [
            call.args[2] for call in ctx.services_required.llm.stream.await_args_list
        ]
        assert len(captured) == 2
        assert all(defs == self._TOOL_DEFS for defs in captured)

    @pytest.mark.asyncio
    async def test_default_off_runs_unbounded_scenario_as_today(self) -> None:
        # tool_unavailable_repeat_max_repeats=0 (repo default): identical hinted
        # results never end the turn (characterization of default-off).
        stop = LLMResponse(
            message={"role": "assistant", "content": "Done"}, finish_reason="stop"
        )
        responses = [self._tool_response(1), self._tool_response(2), stop]
        runner, ctx, guard = self._real_guard_runner(0, responses)

        async def _observe_hook(*_a: object, **_k: object) -> None:
            guard.observe_availability(_hinted_unavailable_result())

        with patch(
            "agent.llm_turn_runner.execute_all_tool_calls",
            AsyncMock(side_effect=_observe_hook),
        ):
            result = await runner.run(
                "http://llm", **WF_CTX, boundary=_ctx(runner).boundary
            )

        assert result.action == "continue"
        assert result.answer == "Done"
        assert guard.scan_unavailable_repeat() is None


class TestAvailabilityHintTokenImpact:
    """REQ-006 / AC-5 measurement: hint-carrying vs unhinted histories.

    The availability hint travels as structured DTO metadata; the tool-result
    text is byte-identical to the legacy rejection text. The only turn-level
    token addition is the fixed guard bound summary. Cached regions (system
    prompt + assistant tool-call serialization) must measure identically.
    """

    _SYSTEM = (
        "You are an agent. Use the available tools to answer user requests. "
        "Prefer short, verified answers and cite tool output. "
    ) * 6
    _TOOL_CALLS: list[Any] = [
        {
            "id": "c1",
            "function": {"name": "mcp_read", "arguments": '{"path": "notes.txt"}'},
        }
    ]

    def _histories(self) -> tuple[list[LLMMessage], list[LLMMessage]]:
        base: list[LLMMessage] = [
            {"role": "system", "content": self._SYSTEM},
            {"role": "user", "content": "Read the notes file."},
            {"role": "assistant", "content": "", "tool_calls": self._TOOL_CALLS},
            {"role": "tool", "tool_call_id": "c1", "content": _UNAVAILABLE_OUTPUT},
            {"role": "assistant", "content": "", "tool_calls": self._TOOL_CALLS},
            {"role": "tool", "tool_call_id": "c2", "content": _UNAVAILABLE_OUTPUT},
        ]
        hinted = list(base)
        # At the bound the runner ends the turn with the fixed guard summary;
        # this is the only conversation-visible hint artifact.
        hinted.append({"role": "assistant", "content": _BOUND_SUMMARY})
        return base, hinted

    def _tool_region_tokens(self, history: list[LLMMessage]) -> int:
        return sum(
            int(len(cast("str", msg["content"])) / RATIO_TEXT)
            for msg in history
            if msg.get("role") == "tool"
        )

    def test_cached_regions_measure_identically(self) -> None:
        unhinted, hinted = self._histories()
        _, base_breakdown = estimate_tokens(unhinted)
        _, hinted_breakdown = estimate_tokens(hinted)
        # Prompt-cached regions: system prompt and tool-call serialization.
        assert hinted_breakdown["system"] == base_breakdown["system"]
        assert hinted_breakdown["tool_calls"] == base_breakdown["tool_calls"]

    def test_tool_result_region_delta_is_zero_and_summary_cost_recorded(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        unhinted, hinted = self._histories()
        base_total, _ = estimate_tokens(unhinted)
        hinted_total, _ = estimate_tokens(hinted)
        tool_region_base = self._tool_region_tokens(unhinted)
        tool_region_hinted = self._tool_region_tokens(hinted)
        total_delta = hinted_total - base_total

        # Tool-result text region: unchanged (hint is structured DTO metadata).
        assert tool_region_hinted == tool_region_base
        # The only added cost is the once-per-turn fixed bound summary.
        assert total_delta == int(len(_BOUND_SUMMARY) / RATIO_TEXT)

        # Recorded value for the plan Execution Status note (AC-5 gate).
        print(
            "REQ-006 measurement: tool-result-region delta="
            f"{tool_region_hinted - tool_region_base} tokens, "
            f"bound-summary cost={total_delta} tokens, "
            f"totals unhinted={base_total} hinted={hinted_total}"
        )


class TestControlMessageInjection:
    """run(control_message=...) per-request injection (toolexec001 row 09)."""

    def _make_runner(self) -> LLMTurnRunner:
        ctx = _make_ctx()
        ctx.conv.history = [{"role": "user", "content": "hi"}]
        return _make_runner(ctx, _make_guard())

    def test_kwarg_exists_with_none_default(self) -> None:
        import inspect

        sig = inspect.signature(LLMTurnRunner.run)
        param = sig.parameters["control_message"]
        assert param.kind is inspect.Parameter.KEYWORD_ONLY
        assert param.default is None

    def test_build_entry_carries_message_text(self) -> None:
        runner = self._make_runner()
        entry = runner._build_control_entry("replay instructions")
        assert entry is not None
        assert entry["role"] == "system"
        assert entry["content"] == "replay instructions"
        assert set(entry) == {"role", "content"}

    def test_build_entry_none_for_no_message(self) -> None:
        runner = self._make_runner()
        assert runner._build_control_entry(None) is None

    def test_stream_appends_entry_without_mutating_history(self) -> None:
        import asyncio

        runner = self._make_runner()
        original = list(_ctx(runner).conv.history)
        runner._control_entry = runner._build_control_entry("replay instructions")
        expected = MagicMock()
        _ctx(runner).services_required.llm.stream = AsyncMock(return_value=expected)
        result = asyncio.run(runner._stream_llm("http://llm", 0))
        assert result is expected
        sent_history = _ctx(runner).services_required.llm.stream.await_args[0][1]
        assert sent_history[:-1] == original
        assert sent_history[-1]["content"] == "replay instructions"
        # Persistent history untouched: completion criterion.
        assert _ctx(runner).conv.history == original

    def test_no_entry_stream_history_identical(self) -> None:
        import asyncio

        runner = self._make_runner()
        original = list(_ctx(runner).conv.history)
        _ctx(runner).services_required.llm.stream = AsyncMock(return_value=MagicMock())
        asyncio.run(runner._stream_llm("http://llm", 0))
        sent_history = _ctx(runner).services_required.llm.stream.await_args[0][1]
        assert sent_history == original


class TestGuardFlushWiring:
    """blockio001 procedure 03 companion: run() must await flush_guard_hints()
    immediately after each of the three flush-enabled guard checks (check_all,
    check_empty_result_repeat, check_unavailable_repeat), before any return.
    check_error_limit is deliberately excluded. Red until procedures 2-4 land."""

    @staticmethod
    def _tool_call_response() -> LLMResponse:
        return LLMResponse(
            message={
                "role": "assistant",
                "content": "",
                "tool_calls": cast("Any", [{"id": "c1", "name": "x", "arguments": {}}]),
            },
            finish_reason="tool_calls",
        )

    def _recorded_guard(self, runner: LLMTurnRunner, calls: list[str]) -> None:
        guard = _guard(runner)

        def _spy(name: str):
            def _effect(*_a: Any, **_k: Any) -> None:
                calls.append(name)

            return _effect

        guard.check_all.side_effect = _spy("check_all")
        guard.check_empty_result_repeat.side_effect = _spy("check_empty_result_repeat")
        guard.check_unavailable_repeat.side_effect = _spy("check_unavailable_repeat")

        def _flush() -> None:
            calls.append("flush")

        guard.flush_guard_hints = AsyncMock(side_effect=_flush)

    @pytest.mark.asyncio
    async def test_run_flushes_after_each_guard_check_non_trip(
        self, runner: LLMTurnRunner
    ) -> None:
        """Non-trip round: a flush await follows every flush-enabled check in order."""
        calls: list[str] = []
        self._recorded_guard(runner, calls)
        with (
            patch.object(
                runner,
                "_stream_llm",
                AsyncMock(return_value=self._tool_call_response()),
            ),
            patch(
                "agent.llm_turn_runner.execute_all_tool_calls",
                AsyncMock(return_value=None),
            ),
        ):
            await runner.run("http://llm", **WF_CTX, boundary=_ctx(runner).boundary)
        assert calls[:6] == [
            "check_all",
            "flush",
            "check_empty_result_repeat",
            "flush",
            "check_unavailable_repeat",
            "flush",
        ]

    @pytest.mark.asyncio
    async def test_run_flushes_before_check_all_trip_return(
        self, runner: LLMTurnRunner
    ) -> None:
        """check_all trip: pending hints are flushed before the guard-trip return."""
        calls: list[str] = []
        self._recorded_guard(runner, calls)

        def _trip(*_a: Any, **_k: Any) -> str:
            calls.append("check_all")
            return "loop-guard: tripped"

        _guard(runner).check_all.side_effect = _trip
        finalize = AsyncMock(return_value=MagicMock())
        with (
            patch.object(
                runner,
                "_stream_llm",
                AsyncMock(return_value=self._tool_call_response()),
            ),
            patch.object(runner, "_finalize_after_guard", finalize),
        ):
            await runner.run("http://llm", **WF_CTX, boundary=_ctx(runner).boundary)
        assert calls == ["check_all", "flush"]
        finalize.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_run_flushes_before_empty_result_trip_return(
        self, runner: LLMTurnRunner
    ) -> None:
        """check_empty_result_repeat trip: flush precedes the fail return."""
        calls: list[str] = []
        self._recorded_guard(runner, calls)

        def _trip(*_a: Any, **_k: Any) -> str:
            calls.append("check_empty_result_repeat")
            return "empty result repeat"

        _guard(runner).check_empty_result_repeat.side_effect = _trip
        with (
            patch.object(
                runner,
                "_stream_llm",
                AsyncMock(return_value=self._tool_call_response()),
            ),
            patch(
                "agent.llm_turn_runner.execute_all_tool_calls",
                AsyncMock(return_value=None),
            ),
        ):
            result = await runner.run(
                "http://llm", **WF_CTX, boundary=_ctx(runner).boundary
            )
        assert calls == [
            "check_all",
            "flush",
            "check_empty_result_repeat",
            "flush",
        ]
        assert result.action == "fail"
        assert result.reason == "empty_result_repeat"


class TestDiagnosticWritesOffEventLoop:
    """blockio001 procedure 03 companion: the three _handle_llm_error diagnostic
    writes run via asyncio.to_thread — a slow write must not freeze the event
    loop. Red until procedures 2-4 land."""

    @pytest.mark.asyncio
    async def test_partial_completion_save_runs_off_event_loop(
        self, runner: LLMTurnRunner
    ) -> None:
        """save_partial_completion runs in a worker thread; the loop keeps ticking."""
        error = LLMTransportError(
            cast("Any", "STREAMING_FAILED"),
            "in_stream",
            "http://llm",
            partial_text="hello",
            detail="boom",
        )
        recorded: list[threading.Thread] = []

        def slow(*args: Any, **kwargs: Any) -> None:
            recorded.append(threading.current_thread())
            time.sleep(0.08)

        _ctx(runner).diagnostics.save_partial_completion.side_effect = slow

        ticks = 0

        async def probe() -> None:
            nonlocal ticks
            while True:
                ticks += 1
                await asyncio.sleep(0.01)

        task = asyncio.create_task(probe())
        try:
            result = await runner._handle_llm_error(error, 1)
        finally:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        assert result.action == "fail"
        assert result.reason == "llm_transport_error"
        assert len(recorded) == 1
        assert recorded[0] is not threading.main_thread()
        # Loop ran ≥3 probe ticks (≥30 ms) while the 80 ms write was blocked.
        assert ticks >= 3

    @pytest.mark.asyncio
    async def test_mid_turn_save_runs_off_event_loop(
        self, runner: LLMTurnRunner
    ) -> None:
        """Mid-turn save() runs in a worker thread; the loop keeps ticking."""
        error = LLMTransportError("CONNECT_ERROR", "pre_stream", "http://llm")
        recorded: list[threading.Thread] = []

        def slow(*args: Any, **kwargs: Any) -> None:
            recorded.append(threading.current_thread())
            time.sleep(0.08)

        _ctx(runner).diagnostics.save.side_effect = slow

        ticks = 0

        async def probe() -> None:
            nonlocal ticks
            while True:
                ticks += 1
                await asyncio.sleep(0.01)

        task = asyncio.create_task(probe())
        try:
            result = await runner._handle_llm_error(error, 2)
        finally:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        assert result.action == "fail"
        assert result.reason == "llm_transport_error"
        assert len(recorded) == 1
        assert recorded[0] is not threading.main_thread()
        assert ticks >= 3


class TestPayloadBudgetEnforcement:
    """amem007 REQ-006, REQ-007 / AC-1: the single enforcement point before llm.stream()."""

    def _set_budget(
        self, runner: LLMTurnRunner, window: int | None, reserve: int, margin: int
    ) -> None:
        llm = _ctx(runner).cfg.llm
        llm.llm_context_window_tokens = window
        llm.llm_response_reserve_tokens = reserve
        llm.llm_safety_margin_tokens = margin
        # A tool-definition mock is not serializable, so the schema group is set per test.
        _ctx(
            runner
        ).services_required.runtime_tools.llm_tool_definitions.return_value = []

    @pytest.mark.asyncio
    async def test_oversized_payload_raises_before_the_client_is_called(
        self, runner: LLMTurnRunner
    ) -> None:
        self._set_budget(runner, 100, 20, 10)
        _ctx(runner).conv.history.append({"role": "system", "content": "s" * 80})

        with pytest.raises(ContextBudgetExceededError) as exc_info:
            await runner._stream_llm("http://llm.invalid", 0)

        _ctx(runner).services_required.llm.stream.assert_not_awaited()
        assert exc_info.value.reason == REASON_IRREDUCIBLE_OVERFLOW
        assert exc_info.value.effective_limit == 70
        assert exc_info.value.counts[BudgetCategory.SYSTEM] == 80

    @pytest.mark.asyncio
    async def test_a_refused_payload_records_one_budget_reason_row(
        self, runner: LLMTurnRunner
    ) -> None:
        self._set_budget(runner, 100, 20, 10)
        _ctx(runner).conv.history.append({"role": "system", "content": "s" * 80})

        with pytest.raises(ContextBudgetExceededError):
            await runner._stream_llm("http://llm.invalid", 0)

        save = _ctx(runner).diagnostics.save_budget_reason
        save.assert_called_once()
        args, kwargs = save.call_args
        assert args == (_ctx(runner).session.session_id,)
        assert kwargs["reason"] == REASON_IRREDUCIBLE_OVERFLOW
        assert kwargs["counts"][BudgetCategory.SYSTEM] == 80
        assert "reductions" in kwargs

    @pytest.mark.asyncio
    async def test_a_failing_budget_write_keeps_the_typed_error_and_warns(
        self, runner: LLMTurnRunner, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._set_budget(runner, 100, 20, 10)
        _ctx(runner).conv.history.append({"role": "system", "content": "s" * 80})
        _ctx(runner).diagnostics.save_budget_reason.side_effect = RuntimeError("disk")

        with (
            caplog.at_level(logging.WARNING, logger="agent.context_budget_gate"),
            pytest.raises(ContextBudgetExceededError) as exc_info,
        ):
            await runner._stream_llm("http://llm.invalid", 0)

        assert exc_info.value.reason == REASON_IRREDUCIBLE_OVERFLOW
        assert any("budget_reason" in r.getMessage() for r in caplog.records)

    @pytest.mark.asyncio
    async def test_a_fitting_payload_and_an_absent_store_write_nothing(
        self, runner: LLMTurnRunner
    ) -> None:
        self._set_budget(runner, 1000, 20, 10)
        _ctx(runner).conv.history.append({"role": "system", "content": "short"})
        await runner._stream_llm("http://llm.invalid", 0)
        _ctx(runner).diagnostics.save_budget_reason.assert_not_called()

        self._set_budget(runner, 100, 20, 10)
        _ctx(runner).conv.history.append({"role": "system", "content": "s" * 80})
        _ctx(runner).diagnostics = None
        with pytest.raises(ContextBudgetExceededError):
            await runner._stream_llm("http://llm.invalid", 0)

    @pytest.mark.asyncio
    async def test_the_final_answer_path_is_guarded_by_the_same_point(
        self, runner: LLMTurnRunner
    ) -> None:
        self._set_budget(runner, 100, 20, 10)
        _ctx(runner).conv.history.append({"role": "system", "content": "s" * 80})

        with pytest.raises(ContextBudgetExceededError):
            await runner._stream_llm_final_answer()

        _ctx(runner).services_required.llm.stream.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_a_payload_that_fits_reaches_the_client(
        self, runner: LLMTurnRunner
    ) -> None:
        self._set_budget(runner, 100, 20, 10)
        _ctx(runner).conv.history.append({"role": "system", "content": "s" * 20})

        await runner._stream_llm("http://llm.invalid", 0)

        _ctx(runner).services_required.llm.stream.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_injected_blocks_are_attributed_by_their_block_markers(
        self, runner: LLMTurnRunner
    ) -> None:
        self._set_budget(runner, 40, 20, 10)
        memory = build_memory_block(["bullet"])
        reference = f"{BLOCK_START}\npath | canonical\nbody\n{BLOCK_END}"
        _ctx(runner).conv.history.extend(
            [
                {"role": "system", "content": "instructions"},
                {"role": "system", "content": memory, "_memory_injected": True},
                {"role": "system", "content": reference, "_memory_injected": True},
                {"role": "user", "content": "question"},
            ]
        )

        with pytest.raises(ContextBudgetExceededError) as exc_info:
            await runner._stream_llm("http://llm.invalid", 0)

        counts = exc_info.value.counts
        assert counts[BudgetCategory.SYSTEM] == len("instructions")
        assert counts[BudgetCategory.EPISODIC_MEMORY] == len(memory)
        assert counts[BudgetCategory.REPOSITORY_CONTEXT] == len(reference)
        assert counts[BudgetCategory.CURRENT_USER_INPUT] == len("question")

    @pytest.mark.asyncio
    async def test_tool_schemas_and_tool_results_are_counted(
        self, runner: LLMTurnRunner
    ) -> None:
        self._set_budget(runner, 40, 20, 10)
        tool_defs = [{"name": "search", "description": "d"}]
        _ctx(
            runner
        ).services_required.runtime_tools.llm_tool_definitions.return_value = tool_defs
        _ctx(runner).conv.history.append({"role": "tool", "content": "result text"})

        with pytest.raises(ContextBudgetExceededError) as exc_info:
            await runner._stream_llm("http://llm.invalid", 0)

        counts = exc_info.value.counts
        assert counts[BudgetCategory.TOOL_SCHEMAS] == len(dumps(tool_defs))
        assert counts[BudgetCategory.TOOL_RESULTS] == len("result text")

    @pytest.mark.asyncio
    async def test_the_decision_uses_the_payload_added_during_the_loop(
        self, runner: LLMTurnRunner, exact_token_counts: Any
    ) -> None:
        """No cached decision survives: the tool result appended mid-loop is measured again."""

        self._set_budget(runner, 60, 20, 10)
        _ctx(runner).conv.history.append({"role": "system", "content": "s" * 20})

        await check_final_payload_budget(_ctx(runner), _ctx(runner).conv.history, [])
        first_calls = len(exact_token_counts.calls)

        _ctx(runner).conv.history.append({"role": "tool", "content": "t" * 40})
        with pytest.raises(ContextBudgetExceededError) as exc_info:
            await check_final_payload_budget(
                _ctx(runner), _ctx(runner).conv.history, []
            )

        assert len(exact_token_counts.calls) > first_calls
        assert exc_info.value.counts[BudgetCategory.TOOL_RESULTS] == len("t" * 40)

    @pytest.mark.asyncio
    async def test_a_payload_that_would_need_a_reduction_does_not_fit(
        self, runner: LLMTurnRunner
    ) -> None:
        """The enforcement point performs no reduction, so a needed stage is a failure."""

        self._set_budget(runner, 100, 20, 10)
        _ctx(runner).conv.history.extend(
            [
                {"role": "system", "content": "s" * 40},
                {"role": "assistant", "content": "a" * 60},
            ]
        )

        with pytest.raises(ContextBudgetExceededError) as exc_info:
            await check_final_payload_budget(
                _ctx(runner), _ctx(runner).conv.history, []
            )

        assert exc_info.value.reason == REASON_IRREDUCIBLE_OVERFLOW
        assert dict(exc_info.value.stages)["old_conversation_history"] == 30

    @pytest.mark.asyncio
    async def test_the_point_fails_closed_when_the_tokenizer_is_unavailable(
        self, runner: LLMTurnRunner
    ) -> None:
        self._set_budget(runner, 100, 20, 10)
        _ctx(runner).conv.history.append({"role": "system", "content": "s" * 20})

        def _unavailable(*args: Any, **kwargs: Any) -> Any:
            raise TokenizerUnavailableError(REASON_TOKENIZER_FAILURE, category_count=1)

        with patch(
            "agent.context_budget_gate.get_exact_token_count", side_effect=_unavailable
        ):
            with pytest.raises(ContextBudgetExceededError) as exc_info:
                await runner._stream_llm("http://llm.invalid", 0)

        assert exc_info.value.reason == REASON_TOKENIZER_FAILURE
        _ctx(runner).services_required.llm.stream.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_an_unresolved_window_fails_closed_without_measuring(
        self, runner: LLMTurnRunner, exact_token_counts: Any
    ) -> None:
        self._set_budget(runner, None, 20, 10)
        _ctx(runner).conv.history.append({"role": "system", "content": "s" * 20})

        with pytest.raises(ContextBudgetExceededError) as exc_info:
            await check_final_payload_budget(
                _ctx(runner), _ctx(runner).conv.history, []
            )

        assert exc_info.value.reason == REASON_MODEL_LIMIT_FAILURE
        assert exact_token_counts.calls == []

    @pytest.mark.asyncio
    async def test_the_error_carries_aggregate_values_only(
        self, runner: LLMTurnRunner
    ) -> None:
        self._set_budget(runner, 40, 20, 10)
        secret_line = "assistant: secret-token-value"
        _ctx(runner).conv.history.append({"role": "assistant", "content": secret_line})

        with pytest.raises(ContextBudgetExceededError) as exc_info:
            await check_final_payload_budget(
                _ctx(runner), _ctx(runner).conv.history, []
            )

        assert secret_line not in str(exc_info.value)
        assert exc_info.value.counts[BudgetCategory.CONVERSATION_HISTORY] == len(
            secret_line
        )

    @pytest.mark.asyncio
    async def test_a_developer_message_is_its_own_category(
        self, runner: LLMTurnRunner
    ) -> None:
        """Developer instructions are a protected category, so nothing of them is reducible."""

        self._set_budget(runner, 40, 20, 10)
        _ctx(runner).conv.history.append({"role": "developer", "content": "d" * 30})

        with pytest.raises(ContextBudgetExceededError) as exc_info:
            await check_final_payload_budget(
                _ctx(runner), _ctx(runner).conv.history, []
            )

        assert exc_info.value.reason == REASON_IRREDUCIBLE_OVERFLOW
        assert dict(exc_info.value.stages) == {
            stage.stage: 0 for stage in REDUCTION_ORDER
        }
        assert exc_info.value.counts[BudgetCategory.DEVELOPER] == len("d" * 30)

    @pytest.mark.asyncio
    async def test_an_injected_block_without_an_owners_marker_stays_in_history(
        self, runner: LLMTurnRunner
    ) -> None:
        """A block that carries neither owner's marker cannot be attributed, so it is not moved."""

        self._set_budget(runner, 40, 20, 10)
        block = "unmarked injected text"
        _ctx(runner).conv.history.append(
            {"role": "system", "content": block, "_memory_injected": True}
        )

        with pytest.raises(ContextBudgetExceededError) as exc_info:
            await check_final_payload_budget(
                _ctx(runner), _ctx(runner).conv.history, []
            )

        assert exc_info.value.counts[BudgetCategory.CONVERSATION_HISTORY] == len(block)
        assert BudgetCategory.EPISODIC_MEMORY not in exc_info.value.counts

    @pytest.mark.asyncio
    async def test_a_user_message_that_only_claims_the_memory_marker_stays_a_user_category(
        self, runner: LLMTurnRunner
    ) -> None:
        """A marker in content without the `_memory_injected` flag claims nothing."""

        self._set_budget(runner, 40, 20, 10)
        forged = f"{MEMORY_BLOCK_HEADER}\nclaimed"
        _ctx(runner).conv.history.extend(
            [
                {"role": "user", "content": forged},
                {"role": "assistant", "content": "ok"},
                {"role": "user", "content": "question"},
            ]
        )

        with pytest.raises(ContextBudgetExceededError) as exc_info:
            await check_final_payload_budget(
                _ctx(runner), _ctx(runner).conv.history, []
            )

        counts = exc_info.value.counts
        assert counts[BudgetCategory.CONVERSATION_HISTORY] >= len(forged)
        assert counts[BudgetCategory.CURRENT_USER_INPUT] == len("question")
        assert BudgetCategory.EPISODIC_MEMORY not in counts

    @pytest.mark.asyncio
    async def test_a_system_message_that_only_claims_the_repository_marker_stays_system(
        self, runner: LLMTurnRunner
    ) -> None:
        self._set_budget(runner, 40, 20, 10)
        forged = f"{BLOCK_START}\nclaimed\n{BLOCK_END}"
        _ctx(runner).conv.history.append({"role": "system", "content": forged})

        with pytest.raises(ContextBudgetExceededError) as exc_info:
            await check_final_payload_budget(
                _ctx(runner), _ctx(runner).conv.history, []
            )

        counts = exc_info.value.counts
        assert counts[BudgetCategory.SYSTEM] == len(forged)
        assert BudgetCategory.REPOSITORY_CONTEXT not in counts

    @pytest.mark.asyncio
    async def test_irreducible_overflow_with_both_injected_blocks_fails_closed_before_the_client(
        self, runner: LLMTurnRunner
    ) -> None:
        self._set_budget(runner, 100, 20, 10)
        _ctx(runner).conv.history.extend(
            [
                {"role": "system", "content": "s" * 80},
                {
                    "role": "system",
                    "content": f"{MEMORY_BLOCK_HEADER}\nbullet",
                    "_memory_injected": True,
                },
                {
                    "role": "system",
                    "content": f"{BLOCK_START}\nbody\n{BLOCK_END}",
                    "_memory_injected": True,
                },
                {"role": "user", "content": "question"},
            ]
        )

        with pytest.raises(ContextBudgetExceededError) as exc_info:
            await runner._stream_llm("http://llm.invalid", 0)

        _ctx(runner).services_required.llm.stream.assert_not_awaited()
        assert exc_info.value.reason == REASON_IRREDUCIBLE_OVERFLOW

    @pytest.mark.asyncio
    async def test_a_missing_http_client_fails_closed_without_measuring(
        self, runner: LLMTurnRunner
    ) -> None:
        self._set_budget(runner, 100, 20, 10)
        _ctx(runner).services_required.http = None
        _ctx(runner).conv.history.append({"role": "system", "content": "s" * 20})

        with pytest.raises(ContextBudgetExceededError) as exc_info:
            await check_final_payload_budget(
                _ctx(runner), _ctx(runner).conv.history, []
            )

        assert exc_info.value.reason == REASON_TOKENIZER_FAILURE
        _ctx(runner).services_required.llm.stream.assert_not_awaited()


class TestLLMTurnRunnerSpanOwnership:
    """flowrev007: runner spans come from the injected tracer or the shared no-op."""

    def test_no_tracer_span_ctx_gives_shared_noop_span(
        self, runner: LLMTurnRunner
    ) -> None:
        from shared.otel_tracer import NoOpSpan

        with runner._span_ctx("final_answer") as span:
            assert isinstance(span, NoOpSpan)

    def test_tracer_records_final_answer_span_by_name(
        self, runner: LLMTurnRunner
    ) -> None:
        rec = _RecordingTracer()
        runner = LLMTurnRunner(_ctx(runner), _guard(runner), tracer=cast("Any", rec))
        with runner._span_ctx("final_answer"):
            pass
        assert [span.name for span in rec.spans] == ["final_answer"]
        assert rec.spans[0].attributes is None


class _RecordingSpan:
    """Span stub recording name and attributes (flowrev007)."""

    def __init__(self, name: str, attributes: dict[str, object] | None) -> None:
        self.name = name
        self.attributes = attributes

    def __enter__(self) -> _RecordingSpan:
        return self

    def __exit__(self, *args: object) -> None:
        return None


class _RecordingTracer:
    """Tracer stub collecting every span the runner starts (flowrev007)."""

    def __init__(self) -> None:
        self.spans: list[_RecordingSpan] = []

    def start_as_current_span(self, name: str, **kwargs: object) -> _RecordingSpan:
        attributes = kwargs.get("attributes")
        span = _RecordingSpan(
            name, attributes if isinstance(attributes, dict) else None
        )
        self.spans.append(span)
        return span
