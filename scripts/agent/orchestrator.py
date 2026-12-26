#!/usr/bin/env python3
"""scripts/agent/orchestrator.py

Turn-level orchestration facade.

Composes the extracted concern classes (see
`issues/done/20260829-080923_refactor_001_orchestrator_separation.md`):
  workflow_engine_adapter.py    — WorkflowEngineAdapter (workflow engine integration)
  bg_task_monitor.py            — BgTaskMonitor (background task failure tracking)
  llm_turn_executor.py          — LlmTurnExecutor (LLM streaming and result processing)
  audit_event_emitter.py        — AuditEventEmitter (audit event construction)
  conversation_state_manager.py — ConversationStateManager (conversation history manipulation)

A workflow definition that cannot be loaded is a fatal construction error: there
is no fallback mode (ADR-001 Decision 4, ADR-004 INV-03).

ADR-014: Orchestrator arbitrates processing within a single turn; it delegates
persistent task state, stage transitions, and retries to
WorkflowEngine, and delegates the LLM/tool-call loop to LlmTurnExecutor.
"""

# ADR-014: Orchestrator arbitrates processing within a turn and does not decide persistent state
from __future__ import annotations

import time
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from audit_store.client import AuditUnavailableError
from shared.logger import AGENT_LOG_PATH, Logger
from shared.otel_tracer import TracerProtocol

from agent.audit_event_emitter import AuditEventEmitter, format_session_id
from agent.bg_task_monitor import BG_FAILURE_THRESHOLD, BgTaskMonitor
from agent.context import AgentContext
from agent.conversation_state_manager import ConversationStateManager
from agent.diagnostic_store import DiagnosticStore
from agent.llm_turn_executor import LlmTurnExecutor
from agent.mcp_call_recovery import McpCallRecoveryService
from agent.services.session_restore import repair_orphan_tool_calls
from agent.turn_persistence import ConversationPersistenceError
from agent.turn_result import ERROR_KIND_CONTEXT_BUDGET_EXCEEDED
from agent.workflow import (
    StateStore,
    WorkflowDef,
    WorkflowEngine,
    WorkflowLoader,
    WorkflowLoadError,
)
from agent.workflow.workflow_loader import WORKFLOWS_DIR
from agent.workflow_engine_adapter import WorkflowEngineAdapter

if TYPE_CHECKING:
    from agent.turn_persistence import TurnPersistence

__all__ = ["BG_FAILURE_THRESHOLD", "Orchestrator"]

logger = Logger(__name__, AGENT_LOG_PATH)


class Orchestrator:
    """Turn-level coordinator: compression -> LLM loop -> tool dispatch.

    Receives AgentContext (shared state) at construction. All terminal output
    and side effects are routed via optional callbacks so this class has no
    direct I/O dependency.

    A thin composition facade over the extracted concern classes (see module
    docstring) — this class only wires them together and arbitrates a turn.
    """

    def __init__(
        self,
        ctx: AgentContext,
        *,
        on_turn_start: Callable[[], None] | None = None,
        on_turn_end: Callable[[], None] | None = None,
        on_error: Callable[[Exception], None] | None = None,
        on_first_turn: Callable[[str], Any] | None = None,
        on_llm_wait_start: Callable[[str], Any] | None = None,
        on_llm_wait_end: Callable[[], None] | None = None,
        tracer: TracerProtocol | None = None,
        workflow_engine: WorkflowEngine | None = None,
    ):
        self._ctx = ctx
        self._on_error = on_error
        self._diagnostic_store = DiagnosticStore(
            diagnostics_cfg=ctx.cfg.diagnostics, db_config=ctx.cfg.db
        )
        ctx.diagnostics = self._diagnostic_store
        self._state_store = StateStore(
            db_config=ctx.cfg.db, capacity=ctx.capacity_monitor.tracker
        )
        self._state_store.recover_stale_attempts()
        self._state_store.purge_finished_workflow_events()

        # ── Component initialization (new constructor signatures) ────────────
        self._bg_task_monitor = BgTaskMonitor(
            tasks=ctx.turn.background_tasks,
            on_error=self._on_error,
        )
        self._audit_emitter = AuditEventEmitter(
            ctx,
            on_turn_start=on_turn_start,
            on_turn_end=on_turn_end,
        )
        self._conversation_manager = ConversationStateManager(
            ctx,
            tasks=ctx.turn.background_tasks,
            on_discard=self._on_discard,
            on_first_turn=on_first_turn,
        )
        self._llm_executor = LlmTurnExecutor(
            ctx,
            tracer=tracer,
            on_error=on_error,
            on_llm_wait_start=on_llm_wait_start,
            on_llm_wait_end=on_llm_wait_end,
        )
        try:
            self._workflow_def: WorkflowDef = WorkflowLoader().load()
        except (WorkflowLoadError, FileNotFoundError) as exc:
            raise RuntimeError(
                f"Workflow definition failed to load "
                f"({WORKFLOWS_DIR / 'default.json'}): {exc}"
            ) from exc

        engine = (
            workflow_engine
            if workflow_engine is not None
            else self._build_workflow_engine(tracer)
        )
        self._workflow_adapter = WorkflowEngineAdapter(
            ctx,
            state_store=self._state_store,
            workflow_engine=engine,
            conversation_manager=self._conversation_manager,
            llm_executor=self._llm_executor,
            on_error=on_error,
        )

    def _build_workflow_engine(self, tracer: TracerProtocol | None) -> WorkflowEngine:
        """Build the default workflow engine over the loaded definition."""

        def server_for_tool(tool_name: str) -> str | None:
            # Services and the tool registry may not be wired yet at construction, so the
            # lookup is lazy and answers None when nothing can (mcpdl004 REQ-005).
            services = self._ctx.services
            registry = services.runtime_tools if services is not None else None
            return registry.resolve(tool_name) if registry is not None else None

        return WorkflowEngine(
            self._workflow_def,
            self._state_store,
            pending_timeout_minutes=self._ctx.cfg.pending_timeout_minutes,
            tracer=tracer,
            call_state_resolver=McpCallRecoveryService(
                self._ctx.cfg.mcp.mcp_servers, server_for_tool
            ),
        )

    # ── Public entry point ────────────────────────────────────────────────────

    async def handle_turn(self, line: str) -> None:
        await self._execute_turn(line)

    async def _execute_turn(self, line: str) -> None:
        answer: str = ""
        error_kind: str | None = None
        had_partial_text: bool = False
        was_compensated: bool = False
        turn_started_at = time.perf_counter()
        boundary: TurnPersistence | None = None
        try:
            await self._audit_emitter.emit_turn_start()
            boundary = await self._ctx.session.turn_boundary(self._ctx.conv)
            (
                answer,
                error_kind,
                returned_is_partial,
            ) = await self._workflow_adapter.execute_turn(
                line,
                turn_started_at,
                format_session_id(self._ctx.session.session_id),
                boundary=boundary,
            )
            had_partial_text = returned_is_partial
            if (
                error_kind == ERROR_KIND_CONTEXT_BUDGET_EXCEEDED
                and not self._ctx.turn.turn_side_effect
            ):
                # A refused turn left in history is re-sent by every later turn and
                # keeps the payload over budget. A turn that ran a side-effecting
                # tool is kept, because its rows are the record of that effect.
                was_compensated = bool(await boundary.rollback_partial_turn())
        except ConversationPersistenceError:
            # boundary.fail_from_error() already compensated (deleted the turn's
            # partial DB rows) and restored history to its turn-start snapshot; the
            # narrow branch records a distinct error_kind so the REPL surfaces a
            # dedicated message. Nothing was persisted, so both signals stay
            # False. Re-raise so the failure is observable end-to-end.
            error_kind = "persistence"
            had_partial_text = False
            was_compensated = False
            raise
        except BaseException as exc:
            error_kind = exc.__class__.__name__
            if boundary is not None:
                # Partial text reaches the audit only through the adapter's typed
                # returned_is_partial; an escaping exception carries none.
                had_partial_text = False
                if self._ctx.turn.turn_side_effect:
                    # The turn's rows are the only record of the effect, so they
                    # are kept. A cancel before the tool round leaves its calls
                    # unanswered in live history; pair them as load repair does.
                    await self._pair_unanswered_tool_calls()
                else:
                    was_compensated = bool(await boundary.rollback_partial_turn())
            raise
        finally:
            try:
                await self._audit_emitter.emit_turn_end(
                    line,
                    answer,
                    turn_started_at,
                    error_kind,
                    had_partial_text,
                    was_compensated,
                )
            except AuditUnavailableError as exc:
                # REQ-011, AC-11: the audit failure is reported, never swallowed. It is not
                # re-raised here because the turn's own exception is what the caller must see;
                # the caller-visible report is the warning route the orchestrator already has.
                logger.warning("turn_end audit refused: %s", exc)
                if self._on_error is not None:
                    self._on_error(exc)
            finally:
                self._workflow_adapter.deactivate_workflow(self._ctx)

    async def _pair_unanswered_tool_calls(self) -> None:
        """Answer any unanswered tool call in live history (memory only)."""
        history = self._ctx.conv.history
        repaired = repair_orphan_tool_calls(history, self._ctx.session.session_id or 0)
        if len(repaired) != len(history):
            await self._ctx.conv.restore_messages(repaired)

    def workflow_status(self) -> dict[str, str]:
        """Return the current workflow tracking status.

        "running" while a workflow task executes within a turn, "enabled"
        otherwise. A definition is always loaded once this object exists:
        __init__ raises RuntimeError when it fails to load.
        """
        if self._ctx.workflow.active:
            return {"tracking": "running"}
        return {"tracking": "enabled"}

    @property
    def state_store(self) -> StateStore:
        """Return the workflow StateStore this orchestrator owns.

        The shutdown coordinator must interrupt the store's open write connection
        while settling writers, and the store is otherwise private to the
        orchestrator. Read-only access: the store is never replaced after __init__.
        """
        return self._state_store

    def close(self) -> None:
        """Close the workflow StateStore. Called once by the shutdown coordinator hook."""
        self._state_store.close()

    def _on_discard(self, task):
        self._bg_task_monitor.on_task_done(task)
