"""scripts/agent/llm_turn_runner.py — LLM streaming and inner tool-call loop for one turn.

This module is the single context-budget enforcement point: the final payload is measured
and evaluated immediately before every `llm.stream()` await, so an oversized payload is
rejected before a request is sent. The point performs no reduction itself, because the
reduction stages belong to the memory, selector and history owners, so a payload that
would need one does not fit and fails closed.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import nullcontext
from typing import TYPE_CHECKING, Any, cast

from shared.json_utils import dumps, now_iso_raw
from shared.llm_exceptions import LLMTransportError
from shared.token_counter import TokenizerUnavailableError, get_exact_token_count
from shared.types import LLMMessage

from agent.context_budget import (
    REASON_IRREDUCIBLE_OVERFLOW,
    REASON_MODEL_LIMIT_FAILURE,
    REASON_TOKENIZER_FAILURE,
    BudgetCategory,
    BudgetCounts,
    BudgetResult,
    evaluate_budget,
)
from agent.memory.snippet_filter import MEMORY_BLOCK_HEADER
from agent.repository_context import BLOCK_START
from agent.tool_loop_guard import ToolLoopGuard, TurnLoopState
from agent.tool_runner import execute_all_tool_calls
from agent.turn_result import ContextBudgetExceededError, TurnResult

if TYPE_CHECKING:
    from agent.context import AgentContext

logger = logging.getLogger(__name__)


class _NoOpSpan:
    """No-op OTel span returned by _span_ctx when no tracer is configured."""

    def set_attribute(self, key: str, value: object) -> None:
        """No-op: set an attribute on the span."""
        pass

    def record_exception(self, exc: BaseException) -> None:
        """No-op: record an exception on the span."""
        pass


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
        tracer: Any = None,
    ) -> None:
        """Initialize the LLM turn runner with context and loop guard."""
        self._ctx = ctx
        self._guard = guard
        self._tracer = tracer
        self.llm_url: str = ""
        self._control_entry: LLMMessage | None = None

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
        try:
            from agent.message_schema import validate_message

            result = validate_message(entry)
            if not result.success:
                logger.warning(
                    "Control message rejected by message validation (%s); proceeding without injection",
                    result.reason,
                )
                return None
        except Exception as exc:  # noqa: BLE001 — validation tooling failure must fall back to no injection, not crash the turn
            logger.warning(
                "Control message validation raised %s; proceeding without injection",
                type(exc).__name__,
            )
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
    ) -> TurnResult:
        """Send ctx.conv.history to LLM, execute tool calls, return TurnResult.

        `control_message` (toolexec001 row 09) is the workflow engine's per-turn
        replay control text; when provided it is appended to the per-request
        history copy only — persistent conversation history is never mutated.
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
                return await self._finalize_after_guard()

            await ctx.conv.append_message(message)
            boundary = ctx.turn.persistence_boundary
            assert boundary is not None, "persistence boundary not set for this turn"  # noqa: B101 — boundary required inside a turn; None means writes bypass the atomic boundary
            await boundary.save(
                "assistant",
                message.get("content") or "",
                tool_calls=message.get("tool_calls"),
            )

            errors_before = ctx.stats.stat_tool_errors
            await execute_all_tool_calls(
                ctx,
                message["tool_calls"],
                turn,
                out_failed_keys=state.failed_calls,
                guard=self._guard,
            )
            n_errors = ctx.stats.stat_tool_errors - errors_before
            state.consecutive_errors = ToolLoopGuard.update_errors(
                state.consecutive_errors, n_errors, len(message["tool_calls"])
            )
            msg = self._guard.check_empty_result_repeat(message)
            await self._guard.flush_guard_hints()
            if msg:
                return TurnResult(
                    action="fail", answer=msg, reason="empty_result_repeat"
                )
            msg = self._guard.check_unavailable_repeat()
            await self._guard.flush_guard_hints()
            if msg:
                return TurnResult(
                    action="fail", answer=msg, reason="unavailable_repeat"
                )
            if msg := self._guard.check_error_limit(state.consecutive_errors):
                return TurnResult(action="fail", answer=msg, reason="error_limit")

        logger.warning("Reached max_tool_turns=%s", ctx.cfg.tool.max_tool_turns)
        return TurnResult(
            action="fail",
            answer="Maximum tool turns reached.",
            reason="max_tool_turns",
        )

    # ── Context-budget enforcement (single point) ─────────────────────────────

    def _payload_category_groups(
        self, history: list[LLMMessage]
    ) -> dict[BudgetCategory, list[LLMMessage]]:
        """Group the outgoing messages by budget category.

        Both injected blocks arrive as system-role messages, so the block markers of the
        owning modules are what separates Repository Context from Episodic Memory here.
        Empty groups are not created.
        """
        current_input_index = -1
        for index in range(len(history) - 1, -1, -1):
            if history[index].get("role") == "user":
                current_input_index = index
                break

        groups: dict[BudgetCategory, list[LLMMessage]] = {}
        for index, message in enumerate(history):
            category = self._message_category(message, index, current_input_index)
            groups.setdefault(category, []).append(message)
        return groups

    @staticmethod
    def _message_category(
        message: LLMMessage, index: int, current_input_index: int
    ) -> BudgetCategory:
        """Attribute one message to a category from its role and its block marker."""
        if message.get("_memory_injected"):
            content = message.get("content") or ""
            if content.startswith(BLOCK_START):
                return BudgetCategory.REPOSITORY_CONTEXT
            if content.startswith(MEMORY_BLOCK_HEADER):
                return BudgetCategory.EPISODIC_MEMORY
            # An injected block with a marker of neither owner cannot be attributed to a
            # category, so it stays in the category it was assembled from.
            return BudgetCategory.CONVERSATION_HISTORY

        role = message.get("role", "")
        if role == "developer":
            return BudgetCategory.DEVELOPER
        if role == "tool":
            return BudgetCategory.TOOL_RESULTS
        if role == "system":
            return BudgetCategory.SYSTEM
        if role == "user":
            if index == current_input_index:
                return BudgetCategory.CURRENT_USER_INPUT
            return BudgetCategory.CONVERSATION_HISTORY
        return BudgetCategory.CONVERSATION_HISTORY

    async def _measure_payload(
        self,
        history: list[LLMMessage],
        tool_defs: list[dict[str, Any]],
    ) -> dict[BudgetCategory, int]:
        """Measure each category with the exact tokenizer, one call per category group.

        A decision never rests on an estimate, so an unavailable tokenizer is a fail-closed
        condition here rather than a fallback; the counts already measured stay in the
        aggregate payload of the raised error.
        """
        ctx = self._ctx
        llm_cfg = ctx.cfg.llm
        http = ctx.services_required.http
        if http is None:
            raise ContextBudgetExceededError(REASON_TOKENIZER_FAILURE)

        counts: dict[BudgetCategory, int] = {}
        try:
            for category, group in self._payload_category_groups(history).items():
                counts[category] = await get_exact_token_count(
                    group,
                    llm_cfg.tokenize_url,
                    http,
                    reason=REASON_TOKENIZER_FAILURE,
                    category_count=len(group),
                )
            if tool_defs:
                counts[BudgetCategory.TOOL_SCHEMAS] = await get_exact_token_count(
                    dumps(tool_defs),
                    llm_cfg.tokenize_url,
                    http,
                    reason=REASON_TOKENIZER_FAILURE,
                    category_count=len(tool_defs),
                )
        except TokenizerUnavailableError as exc:
            raise ContextBudgetExceededError(
                REASON_TOKENIZER_FAILURE,
                window=llm_cfg.llm_context_window_tokens,
                effective_limit=self._effective_limit(llm_cfg),
                counts=counts,
            ) from exc
        return counts

    @staticmethod
    def _effective_limit(llm_cfg: Any) -> int | None:
        """Return the effective limit, or None when the window is not resolved."""
        window = llm_cfg.llm_context_window_tokens
        return (
            None
            if window is None
            else window
            - llm_cfg.llm_response_reserve_tokens
            - llm_cfg.llm_safety_margin_tokens
        )

    async def _check_final_payload_budget(
        self,
        history: list[LLMMessage],
        tool_defs: list[dict[str, Any]],
    ) -> None:
        """Raise the typed error when the payload about to be sent does not fit.

        Called immediately before every `llm.stream()` await, so the decision reads the
        payload as it is at that moment and no budget state is cached across attempts.
        The mandatory part of a partially protected category is not visible from the
        payload, and this point performs no reduction, so a payload that would need one
        is not considered to fit.
        """
        llm_cfg = self._ctx.cfg.llm
        window = llm_cfg.llm_context_window_tokens
        reserve = llm_cfg.llm_response_reserve_tokens
        margin = llm_cfg.llm_safety_margin_tokens
        if not window or not reserve or not margin:
            # An unresolved effective budget leaves no ceiling to enforce.
            raise ContextBudgetExceededError(REASON_MODEL_LIMIT_FAILURE)

        counts = await self._measure_payload(history, tool_defs)
        result = evaluate_budget(
            window=window,
            reserve=reserve,
            margin=margin,
            counts=BudgetCounts(counts=counts),
        )
        if result.fail_closed:
            raise ContextBudgetExceededError(
                result.reason,
                window=result.window,
                effective_limit=result.effective_limit,
                counts=result.counts,
                stages=self._stage_pairs(result),
            )
        if any(reduction.tokens_reduced for reduction in result.reductions):
            raise ContextBudgetExceededError(
                REASON_IRREDUCIBLE_OVERFLOW,
                window=result.window,
                effective_limit=result.effective_limit,
                counts=result.counts,
                stages=self._stage_pairs(result),
            )

    @staticmethod
    def _stage_pairs(result: BudgetResult) -> tuple[tuple[str, int], ...]:
        """Return the `(stage name, tokens reduced)` pairs of one evaluation."""
        return tuple(
            (reduction.stage, reduction.tokens_reduced)
            for reduction in result.reductions
        )

    # ── Internal helpers ──────────────────────────────────────────────────────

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
                try:
                    await asyncio.to_thread(
                        ctx.diagnostics.save,
                        ctx.session.session_id,
                        "llm_transport_error",
                        incomplete_msg,
                        workflow_id=workflow_id,
                        task_id=task_id,
                    )
                except Exception:  # noqa: BLE001 — best-effort diagnostic; a refusal or I/O failure must not break the turn
                    logger.warning(
                        "Failed to persist llm_transport_error diagnostic for %s (kind=llm_transport_error)",
                        ctx.session.session_id,
                        exc_info=True,
                    )
                try:
                    await asyncio.to_thread(
                        ctx.diagnostics.save_partial_completion,
                        session_id=ctx.session.session_id,
                        turn=turn,
                        reason=e.kind,
                        content_length=len(e.partial_text),
                    )
                except Exception:  # noqa: BLE001 — best-effort diagnostic; a refusal or I/O failure must not break the turn
                    logger.warning(
                        "Failed to persist partial_completion diagnostic for %s (kind=partial_completion)",
                        ctx.session.session_id,
                        exc_info=True,
                    )
            ctx.stats.stat_partial_completions += 1
            logger.warning("Partial LLM completion saved: %s", e.kind)
        elif ctx.diagnostics is not None:
            try:
                await asyncio.to_thread(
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
            except Exception:  # noqa: BLE001 — best-effort diagnostic; a refusal or I/O failure must not break the turn
                logger.warning(
                    "Failed to persist mid_turn_error diagnostic for %s (kind=mid_turn_error)",
                    ctx.session.session_id,
                    exc_info=True,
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
            persist_as_assistant=False,
        )

    def _span_ctx(
        self,
        name: str,
        task_id: str = "",
        session_id: str = "",
        model_url: str = "",
        workflow_id: str = "",
        stage_id: str = "",
        attempt_id: str = "",
    ) -> Any:
        """Return a real OTel span or a no-op context manager when no tracer."""
        if self._tracer is not None:
            attrs: dict[str, object] = {}  # noqa: S603 — OTel span attribute keys vary by context
            if task_id:
                attrs["workflow.task_id"] = task_id
            if session_id:
                attrs["workflow.session_id"] = session_id
            if model_url:
                attrs["llm.model_url"] = model_url
            if workflow_id:
                attrs["workflow.workflow_id"] = workflow_id
            if stage_id:
                attrs["workflow.stage_id"] = stage_id
            if attempt_id:
                attrs["workflow.attempt_id"] = attempt_id
            return self._tracer.start_as_current_span(name, attributes=attrs or None)
        return nullcontext(_NoOpSpan())

    async def _finalize_answer_text(self, message: LLMMessage) -> str:
        """Append the done-turn message to history and return the answer text."""
        ctx = self._ctx
        await ctx.conv.append_message(message)
        return message.get("content") or ""

    async def _stream_llm_final_answer(self) -> Any:
        """Call LLM with empty tool_defs to get a final answer."""
        ctx = self._ctx
        with self._span_ctx("final_answer"):
            await self._check_final_payload_budget(ctx.conv.history, [])
            return await ctx.services_required.llm.stream(
                self.llm_url,
                ctx.conv.history,
                [],  # tool_defs=[]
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
        try:
            from agent.message_schema import validate_message

            result = validate_message(ephemeral_msg)
            if not result.success:
                logger.warning(
                    "Ephemeral message injection failed validation: %s — falling back to hard stop",
                    result.reason,
                )
                return TurnResult(action="fail", answer="", reason="tool_loop_guard")
        except Exception as e:  # noqa: BLE001 — ephemeral message validation failure must fall back to a hard stop rather than crash the turn
            logger.warning(
                "Ephemeral message injection raised %s — falling back to hard stop",
                type(e).__name__,
            )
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
    ) -> Any:
        """Stream one LLM response; raise on first-turn failure, inject on mid-turn."""
        ctx = self._ctx
        logger.debug("_stream_llm: turn=%d url=%s", turn, llm_url)
        registry = ctx.services_required.runtime_tools
        if registry is None:
            raise RuntimeError(
                "RuntimeToolRegistry is absent; the runtime tool registry is the "
                "sole source of LLM-facing tool definitions (no config-driven fallback)."
            )
        tool_defs = registry.llm_tool_definitions()
        history = ctx.conv.history
        if self._control_entry is not None:
            # Per-request copy: the control entry reaches this turn's LLM calls
            # only; persistent history is untouched (row 09 contract).
            history = [*ctx.conv.history, self._control_entry]
        await self._check_final_payload_budget(history, tool_defs)
        return await ctx.services_required.llm.stream(
            llm_url,
            history,
            tool_defs,
        )
