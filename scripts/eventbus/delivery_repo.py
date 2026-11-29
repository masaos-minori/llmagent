"""scripts/eventbus/delivery_repo.py — Delivery repository: ack/nack semantics and per-consumer delivery state."""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from typing import Literal

logger = logging.getLogger(__name__)

# Shared column constants
from eventbus._constants import (  # noqa: PLC0415 — deferred import avoids a circular import with eventbus._constants
    _COL_CONSUMER_DELIVERY_FAILURE_COUNT,
    _COL_CONSUMER_LAST_NACK_ATTEMPT,
    _COL_DLQ_AT,
    _COL_EVENT_ID,
)


@dataclass(frozen=True)
class NackResult:
    """Return value for nack_event().

    status: Literal["ok", "not_found", "invalid_state"] — "ok" when the NACK was
      recorded (or an idempotent repeat of the same attempt); "not_found" when the
      event does not exist; "invalid_state" when the event is already DLQ'd or
      already ACKed by this consumer.
    consumer_failure_count: int | None — per-consumer failure count for "ok"
      results, None for "not_found" / "invalid_state".
    """

    status: Literal["ok", "not_found", "invalid_state"]
    consumer_failure_count: int | None = None


def nack_event(
    conn: sqlite3.Connection,
    event_id: str,
    consumer_id: str,
    last_nack_attempt: str | None = None,  # idempotency key for NACK
) -> NackResult:
    """Record a per-consumer NACK failure for an event.

    consumer_id is required and must be a non-empty string; an empty value raises
    ValueError before any query. The consumer's failure count is incremented and
    its last NACK attempt marker is stored. The per-consumer count is the only
    failure counter; the events table carries none.

    Nothing is recorded if the event is already DLQ'd (has dlq_at) or if that
    consumer has already ACKed the event — attempting to do so would corrupt state.
    NACK is idempotent per delivery attempt: if the same consumer has already
    NACKed this event for the same attempt ID (last_nack_attempt matches), the
    count is not incremented again.

    Returns NackResult with:
      - status: "ok" when the NACK was recorded (or an idempotent repeat of the
        same attempt); "not_found" when the event does not exist;
        "invalid_state" when the event is already DLQ'd or already ACKed by this
        consumer.
      - consumer_failure_count: per-consumer count for "ok" results, None for
        "not_found" / "invalid_state".
    """
    if not consumer_id:
        raise ValueError("consumer_id must be a non-empty string")
    try:
        # Check if event exists and is not DLQ'd
        existing = conn.execute(
            f"SELECT {_COL_DLQ_AT} FROM events WHERE {_COL_EVENT_ID} = ?",  # nosec B608 — column names are module-level constants, values parameterized
            (event_id,),
        ).fetchone()
        if not existing:
            return NackResult("not_found")
        if existing[_COL_DLQ_AT] is not None:
            return NackResult("invalid_state")

        # Per-consumer ACK guard: reject NACK if this consumer already ACKed
        acked = conn.execute(
            "SELECT 1 FROM consumer_delivery "
            "WHERE consumer_id = ? AND event_id = ? AND acked = 1",
            (consumer_id, event_id),
        ).fetchone()
        if acked:
            return NackResult("invalid_state")

        # NACK idempotency: skip if same consumer already NACKed this attempt
        last_attempt = conn.execute(
            f"SELECT {_COL_CONSUMER_LAST_NACK_ATTEMPT} FROM consumer_delivery "  # nosec B608 — column names are module-level constants, values parameterized
            f"WHERE consumer_id = ? AND event_id = ?",
            (consumer_id, event_id),
        ).fetchone()
        if (
            last_attempt
            and last_attempt[_COL_CONSUMER_LAST_NACK_ATTEMPT] == last_nack_attempt
        ):
            # Idempotent: return current counts without incrementing
            consumer_row = conn.execute(
                f"SELECT {_COL_CONSUMER_DELIVERY_FAILURE_COUNT} FROM consumer_delivery "  # nosec B608 — column names are module-level constants, values parameterized
                f"WHERE consumer_id = ? AND event_id = ?",
                (consumer_id, event_id),
            ).fetchone()
            if consumer_row:
                return NackResult(
                    "ok",
                    consumer_failure_count=int(
                        consumer_row[_COL_CONSUMER_DELIVERY_FAILURE_COUNT]
                    ),
                )
            return NackResult("not_found")

        # Per-consumer model: only the per-consumer failure counter is authoritative for
        # DLQ promotion (ADR-006 INV-13); there is no events-level failure counter under
        # this model.
        conn.execute(
            f"INSERT INTO consumer_delivery (consumer_id, event_id, {_COL_CONSUMER_DELIVERY_FAILURE_COUNT}, {_COL_CONSUMER_LAST_NACK_ATTEMPT}) "  # nosec B608 — column names are module-level constants, values parameterized
            f"VALUES (?, ?, 1, ?) "
            f"ON CONFLICT(consumer_id, event_id) DO UPDATE SET "
            f"{_COL_CONSUMER_DELIVERY_FAILURE_COUNT} = {_COL_CONSUMER_DELIVERY_FAILURE_COUNT} + 1, "
            f"{_COL_CONSUMER_LAST_NACK_ATTEMPT} = excluded.{_COL_CONSUMER_LAST_NACK_ATTEMPT}",
            (consumer_id, event_id, last_nack_attempt),
        )

        conn.commit()

        # Read back the per-consumer count
        consumer_row = conn.execute(
            f"SELECT {_COL_CONSUMER_DELIVERY_FAILURE_COUNT} FROM consumer_delivery "  # nosec B608 — column names are module-level constants, values parameterized
            f"WHERE consumer_id = ? AND event_id = ?",
            (consumer_id, event_id),
        ).fetchone()
        if consumer_row:
            return NackResult(
                "ok",
                consumer_failure_count=int(
                    consumer_row[_COL_CONSUMER_DELIVERY_FAILURE_COUNT]
                ),
            )
        return NackResult("not_found")
    except Exception:
        conn.rollback()
        raise


def ack_event_for_consumer(
    conn: sqlite3.Connection,
    event_id: str,
    consumer_id: str,
    now: str,
) -> tuple[bool, bool, int | None]:
    """Acknowledge an event for a specific consumer atomically.

    Performs the per-consumer delivery-state UPSERT and the per-consumer
    offset advancement in a single SQLite transaction. Commits once at the
    end (or rolls back on exception).

    Returns (found, newly_acked, seq):
      - (True, True, seq)  = event found, newly acked by this consumer
      - (True, False, seq) = event found but already acked by this consumer
      - (True, False, None) = event found but already in the DLQ; nothing is
        written (the caller rejects the ACK)
      - (False, False, None) = event not found

    Args:
        conn: SQLite connection (must be the shared eventbus connection).
        event_id: Event identifier.
        consumer_id: Non-empty consumer identifier.
        now: ISO-8601 UTC timestamp string.

    Raises:
        sqlite3.Error: If the transaction fails to commit or roll back.
    """
    assert consumer_id, "consumer_id must be non-empty"  # nosec B101 — contract invariant; caller validates before calling
    newly_acked = False
    seq: int | None = None

    try:
        # Verify event existence BEFORE writing consumer_delivery
        # This prevents orphan rows in consumer_delivery for nonexistent events
        event_exists = conn.execute(
            f"SELECT 1 FROM events WHERE {_COL_EVENT_ID} = ?",  # nosec B608 — column names are module-level constants, values parameterized
            (event_id,),
        ).fetchone()
        if not event_exists:
            return False, False, None

        # Reject ACK for DLQ events
        dlq_row = conn.execute(
            f"SELECT {_COL_DLQ_AT} FROM events WHERE {_COL_EVENT_ID} = ?",  # nosec B608 — column names are module-level constants, values parameterized
            (event_id,),
        ).fetchone()
        if dlq_row and dlq_row[_COL_DLQ_AT] is not None:
            return True, False, None

        # Check if the delivery record exists and its ACK status
        existing = conn.execute(
            "SELECT acked FROM consumer_delivery WHERE consumer_id = ? AND event_id = ?",
            (consumer_id, event_id),
        ).fetchone()
        # Pending delivery (acked = 0) counts as newly_acked
        newly_acked = existing is None or existing["acked"] == 0

        # Mark the delivery acked. A pending (acked = 0) delivery becomes
        # acked on the first ACK; an already-acked row stays acked (idempotent).
        # MAX keeps the higher of the two so an ack never downgrades a prior ack.
        conn.execute(
            "INSERT INTO consumer_delivery "
            "(consumer_id, event_id, acked) VALUES (?, ?, 1) "
            "ON CONFLICT(consumer_id, event_id) DO UPDATE SET "
            "acked = MAX(consumer_delivery.acked, excluded.acked)",
            (consumer_id, event_id),
        )

        if newly_acked:
            # Get the event seq for offset tracking
            row = conn.execute(
                "SELECT seq FROM events WHERE event_id = ?",
                (event_id,),
            ).fetchone()
            if row:
                seq = int(row["seq"])
                # Atomic monotonic offset advancement
                conn.execute(
                    "INSERT INTO consumer_offsets(consumer_id, offset) "
                    "VALUES (?, ?) "
                    "ON CONFLICT(consumer_id) DO UPDATE SET "
                    "offset = excluded.offset "
                    "WHERE excluded.offset > consumer_offsets.offset",
                    (consumer_id, seq),
                )
                # Retention participant registration (ADR-006 Decision Detail 18,
                # AAL-042): a consumer becomes an active participant in the
                # transaction of its first successful ACK, in the same commit as
                # the delivery row and the offset, so no consumer ever holds an
                # offset without a registry row. DO NOTHING keeps registered_at
                # on re-ACK and never reactivates a decommissioned participant.
                conn.execute(
                    "INSERT INTO retention_participants "
                    "(consumer_id, status, registered_at, updated_at) "
                    "VALUES (?, 'active', ?, ?) "
                    "ON CONFLICT(consumer_id) DO NOTHING",
                    (consumer_id, now, now),
                )

        conn.commit()
    except Exception:
        conn.rollback()
        raise

    if newly_acked:
        return True, True, seq

    # Event exists but was already acked by this consumer
    row = conn.execute(
        "SELECT seq FROM events WHERE event_id = ?",
        (event_id,),
    ).fetchone()
    return True, False, (int(row["seq"]) if row else None)


def get_consumer_offset(conn: sqlite3.Connection, consumer_id: str) -> int:
    """Return the last-committed sequence offset for a consumer, or 0 if none exists."""
    row = conn.execute(
        "SELECT offset FROM consumer_offsets WHERE consumer_id = ?",
        (consumer_id,),
    ).fetchone()
    return int(row["offset"]) if row else 0


def get_resume_position(conn: sqlite3.Connection, consumer_id: str) -> int:
    """Compute the resume position for a reconnecting consumer.

    Return the first seq to deliver on reconnect. Return 0 when the consumer has
    no stored offset. Otherwise return the lowest seq at or below the stored
    offset that this consumer has not acknowledged (a consumer_delivery row with
    acked = 0, or no row at all), or stored_offset + 1 when every such event is
    acknowledged. This lets a reconnecting consumer skip already-acknowledged
    events without skipping an unacknowledged one.

    Args:
        conn: SQLite connection.
        consumer_id: Consumer identifier.

    Returns:
        Resume position (int): 0 without an offset row, the lowest unacked seq,
        or stored_offset + 1.
    """
    # Get stored offset
    row = conn.execute(
        "SELECT offset FROM consumer_offsets WHERE consumer_id = ?",
        (consumer_id,),
    ).fetchone()
    if row is None:
        return 0  # No offset yet — start from beginning

    stored_offset = int(row["offset"])

    # Find lowest unacked seq <= stored_offset
    # LEFT JOIN required: events with NO consumer_delivery record must be
    # treated as unacked (never attempted for delivery to this consumer).
    row = conn.execute(
        "SELECT MIN(e.seq) FROM events e "
        "LEFT JOIN consumer_delivery cd ON e.event_id = cd.event_id "
        "AND cd.consumer_id = ? "
        "WHERE (cd.acked = 0 OR cd.event_id IS NULL) "
        "AND e.seq <= ?",
        (consumer_id, stored_offset),
    ).fetchone()

    if row and row[0]:
        # Unacked event found — deliver starting from the lowest unacked seq
        return int(row[0])
    else:
        # All events up to stored_offset are acked — fast-forward past them
        return stored_offset + 1
