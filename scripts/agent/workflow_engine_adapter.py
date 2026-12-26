#!/usr/bin/env python3
"""scripts/agent/workflow_engine_adapter.py

Workflow engine integration: task creation, activation/deactivation,
halt handling.
"""

# ADR-014: adapter between the Orchestrator and the WorkflowEngine that owns persistent state
from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from shared.llm_exceptions import LLMTransportError
from shared.store_offload import run_store_call

from agent.conversation_state_manager import ConversationStateManager
from agent.llm_turn_executor import LlmTurnExecutor
from agent.mode_classification import classify_and_inject_mode
from agent.tool_audit import (
    audit_stage_completed,
    audit_workflow_start,
)
from agent.turn_persistence import ConversationPersistenceError
from agent.workflow import (
    StateStore,
    TaskRecord,
    WorkflowEngine,
    WorkflowHaltError,
    WorkflowStageFailure,
    WorkflowTimeoutError,
)

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from agent.context import AgentContext
    from agent.turn_persistence import TurnPersistence
# ── Typed guard errors ───────────────────────────────────────────────────────


@dataclass
class _ExecuteOutcome:
    """The answer, error kind, and partial flag of the latest execute attempt."""

    answer: str = ""
    error_kind: str | None = None
    is_partial: bool = False


async def _no_op_stage() -> str | None:
    """Stage callback for a stage with no work in this adapter."""
    return None


class WorkflowEngineWiringError(Exception):
    """Constructor wiring bug: the adapter was built without a WorkflowEngine."""


# ── Private helpers ───────────────────────────────────────────────────────────


def _status_for_exit(exit_reason: str) -> str | None:
    """Return a status the adapter must write, or None when the engine already wrote it.

    `exit_reason` is one of "not-started" (the engine call was never reached),
    "engine-started" (engine.run raised or is still unwound), "halted", "cancelled" or
    "completed". `None` covers every exit the workflow engine already recorded: the
    engine writes the task status exactly once per turn, so a completed
    exit does not trigger a second write here — the engine already wrote the
    terminal stage failure status itself.
    """
    if exit_reason == "cancelled":
        return "halted"
    return None


# ── WorkflowEngineAdapter class ───────────────────────────────────────────────


class WorkflowEngineAdapter:
    """Wires workflow engine lifecycle around an LLM turn.

    Responsibilities:
      - Create/resume workflow tasks
      - Activate/deactivate workflow state on context
      - Handle halt events
      - Run the workflow engine with plan/execute/verify callbacks

    Engine lifecycle: ``self._workflow_engine`` is the single source of truth for
    engine lifecycle — it is injected once and reused across turns. Do not recreate
    it per-turn; reuse ``self._workflow_engine`` directly.
    """

    def __init__(
        self,
        ctx: AgentContext,
        *,
        state_store: StateStore,
        workflow_engine: WorkflowEngine,
        conversation_manager: ConversationStateManager,
        llm_executor: LlmTurnExecutor,
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        """Initialize the workflow engine adapter."""
        self._ctx = ctx
        self._state_store = state_store
        self._workflow_engine = workflow_engine
        self._conversation_manager = conversation_manager
        self._llm_executor = llm_executor
        self._on_error = on_error

    # ── Private implementation ────────────────────────────────────────────────

    async def execute_turn(
        self,
        line: str,
        turn_started_at: float,
        session_id: str,
        existing_task_id: str | None = None,
        *,
        boundary: TurnPersistence,
    ) -> tuple[str, str | None, bool]:
        """Execute one turn through the workflow engine.

        *boundary* is the turn's persistence boundary: every write the turn makes
        (the user row, a mid-turn compression rewrite, the per-round assistant and
        tool rows, the final answer row) goes through it.
        """
        outcome = _ExecuteOutcome()
        exit_reason: str = "not-started"
        task: TaskRecord | None = None

        try:
            workflow_id, task = await self._start_task(session_id, existing_task_id)
            exit_reason = "engine-started"
            execute_fn = self._execute_stage_fn(
                outcome,
                workflow_id,
                session_id,
                task.task_id,
                turn_started_at,
                boundary=boundary,
            )
            await self._run_turn_entry(
                line,
                self._ctx,
                task,
                _no_op_stage,
                execute_fn,
                # The verify stage is required by the definition loader
                # (_REQUIRED_STAGES in workflow_loader.py); turn-end work lives in the
                # Orchestrator's _execute_turn bracket.
                _no_op_stage,
                boundary=boundary,
            )
            exit_reason = "completed"
        except WorkflowTimeoutError as exc:
            exit_reason = "halted"
            outcome.error_kind = "workflow_timeout"
            self._handle_workflow_halt(exc)
        except WorkflowHaltError as exc:
            exit_reason = "halted"
            outcome.error_kind = "workflow_halted"
            self._handle_workflow_halt(exc)
        except WorkflowStageFailure as exc:
            # Terminal stage failure: the engine already wrote the task status once;
            # restore the outward typed tuple from the error attributes.
            exit_reason = "halted"
            outcome.answer = exc.answer or ""
            outcome.error_kind = exc.error_kind or "llm_failure"
            outcome.is_partial = exc.is_partial
        except asyncio.CancelledError:
            exit_reason = "cancelled"
            raise
        finally:
            # Cancel-boundary write: it stays synchronous so the status row is committed
            # before CancelledError propagates. Offloading here would let the submission be
            # cancelled before the worker started it, which would break the single-writer
            # guarantee the AC-8 pin asserts (flowrev001 owner decision).
            self._record_exit_status(exit_reason, task)
            if exit_reason == "completed":
                self._retire_offered_directives()

        return outcome.answer, outcome.error_kind, outcome.is_partial

    async def _start_task(
        self, session_id: str, existing_task_id: str | None
    ) -> tuple[str, TaskRecord]:
        """Initialize (or resume) the workflow task and activate it."""
        if self._workflow_engine is None:
            raise WorkflowEngineWiringError(
                "WorkflowEngine must be injected via constructor"
            )
        initialized, cancellation = await self._init_workflow_task_settled(
            session_id, existing_task_id
        )
        if cancellation is not None:
            # A task that was initialized before the cancellation is still recorded.
            if initialized is not None:
                self._record_exit_status("cancelled", initialized[1])
            raise cancellation
        assert initialized is not None  # an uncancelled init returns a task or raises
        workflow_id, task = initialized
        self._activate_workflow(self._ctx, task)
        return workflow_id, task

    def _execute_stage_fn(
        self,
        outcome: _ExecuteOutcome,
        workflow_id: str,
        session_id: str,
        task_id: str,
        turn_started_at: float,
        *,
        boundary: TurnPersistence,
    ) -> Callable[[], Awaitable[str | None]]:
        """Return the execute-stage callback, which records its result in *outcome*."""

        async def execute_fn() -> str | None:
            """Run one execute-stage attempt and return its result."""
            # Per-attempt side-effect flag reset: TurnState is not
            # recreated per attempt, so the adapter clears it at attempt start.
            self._ctx.turn.attempt_side_effect = False
            try:
                (
                    outcome.answer,
                    outcome.error_kind,
                    outcome.is_partial,
                ) = await self._run_execute_attempt(
                    workflow_id,
                    session_id,
                    task_id,
                    turn_started_at,
                    boundary=boundary,
                )
            finally:
                # A raising or cancelled stage must still report its side effect.
                self._ctx.turn.turn_side_effect |= self._ctx.turn.attempt_side_effect
            if outcome.error_kind is not None:
                # LLM-level failure results enter the engine as typed stage
                # failures of kind llm_failure (AC-5).
                raise WorkflowStageFailure(
                    f"stage execute failed: {outcome.error_kind}",
                    answer=outcome.answer,
                    error_kind=outcome.error_kind,
                    is_partial=outcome.is_partial,
                )
            return None

        return execute_fn

    async def _run_turn_entry(
        self,
        line: str,
        ctx: AgentContext,
        task: TaskRecord,
        plan_fn: Callable[[], Awaitable[str | None]],
        execute_fn: Callable[[], Awaitable[str | None]],
        verify_fn: Callable[[], Awaitable[str | None]],
        *,
        boundary: TurnPersistence,
    ) -> None:
        """Turn-entry preparation plus the engine run.

        Calls ``_prepare_turn_input``, and reproduces the halt routing: passthrough
        of ``WorkflowHaltError``/``WorkflowTimeoutError``; generic exception -> mark
        the task ``halted`` -> raise ``WorkflowHaltError``.
        """
        try:
            await self._prepare_turn_input(line, ctx, boundary=boundary)
        except WorkflowHaltError, WorkflowTimeoutError:
            raise
        except ConversationPersistenceError:
            # A persistence failure is terminal: keep the best-effort halted
            # write, then re-raise unchanged so the persistence handlers in
            # Orchestrator and the REPL see it instead of a WorkflowHaltError
            # (Decision D-1).
            if task.task_id:
                try:
                    await run_store_call(
                        self._state_store.update_task_status,
                        task.task_id,
                        "halted",
                    )
                except Exception as write_exc:  # noqa: BLE001 — marking the task halted is best-effort; a status-write failure must not replace the propagated ConversationPersistenceError
                    logger.error(
                        "Failed to record halted status for task %s after turn-entry persistence failure: %s",
                        task.task_id,
                        write_exc,
                    )
            raise
        except Exception as prepared_exc:
            # A turn-entry failure must surface exactly as a stage failure
            # does today: mark the task halted and route it through the
            # existing halt handler so on_error receives a WorkflowHaltError
            # — identical end state to a stage halt.
            if task.task_id:
                try:
                    await run_store_call(
                        self._state_store.update_task_status,
                        task.task_id,
                        "halted",
                    )
                except Exception as write_exc:  # noqa: BLE001 — marking the task halted is best-effort; a status-write failure must not replace the routed WorkflowHaltError
                    logger.error(
                        "Failed to record halted status for task %s after turn-entry failure: %s",
                        task.task_id,
                        write_exc,
                    )
            raise WorkflowHaltError(
                f"Turn-entry preparation failed: {prepared_exc}"
            ) from prepared_exc
        await self._workflow_engine.run(task, plan_fn, execute_fn, verify_fn)

    async def _init_workflow_task_settled(
        self, session_id: str, existing_task_id: str | None
    ) -> tuple[tuple[str, TaskRecord] | None, asyncio.CancelledError | None]:
        """Run the offloaded task init to completion, even when the turn is cancelled.

        The row may already exist when a cancellation lands, and only a bound task can
        be marked, so the cancellation is returned to the caller to raise after binding.
        """
        init = asyncio.ensure_future(
            run_store_call(
                self._init_workflow_task,
                self._ctx,
                session_id,
                existing_task_id,
                store=self._state_store,
            )
        )
        try:
            return await asyncio.shield(init), None
        except asyncio.CancelledError as exc:
            cancellation = exc
        while not init.done():
            try:
                # wait() never cancels `init`; a repeated cancel only interrupts the wait.
                await asyncio.wait({init})
            except asyncio.CancelledError:
                continue
        # Event-loop teardown can cancel the init task itself.
        if init.cancelled():
            return None, cancellation
        error = init.exception()
        if error is not None:
            logger.error("Task init failed during a cancelled turn: %s", error)
            return None, cancellation
        return init.result(), cancellation

    def _retire_offered_directives(self) -> None:
        """Stop offering the replay directives of a turn that completed.

        Best-effort: on failure the rows stay `interrupted` and are offered again.
        """
        call_ids = [d.original_call_id for d in self._ctx.turn.replay_directives]
        if not call_ids:
            return
        try:
            self._state_store.retire_replay_directives(call_ids)
        except Exception as exc:  # noqa: BLE001 — retirement is best-effort; failure must not fail a completed turn
            logger.warning(
                "Failed to retire %d replay directives: %s", len(call_ids), exc
            )

    def _record_exit_status(self, exit_reason: str, task: TaskRecord | None) -> None:
        """Best-effort write of the status the adapter owns for this exit.

        Writes nothing when the workflow engine already recorded the outcome.
        """
        intended_status = _status_for_exit(exit_reason)
        if intended_status is None or task is None or not task.task_id:
            return
        try:
            self._state_store.update_task_status(task.task_id, intended_status)
        except Exception as exc:  # noqa: BLE001 — updating task status on engine exit is best-effort; failure must not abort the turn
            logger.error(
                "Failed to update task status for task %s to %s: %s",
                task.task_id,
                intended_status,
                exc,
            )

    def _init_workflow_task(
        self,
        ctx: AgentContext,
        session_id: str,
        existing_task_id: str | None = None,
        *,
        store: StateStore,
    ) -> tuple[str, TaskRecord]:
        """Create a workflow task and audit its start."""
        if existing_task_id is None:
            workflow_id = str(uuid.uuid4())
            # Freshness before the guarded create (Decision D1): the gate in
            # task_ops reads the level this refresh records for `workflow`.
            self._ctx.capacity_monitor.refresh()
            task = store.create_task(
                session_id=session_id,
                turn_number=ctx.stats.stat_turns,
                workflow_version=self._workflow_engine.version,
                workflow_id=workflow_id,
            )
            audit_workflow_start(
                ctx,
                task.task_id,
                self._workflow_engine.version,
                workflow_id=workflow_id,
                session_id=session_id,
            )
        else:
            _fetched = store.get_task_by_id(existing_task_id)
            if _fetched is None:
                raise RuntimeError(f"Task {existing_task_id} not found")
            if _fetched.status == "halted":
                raise RuntimeError(
                    f"Task {existing_task_id} is halted and cannot be automatically resumed"
                )
            task = _fetched
            workflow_id = task.workflow_id or str(uuid.uuid4())
        return workflow_id, task

    def _activate_workflow(self, ctx: AgentContext, task: TaskRecord) -> None:
        """Set workflow state to active."""
        ctx.workflow.current_task_id = task.task_id
        # Producer wiring (plans/20261101-105136_toolstate001 plan.md):
        # tool_runner records tool_call_state through this facade while active.
        ctx.workflow.tool_call_recorder = self._state_store
        ctx.workflow.workflow_id = task.workflow_id
        ctx.workflow.active = True

    def deactivate_workflow(self, ctx: AgentContext) -> None:
        """Reset workflow state after engine completion."""
        ctx.workflow.active = False
        ctx.workflow.current_task_id = None
        ctx.workflow.tool_call_recorder = None
        ctx.workflow.workflow_id = None

    def _handle_workflow_halt(
        self, exc: WorkflowHaltError | WorkflowTimeoutError
    ) -> None:
        """Handle workflow halt event."""
        logger.error("Turn halted by workflow engine: %s", exc)
        if self._on_error:
            self._on_error(exc)

    async def _prepare_turn_input(
        self, line: str, ctx: AgentContext, *, boundary: TurnPersistence
    ) -> None:
        """Run turn-entry input preparation once, before the engine runs.

        Clears the previous turn's ephemeral messages, injects memory, classifies
        the turn mode, and appends the user message. Runs once
        per execute_turn() regardless of execute-stage retries. Called
        from execute_turn(), before engine.run().
        """
        ctx.turn.turn_side_effect = False
        self._conversation_manager.clear_previous_turn_ephemeral_messages()
        await self._conversation_manager.handle_memory_injection(line)
        await classify_and_inject_mode(line, ctx)
        await self._conversation_manager.append_user_message(line, boundary=boundary)

    async def _run_execute_attempt(
        self,
        workflow_id: str,
        session_id: str,
        task_id: str,
        turn_started_at: float,
        *,
        boundary: TurnPersistence,
    ) -> tuple[str, str | None, bool]:
        """Perform one execute-stage attempt; a failed attempt that already
        attempted a side effect is terminal regardless of retry_on (AC-6).

        Groups the per-attempt ``execute_fn`` reset, the attempt body, and the
        AC-6 terminal guard in one visually grouped helper.
        """
        try:
            return await self._run_execute_stage(
                self._ctx,
                workflow_id,
                session_id,
                task_id,
                turn_started_at,
                boundary=boundary,
            )
        except ConversationPersistenceError:
            if self._ctx.turn.attempt_side_effect:
                # The persistence error wins over the side-effect halt: history
                # is already rolled back; warn that a side-effecting tool was
                # attempted (Decision D-2).
                logger.warning(
                    "Execute attempt for task %s failed to persist after a tool "
                    "side effect was attempted; propagating the persistence error",
                    task_id,
                )
            raise
        except Exception as exc:
            if self._ctx.turn.attempt_side_effect:
                # A failed attempt that already attempted a side effect is
                # terminal regardless of retry_on (AC-6).
                raise WorkflowHaltError(
                    "stage execute halted: side effect attempted"
                ) from exc
            raise

    async def _run_execute_stage(
        self,
        ctx: AgentContext,
        workflow_id: str,
        session_id: str,
        task_id: str,
        turn_started_at: float,
        *,
        boundary: TurnPersistence,
    ) -> tuple[str, str | None, bool]:
        """Perform one execute-stage attempt: LLM/tool execution, error and
        partial-answer classification, assistant persistence, and
        audit_stage_completed. Per-attempt only; turn-entry preparation lives in
        _prepare_turn_input. Returns (answer, error_kind, is_partial)
        with the same contract as the removed _process_turn.
        """
        # Turn-entry replay detection (toolexec001 row 08): the engine owns the
        # decision; the adapter carries the control text to the runner and registers
        # the directives on the turn state, where preparation reads them during the
        # same turn (REQ-002). TurnState is not reset between turns, so this
        # assignment is the per-turn reset: a turn with no control starts with none.
        control = self._workflow_engine.build_turn_control_message(task_id)
        ctx.turn.replay_directives = list(control.directives) if control else []
        result = await self._llm_executor.handle_llm_turn(
            ctx.conv.llm_url,
            workflow_id=ctx.workflow.workflow_id or "",
            task_id=ctx.workflow.current_task_id or "",
            stage_id="execute",
            attempt_id=ctx.turn.current_turn_id or "",
            control_message=control.text if control else None,
            boundary=boundary,
        )
        answer = result.answer
        error_kind: str | None = None
        is_partial = False
        if result.action != "continue":
            error_kind = result.error_kind or result.reason or result.action
            if (
                isinstance(result.exception, LLMTransportError)
                and result.exception.partial_text
            ):
                is_partial = True
        else:
            # Persist the final answer through the turn's atomic boundary (SEQ-09)
            # instead of a standalone commit; a later failure compensates it with
            # every other turn write (AC-001, AC-002).
            await boundary.save("assistant", answer)

        elapsed_ms = round((time.perf_counter() - turn_started_at) * 1000, 1)
        await audit_stage_completed(
            ctx,
            task_id,
            "execute",
            elapsed_ms,
            workflow_id=workflow_id,
            session_id=session_id,
        )
        return answer, error_kind, is_partial
