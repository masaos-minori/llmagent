#!/usr/bin/env python3
"""scripts/agent/audit_event_emitter.py

Audit event construction and emission for turn lifecycle events.

No record shape is built here: the event is the contract shape from `audit_store.events`
(REQ-005), assembled with the Agent-side builder of `agent.tool_audit` and appended through
the client. The unavailable state is the typed refusal, not a skipped write (REQ-002).
"""

from __future__ import annotations

import asyncio
import time
import uuid
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from audit_store.events import AuditEvent
from shared.otel_tracer import TracerProtocol

from agent.tool_audit import append_event_async, build_event

if TYPE_CHECKING:
    from agent.context import AgentContext
    from agent.diagnostic_store import DiagnosticStore

# ── Public helpers ──────────────────────────────────────────────────────────────


def format_session_id(session_id: int | None) -> str:
    """Format session_id for audit events, returning empty string when None."""
    return str(session_id) if session_id is not None else ""


# ── AuditEventEmitter class ────────────────────────────────────────────────────


class AuditEventEmitter:
    """Constructs and emits contract events for turn lifecycle boundaries.

    Responsibilities:
      - Build turn_end events with elapsed_ms, token stats, error_kind
      - Append turn_start and turn_end events through the client
      - Format session IDs consistently across audit events

    `turn_id` is the turn, `task_id` is the workflow task (mcpai007 REQ-004, REQ-007):
    the turn id never travels in the task field.
    """

    def __init__(
        self,
        ctx: AgentContext,
        *,
        diagnostic_store: DiagnosticStore | None = None,
        tracer: TracerProtocol | None = None,
        on_turn_start: Callable[[], None] | None = None,
        on_turn_end: Callable[[], None] | None = None,
        on_error: Callable[[Exception], None] | None = None,
        on_first_turn: Callable[[str], Any] | None = None,
    ) -> None:
        """Initialize the audit event emitter."""
        self._ctx = ctx
        self._diagnostic_store = diagnostic_store
        self._tracer = tracer
        self._on_turn_start = on_turn_start
        self._on_turn_end = on_turn_end
        self._on_error = on_error
        self._on_first_turn = on_first_turn

    @staticmethod
    def format_session_id(session_id: int | None) -> str:
        """Format session_id for audit events, returning empty string when None."""
        return str(session_id) if session_id is not None else ""

    async def emit_turn_start(self) -> None:
        """Append a turn_start event through the client (best-effort, counted on refusal)."""
        if self._on_turn_start:
            self._on_turn_start()
        ctx = self._ctx
        ctx.turn.current_turn_id = str(uuid.uuid4())
        await append_event_async(
            ctx,
            build_event(
                ctx,
                "turn_start",
                "ok",
                {"worker_id": self.format_session_id(ctx.session.session_id) or "none"},
            ),
            mandatory=False,
        )

    def build_turn_end_metadata(self, ctx: AgentContext) -> dict[str, str]:
        """Build turn_end metadata (task_id, workflow_id, session_id)."""
        return {
            "task_id": ctx.workflow.current_task_id or "",
            "workflow_id": ctx.workflow.workflow_id or "",
            "session_id": self.format_session_id(ctx.session.session_id),
        }

    def build_turn_end_llm_stats(self, llm: object) -> dict[str, int]:
        """Build turn_end LLM stats fields."""
        return {
            "parse_error_count": getattr(llm, "stat_parse_errors", 0),
            "heartbeat_timeout_count": getattr(llm, "stat_heartbeat_timeouts", 0),
            "reconnect_count": getattr(llm, "stat_reconnects", 0),
        }

    def build_turn_end_event(
        self,
        elapsed_ms: float,
        error_kind: str | None,
        had_partial_text: bool = False,
        was_compensated: bool = False,
    ) -> AuditEvent:
        """Build the turn_end contract event."""
        ctx = self._ctx
        details = {
            "elapsed_ms": elapsed_ms,
            "input_tokens": ctx.stats.stat_input_tokens,
            "output_tokens": ctx.stats.stat_output_tokens,
            **self.build_turn_end_llm_stats(ctx.services_required.llm),
            "partial_completion": had_partial_text,
            "had_partial_text": had_partial_text,
            "was_compensated": was_compensated,
            "error_kind": error_kind,
        }
        return build_event(
            self._ctx,
            "turn_end",
            "error" if error_kind else "ok",
            details,
            context=self.build_turn_end_metadata(ctx),
        )

    async def emit_turn_end(
        self,
        line: str,
        answer: str,
        turn_started_at: float,
        error_kind: str | None,
        had_partial_text: bool = False,
        was_compensated: bool = False,
    ) -> None:
        """Append a turn_end event through the client and clear the current turn ID.

        The record is best-effort: a refusal is counted and reported by the append path and
        never raised, so a Writer outage cannot fail a turn at its close.
        """
        ctx = self._ctx
        elapsed_ms = round((time.perf_counter() - turn_started_at) * 1000, 1)
        try:
            try:
                await append_event_async(
                    ctx,
                    self.build_turn_end_event(
                        elapsed_ms, error_kind, had_partial_text, was_compensated
                    ),
                    mandatory=False,
                )
            except asyncio.CancelledError:
                # The record is still being written; close the turn in the view too.
                if self._on_turn_end:
                    self._on_turn_end()
                raise
            if self._on_turn_end:
                self._on_turn_end()
        finally:
            ctx.turn.current_turn_id = None
