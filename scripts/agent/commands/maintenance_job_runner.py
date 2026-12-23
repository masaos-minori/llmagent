#!/usr/bin/env python3
"""scripts/agent/commands/maintenance_job_runner.py — Recorded maintenance runs.

Run one maintenance operation as a recorded job: register, approve, run, report.
The session commands supply the operation; the job record is the message.
"""

from __future__ import annotations

import asyncio
import shutil
import threading
from collections.abc import Callable
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from agent.output_port import OutputPort
from agent.repl_input_controller import (
    InputBusyError,
    InputOutcome,
    InputRequest,
    PromptKind,
    get_input_controller,
)
from agent.services.maintenance_jobs import (
    ApprovalLevel,
    JobConflictError,
    JobState,
    MaintenanceJob,
    StoreTarget,
    profile_for,
)

if TYPE_CHECKING:
    from agent.context import AgentContext


class MaintenanceJobRunner:
    """Register, approve, run, and report one maintenance job."""

    def __init__(self, ctx: AgentContext, out: OutputPort) -> None:
        """Bind the context whose job registry records the runs, and the output port."""
        self._ctx = ctx
        self._out = out

    async def run(
        self,
        operation: str,
        store: StoreTarget,
        run: Callable[[threading.Event | None], object],
    ) -> None:
        """Record one maintenance run: register, approve, run, report, in that order.

        A second write job against a store that already has a running writer is
        refused naming the running job id, not queued (REQ-001). The run enters the
        controller job state, so Ctrl-C requests this job's own cancellation: a
        cooperative run stops at its next progress callback, a `not_cancelable` run
        states the registry's refusal and continues. An awaiter cancelled before the
        worker finished still ends as `outcome_unknown` (REQ-002, REQ-004).
        """
        registry = self._ctx.services_required.job_registry
        profile = profile_for(operation)
        guard = (
            self._free_space_guard
            if profile.approval_level is ApprovalLevel.GUARD
            else None
        )
        try:
            job = registry.register(
                operation=operation,
                store=store,
                session_target=self._job_session_target(),
                precondition=guard,
            )
        except JobConflictError as exc:
            self._out.write_error(f"job refused: {exc}")
            return
        approved = (
            profile.approval_level is ApprovalLevel.NONE
            or await self._confirm_for_job(job, self._out)
        )
        decision = registry.authorize(job, confirmed=approved)
        if not decision.approved:
            self._out.write_error(f"job {job.job_id}: {decision.detail}")
            return
        registry.start(job)

        def cancel_running_job() -> None:
            """Ask this job to stop; a refusal reads as the `/jobs cancel` refusal."""
            result = registry.cancel(job.job_id)
            if not result.interrupted:
                self._out.write_error(f"job {result.job_id}: {result.reason}")

        controller = get_input_controller()
        controller.begin_job(cancel_running_job)
        try:
            outcome = await asyncio.to_thread(run, job.stop_event)
        except asyncio.CancelledError:
            registry.mark_outcome_unknown(job)
            raise
        except Exception as exc:
            registry.finish(
                job, outcome=str(exc), verified=False, state=JobState.FAILED
            )
            raise
        finally:
            controller.end_job()
        state = (
            JobState.CANCELLED
            if getattr(outcome, "interrupted", False)
            else JobState.COMPLETED
        )
        registry.finish(
            job,
            outcome="",
            verified=bool(getattr(outcome, "verified", False)),
            state=state,
        )
        self._report_job(job, outcome)

    def _job_session_target(self) -> str:
        """Return the live session identity the job is attributed to (REQ-001)."""
        target = self._ctx.session.capture_target()
        return f"{target.session_id}:{target.generation}"

    def _free_space_guard(self) -> bool:
        """Guard precondition for VACUUM: free space must cover twice the DB file."""
        db_path = Path(self._ctx.cfg.db.session_db_path)
        try:
            return shutil.disk_usage(db_path.parent).free >= 2 * db_path.stat().st_size
        except OSError:
            return False

    async def _confirm_for_job(self, job: MaintenanceJob, out: OutputPort) -> bool:
        """Ask one approval for a run through the request-bound input controller.

        The approval is bound to this run because the operation id is the job id: a
        confirmation obtained for another run is not accepted (REQ-003).
        """
        request = InputRequest(
            PromptKind.NORMAL,
            f"Approve {job.operation} on {job.store} (job {job.job_id})? [y/N] ",
            operation_id=job.job_id,
            destructive=True,
        )
        try:
            result = await get_input_controller().submit(request)
        except InputBusyError:
            out.write("  [approval] Input is busy; approval refused")
            return False
        if result.outcome is not InputOutcome.COMPLETED:
            return False
        return result.text.strip().lower() in {"y", "yes"}

    def _report_job(self, job: MaintenanceJob, result: object) -> None:
        """Emit the job id and its terminal state, then the values the result measured.

        A stopped run is reported as `cancelled`, never as success (REQ-004).
        """
        self._out.write(f"  job {job.job_id} {job.state}")
        if not is_dataclass(result) or isinstance(result, type):
            return
        pairs = [
            (name, str(value))
            for name, value in asdict(result).items()
            if name not in ("verified", "interrupted")
        ]
        if pairs:
            self._out.write_kv(pairs)
