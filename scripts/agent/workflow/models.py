#!/usr/bin/env python3
"""scripts/agent/workflow/models.py

Dataclasses for the Metadata DB entities and workflow definition schema.
"""

from __future__ import annotations

from dataclasses import dataclass

# Status vocabularies for the workflow state tables, mirroring the CHECK
# constraints in the DDL (db/schema_sql.py). The writers in task_ops,
# attempt_ops, and tool_call_state_ops validate through require_vocabulary()
# below before writing; tests/db/test_create_schema.py pins the DDL to these sets.
# tasks.status
TASK_STATUSES = frozenset({"pending", "running", "completed", "failed", "halted"})
# Statuses a task never leaves; a tuple because SQL placeholders need an order.
TERMINAL_TASK_STATUSES = ("completed", "failed", "halted")
# Retry kinds a failed attempt is classified as (attempts.error_kind), and the
# values retry_policy.retry_on accepts; a tuple because the loader's text lists them.
RETRY_KIND_EXCEPTION = "exception"
RETRY_KIND_TIMEOUT = "timeout"
RETRY_KIND_LLM_FAILURE = "llm_failure"
RETRY_KINDS = (RETRY_KIND_EXCEPTION, RETRY_KIND_TIMEOUT, RETRY_KIND_LLM_FAILURE)
# attempts.status
ATTEMPT_STATUSES = frozenset({"running", "completed", "failed"})
# tool_call_state.state — the dispatch-intent vocabulary. Never-dispatched rows
# expire to `interrupted` (replayable); rows that reached a dispatch-stage state
# (`dispatch_starting`, `dispatched`, `response_received`) expire to
# `outcome_unknown` — terminal and never replayed (AC-6).
# `reconciliation_required` is written by `retire_replay_directives`
# (`tool_call_state_ops`) for an offered replay that was not consumed.
# A refused dispatch ends in the existing terminal state `failed`; no member is added
# (Plan `auditsql004`, `UNK-03` closed 2026-12-04).
TOOL_CALL_STATES = frozenset(
    {
        "pending",
        "dispatch_starting",
        "dispatched",
        "response_received",
        "completed",
        "failed",
        "interrupted",
        "outcome_unknown",
        "reconciliation_required",
    }
)


def require_vocabulary(value: str, column: str, allowed: frozenset[str]) -> str:
    """Return ``value`` when it is in the ``allowed`` vocabulary for ``column``.

    The three writers share this guard so the rejection message has one spelling.

    Raises:
        ValueError: if ``value`` is not in ``allowed``.
    """
    if value not in allowed:
        raise ValueError(f"invalid {column} {value!r} (allowed: {sorted(allowed)})")
    return value


@dataclass
class TaskRecord:
    """Database record for a workflow task execution."""

    task_id: str
    session_id: str | None
    turn_number: int | None
    workflow_version: str
    status: str  # pending | running | completed | failed | halted
    task_nonce: str
    created_at: str  # ISO-8601
    updated_at: str  # ISO-8601
    workflow_id: str = ""


@dataclass
class AttemptRecord:
    """Database record for a single stage attempt within a task.

    Represents the full attempts row. ``owner_id`` and ``lease_expires_at`` are
    required and always populated for a running attempt.
    """

    attempt_id: str
    task_id: str
    stage_id: str
    status: str  # running | completed | failed
    started_at: str  # ISO-8601
    owner_id: str
    lease_expires_at: str
    ended_at: str | None = None
    error_msg: str | None = None


@dataclass
class ArtifactRef:
    """Reference to an artifact produced by a stage execution."""

    artifact_id: str
    task_id: str
    stage_id: str
    uri: str
    created_at: str  # ISO-8601


@dataclass
class StageDefinition:
    """A single stage in a workflow definition."""

    id: str
    timeout_sec: int
    retryable: bool


@dataclass
class RetryPolicy:
    """Retry policy configuration for a workflow.

    retry_on holds members of RETRY_KINDS.
    """

    max_attempts: int
    retry_wait_sec: int
    retry_on: tuple[str, ...]


@dataclass
class WorkflowDef:
    """Workflow definition with stages and retry configuration."""

    name: str
    version: str
    stages: list[StageDefinition]
    retry_policy: RetryPolicy

    def __post_init__(self) -> None:
        """Reject a definition with no stages."""
        if not self.stages:
            raise ValueError("WorkflowDef requires at least one stage")

    def get_stage(self, stage_id: str) -> StageDefinition | None:
        """Return the StageDefinition for the given id, or None."""
        return next((s for s in self.stages if s.id == stage_id), None)
