#!/usr/bin/env python3
"""scripts/agent/workflow/state_store.py

CRUD operations and idempotency enforcement for workflow.sqlite.

Cross-thread pattern (flowrev001): the long-lived connection is opened
check_same_thread=False and used sequentially only; every connection
operation is serialized behind one instance lock, so offloaded worker
calls never touch the connection concurrently.
"""

from __future__ import annotations

import logging
import threading
import uuid

from db.config import DbConfig
from db.helper import SQLiteHelper
from shared.capacity_metrics import RevalidationTracker
from shared.json_utils import now_iso as _now

from agent.workflow import (
    attempt_ops,
    recovery_ops,
    tool_call_state_ops,
)
from agent.workflow.models import (
    ArtifactRef,
    AttemptRecord,
    TaskRecord,
)
from agent.workflow.recovery_ops import RecoveryReport
from agent.workflow.task_ops import (
    _scalar_count,
    create_task,
    get_task_by_id,
    get_task_count,
    get_workflow_count,
    update_task_status,
)
from agent.workflow.tool_call_state_ops import CallStateResolver, ToolCallState

logger = logging.getLogger(__name__)


class StateStore:
    """CRUD facade over workflow.sqlite. One instance per workflow engine lifecycle."""

    def __init__(
        self, *, db_config: DbConfig, capacity: RevalidationTracker | None = None
    ) -> None:
        """Initialize the state store by opening the workflow SQLite database in write mode.

        ``capacity`` is the revalidation tracker forwarded to task creation; `None`
        keeps writes ungated, as before.
        """
        self._db_config = db_config
        self._capacity = capacity
        self._db = SQLiteHelper(target="workflow", db_config=self._db_config)
        self._op_lock = threading.Lock()
        self._db.open(write_mode=True, row_factory=True, check_same_thread=False)
        # Test observation seam, not an operator surface: nothing in scripts/ reads
        # it and the summary log line is the operator record.
        self.last_recovery_report = RecoveryReport()

    def close(self) -> None:
        """Close the underlying database connection."""
        self._db.close()

    def interrupt_when(
        self,
        stop: threading.Event | None,
        *,
        check_every: int = 1000,
    ) -> None:
        """Arm or disarm the shutdown interrupt on this store's own connection.

        Settling arms a progress-handler interrupt on each tracked writer before it
        settles and releases it afterwards. This is the store-level capability the
        shutdown coordinator needs: the interrupt is armed on the store's own
        connection, and no caller reaches the connection itself. Pass None to
        remove the handler.
        """
        self._db.interrupt_when(stop, check_every=check_every)

    # ── Task ─────────────────────────────────────────────────────────────────

    def create_task(
        self,
        session_id: str | None,
        turn_number: int | None,
        workflow_version: str,
        workflow_id: str,
    ) -> TaskRecord:
        """Create a new task record, gated on the recorded workflow level."""
        with self._op_lock:
            return create_task(
                self._db,
                session_id,
                turn_number,
                workflow_version,
                workflow_id,
                capacity=self._capacity,
            )

    def update_task_status(self, task_id: str, status: str) -> None:
        """Update the task's status and set updated_at timestamp."""
        with self._op_lock:
            update_task_status(self._db, task_id, status)

    def get_task_by_id(self, task_id: str) -> TaskRecord | None:
        """Return the task record for the given task_id, or None if absent."""
        with self._op_lock:
            return get_task_by_id(self._db, task_id)

    # ── Attempt ───────────────────────────────────────────────────────────────

    def finish_attempt(
        self,
        attempt_id: str,
        status: str,
        error_msg: str | None = None,
        error_kind: str | None = None,
        error_detail: str | None = None,
    ) -> None:
        """Mark an attempt as completed with its final status and optional error details."""
        with self._op_lock:
            attempt_ops.finish_attempt(
                self._db, attempt_id, status, error_msg, error_kind, error_detail
            )

    def begin_stage_if_new(
        self,
        event_id: str,
        task_id: str,
        stage_id: str,
        lease_duration_sec: int,
        workflow_id: str | None = None,
    ) -> AttemptRecord | None:
        """Start an attempt for the event if it has not been processed yet.

        Delegates to attempt_ops.begin_stage_if_new with the store's own
        connection. Returns AttemptRecord if the stage should run, None if the
        event was already processed. begin_immediate handles the transaction;
        no explicit commit here.
        """
        with self._op_lock:
            return attempt_ops.begin_stage_if_new(
                self._db,
                event_id,
                task_id,
                stage_id,
                workflow_id=workflow_id,
                lease_duration_sec=lease_duration_sec,
            )

    # ── Tool-call state (workflow.sqlite tool_call_state table) ──────────────

    def record_tool_call(
        self,
        task_id: str,
        call_id: str,
        tool: str,
        retry_class: str,
        args_hash: str,
    ) -> None:
        """Insert a tool-call row in state 'pending' for the task.

        `call_id` is the opaque uuid7 logical call id (the call's execution
        context `call_id`), unique by construction. `args_hash` is passed through
        unchanged: hash computation belongs to the preparation phase, so the facade
        stores the same value the caller computed.
        """
        with self._op_lock:
            tool_call_state_ops.record_tool_call(
                self._db, task_id, call_id, tool, retry_class, args_hash
            )

    def finalize_tool_call(self, call_id: str, state: str) -> None:
        """Move a tool-call row to another state in the intent vocabulary."""
        with self._op_lock:
            tool_call_state_ops.finalize_tool_call(self._db, call_id, state)

    def classify_stale_pending(
        self,
        task_id: str,
        timeout_seconds: float,
        resolver: CallStateResolver | None = None,
    ) -> list[ToolCallState]:
        """Transition the session's stale tool-call rows by dispatch stage:
        never-dispatched rows become 'interrupted' (replayable), dispatched rows
        become 'outcome_unknown' (never replayed).

        `resolver` (mcpdl004 REQ-005) is the optional call-state reader consulted for a
        dispatched row before its target is decided; pass-through only, so the store
        stays free of control-plane logic. Without it the behavior is unchanged.
        """
        with self._op_lock:
            return tool_call_state_ops.classify_stale_pending(
                self._db, task_id, timeout_seconds, resolver=resolver
            )

    def reconstruct_replay_directives(self, task_id: str) -> list[ToolCallState]:
        """Return the session's `interrupted` replayable rows, oldest first.

        Pass-through only: the facade does not decide what a directive is, it lists
        the persisted rows the engine builds directives from (REQ-006). Read-only, so
        it cannot race the guarded UPDATE in `classify_stale_pending`.
        """
        with self._op_lock:
            return tool_call_state_ops.reconstruct_replay_directives(self._db, task_id)

    def retire_replay_directives(self, call_ids: list[str]) -> int:
        """Move the offered rows still `interrupted` to `reconciliation_required`.

        Returns the number of rows retired, so they are not offered again.
        """
        with self._op_lock:
            return tool_call_state_ops.retire_replay_directives(self._db, call_ids)

    # ── Artifact ─────────────────────────────────────────────────────────────

    def record_artifact(
        self,
        task_id: str,
        stage_id: str,
        uri: str,
        workflow_id: str | None = None,
        attempt_number: int | None = None,
    ) -> ArtifactRef:
        """Insert an artifact reference using the store's own connection.

        The store owns the insert and commits it.
        """
        with self._op_lock:
            artifact_id = str(uuid.uuid4())
            now = _now()
            self._db.execute(
                "INSERT INTO artifacts (artifact_id, task_id, stage_id, uri, created_at, "
                "workflow_id, attempt_number) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (artifact_id, task_id, stage_id, uri, now, workflow_id, attempt_number),
            )
            self._db.commit()
            return ArtifactRef(
                artifact_id=artifact_id,
                task_id=task_id,
                stage_id=stage_id,
                uri=uri,
                created_at=now,
            )

    # ── Diagnostic Queries ───────────────────────────────────────────────

    def _scalar_count(self, sql: str, params: tuple[object, ...]) -> int:
        """Run a `COUNT(*) as cnt`-style query and return the scalar result.

        Delegates to the canonical ``task_ops._scalar_count`` so the workflow
        persistence scalar-count logic has a single definition.
        """
        return _scalar_count(self._db, sql, params)

    def get_task_count(self, session_id: str) -> int:
        """Return the number of tasks associated with a session."""
        with self._op_lock:
            return get_task_count(self._db, session_id)

    def get_workflow_count(self, session_id: str) -> int:
        """Return the number of distinct workflows for a session."""
        with self._op_lock:
            return get_workflow_count(self._db, session_id)

    def get_execute_attempt_count(self, session_id: str) -> int:
        """Return the number of execute-stage attempts for tasks in a session.

        Returns:
            Non-negative integer. Always returns a valid int even if no matching
            rows exist (defaults to 0 via _scalar_count). Never returns None.
        """
        with self._op_lock:
            return self._scalar_count(
                "SELECT COUNT(*) as cnt FROM attempts"
                " WHERE task_id IN (SELECT task_id FROM tasks WHERE session_id=?)"
                " AND stage_id='execute'",
                (session_id,),
            )

    def get_artifact_uris(self, session_id: str) -> list[str]:
        """Return artifact URIs for tasks in a session."""
        with self._op_lock:
            rows = self._db.fetchall(
                "SELECT uri FROM artifacts WHERE task_id IN (SELECT task_id FROM tasks WHERE session_id=?)",
                (session_id,),
            )
            uris = (dict(r) for r in rows)
            return [str(d["uri"]) for d in uris if d.get("uri")]

    # ── Startup Recovery ─────────────────────────────────────────────────────

    def recover_stale_attempts(self) -> int:
        """Mark lease-expired running attempts as failed.

        Always operates on the store's own connection; callers pass no arguments.

        An attempt is stale when its ``lease_expires_at`` is in the past. The
        lease-less legacy age rule was removed (adrrev005): the sole
        attempts writer always stamps a lease, so a lease-less row has no
        expiry evidence and stays live, and legacy databases that carry such
        rows are refused earlier by the workflow fingerprint gate. A live lease
        is never recovered, including by another process (AC-4). This
        method is called once during process initialization before any turn
        processing begins.

        Takeover is a conditional compare-and-swap UPDATE pinned to the exact
        ``owner_id``/``lease_expires_at`` values seen by the classify pass: ``rowcount == 0`` means another recoverer won the race and
        the row is skipped. Every claimed attempt also deletes the
        ``processed_events`` rows of its (``task_id``, ``stage_id``) pair in the
        same transaction, so a resumed stage re-executes instead of being
        permanently skipped. After the loop, every claimed task with
        no remaining live attempt is reconciled from ``running`` to ``failed``
        through the validated ops helper (still one transaction); tasks that
        keep a live-leased or terminal-status attempt are never touched. The
        classification and reconciliation counts are logged in the
        ``startup recovery:`` summary line, which is the operator-visible record
        and is emitted once for every completed pass; ``last_recovery_report`` is
        only a startup-scoped test observation seam, read by tests. The return
        value stays the recovered count.
        """
        with self._op_lock:
            self.last_recovery_report = recovery_ops.recover_stale_attempts(self._db)
            return self.last_recovery_report.recovered

    def purge_finished_workflow_events(self) -> int:
        """Delete ``processed_events`` rows of terminal tasks past the retention horizon.

        Always operates on the store's own connection; callers pass no arguments.

        Startup-only retention purge: tasks whose status is terminal
        (``models.TERMINAL_TASK_STATUSES``) with ``updated_at`` older than
        the retention horizon lose their event rows; running/pending tasks
        and the ``tasks``/``attempts`` rows themselves are never touched. The
        cutoff is computed in the same UTC ISO Z form the tasks table stores,
        so the ``updated_at <`` comparison is same-format lexicographic.
        Returns the number of deleted rows.
        """
        with self._op_lock:
            return recovery_ops.purge_finished_workflow_events(self._db)
