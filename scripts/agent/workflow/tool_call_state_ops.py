#!/usr/bin/env python3
"""scripts/agent/workflow/tool_call_state_ops.py — Tool-call state operations for workflow.sqlite.

Read/write helpers over the ``tool_call_state`` table (toolexec001
). The agent's view of a tool call lives here, written by the executor
path; the durable dedup store stays behind the dispatcher boundary (ADR-008), so these
helpers never touch ``mcp_dedup.sqlite``.

``created_at``/``updated_at`` are REAL epoch seconds, matching the row-06 DDL of the
table (unlike the ISO-8601 TEXT columns of the older workflow tables).
"""

from __future__ import annotations

import logging
import sqlite3
import time
from dataclasses import dataclass
from typing import Protocol

from db.helper import SQLiteHelper
from shared.write_outcome import NO_AUTO_RETRY_OUTCOMES

from agent.workflow.models import (
    TERMINAL_TASK_STATUSES,
    TOOL_CALL_STATES,
    require_vocabulary,
)

logger = logging.getLogger(__name__)


@dataclass
class ToolCallState:
    """Database record for one tool-call lifecycle row."""

    idempotency_key: str
    task_id: str
    tool: str
    # intent vocabulary: pending | dispatch_starting | dispatched | response_received
    # | completed | failed | interrupted | outcome_unknown | reconciliation_required
    state: str
    retry_class: str
    args_hash: str  # canonical argument hash read by replay-directive reconstruction
    created_at: float  # epoch seconds
    updated_at: float  # epoch seconds


class CallStateResolver(Protocol):
    """The seam stale classification consults for an already-dispatched row.

    Implementations read evidence and return a state from the shared mapping table, or
    None when nothing can be established. They never write a tool_call_state row: the
    guarded UPDATE below is the only writer, so a resolver cannot race it.
    """

    def resolve_state(self, row: ToolCallState) -> str | None: ...


def _row_to_state(r: sqlite3.Row) -> ToolCallState:
    row = dict(r)
    return ToolCallState(
        idempotency_key=row["idempotency_key"],
        task_id=row["task_id"],
        tool=row["tool"],
        state=row["state"],
        retry_class=row["retry_class"],
        args_hash=row["args_hash"],
        created_at=float(row["created_at"]),
        updated_at=float(row["updated_at"]),
    )


def record_tool_call(
    db: SQLiteHelper,
    task_id: str,
    idempotency_key: str,
    tool: str,
    retry_class: str,
    args_hash: str,
) -> None:
    """Insert a tool-call row in state 'pending'.

    `args_hash` is the canonical argument hash computed at preparation; the column is
    `NOT NULL` with no default, so this writer is the place it is populated. It is the
    field replay-directive reconstruction matches a reissued call against.

    `idempotency_key` is the opaque uuid7 logical call id from the call's
    execution context — unique by construction, so distinct calls can never
    merge into one row. Re-recording a key that already exists is a no-op
    re-finalize candidate, not a second row: the primary key rejects the insert
    and the caller's dispatch flow reaches this only for new calls, so INSERT
    OR IGNORE keeps the helper safe under a racing writer, and the stored hash
    stays the one written by the first insert. The row's `task_id` does move to the
    given task: a replayed call keeps its original key, and staleness is then judged by
    the task that reissued it.
    """
    now = time.time()
    db.execute(
        "INSERT OR IGNORE INTO tool_call_state"
        " (idempotency_key, task_id, tool, state, retry_class, args_hash,"
        " created_at, updated_at)"
        " VALUES (?, ?, ?, 'pending', ?, ?, ?, ?)",
        (idempotency_key, task_id, tool, retry_class, args_hash, now, now),
    )
    db.execute(
        "UPDATE tool_call_state SET task_id=? WHERE idempotency_key=? AND task_id<>?",
        (task_id, idempotency_key, task_id),
    )
    db.commit()


def finalize_tool_call(db: SQLiteHelper, idempotency_key: str, state: str) -> None:
    """Move a tool-call row to another state in the intent vocabulary, bumping
    updated_at.

    Accepts the intermediate dispatch-stage states (`dispatch_starting`,
    `dispatched`, `response_received`) exactly like the terminal ones — the
    vocabulary check is the only gate.

    Raises:
        ValueError: if `state` is not in the `tool_call_state.state` vocabulary.
    """
    require_vocabulary(state, "tool_call_state.state", TOOL_CALL_STATES)
    db.execute(
        "UPDATE tool_call_state SET state=?, updated_at=? WHERE idempotency_key=?",
        (state, time.time(), idempotency_key),
    )
    db.commit()


# Stale-scan source-state groups (REQ-009, AC-6): rows that never reached the
# wire replay safely as 'interrupted'; rows already dispatched get
# 'outcome_unknown' because their server-side outcome is unknowable.
#
# The no-auto-retry rule is read from the shared vocabulary, not restated here
# (rules/coding.md Shared Constants). The state row stores no outcome (UNK-04, closed
# 2026-12-04), so the enforcement point is the state that already represents an outcome:
# the intersection of NO_AUTO_RETRY_OUTCOMES with TOOL_CALL_STATES. Only `outcome_unknown`
# is representable; `applied_audit_failed` has no state member and its enforcement waits
# for the audit read interface, `NC-004` (open, owned by Plan `auditsql005`). No read path
# is added here: the client stays append-only.
_STALE_REPLAYABLE_STATES = ("pending", "dispatch_starting")
_STALE_OUTCOME_UNKNOWN_STATES = ("dispatched", "response_received")
_NO_AUTO_RETRY_STATES = NO_AUTO_RETRY_OUTCOMES & TOOL_CALL_STATES
_STALE_SCAN_STATES = _STALE_REPLAYABLE_STATES + _STALE_OUTCOME_UNKNOWN_STATES
# Rows of the given task, plus rows of every task sharing its non-empty session id. Turns
# of one session run one at a time, and each turn creates its own task. Binds the current
# task id twice. A NULL session id never equals itself, so it widens nothing.
_SESSION_SCOPE_SQL = (
    "(task_id=? OR task_id IN ("
    "SELECT t.task_id FROM tasks AS t JOIN tasks AS cur ON t.session_id=cur.session_id"
    " WHERE cur.task_id=? AND cur.session_id<>''))"
)
# A row is stale past the timeout, or at once when another, already ended task left it.
_STALE_SCAN_SQL = (
    "SELECT * FROM tool_call_state"  # nosec B608 — the concatenation only emits module-constant SQL and literal ? placeholders; all values bind through the placeholders
    f" WHERE {_SESSION_SCOPE_SQL} AND state IN ("
    + ", ".join("?" for _ in _STALE_SCAN_STATES)
    + ") AND (created_at < ? OR (task_id<>? AND task_id IN ("
    "SELECT task_id FROM tasks WHERE status IN ("
    + ", ".join("?" for _ in TERMINAL_TASK_STATUSES)
    + "))))"
)


def _is_no_auto_retry(state: str) -> bool:
    """True when a row in this state must never be replayed (REQ-004, AC-6).

    This module owns the rule: membership is read from the shared vocabulary through the
    intersection with this state vocabulary and is not restated here, and
    `_without_no_auto_retry` is the only place it is applied to rows.
    """
    return state in _NO_AUTO_RETRY_STATES


def _without_no_auto_retry(states: list[ToolCallState]) -> list[ToolCallState]:
    """Return the rows whose state is not a no-auto-retry outcome (REQ-004).

    Pure seam for the rule this module owns, so a row the SQL cannot produce — a state the
    `interrupted` clause never matches — can still be handed to it.
    """
    return [s for s in states if not _is_no_auto_retry(s.state)]


def _resolved_target(
    resolver: CallStateResolver, row: ToolCallState | None
) -> str | None:
    """Target state for a dispatched row, or None when the row must be left alone.

    A resolver that establishes nothing, or returns a value outside this vocabulary,
    leaves the row at the outcome it would have had without a resolver. `in_progress` is
    a recovery outcome only (mcpdl004 REQ-005): it is not a tool_call_state state, so
    the row stays as it is and is not listed to turn control.
    """
    if row is None:
        return "outcome_unknown"
    try:
        value = resolver.resolve_state(row)
    except Exception as exc:  # noqa: BLE001 — a resolver is optional evidence; its failure must not change a row that was already going to be classified
        logger.warning(
            "event=call_state_resolver label=resolver_failed call=%s error=%s",
            row.idempotency_key[:8],
            type(exc).__name__,
        )
        return "outcome_unknown"
    if value is None:
        return "outcome_unknown"
    if value == "in_progress":
        return None
    if value not in TOOL_CALL_STATES:
        return "outcome_unknown"
    return value


def classify_stale_pending(
    db: SQLiteHelper,
    task_id: str,
    timeout_seconds: float,
    resolver: CallStateResolver | None = None,
) -> list[ToolCallState]:
    """Transition the session's stale tool-call rows by dispatch stage.

    The scan covers the given task and every task of its session. A row is stale once
    it is older than the timeout; a row of another task that already ended is stale at
    once, because nothing can still be writing it.

    Rows still at ``pending``/``dispatch_starting`` (never dispatched) become
    ``interrupted`` — the replayable outcome callers have always seen. Rows at
    ``dispatched``/``response_received`` become ``outcome_unknown``: the request
    may have executed server-side, so automatic replay is forbidden (AC-6).

    With a ``resolver`` (mcpdl004 REQ-005), a dispatched row is asked before the
    decision is made, and the answer it gives replaces ``outcome_unknown`` when
    that answer is a state this vocabulary can store. ``in_progress`` is not a
    stored state, so such a row is left untouched and not listed. Without a
    resolver the behavior is byte-identical to before, and a resolver failure
    never changes a row that would otherwise have become ``outcome_unknown``. No
    resolver re-executes a handler here: it reports what it read.

    Idempotent on re-run: only rows still in the source state listed beside
    them are transitioned, and the transition happens inside the WHERE-guarded
    UPDATE (optimistic-lock style, same discipline as ``recover_stale_attempts``).
    Returns the rows this call transitioned. The re-read after the guarded UPDATE
    returns the persisted row, so a concurrent re-transition or deletion in that
    window is reflected or skipped rather than masked by the intended state. The
    timeout value comes from the caller (the Agent-side ``AgentConfig.pending_timeout_minutes``), not read
    here — this module stays config-free.
    """
    cutoff = time.time() - timeout_seconds
    rows = db.fetchall(
        _STALE_SCAN_SQL,
        (
            task_id,
            task_id,
            *_STALE_SCAN_STATES,
            cutoff,
            task_id,
            *TERMINAL_TASK_STATUSES,
        ),
    )
    if not rows:
        return []
    stale: list[ToolCallState] = []
    now = time.time()
    for row in rows:
        scanned = _row_to_state(row)
        source_state = scanned.state
        target_state: str | None = (
            "interrupted"
            if source_state in _STALE_REPLAYABLE_STATES
            else "outcome_unknown"
        )
        if resolver is not None and source_state in _STALE_OUTCOME_UNKNOWN_STATES:
            target_state = _resolved_target(resolver, scanned)
        if target_state is None:
            continue
        cursor = db.execute(
            "UPDATE tool_call_state SET state=?, updated_at=?"
            " WHERE idempotency_key=? AND state=?",
            (target_state, now, scanned.idempotency_key, source_state),
        )
        if cursor.rowcount == 1:
            state_row = get_tool_call_state(db, scanned.idempotency_key)
            if state_row is not None:
                stale.append(state_row)
    db.commit()
    return stale


def reconstruct_replay_directives(
    db: SQLiteHelper, task_id: str
) -> list[ToolCallState]:
    """Return the session's `interrupted` replayable rows, oldest first.

    These are the rows a replay directive is built from (REQ-004): `interrupted` with
    `retry_class` 'retryable'. Consumption is recorded by the row leaving the
    replayable states, so a restarted process sees no directive for a row the replay
    completed (REQ-006). A row the replay left at `dispatch_starting` is still
    replayable — `classify_stale_pending` re-transitions a stale row in that state to
    `interrupted` (mcpdl001 REQ-009), so it produces a directive again.

    Reads only: `classify_stale_pending` is the only writer of `interrupted`, so this
    query cannot race its guarded UPDATE. It runs at turn entry after that call, so the
    rows it lists are the rows classification just transitioned.

    This module owns the no-auto-replay rule (REQ-004): `_without_no_auto_retry` is the
    only filter, and it reads the rule from the shared vocabulary through
    `_is_no_auto_retry`, so a row whose state is a no-auto-retry outcome is never listed,
    even if a future member makes it reachable here. The engine relies on this filter and
    does not apply the rule again.
    """
    rows = db.fetchall(
        "SELECT * FROM tool_call_state"  # nosec B608 — only a module-constant clause is interpolated; the ids bind through placeholders
        f" WHERE {_SESSION_SCOPE_SQL} AND state='interrupted'"
        " AND retry_class='retryable' ORDER BY created_at ASC",
        (task_id, task_id),
    )
    return _without_no_auto_retry(list(map(_row_to_state, rows)))


def retire_replay_directives(db: SQLiteHelper, call_ids: list[str]) -> int:
    """Move offered rows still `interrupted` to `reconciliation_required`.

    A replay that ran has already left `interrupted`, so only unconsumed offers move.
    The row is kept for operator inspection and is not offered again.
    """
    now = time.time()
    retired = 0
    for call_id in call_ids:
        cursor = db.execute(
            "UPDATE tool_call_state SET state='reconciliation_required', updated_at=?"
            " WHERE idempotency_key=? AND state='interrupted'",
            (now, call_id),
        )
        retired += cursor.rowcount
    db.commit()
    return retired


def get_tool_call_state(db: SQLiteHelper, idempotency_key: str) -> ToolCallState | None:
    """Return one tool-call row by key, or None if absent."""
    row = db.fetchall(
        "SELECT * FROM tool_call_state WHERE idempotency_key=?", (idempotency_key,)
    )
    if not row:
        return None
    return _row_to_state(row[0])
