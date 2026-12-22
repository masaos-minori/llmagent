#!/usr/bin/env python3
"""scripts/agent/llm_turn_executor.py

LLM streaming and result processing: turn execution, callback invocation,
result handling.
"""

from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

from shared.llm_exceptions import LLMTransportError
from shared.otel_tracer import TracerProtocol

from agent.llm_turn_runner import LLMTurnRunner
from agent.tool_loop_guard import ToolLoopGuard
from agent.turn_result import (
    ERROR_KIND_CONTEXT_BUDGET_EXCEEDED,
    ContextBudgetExceededError,
    TurnResult,
)

if TYPE_CHECKING:
    from agent.context import AgentContext
    from agent.diagnostic_store import DiagnosticStore
    from agent.turn_persistence import TurnPersistence


class LlmTurnExecutor:
    """Executes an LLM turn: streaming + inner tool-call loop.

    Responsibilities:
      - Run the LLM turn via LLMTurnRunner
      - Process TurnResult (answer, error_kind, is_partial)
      - Invoke callbacks on turn completion
    """

    def __init__(
        self,
        ctx: AgentContext,
        *,
        diagnostic_store: DiagnosticStore | None = None,
        tracer: TracerProtocol | None = None,
        on_error: Callable[[Exception], None] | None = None,
        on_llm_wait_start: Callable[[str], Awaitable[None] | None] | None = None,
        on_llm_wait_end: Callable[[], None] | None = None,
    ) -> None:
        """Initialize the LLM turn executor."""
        self._ctx = ctx
        self._diagnostic_store = diagnostic_store
        self._tracer = tracer
        self._on_error = on_error
        self._on_llm_wait_start = on_llm_wait_start
        self._on_llm_wait_end = on_llm_wait_end

    # ── Callback invocation helpers ───────────────────────────────────────────

    def call_on_llm_wait_end(self) -> None:
        """Invoke on_llm_wait_end if configured."""
        if self._on_llm_wait_end:
            self._on_llm_wait_end()

    async def call_on_llm_wait_start(self, msg: str = "Thinking") -> None:
        """Invoke on_llm_wait_start if configured, awaiting it if it is async."""
        if self._on_llm_wait_start:
            result = self._on_llm_wait_start(msg)
            if inspect.isawaitable(result):
                await result

    def call_on_error(self, exc: Exception) -> None:
        """Invoke on_error with exc if configured."""
        if self._on_error:
            self._on_error(exc)

    async def handle_llm_turn(
        self,
        llm_url: str,
        *,
        workflow_id: str = "",
        task_id: str = "",
        stage_id: str = "",
        attempt_id: str = "",
        control_message: str | None = None,
        boundary: TurnPersistence,
    ) -> TurnResult:
        """Execute one LLM turn and return the result.

        `control_message` (toolexec001 row 08 hand-off) is the workflow engine's
        per-turn replay control text, constructed by WorkflowEngine and carried to
        LLMTurnRunner unchanged; this module does not interpret it.
        `boundary` is the turn's persistence boundary, carried unchanged to
        LLMTurnRunner.run(): every write the turn makes goes through it.
        """
        # defer_hints=True: hint writes queue at event time; LLMTurnRunner.run() flushes
        # them off the event loop (blockio001).
        guard = ToolLoopGuard(self._ctx, defer_hints=True)
        runner = LLMTurnRunner(
            self._ctx,
            guard,
            tracer=self._tracer,
        )
        try:
            await self.call_on_llm_wait_start()
            result = await runner.run(
                llm_url,
                workflow_id=workflow_id,
                task_id=task_id,
                stage_id=stage_id,
                attempt_id=attempt_id,
                control_message=control_message,
                boundary=boundary,
            )
            if result.exception is not None:
                self.call_on_error(result.exception)
        except ContextBudgetExceededError as exc:
            # The enforcement point raised before any request was sent. Map the outcome to
            # the typed error with no answer text; the aggregate metadata stays on the
            # exception fields, so nothing from the payload enters the returned result.
            self.call_on_error(exc)
            result = TurnResult(
                action="fail",
                answer="",
                error_kind=ERROR_KIND_CONTEXT_BUDGET_EXCEEDED,
                reason=exc.reason,
                exception=exc,
            )
        finally:
            self.call_on_llm_wait_end()
        return result

    def process_turn_result(
        self,
        result: TurnResult,
    ) -> tuple[str, str | None, bool]:
        """Process a TurnResult and return (answer, error_kind, is_partial)."""
        answer = result.answer
        error_kind = None
        is_partial = False

        if result.action != "continue":
            error_kind = result.error_kind or result.reason or result.action
            if (
                isinstance(result.exception, LLMTransportError)
                and result.exception.partial_text
            ):
                is_partial = True

        return answer, error_kind, is_partial
