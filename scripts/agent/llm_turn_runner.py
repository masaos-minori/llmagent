"""scripts/agent/llm_turn_runner.py — LLM streaming and inner tool-call loop for one turn.

Context-budget enforcement lives in `agent/context_budget_gate.py`: this module calls
its entry point immediately before every `llm.stream()` await and holds no budget
computation itself.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from contextlib import nullcontext
from typing import TYPE_CHECKING, Any, cast

from shared.json_utils import dumps, now_iso_raw
from shared.llm_client import LLMResponse
from shared.llm_exceptions import LLMTransportError
from shared.otel_tracer import NoOpSpan, SpanProtocol, TracerProtocol
from shared.types import LLMMessage

from agent.context_budget_gate import check_final_payload_budget
from agent.context_payload import build_payload
from agent.tool_loop_guard import ToolLoopGuard, TurnLoopState
from agent.tool_runner import execute_all_tool_calls
from agent.turn_result import TurnResult

if TYPE_CHECKING:
    from agent.context import AgentContext
    from agent.turn_persistence import TurnPersistence

logger = logging.getLogger(__name__)


class LLMTurnRunner:
    """Manages the inner LLM streaming + tool-call loop for one agent turn.

    Accepts the same ctx/callbacks used by Orchestrator so it can be wired in
    without changing the call-site interface.
    """

    def __init__(
        self,
        ctx: AgentContext,
        guard: ToolLoopGuard,
        *,
        tracer: TracerProtocol | None = None,
    ) -> None:
        """Initialize the LLM turn runner with context and loop guard."""
        self._ctx = ctx
        self._guard = guard
        self._tracer = tracer
        self.llm_url: str = ""
        self._control_entry: LLMMessage | None = None
        self._boundary: TurnPersistence | None = None

    def _build_control_entry(self, control_message: str | None) -> LLMMessage | None:
        """Build the per-request system-role control entry, or None.

        Validation-failure falls back to no injection (log-only): a malformed
        control text must not crash the turn.
        """
        if not control_message:
            return None
        # Schema-strict entry (role+content only, the system-role whitelist):
        # no `_ephemeral`/`source` keys — the entry is never persisted (per-request
        # copy only) and message_schema restricts those keys to trusted sources.
        # Provenance is carried by the message text itself (row 08 header).
        entry: dict[str, object] = {
            "role": "system",
            "content": control_message,
        }
        if not self._entry_passes_validation(
            entry,
            "Control message rejected by message validation (%s); proceeding without injection",
            "Control message validation raised %s; proceeding without injection",
        ):
            return None
        return cast(LLMMessage, entry)

    # ── Public entry point ────────────────────────────────────────────────────

    async def run(
        self,
        llm_url: str,
        *,
        workflow_id: str,
        task_id: str,
        stage_id: str,
        attempt_id: str,
        control_message: str | None = None,
        boundary: TurnPersistence,
    ) -> TurnResult:
        """Send the assembled payload to the LLM, execute tool calls, return TurnResult.

        `control_message` (toolexec001 row 09) is the workflow engine's per-turn
        replay control text; when provided it is appended to the per-request
        payload only — persistent conversation history is never mutated.
        `boundary` is the turn's persistence boundary: every write this turn
        makes (the per-round assistant row, the tool-round rows) goes through it.
        """
        if not (workflow_id and task_id and stage_id and attempt_id):
            raise RuntimeError(
                "LLMTurnRunner.run() requires non-empty workflow context: "
                f"workflow_id={workflow_id!r}, task_id={task_id!r}, "
                f"stage_id={stage_id!r}, attempt_id={attempt_id!r}"
            )
        self.llm_url = llm_url
        ctx = self._ctx
        state = TurnLoopState()
        self._control_entry = self._build_control_entry(control_message)
        self._boundary = boundary

        for turn in range(ctx.cfg.tool.max_tool_turns):
            try:
                response = await self._stream_llm(llm_url, turn)
            except LLMTransportError as e:
                return await self._handle_llm_error(
                    e, turn, workflow_id=workflow_id, task_id=task_id
                )

            message, finish_reason = response.message, response.finish_reason

            has_tool_calls = bool(message.get("tool_calls"))
            if (finish_reason != "tool_calls") or not has_tool_calls:
                answer = await self._finalize_answer_text(message)
                return TurnResult(action="continue", answer=answer)

            msg = self._guard.check_all(
                state.seen_calls,
                state.round_fingerprints,
                state.round_tool_names,
                state.failed_calls,
                message,
            )
            # blockio001 drain deferred guard hints before any return or continue.
            await self._guard.flush_guard_hints()
            if msg:
                try:
                    return await self._finalize_after_guard()
                except LLMTransportError as e:
                    return await self._handle_llm_error(
                        e, turn, workflow_id=workflow_id, task_id=task_id
                    )

            outcome = await self._run_tool_round(message, turn, state, boundary)
            if outcome is not None:
                return outcome

        logger.warning("Reached max_tool_turns=%s", ctx.cfg.tool.max_tool_turns)
        return TurnResult(
            action="fail",
            answer="Maximum tool turns reached.",
            reason="max_tool_turns",
        )

    # ── Internal helpers ──────────────────────────────────────────────────────

    async def _run_tool_round(
        self,
        message: LLMMessage,
        turn: int,
        state: TurnLoopState,
        boundary: TurnPersistence,
    ) -> TurnResult | None:
        """Persist and execute one tool-call round; return a result to end the turn."""
        ctx = self._ctx
        await ctx.conv.append_message(message)
        await boundary.save(
            "assistant",
            message.get("content") or "",
            tool_calls=cast("list[dict[Any, Any]] | None", message.get("tool_calls")),
        )

        errors_before = ctx.stats.stat_tool_errors
        await execute_all_tool_calls(
            ctx,
            cast("list[dict[Any, Any]]", message["tool_calls"]),
            turn,
            out_failed_keys=state.failed_calls,
            guard=self._guard,
            boundary=boundary,
        )
        n_errors = ctx.stats.stat_tool_errors - errors_before
        state.consecutive_errors = ToolLoopGuard.update_errors(
            state.consecutive_errors, n_errors, len(message["tool_calls"])
        )
        msg = self._guard.check_empty_result_repeat(message)
        await self._guard.flush_guard_hints()
        if msg:
            return TurnResult(action="fail", answer=msg, reason="empty_result_repeat")
        msg = self._guard.check_unavailable_repeat()
        await self._guard.flush_guard_hints()
        if msg:
            return TurnResult(action="fail", answer=msg, reason="unavailable_repeat")
        if msg := self._guard.check_error_limit(state.consecutive_errors):
            return TurnResult(action="fail", answer=msg, reason="error_limit")
        return None

    async def _save_diagnostic(
        self,
        kind: str,
        writer: Callable[..., object],
        /,
        *args: object,
        **kwargs: object,
    ) -> None:
        """Run a diagnostic writer in a worker thread; log a warning instead of raising."""
        try:
            await asyncio.to_thread(writer, *args, **kwargs)
        except Exception:  # noqa: BLE001 — best-effort diagnostic; a refusal or I/O failure must not break the turn
            logger.warning(
                "Failed to persist %s diagnostic for %s (kind=%s)",
                kind,
                self._ctx.session.session_id,
                kind,
                exc_info=True,
            )

    @staticmethod
    def _entry_passes_validation(
        entry: dict[str, Any], rejected_fmt: str, raised_fmt: str
    ) -> bool:
        """Return True when `validate_message` accepts the entry.

        A rejection logs `rejected_fmt` with the reason; a raising validator logs
        `raised_fmt` with the exception type. Either way the caller falls back.
        """
        try:
            from agent.message_schema import validate_message

            result = validate_message(entry)
        except Exception as exc:  # noqa: BLE001 — validation tooling failure must fall back, not crash the turn
            logger.warning(raised_fmt, type(exc).__name__)
            return False
        if not result.success:
            logger.warning(rejected_fmt, result.reason)
            return False
        return True

    async def _handle_llm_error(
        self,
        e: LLMTransportError,
        turn: int,
        workflow_id: str = "",
        task_id: str = "",
    ) -> TurnResult:
        """Store mid-turn LLM error in diagnostic channel and return a fail TurnResult."""
        ctx = self._ctx
        summary = e.detail or str(e)
        if e.partial_text:
            incomplete_msg = f"{e.partial_text}\n[INCOMPLETE: {e.kind}]"
            if ctx.diagnostics is not None:
                await self._save_diagnostic(
                    "llm_transport_error",
                    ctx.diagnostics.save,
                    ctx.session.session_id,
                    "llm_transport_error",
                    incomplete_msg,
                    workflow_id=workflow_id,
                    task_id=task_id,
                )
                await self._save_diagnostic(
                    "partial_completion",
                    ctx.diagnostics.save_partial_completion,
                    session_id=ctx.session.session_id,
                    turn=turn,
                    reason=e.kind,
                    content_length=len(e.partial_text),
                )
            ctx.stats.stat_partial_completions += 1
            logger.warning("Partial LLM completion saved: %s", e.kind)
        elif ctx.diagnostics is not None:
            await self._save_diagnostic(
                "mid_turn_error",
                ctx.diagnostics.save,
                ctx.session.session_id,
                "mid_turn_error",
                dumps(
                    {
                        "error_type": type(e).__name__,
                        "detail": summary,
                        "turn": turn,
                        "timestamp": now_iso_raw(),
                    }
                ),
                workflow_id=workflow_id,
                task_id=task_id,
            )
        logger.warning(
            "LLM transport error during tool continuation (turn=%s): %s",
            turn,
            e.kind,
        )
        return TurnResult(
            action="fail",
            answer=summary,
            error_kind=e.kind,
            reason="llm_transport_error",
            exception=e,
        )

    def _span_ctx(self, name: str) -> SpanProtocol | nullcontext[NoOpSpan]:
        """Return a real OTel span or a no-op context manager when no tracer."""
        if self._tracer is not None:
            return self._tracer.start_as_current_span(name, attributes=None)
        return nullcontext(NoOpSpan())

    async def _finalize_answer_text(self, message: LLMMessage) -> str:
        """Append the done-turn message to history and return the answer text."""
        ctx = self._ctx
        await ctx.conv.append_message(message)
        return message.get("content") or ""

    async def _stream_llm_final_answer(self) -> LLMResponse:
        """Call LLM with empty tool_defs to get a final answer."""
        ctx = self._ctx
        with self._span_ctx("final_answer"):
            payload = await self._build_payload([])
            await check_final_payload_budget(ctx, payload, [])
            return await ctx.services_required.llm.stream(
                self.llm_url,
                payload,
                [],  # tool_defs=[]
            )

    async def _build_payload(
        self,
        tool_defs: list[dict[str, Any]],
        control_entry: LLMMessage | None = None,
    ) -> list[LLMMessage]:
        """Assemble one payload, storing any reduction through the turn boundary."""
        if self._boundary is None:
            raise RuntimeError("LLMTurnRunner has no turn persistence boundary")
        return await build_payload(
            self._ctx,
            tool_defs,
            boundary=self._boundary,
            control_entry=control_entry,
        )

    async def _finalize_after_guard(self) -> TurnResult:
        """Handle final-answer fallback after ToolLoopGuard triggers."""
        ctx = self._ctx
        loop_guard_source = "loop_guard"
        ephemeral_msg: dict = {
            "role": "system",
            "content": "You are about to produce a final answer without calling any tools. Use only the information already available in the conversation history.",
            "source": loop_guard_source,
            "_ephemeral": True,
        }
        if not self._entry_passes_validation(
            ephemeral_msg,
            "Ephemeral message injection failed validation: %s — falling back to hard stop",
            "Ephemeral message injection raised %s — falling back to hard stop",
        ):
            return TurnResult(action="fail", answer="", reason="tool_loop_guard")
        await ctx.conv.append_message(cast(LLMMessage, ephemeral_msg))
        response = await self._stream_llm_final_answer()
        message, finish_reason = response.message, response.finish_reason
        if finish_reason == "tool_calls" and message.get("tool_calls"):
            return TurnResult(action="fail", answer="", reason="tool_loop_guard")
        answer = await self._finalize_answer_text(message)
        return TurnResult(action="continue", answer=answer)

    async def _stream_llm(
        self,
        llm_url: str,
        turn: int,
    ) -> LLMResponse:
        """Stream one LLM response; an `LLMTransportError` propagates to the caller."""
        ctx = self._ctx
        logger.debug("_stream_llm: turn=%d url=%s", turn, llm_url)
        registry = ctx.services_required.runtime_tools
        if registry is None:
            raise RuntimeError(
                "RuntimeToolRegistry is absent; the runtime tool registry is the "
                "sole source of LLM-facing tool definitions (no config-driven fallback)."
            )
        tool_defs = registry.llm_tool_definitions()
        # The control entry reaches this turn's LLM calls only; persistent history
        # is untouched (row 09 contract).
        payload = await self._build_payload(tool_defs, self._control_entry)
        await check_final_payload_budget(ctx, payload, tool_defs)
        return await ctx.services_required.llm.stream(
            llm_url,
            payload,
            tool_defs,
        )
