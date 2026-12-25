"""scripts/eventbus/retention.py — Retention engine: participant registry reads,
state-aware purge, replay floor, and the dedicated maintenance task.

Implements ADR-006 Decision Details 18-20 and INV-19/INV-22 (adrr004):
- Participants are the `active` rows of `retention_participants`; a participant
  blocks purge until it acknowledges an Event (`consumer_delivery.acked = 1`)
  or is decommissioned. `consumer_offsets` alone is never acknowledgement
  evidence: `get_resume_position` treats `seq <= offset` Events without an acked
  row as unacknowledged, so an offset would wrongly clear intermediate Events.
- Eligibility is the blocker set only; no age criterion gates a purge
  (`events` carries no EventBus-generated event timestamp, so oldest-retained-age
  stays a documented gap). Candidates are selected oldest-first by `seq`.
- The retained-history bounds are the floor read from `retention_state` and the
  upper bound `MAX(seq)` over the rows still present in `events`.
- One Event is purged per cycle in one transaction, together with its dependent
  `consumer_delivery` and `dlq_outbox` rows, in FK-safe order.
- The task is inert while `retention_enabled` is false and never holds the DB
  lock across the sleep between cycles.

Registration and decommission writes live in `delivery_repo.py` and
`admin_route.py`; this module only reads the registry.
"""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from collections.abc import Callable
from typing import Any

from fastapi import FastAPI
from shared.json_utils import now_iso

from eventbus.db_conn import is_shutting_down
from eventbus.route_helpers import app_get_config, app_get_db, run_with_db_lock

logger = logging.getLogger(__name__)

# retention_state is a single-row table (schema.sql: id CHECK (id = 1)).
_STATE_ID = 1

# Closed value set persisted in retention_state.last_retention_result.
# 'no_eligible_event' means the cycle ran and found nothing purge-eligible;
# health reads it through the blocked-count signal, not as a failure.
RESULT_OK = "ok"
RESULT_NO_ELIGIBLE_EVENT = "no_eligible_event"
RESULT_FAILED = "failed"

# Blockers of one Event `e` (ADR-006 Decision Detail 19): a pending or failed
# dlq_outbox row (incomplete DLQ processing and requeue lineage in flight, judged
# from dlq_at plus dlq_outbox status per AAL-042), or an active participant
# without an acked consumer_delivery row. `dlq_at` on its own is not a blocker: a
# `done` outbox row is the durable generation record and leaves with its Event's
# purge unit (docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md),
# and promote_single writes dlq_at and the outbox row in one transaction, so a
# dlq_at stamp with no outbox row is not a reachable state on an accepted
# database. Legal hold is checked separately and blocks every Event when set.
# Purge selection and the health blocked count both read this one predicate.
_BLOCKER_PREDICATE = """
EXISTS (
    SELECT 1 FROM dlq_outbox o
    WHERE o.event_id = e.event_id AND o.status IN ('pending', 'failed')
)
OR EXISTS (
    SELECT 1 FROM retention_participants p
    WHERE p.status = 'active'
      AND NOT EXISTS (
          SELECT 1 FROM consumer_delivery cd
          WHERE cd.consumer_id = p.consumer_id
            AND cd.event_id = e.event_id
            AND cd.acked = 1
      )
)
"""

# Oldest eligible Event, oldest-first by seq.
_ELIGIBLE_EVENT_SQL = f"""
SELECT event_id, seq FROM events e
WHERE NOT ({_BLOCKER_PREDICATE})
ORDER BY seq ASC
LIMIT 1
"""  # nosec B608 — interpolates a module constant, never input

# Per-Event blocker view for the health blocked-count signal: (blocked, total).
_BLOCKED_COUNT_SQL = f"""
SELECT
    SUM(CASE WHEN {_BLOCKER_PREDICATE} THEN 1 ELSE 0 END),
    COUNT(*)
FROM events e
"""  # nosec B608 — interpolates a module constant, never input


def get_retention_state(conn: sqlite3.Connection) -> dict[str, Any]:
    """Return the persisted retention maintenance state.

    A database that has never run a retention cycle has no `retention_state`
    row; the absent row means floor 0 (no position is expired), legal_hold
    false, and no last result.
    """
    row = conn.execute(
        "SELECT earliest_available_seq, legal_hold, last_retention_result, last_retention_at "
        "FROM retention_state WHERE id = ?",
        (_STATE_ID,),
    ).fetchone()
    if row is None:
        return {
            "earliest_available_seq": 0,
            "legal_hold": False,
            "last_retention_result": None,
            "last_retention_at": None,
        }
    return {
        "earliest_available_seq": int(row["earliest_available_seq"]),
        "legal_hold": bool(row["legal_hold"]),
        "last_retention_result": row["last_retention_result"],
        "last_retention_at": row["last_retention_at"],
    }


def get_earliest_available_seq(conn: sqlite3.Connection) -> int:
    """Return the persisted replay floor (0 when no purge has ever run)."""
    row = conn.execute(
        "SELECT earliest_available_seq FROM retention_state WHERE id = ?",
        (_STATE_ID,),
    ).fetchone()
    return int(row["earliest_available_seq"]) if row else 0


def get_latest_available_seq(conn: sqlite3.Connection) -> int:
    """Return the highest `seq` still in `events` (0 for an empty store).

    The upper bound of the retained history (ADR-006 Decision Detail 19). It is
    read from `events` on the read path, not persisted: the documented no-purge
    state is the same `0` that `get_earliest_available_seq` returns, so an empty
    store and a never-purged store report the same value.
    """
    row = conn.execute("SELECT MAX(seq) AS latest_seq FROM events").fetchone()
    latest = row["latest_seq"] if row else None
    return int(latest) if latest is not None else 0


def get_legal_hold(conn: sqlite3.Connection) -> bool:
    """Return the persisted legal-hold flag (False when no state row exists)."""
    row = conn.execute(
        "SELECT legal_hold FROM retention_state WHERE id = ?",
        (_STATE_ID,),
    ).fetchone()
    return bool(row and row["legal_hold"])


def count_blocked_events(conn: sqlite3.Connection) -> tuple[int, int]:
    """Return (blocked Event count, retained Event count) for the health signal.

    When the legal hold is set every retained Event is blocked; the flag is
    read from the persisted state, not recomputed per Event.
    """
    total_row = conn.execute("SELECT COUNT(*) FROM events").fetchone()
    total = int(total_row[0])
    if total == 0:
        return 0, 0
    if get_legal_hold(conn):
        return total, total
    row = conn.execute(_BLOCKED_COUNT_SQL).fetchone()
    blocked = int(row[0] or 0)
    return blocked, total


def _record_cycle_result(
    conn: sqlite3.Connection,
    status: str,
    earliest_available_seq: int,
    at: str,
) -> None:
    """Upsert the single retention_state row with this cycle's outcome."""
    conn.execute(
        "INSERT INTO retention_state (id, earliest_available_seq, last_retention_result, last_retention_at) "
        "VALUES (?, ?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET "
        "earliest_available_seq = excluded.earliest_available_seq, "
        "last_retention_result = excluded.last_retention_result, "
        "last_retention_at = excluded.last_retention_at",
        (_STATE_ID, earliest_available_seq, status, at),
    )


def _record_cycle_failure(conn: sqlite3.Connection, floor: int, at: str) -> None:
    """Record a failed cycle without moving a stored floor.

    `floor` is used only when no row exists yet: after a failed state read it is
    0, the value an absent row already means.
    """
    conn.execute(
        "INSERT INTO retention_state (id, earliest_available_seq, last_retention_result, last_retention_at) "
        "VALUES (?, ?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET "
        "last_retention_result = excluded.last_retention_result, "
        "last_retention_at = excluded.last_retention_at",
        (_STATE_ID, floor, RESULT_FAILED, at),
    )


def _purge_one_event(
    conn: sqlite3.Connection,
    event_id: str,
    seq: int,
    state: dict[str, Any],
    at: str,
) -> int:
    """Delete one eligible Event with its dependent rows in one transaction.

    Deletion order respects the `dlq_outbox.event_id REFERENCES events` foreign
    key. The floor advances to the deleted seq + 1 only when that seq was the
    current minimum (or no Events remain), so every seq below the floor has
    genuinely been purged. Runs inside the caller's transaction; no commit here.
    """
    conn.execute(
        "DELETE FROM consumer_delivery WHERE event_id = ?",
        (event_id,),
    )
    conn.execute(
        "DELETE FROM dlq_outbox WHERE event_id = ?",
        (event_id,),
    )
    conn.execute(
        "DELETE FROM events WHERE event_id = ?",
        (event_id,),
    )
    min_row = conn.execute("SELECT MIN(seq) FROM events").fetchone()
    new_floor = int(state["earliest_available_seq"])
    if min_row[0] is None or seq + 1 <= int(min_row[0]):
        new_floor = max(new_floor, seq + 1)
    _record_cycle_result(conn, RESULT_OK, new_floor, at)
    return new_floor


def run_retention_cycle(
    conn: sqlite3.Connection,
    clock: Callable[[], str] = now_iso,
) -> dict[str, Any]:
    """Run one retention cycle and return its outcome.

    Selects the oldest eligible Event, purges it in one transaction (with the
    result record), and commits once. A cycle that finds a legal hold or no
    eligible Event records `no_eligible_event` and deletes nothing. Any
    failure rolls the transaction back — no row is ever half-purged — records
    `failed` in a separate transaction, and raises nothing: per-cycle errors
    must not crash the maintenance task.
    """
    floor = 0
    try:
        state = get_retention_state(conn)
        floor = state["earliest_available_seq"]
        at = clock()
        if state["legal_hold"]:
            _record_cycle_result(
                conn, RESULT_NO_ELIGIBLE_EVENT, state["earliest_available_seq"], at
            )
            conn.commit()
            return {"status": RESULT_NO_ELIGIBLE_EVENT, "purged_seq": None}

        row = conn.execute(_ELIGIBLE_EVENT_SQL).fetchone()
        if row is None:
            _record_cycle_result(
                conn, RESULT_NO_ELIGIBLE_EVENT, state["earliest_available_seq"], at
            )
            conn.commit()
            return {"status": RESULT_NO_ELIGIBLE_EVENT, "purged_seq": None}

        new_floor = _purge_one_event(
            conn, str(row["event_id"]), int(row["seq"]), state, at
        )
        conn.commit()
        logger.info(
            "retention: purged event_id=%s seq=%d earliest_available_seq=%d",
            row["event_id"],
            row["seq"],
            new_floor,
        )
        return {"status": RESULT_OK, "purged_seq": int(row["seq"])}
    except sqlite3.Error as exc:
        conn.rollback()
        logger.error("retention: cycle failed: %s", exc)
        try:
            _record_cycle_failure(conn, floor, clock())
            conn.commit()
        except sqlite3.Error:  # noqa: BLE001 — the failure record is best-effort; the cycle error is already logged
            conn.rollback()
        return {"status": RESULT_FAILED, "purged_seq": None}


async def retention_loop(app: FastAPI) -> None:
    """Dedicated retention maintenance task (ADR-006 Decision Detail 20, INV-22).

    A separate task object from the DLQ repair loop and the authorization
    sweep. Inert while `retention_enabled` is false. Each cycle runs inside
    run_with_db_lock (the same lock shutdown serializes behind); the lock is
    never held across the sleep. Cancellation at shutdown propagates like the
    DLQ loop's.
    """
    while True:
        cfg = app_get_config(app)
        if cfg.retention_enabled and not is_shutting_down():
            db = app_get_db(app)
            try:
                await run_with_db_lock(lambda: run_retention_cycle(db))
            except RuntimeError as exc:  # shutdown began while the cycle was queued
                logger.info("retention_loop: stopping: %s", exc)
                break
        await asyncio.sleep(cfg.retention_interval_seconds)
        if is_shutting_down():
            break
