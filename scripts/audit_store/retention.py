"""scripts/audit_store/retention.py — The only code that deletes audit rows.

Retention removes a contiguous protected-stop prefix per stream (REQ-003): the walk starts
at the stream's anchor and deletes rows older than the retention window until the first
protected row or the batch bound. The stop rule is first-match, so a protected row in the
middle of a stream freezes that stream's prefix and the anchor stays provable: it is the
last deleted row and every retained row after it is contiguous.

A row is protected when a legal hold covers its stream, when it is an intent record with no
completion in the same stream, or when its write outcome is `outcome_unknown`. The anchor and
the counters are written in the same `BEGIN IMMEDIATE` transaction as the deletes, so a crash
leaves either the deletes and the anchor together or neither. The purge event is appended
after the batch commits, through the normal append path, so its chain position is the one the
store assigns.

Legal holds are read and written here: `create_hold` records one hold row and `release_hold`
removes one by identifier (REQ-008), which is the write side of the same table the purge reads
for coverage. The `legal_hold` flag column of `audit_retention_state` is not written: the hold
rows are the source of truth for coverage, so the flag would be a copy that can go stale
(owner decision of 2026-12-07).

No statement is built from a value: every statement here is a fixed string with bound
parameters (AC-8). The retention window and the batch size arrive as arguments, so a request
cannot widen a purge past the configured bound.
"""

from __future__ import annotations

import sqlite3
import time
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from shared.json_utils import now_iso

from audit_store.events import (
    INTENT_EVENT_TYPES,
    INTENT_OUTCOME,
    AuditEvent,
    detail_value,
)
from audit_store.maintenance_protocol import (
    SCOPE_ALL,
    SCOPE_STREAM_PREFIX,
    PartialEffectError,
)

# Source value the purge event carries; the identity fields are stamped by the append path.
SOURCE = "retention"

UNKNOWN_WRITE_OUTCOME = "outcome_unknown"

# Fixed reason values.
REASON_HOLD = "legal_hold"
REASON_INCOMPLETE = "incomplete_operation"
REASON_UNKNOWN_OUTCOME = "outcome_unknown"

# Fixed statements with bound parameters only (AC-8).
_SELECT_STREAMS = "SELECT DISTINCT stream_id FROM audit_events WHERE occurred_at < ? ORDER BY stream_id"
_SELECT_HOLD_SCOPES = "SELECT scope FROM audit_legal_holds"
_SELECT_ANCHOR = "SELECT anchor_seq, anchor_record_hash FROM audit_retention_anchors WHERE stream_id = ?"
_SELECT_ROWS = (
    "SELECT event_seq, record_hash, event_type, outcome, write_outcome, "
    "idempotency_key_hash, operation_id, occurred_at FROM audit_events "
    "WHERE stream_id = ? AND event_seq > ? AND occurred_at < ? ORDER BY event_seq"
)
_SELECT_COMPLETIONS = (
    "SELECT idempotency_key_hash, operation_id FROM audit_events "
    "WHERE stream_id = ? AND event_seq > ? AND outcome IN ('ok', 'error')"
)
_DELETE_ROW = "DELETE FROM audit_events WHERE stream_id = ? AND event_seq = ?"
_UPSERT_ANCHOR = (
    "INSERT INTO audit_retention_anchors (stream_id, anchor_seq, anchor_record_hash) "
    "VALUES (?, ?, ?) ON CONFLICT(stream_id) DO UPDATE SET "
    "anchor_seq = excluded.anchor_seq, anchor_record_hash = excluded.anchor_record_hash"
)
_UPSERT_COUNTERS = (
    "INSERT INTO audit_retention_state (id, rows_deleted, rows_blocked) VALUES (1, ?, ?) "
    "ON CONFLICT(id) DO UPDATE SET "
    "rows_deleted = rows_deleted + excluded.rows_deleted, "
    "rows_blocked = rows_blocked + excluded.rows_blocked"
)
_UPSERT_FAILED = (
    "INSERT INTO audit_retention_state (id, batches_failed) VALUES (1, 1) "
    "ON CONFLICT(id) DO UPDATE SET "
    "batches_failed = batches_failed + excluded.batches_failed"
)
_INSERT_HOLD = (
    "INSERT INTO audit_legal_holds (hold_id, created_at, scope) VALUES (?, ?, ?)"
)
_DELETE_HOLD = "DELETE FROM audit_legal_holds WHERE hold_id = ?"

# Row columns in the order the read statement lists them.
_ROW_FIELDS = (
    "event_seq",
    "record_hash",
    "event_type",
    "outcome",
    "write_outcome",
    "idempotency_key_hash",
    "operation_id",
    "occurred_at",
)


class RetentionError(RuntimeError):
    """Batch refused: the transaction failed, so nothing was deleted for that stream."""


@dataclass(frozen=True)
class RetentionResult:
    """One stream's batch: what it removed, what stopped it, and the batch count."""

    stream_id: str
    deleted: int
    blocked: int
    batches: int


def protected_row(
    row: dict[str, object],
    *,
    covered_by_hold: bool,
    has_completion: bool,
) -> str | None:
    """Return why one row cannot be deleted, or None when it is eligible."""
    if covered_by_hold:
        return REASON_HOLD
    if (
        not has_completion
        and row["event_type"] in INTENT_EVENT_TYPES
        and row["outcome"] == INTENT_OUTCOME
    ):
        return REASON_INCOMPLETE
    if row["write_outcome"] == UNKNOWN_WRITE_OUTCOME:
        return REASON_UNKNOWN_OUTCOME
    return None


def scope_covers(scopes: Iterable[str], stream_id: str) -> bool:
    """True when a hold covers the whole store or this stream."""
    return any(
        scope == SCOPE_ALL or scope == f"{SCOPE_STREAM_PREFIX}{stream_id}"
        for scope in scopes
    )


def _completion_keys(
    conn: sqlite3.Connection, stream_id: str, after_seq: int
) -> tuple[set[str], set[str]]:
    """Completion identities for one stream, read once per stream rather than per row."""
    hashes: set[str] = set()
    operations: set[str] = set()
    for key_hash, operation_id in conn.execute(
        _SELECT_COMPLETIONS, (stream_id, after_seq)
    ):
        if key_hash:
            hashes.add(str(key_hash))
        elif operation_id:
            operations.add(str(operation_id))
    return hashes, operations


def _row_stream_ids(conn: sqlite3.Connection, cutoff: float) -> list[str]:
    """Streams that have a row older than the cutoff."""
    return [str(row[0]) for row in conn.execute(_SELECT_STREAMS, (cutoff,))]


def create_hold(
    conn: sqlite3.Connection,
    *,
    hold_id: str,
    scope: str,
    created_at: str | None = None,
) -> None:
    """Record one legal hold (REQ-008); the scope is the grammar the protocol validated.

    `created_at` is the shared ISO UTC stamp, so the stored text cannot drift from the
    format the rest of the repository writes. An identifier that already exists is refused
    as the typed error: a hold is never silently replaced.
    """
    try:
        conn.execute(_INSERT_HOLD, (hold_id, created_at or now_iso(), scope))
    except sqlite3.IntegrityError as exc:
        raise RetentionError(f"hold already exists: {hold_id}") from exc


def release_hold(conn: sqlite3.Connection, *, hold_id: str) -> int:
    """Remove one hold by identifier and report how many rows it removed (0 when absent)."""
    return conn.execute(_DELETE_HOLD, (hold_id,)).rowcount


def emit_purge_event(
    append: Callable[[AuditEvent], str],
    *,
    run_id: str,
    stream_id: str,
    rows_deleted: int,
    rows_blocked: int,
    batches_run: int,
) -> str:
    """Append the `retention_purged` event for one batch through the runtime path."""
    event = AuditEvent(
        event_id=str(uuid.uuid4()),
        event_type="retention_purged",
        occurred_at=time.time(),
        source=SOURCE,
        outcome="ok",
        details_json={
            "run_id": detail_value(run_id),
            "stream_id": detail_value(stream_id),
            "rows_deleted": detail_value(rows_deleted),
            "rows_blocked": detail_value(rows_blocked),
            "batches_run": detail_value(batches_run),
        },
    )
    return append(event)


def _purge_stream(
    conn: sqlite3.Connection,
    stream: str,
    *,
    cutoff: float,
    covered: bool,
    allowance: int,
) -> tuple[int, int]:
    """Delete one stream's eligible prefix in one transaction; return (deleted, blocked).

    `allowance` is what the run's batch bound still permits. The first protected row stops
    the walk and counts as blocked. A failed transaction is rolled back, counted, and raised.
    """
    anchor = conn.execute(_SELECT_ANCHOR, (stream,)).fetchone()
    after_seq = int(anchor[0]) if anchor is not None else 0
    hashes, operations = _completion_keys(conn, stream, after_seq)
    rows = [
        dict(zip(_ROW_FIELDS, row))
        for row in conn.execute(_SELECT_ROWS, (stream, after_seq, cutoff))
    ]
    deleted = 0
    blocked = 0
    last_anchor: tuple[int, str] | None = None
    try:
        conn.execute("BEGIN IMMEDIATE")
        for row in rows:
            key_hash = str(row["idempotency_key_hash"])
            has_completion = key_hash in hashes or (
                not key_hash and str(row["operation_id"]) in operations
            )
            reason = protected_row(
                row,
                covered_by_hold=covered,
                has_completion=has_completion,
            )
            if reason is not None:
                blocked += 1
                break
            if deleted >= allowance:
                break
            conn.execute(_DELETE_ROW, (stream, int(row["event_seq"])))
            last_anchor = (int(row["event_seq"]), str(row["record_hash"]))
            deleted += 1
        if last_anchor is not None:
            conn.execute(_UPSERT_ANCHOR, (stream, last_anchor[0], last_anchor[1]))
        if deleted or blocked:
            conn.execute(_UPSERT_COUNTERS, (deleted, blocked))
        conn.execute("COMMIT")
    except sqlite3.Error as exc:
        conn.execute("ROLLBACK")
        conn.execute(_UPSERT_FAILED)
        raise RetentionError(f"batch for stream {stream!r} failed: {exc}") from exc
    return deleted, blocked


def run_purge(
    conn: sqlite3.Connection,
    *,
    append: Callable[[AuditEvent], str],
    retention_days: int,
    batch_rows: int,
    run_id: str,
    now: float | None = None,
    stream_id: str | None = None,
) -> list[RetentionResult]:
    """Purge one bounded batch per stream, then emit the event for each batch (REQ-003).

    `stream_id` restricts the run to one stream, which is the optional argument the maintenance
    request carries; empty means every stream with a row older than the cutoff. The batch bound
    is counted across the whole run either way, so a single-stream request cannot widen it.
    A failure after a batch committed raises `PartialEffectError`, so the run is not
    reported as refused.
    """
    run_started = time.time() if now is None else now
    cutoff = run_started - retention_days * 86400.0
    scopes = [str(row[0]) for row in conn.execute(_SELECT_HOLD_SCOPES)]
    results: list[RetentionResult] = []
    total_deleted = 0
    streams = [stream_id] if stream_id else _row_stream_ids(conn, cutoff)
    try:
        for stream in streams:
            if total_deleted >= batch_rows:
                break
            deleted, blocked = _purge_stream(
                conn,
                stream,
                cutoff=cutoff,
                covered=scope_covers(scopes, stream),
                allowance=batch_rows - total_deleted,
            )
            total_deleted += deleted
            if deleted or blocked:
                results.append(
                    RetentionResult(
                        stream_id=stream,
                        deleted=deleted,
                        blocked=blocked,
                        batches=1,
                    )
                )
                emit_purge_event(
                    append,
                    run_id=run_id,
                    stream_id=stream,
                    rows_deleted=deleted,
                    rows_blocked=blocked,
                    batches_run=len(results),
                )
    except Exception as exc:
        # A result is recorded only after its batch committed.
        if results:
            raise PartialEffectError("purge failed after a committed batch") from exc
        raise
    return results
