"""scripts/agent/commands/session_title.py — Session title generation logic.

This layer is the sole owner of target capture: it resolves the target with
``current_task_target()``, falling back to the live session when the task was
not created through the first-turn path, and hands the captured value to the
service. A service call without a target is impossible by the service's
signature; the service never decides which session to write.
"""

from __future__ import annotations

import logging
import sqlite3

from audit_store.client import AuditUnavailableError

from agent.bg_task_monitor import current_task_target
from agent.context import AgentContext
from agent.output_port import OutputPort
from agent.services.exceptions import SessionTitleGenerationError
from agent.services.models import SessionTarget
from agent.services.session_title import SessionTitleService
from agent.session_store_repo import (
    SESSION_TITLE_MAX_CHARS,
    UNTITLED_SESSION_PLACEHOLDER,
)
from agent.tool_audit import append_event_async, build_event, count_and_report

logger = logging.getLogger(__name__)

# The failure code for the audited path, taken from the closed vocabulary instead of the
# exception name (`error_type` -> `error_code`, docs/41_db/db_10_audit_store.md Normalization
# map). An exception class name is not a vocabulary member, so `validate_event` would refuse
# it; the name stays in the log line. Only the fallback that persisted is recorded, as before.
_ERROR_CODE_GENERATION = "provider_error"


class SessionTitleGen:
    """Handles session title generation (LLM-based with fallback)."""

    def __init__(self, ctx: AgentContext, out: OutputPort) -> None:
        """Initialize the session title generator with context and output port."""
        self._ctx = ctx
        self._out = out

    @staticmethod
    def _fallback_title(first_input: str) -> str:
        """Return the fallback title: the (truncated) first input or a placeholder."""
        clean_input = first_input.strip() if first_input else ""
        if not clean_input:
            return UNTITLED_SESSION_PLACEHOLDER
        if len(clean_input) > SESSION_TITLE_MAX_CHARS:
            return clean_input[: SESSION_TITLE_MAX_CHARS - 3] + "..."
        return clean_input

    async def _emit_fallback_audit(
        self, target: SessionTarget, error_code: str
    ) -> None:
        """Append the session-title fallback record through the client (Plan row 20).

        Title text and raw failure reasons stay out of the record. `error_code` is the
        closed-vocabulary code for the branch that emitted it, not the exception name: an
        exception name would be refused by `validate_event` (Normalization map,
        docs/41_db/db_10_audit_store.md). The exception name stays in the log line.

        The unavailable state is reported, never skipped. This runs in a background task with
        no caller to deny, so the typed refusal is counted, reported once and surfaced as a
        warning instead of escaping the task.
        """
        ctx = self._ctx
        try:
            await append_event_async(
                ctx,
                build_event(
                    ctx,
                    "privileged_action",
                    "error",
                    {"generation": target.generation},
                    error_code=error_code,
                    context={
                        "session_id": str(target.session_id)
                        if target.session_id
                        else "",
                    },
                ),
            )
        except AuditUnavailableError as exc:
            count_and_report(str(exc), "session_title_fallback", "session_title")
            self._out.write_warning(f"Audit record not written: {exc}")

    async def generate(self, first_input: str) -> None:
        """Generate and persist a session title via LLM (background task).

        The target is captured once here - ``current_task_target()``, falling
        back to the live session when the task was not created through the
        first-turn path - and every write of the flow, the service write and
        the fallback write, is checked against that same captured value.
        Neither logs nor audit carry title text or raw failure reasons.
        """
        session = self._ctx.session
        target = current_task_target() or session.capture_target()
        # A title the session already has, stored or user-entered, is kept.
        if target.session_id is None:
            return
        try:
            if not session.needs_title(target.session_id):
                return
        except sqlite3.Error as e:
            logger.warning(
                "Session title generation skipped: session=%s error=%s",
                target.session_id,
                type(e).__name__,
            )
            return
        session.set_title_pending(True, target.session_id)
        try:
            await SessionTitleService().generate(self._ctx, first_input, target=target)
        except SessionTitleGenerationError as e:
            error_class = type(e.__cause__ or e).__name__
            logger.warning(
                "Session title generation failed, using fallback: "
                "session=%s generation=%s error=%s",
                target.session_id,
                target.generation,
                error_class,
            )
            fallback_title = self._fallback_title(first_input)
            try:
                persisted = session.set_generated_title(fallback_title, target=target)
            except Exception as db_err:  # noqa: BLE001 — a failed fallback write must not escape the background task
                logger.error(
                    "Session title fallback write failed: %s (session=%s)",
                    type(db_err).__name__,
                    target.session_id,
                )
            else:
                if persisted is False:
                    logger.info(
                        "Session title fallback discarded: session %s generation %s "
                        "is not current or already titled",
                        target.session_id,
                        target.generation,
                    )
                else:
                    await self._emit_fallback_audit(target, _ERROR_CODE_GENERATION)
        finally:
            session.set_title_pending(False, target.session_id)
