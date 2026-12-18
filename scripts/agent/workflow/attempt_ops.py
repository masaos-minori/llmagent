#!/usr/bin/env python3
"""scripts/agent/workflow/attempt_ops.py — Attempt operations for workflow.sqlite."""

import os
import secrets
import socket
import uuid
from datetime import timedelta

from db.helper import SQLiteHelper
from shared.json_utils import format_iso_utc, parse_iso_utc
from shared.json_utils import now_iso as _now

from agent.workflow.models import ATTEMPT_STATUSES, AttemptRecord

_owner_id_cache: str | None = None


def get_owner_id() -> str:
    """Return this process's owner identity: hostname-pid-random.

    Built once per process (Plan Design 'Owner identity'). The random suffix
    is required because a bare PID can be reused by a later process, which
    would let a dead owner masquerade as a live one during recovery.
    """
    global _owner_id_cache
    if _owner_id_cache is None:
        _owner_id_cache = f"{socket.gethostname()}-{os.getpid()}-{secrets.token_hex(4)}"
    return _owner_id_cache


def lease_expires_from(started_at: str, lease_duration_sec: int) -> str:
    """Derive the lease deadline from a production timestamp plus a duration.

    The result uses the same ``Z`` format as ``started_at`` so both values
    round-trip through :func:`parse_iso_utc`.
    """
    expires = parse_iso_utc(started_at) + timedelta(seconds=lease_duration_sec)
    return format_iso_utc(expires)


def finish_attempt(
    db: SQLiteHelper,
    attempt_id: str,
    status: str,
    error_msg: str | None = None,
    error_kind: str | None = None,
    error_detail: str | None = None,
) -> None:
    """Mark an attempt as completed with the given status and optional error details.

    Raises:
        ValueError: if `status` is not in the `attempts.status` vocabulary.
    """
    if status not in ATTEMPT_STATUSES:
        raise ValueError(
            f"invalid attempts.status {status!r} (allowed: {sorted(ATTEMPT_STATUSES)})"
        )
    db.execute(
        "UPDATE attempts SET status=?, ended_at=?, error_msg=?, error_kind=?, error_detail=? WHERE attempt_id=?",
        (status, _now(), error_msg, error_kind, error_detail, attempt_id),
    )
    db.commit()


def _validate_lease_duration(lease_duration_sec: int) -> None:
    """Reject a non-positive/non-int lease duration before any DB mutation.

    Rejects None, bool, 0, negatives, floats, and strings. bool is excluded
    explicitly because bool is a subclass of int; a bare isinstance(x, int)
    check would accept True/False.
    """
    if not isinstance(lease_duration_sec, int) or isinstance(lease_duration_sec, bool):
        raise TypeError(
            f"lease_duration_sec must be an int, got {type(lease_duration_sec).__name__}"
        )
    if lease_duration_sec <= 0:
        raise ValueError(
            f"lease_duration_sec must be positive, got {lease_duration_sec!r}"
        )


def is_event_processed(db: SQLiteHelper, event_id: str) -> bool:
    """Check whether an event has already been processed by looking up its ID."""
    rows = db.fetchall("SELECT 1 FROM processed_events WHERE event_id=?", (event_id,))
    return len(rows) > 0


def begin_stage_if_new(
    db: SQLiteHelper,
    event_id: str,
    task_id: str,
    stage_id: str,
    lease_duration_sec: int,
    workflow_id: str | None = None,
) -> AttemptRecord | None:
    """Atomically check event_id and start attempt if new.

    Note: 'processed_events' refers to events that have been STARTED,
    not necessarily completed. An attempt may be in progress when
    processed_events includes its event ID.

    Uses begin_immediate to hold the write lock across the check-then-insert.
    Returns AttemptRecord if the stage should run, None if already processed.
    No explicit commit() is called — begin_immediate handles the transaction.

    With a ``lease_duration_sec``, the attempt row is stamped with this
    process's ``owner_id`` and a ``lease_expires_at`` derived from
    ``started_at`` inside the same transaction. A lease is always required,
    so the row is always stamped with a non-empty owner and a non-null lease.
    """
    # processed_events semantics:
    # - Contains event IDs for attempts that have been STARTED (not necessarily completed)
    # - A running attempt's event ID will be in processed_events even though the attempt
    # is still in progress
    # - Startup recovery marks stale running attempts as failed and deletes the
    # processed_events rows for their (task_id, stage_id) pair, so a resumed
    # stage runs again
    _validate_lease_duration(lease_duration_sec)
    attempt_id = str(uuid.uuid4())
    now = _now()
    owner_id = get_owner_id()
    lease_expires_at = lease_expires_from(now, lease_duration_sec)
    with db.begin_immediate():
        if is_event_processed(db, event_id):
            return None
        # Single-source attempts insert: this begin_immediate() transaction is the
        # only path that writes running attempts rows, stamped with lease columns here.
        db.execute(
            """

            INSERT INTO attempts (attempt_id, task_id, stage_id, status, started_at, owner_id, lease_expires_at)
            VALUES (?, ?, ?, 'running', ?, ?, ?)
            """,
            (attempt_id, task_id, stage_id, now, owner_id, lease_expires_at),
        )
        db.execute(
            """

            INSERT INTO processed_events (event_id, task_id, stage_id, recorded_at, workflow_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            (event_id, task_id, stage_id, now, workflow_id),
        )
    return AttemptRecord(
        attempt_id=attempt_id,
        task_id=task_id,
        stage_id=stage_id,
        status="running",
        started_at=now,
        owner_id=owner_id,
        lease_expires_at=lease_expires_at,
    )
