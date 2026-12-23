#!/usr/bin/env python3
"""scripts/agent/workflow/recovery_ops.py — Startup recovery and event purge for workflow.sqlite.

Operations over an already open ``SQLiteHelper``. Serialization is the caller's job:
``StateStore`` holds its operation lock around each call.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal, NotRequired, TypedDict

from db.helper import SQLiteHelper
from shared.json_utils import format_iso_utc, parse_iso_utc
from shared.json_utils import now_iso as _now

from agent.workflow.models import TERMINAL_TASK_STATUSES
from agent.workflow.task_ops import update_task_status

logger = logging.getLogger(__name__)

# Retention horizon for processed_events rows of terminal tasks (wfaudit001
# the 30-day value is the plan UNK-01 choice, not the dedup default).
_EVENT_RETENTION_SEC = 30 * 24 * 3600


@dataclass(frozen=True)
class RecoveryReport:
    """Classification counts from the last ``recover_stale_attempts()`` run."""

    recovered: int = 0
    still_live: int = 0
    unparseable: int = 0
    tasks_reconciled: int = 0


AttemptClassification = Literal["stale", "live", "unparseable"]


class AttemptEntry(TypedDict):
    """One classification row read from the attempts table.

    Values come from the row as `Any`; the declared types pin the key set the
    startup recovery path reads, not a runtime check.
    """

    attempt_id: str
    task_id: str
    stage_id: str
    started_at: str
    owner_id: str
    lease_expires_at: str | None
    elapsed_sec: NotRequired[float]


class ClassifiedAttempt(AttemptEntry):
    """An `AttemptEntry` plus the classification decision."""

    classification: AttemptClassification


def _classify_running_attempts(db: SQLiteHelper) -> list[ClassifiedAttempt]:
    """Classify every running attempt row as stale, live, or unparseable.

    Staleness is decided from ``lease_expires_at`` when present (expired =
    stale). Lease-less rows stay live: the lease-less legacy age rule was
    removed (adrrev005) and the sole attempts writer always stamps a
    lease. All comparisons use aware UTC datetimes via ``parse_iso_utc`` — no
    host-local time anywhere (AC-2). Unparseable ``started_at`` or
    ``lease_expires_at`` values are logged with the attempt id and raw value
    and classified ``unparseable`` — the row is neither recovered nor silently
    skipped (AC-3).
    """
    rows = db.fetchall(
        "SELECT attempt_id, task_id, stage_id, started_at, owner_id, lease_expires_at "
        "FROM attempts WHERE status='running'"
    )
    now_utc = datetime.now(UTC)
    classified: list[ClassifiedAttempt] = []
    for row in rows:
        attempt_id = row["attempt_id"]
        started_at = row["started_at"]
        lease_expires_at = row["lease_expires_at"]
        entry: AttemptEntry = {
            "attempt_id": attempt_id,
            "task_id": row["task_id"],
            "stage_id": row["stage_id"],
            "started_at": started_at,
            "owner_id": row["owner_id"],
            "lease_expires_at": lease_expires_at,
        }
        try:
            started_dt = parse_iso_utc(started_at)
        except ValueError:
            logger.warning(
                "unparseable workflow attempt timestamp: attempt_id=%s value=%s",
                attempt_id,
                started_at,
            )
            classified.append({**entry, "classification": "unparseable"})
            continue
        entry["elapsed_sec"] = (now_utc - started_dt).total_seconds()
        if lease_expires_at is not None:
            try:
                lease_dt = parse_iso_utc(lease_expires_at)
            except ValueError:
                logger.warning(
                    "unparseable workflow attempt timestamp: attempt_id=%s value=%s",
                    attempt_id,
                    lease_expires_at,
                )
                classified.append({**entry, "classification": "unparseable"})
                continue
            stale = lease_dt < now_utc
        else:
            # adrrev005 no lease means no expiry evidence; the row
            # stays live instead of falling back to a legacy age threshold.
            stale = False
        classified.append({**entry, "classification": "stale" if stale else "live"})
    return classified


def recover_stale_attempts(db: SQLiteHelper) -> RecoveryReport:
    """Mark lease-expired running attempts as failed and reconcile their tasks.

    See ``StateStore.recover_stale_attempts`` for the takeover and reconciliation
    contract.
    """
    classified = _classify_running_attempts(db)
    unparseable = sum(1 for r in classified if r["classification"] == "unparseable")
    still_live = sum(1 for r in classified if r["classification"] == "live")
    stale = [r for r in classified if r["classification"] == "stale"]
    recovered = 0
    reconciled_candidates: set[str] = set()
    for item in stale:
        attempt_id = item["attempt_id"]
        logger.warning(
            "Attempting recovery of stale attempt %s (started_at=%s, elapsed=%.1fs)",
            attempt_id,
            item["started_at"],
            item["elapsed_sec"],
        )
        cursor = db.execute(
            "UPDATE attempts SET status='failed', ended_at=?, error_msg=? "
            "WHERE attempt_id=? AND status='running' AND owner_id IS ? "
            "AND lease_expires_at IS ?",
            (
                _now(),
                "recovered at startup: lease expired",
                attempt_id,
                item["owner_id"],
                item["lease_expires_at"],
            ),
        )
        if cursor.rowcount == 1:
            recovered += 1
            reconciled_candidates.add(item["task_id"])
            # A claimed (orphaned) attempt's stage must be re-executable on
            # resume: clear the whole (task_id, stage_id) event pair in the
            # same transaction as the attempt failover.
            db.execute(
                "DELETE FROM processed_events WHERE task_id=? AND stage_id=?",
                (item["task_id"], item["stage_id"]),
            )
            logger.info("Successfully marked attempt %s as failed", attempt_id)
        else:
            logger.info(
                "Failed to mark attempt %s as failed (already claimed or changed state)",
                attempt_id,
            )

    tasks_reconciled = 0
    if stale:
        # Parent-task reconciliation (wfaudit007): a claimed task
        # whose attempts are now all terminal moves running -> failed in
        # this same transaction. The status check mirrors a guarded UPDATE
        # (only a still-running task is written); tasks with a live
        # attempt are skipped outright.
        for task_id in reconciled_candidates:
            live = db.fetchall(
                "SELECT 1 FROM attempts WHERE task_id=? AND status='running' LIMIT 1",
                (task_id,),
            )
            if live:
                continue
            current = db.fetchall(
                "SELECT status FROM tasks WHERE task_id=?", (task_id,)
            )
            if not current or current[0]["status"] != "running":
                continue
            update_task_status(db, task_id, "failed", commit=False)
            tasks_reconciled += 1
        db.commit()
    logger.info(
        "startup recovery: recovered=%s still_live=%s "
        "unparseable=%s tasks_reconciled=%s",
        recovered,
        still_live,
        unparseable,
        tasks_reconciled,
    )
    return RecoveryReport(
        recovered=recovered,
        still_live=still_live,
        unparseable=unparseable,
        tasks_reconciled=tasks_reconciled,
    )


def purge_finished_workflow_events(db: SQLiteHelper) -> int:
    """Delete ``processed_events`` rows of terminal tasks past the retention horizon.

    Returns the number of deleted rows.
    """
    cutoff = format_iso_utc(datetime.now(UTC) - timedelta(seconds=_EVENT_RETENTION_SEC))
    cursor = db.execute(
        "DELETE FROM processed_events WHERE task_id IN "
        "(SELECT task_id FROM tasks WHERE status IN (?, ?, ?) AND updated_at < ?)",
        (*TERMINAL_TASK_STATUSES, cutoff),
    )
    db.commit()
    deleted = cursor.rowcount
    if deleted:
        logger.info(
            "purge_finished_workflow_events: deleted %s processed_events rows (cutoff=%s)",
            deleted,
            cutoff,
        )
    return deleted
