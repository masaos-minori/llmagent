"""tests/agent/test_tool_loop_guard_wiring.py

The per-turn ToolLoopGuard reaches the tool-execution path: every non-error tool
result is recorded on the guard that LLMTurnRunner later consults, at the moment
the result is produced, for sequential and gathered groups alike. The observation
point is synchronized on recording completion rather than on a timing constant
(flowrev001 row 10), so the gathered case is deterministic under CPU contention.
"""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.llm_turn_runner import LLMTurnRunner
from agent.tool_loop_guard import ToolLoopGuard
from agent.tool_runner import execute_all_tool_calls
from shared.llm_types import LLMResponse
from shared.mcp_health import McpServerHealthState
from shared.transport_dto import DynamicAvailabilityHint, ToolCallResult

from tests.agent.test_tool_runner import _cfg, _make_ctx

WF_CTX = dict(
    workflow_id="wf-1", task_id="task-1", stage_id="execute", attempt_id="attempt-1"
)
TOOL = "read_text_file"


def _ctx(max_repeats: int, *, serial: bool = False):
    ctx = _make_ctx(_cfg(serial_tool_calls=serial))
    ctx.cfg.tool.tool_empty_result_max_repeats = max_repeats
    ctx.cfg.tool.max_tool_turns = 3
    ctx.diagnostics = None
    # Per-round assistant persist routes through the turn's atomic boundary (SEQ-07);
    # this test-only handle is the boundary every runner.run() call passes.
    ctx.boundary = _persistence_boundary_mock()
    return ctx


def _persistence_boundary_mock() -> MagicMock:
    """A stand-in TurnPersistence with awaitable write methods.

    Passed as ``boundary=`` to LLMTurnRunner.run() and execute_all_tool_calls(),
    which route their per-round assistant persist (SEQ-07) and round persist
    (SEQ-08) through it without a real session/DB.
    """
    boundary = MagicMock()
    boundary.save = AsyncMock(return_value=None)
    boundary.save_many = AsyncMock(return_value=None)
    boundary.save_phase_grouped = AsyncMock(return_value=None)
    boundary.replace_messages = AsyncMock(return_value=None)
    return boundary


def _batch(n: int) -> list[dict]:
    """n distinct calls of one tool (distinct args avoid the dedup guard)."""
    return [
        {
            "id": f"call_{i}",
            "function": {"name": TOOL, "arguments": f'{{"path": "/tmp/f{i}"}}'},
        }
        for i in range(n)
    ]


def _empty() -> ToolCallResult:
    return ToolCallResult(output="", is_error=False, request_id="r", server_key="")


def _hinted_result(server_key: str = "srv") -> ToolCallResult:
    """Hinted unavailable result; minimal local copy of the same-named helper
    in test_tool_loop_guard.py (no cross-test-module imports)."""
    return ToolCallResult(
        output="",
        is_error=True,
        request_id="",
        server_key=server_key,
        source="mcp",
        error_type="transport",
        availability_hint=DynamicAvailabilityHint(
            reason="server_unavailable",
            circuit_state=McpServerHealthState.UNAVAILABLE,
            retry_after_seconds=5,
        ),
    )


def _approve_all():
    return patch(
        "agent.tool_approval.run_approval_checks",
        new_callable=AsyncMock,
        side_effect=lambda ctx, prepared: (prepared, []),
    )


class TestRecordedWhileBatchIsStillRunning:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("serial", [True, False])
    async def test_earlier_empty_results_are_visible_to_a_later_call(
        self, serial: bool, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ctx = _ctx(max_repeats=5, serial=serial)
        guard = ToolLoopGuard(ctx)
        seen_by_third_call: list[int] = []
        recorded_counts: list[int] = []
        earlier_recorded = asyncio.Event()
        calls = 0

        original_record = guard.record_tool_result

        def record_and_signal(name: str, result: object) -> None:
            original_record(name, result)
            recorded_counts.append(guard._empty_result_counts.get(TOOL, 0))
            if len(recorded_counts) == 2:
                earlier_recorded.set()

        monkeypatch.setattr(guard, "record_tool_result", record_and_signal)

        async def execute(
            name: str, args: dict, *, context: object | None = None
        ) -> ToolCallResult:
            nonlocal calls
            calls += 1
            if calls == 3:
                # Deterministic boundary (flowrev001 row 10): the completion record and the guard
                # increment for a call now run behind an executor await, so a fixed sleep would race
                # the scheduler. Wait for the two earlier calls to finish recording instead, then read
                # the guard state while the batch is still running.
                await earlier_recorded.wait()
                seen_by_third_call.append(guard._empty_result_counts.get(TOOL, 0))
            return _empty()

        ctx.services_required.tools.execute = execute

        with _approve_all():
            await execute_all_tool_calls(
                ctx, _batch(3), 0, guard=guard, boundary=ctx.boundary
            )

        # Both earlier results were already on the guard while the third call ran.
        assert seen_by_third_call == [2]
        assert guard._empty_result_counts[TOOL] == 3
        assert recorded_counts == [1, 2, 3]


class TestTurnLevelAcceptance:
    @pytest.mark.asyncio
    async def test_three_empty_results_fail_the_turn_with_empty_result_repeat(
        self,
    ) -> None:
        ctx = _ctx(max_repeats=2)
        ctx.services_required.tools.execute = AsyncMock(return_value=_empty())
        guard = ToolLoopGuard(ctx)
        runner = LLMTurnRunner(ctx, guard)
        tool_turn = LLMResponse(
            message={"role": "assistant", "content": "", "tool_calls": _batch(3)},
            finish_reason="tool_calls",
        )

        with (
            _approve_all(),
            patch.object(runner, "_stream_llm", AsyncMock(return_value=tool_turn)),
        ):
            result = await runner.run("http://llm", **WF_CTX, boundary=ctx.boundary)

        assert result.action == "fail"
        assert result.reason == "empty_result_repeat"
        assert TOOL in result.answer

    @pytest.mark.asyncio
    async def test_option_off_never_fires_and_records_nothing(self) -> None:
        ctx = _ctx(max_repeats=0)
        ctx.services_required.tools.execute = AsyncMock(return_value=_empty())
        guard = ToolLoopGuard(ctx)
        runner = LLMTurnRunner(ctx, guard)
        tool_turn = LLMResponse(
            message={"role": "assistant", "content": "", "tool_calls": _batch(3)},
            finish_reason="tool_calls",
        )
        final = LLMResponse(
            message={"role": "assistant", "content": "done"}, finish_reason="stop"
        )

        with (
            _approve_all(),
            patch.object(
                runner, "_stream_llm", AsyncMock(side_effect=[tool_turn, final])
            ),
        ):
            result = await runner.run("http://llm", **WF_CTX, boundary=ctx.boundary)

        assert result.reason != "empty_result_repeat"
        assert guard._empty_result_counts == {}

    @pytest.mark.asyncio
    async def test_counts_do_not_leak_into_the_next_turn(self) -> None:
        ctx = _ctx(max_repeats=3)
        ctx.services_required.tools.execute = AsyncMock(return_value=_empty())

        with _approve_all():
            first = ToolLoopGuard(ctx)
            await execute_all_tool_calls(
                ctx, _batch(2), 0, guard=first, boundary=ctx.boundary
            )
            second = ToolLoopGuard(ctx)  # a new turn builds a new guard

        assert first._empty_result_counts[TOOL] == 2
        assert second._empty_result_counts == {}

    @pytest.mark.asyncio
    async def test_runner_passes_its_own_guard_to_the_tool_runner(self) -> None:
        ctx = _ctx(max_repeats=2)
        guard = ToolLoopGuard(ctx)
        runner = LLMTurnRunner(ctx, guard)
        tool_turn = LLMResponse(
            message={"role": "assistant", "content": "", "tool_calls": _batch(1)},
            finish_reason="tool_calls",
        )
        final = LLMResponse(
            message={"role": "assistant", "content": "done"}, finish_reason="stop"
        )

        with (
            patch.object(
                runner, "_stream_llm", AsyncMock(side_effect=[tool_turn, final])
            ),
            patch("agent.llm_turn_runner.execute_all_tool_calls") as mock_exec,
        ):
            await runner.run("http://llm", **WF_CTX, boundary=ctx.boundary)

        assert mock_exec.call_args.kwargs["guard"] is guard
        assert mock_exec.call_args.kwargs["boundary"] is ctx.boundary

    def test_old_knob_alone_does_not_arm_unavailable_repeat(self) -> None:
        """REQ-005/REQ-006: tool_empty_result_max_repeats alone never arms the
        unavailable-repeat guard; only tool_unavailable_repeat_max_repeats does."""
        ctx = _ctx(3)  # old knob armed; new knob stays at its 0 default
        guard = ToolLoopGuard(ctx)
        for _ in range(3):
            guard.observe_availability(_hinted_result())

        assert guard.scan_unavailable_repeat() is None
        assert guard.check_unavailable_repeat() is None
