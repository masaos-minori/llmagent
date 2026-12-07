"""scripts/audit_store/integrity.py — Hash-chain verification: read-only, never a repair.

A finding says one stored row cannot be proved from the chain entry point. The entry point is
the stream's retention anchor: the anchor row is the last row the purge deleted, so every
retained row after it must be contiguous and each `previous_hash` must be the hash of the row
before it. A stream with no anchor row starts at `event_seq` 1 with an empty previous hash.
Rows before the anchor are gone by design and are not expected to be verifiable.

Verification never writes: nothing here can turn a check into a repair, which is the same rule
as the refusal-not-upgrade policy in `rules/persisted-schema-change.md`. Findings are data, so
one run reports every stream; the exception path is used only by the bounded startup check,
where a failure must stop the process before it serves.

The reasons are fixed strings. `protected_gap` names a gap the purge could not have produced:
a legal hold covers the stream, so a missing row inside it is not a retention effect. Every
statement is a fixed string with bound parameters, and no hash logic is duplicated here: the
recomputation is imported from `scripts/audit_store/store.py`.
"""

from __future__ import annotations

import dataclasses
import sqlite3
from collections.abc import Iterable
from typing import Any

from audit_store import retention
from audit_store.events import AuditEvent
from audit_store.store import recompute_from_stored_row

REASON_ANCHOR_MISMATCH = "anchor_mismatch"
REASON_SEQUENCE_GAP = "sequence_gap"
REASON_HASH_MISMATCH = "hash_mismatch"
REASON_HEAD_MISMATCH = "head_mismatch"
REASON_PROTECTED_GAP = "protected_gap"
FINDING_REASONS = frozenset(
    {
        REASON_ANCHOR_MISMATCH,
        REASON_SEQUENCE_GAP,
        REASON_HASH_MISMATCH,
        REASON_HEAD_MISMATCH,
        REASON_PROTECTED_GAP,
    }
)

# Column order is the contract field order, the equality tests/audit_store/test_store.py pins, so
# a stored row is read as the same dict shape `recompute_from_stored_row` expects. The column list
# is written as a literal rather than built from the field names: a statement is a fixed string,
# and the tests pin that the literal names are the contract fields.
ROW_FIELDS = tuple(field.name for field in dataclasses.fields(AuditEvent))

_SELECT_ANCHOR = "SELECT anchor_seq, anchor_record_hash FROM audit_retention_anchors WHERE stream_id = ?"
_SELECT_ROWS = (
    "SELECT event_id, schema_version, event_type, occurred_at, recorded_at, service, "
    "service_instance_id, stream_id, event_seq, source, actor_type, actor_id_hash, session_id, "
    "turn_id, workflow_id, task_id, operation_id, request_id, idempotency_key_hash, args_hash, "
    "tool_name, target_type, target_id, outcome, write_outcome, error_code, details_json, "
    "previous_hash, record_hash FROM audit_events "
    "WHERE stream_id = ? AND event_seq > ? ORDER BY event_seq"
)
_SELECT_ROWS_IN_WINDOW = (
    "SELECT event_id, schema_version, event_type, occurred_at, recorded_at, service, "
    "service_instance_id, stream_id, event_seq, source, actor_type, actor_id_hash, session_id, "
    "turn_id, workflow_id, task_id, operation_id, request_id, idempotency_key_hash, args_hash, "
    "tool_name, target_type, target_id, outcome, write_outcome, error_code, details_json, "
    "previous_hash, record_hash FROM audit_events "
    "WHERE stream_id = ? ORDER BY event_seq DESC LIMIT ?"
)
_SELECT_HEAD = "SELECT last_event_seq, last_record_hash FROM audit_stream_heads WHERE stream_id = ?"
_SELECT_STREAMS = "SELECT DISTINCT stream_id FROM audit_events ORDER BY stream_id"
_SELECT_HOLD_SCOPES = "SELECT scope FROM audit_legal_holds"


class IntegrityError(RuntimeError):
    """Chain refused at startup: the bounded window contains a row it cannot prove."""

    def __init__(self, stream_id: str, event_seq: int, reason: str) -> None:
        super().__init__(f"stream {stream_id!r} sequence {event_seq}: {reason}")
        self.stream_id = stream_id
        self.event_seq = event_seq
        self.reason = reason


@dataclasses.dataclass(frozen=True)
class Finding:
    """One row verification could not prove: the operator command prints these fields."""

    stream_id: str
    event_seq: int
    reason: str


def covered_by_hold(scopes: Iterable[str], stream_id: str) -> bool:
    """True when a hold covers the whole store or this stream, the grammar row 7 accepts."""
    return any(
        scope == retention.SCOPE_ALL
        or scope == f"{retention.SCOPE_STREAM_PREFIX}{stream_id}"
        for scope in scopes
    )


def _row_dict(row: tuple[Any, ...]) -> dict[str, Any]:
    """Map a stored row onto the contract field names.

    Values are kept as the DB returns them: `recompute_from_stored_row` hashes the canonical
    serialization of the stored values, so casting a REAL column to `str` here would change the
    hash input.
    """
    return dict(zip(ROW_FIELDS, row, strict=True))


def _gap_reason(covered: bool) -> str:
    """Name a gap: a held stream cannot lose a row to retention, so the gap is a protected one."""
    return REASON_PROTECTED_GAP if covered else REASON_SEQUENCE_GAP


def _head_finding(
    conn: sqlite3.Connection, stream_id: str, last_row: dict[str, Any]
) -> Finding | None:
    """Compare the stream head with the last retained row."""
    head = conn.execute(_SELECT_HEAD, (stream_id,)).fetchone()
    if head is None:
        return None
    last_seq = int(last_row["event_seq"])
    if int(head[0]) != last_seq or str(head[1]) != str(last_row["record_hash"]):
        return Finding(stream_id, last_seq, REASON_HEAD_MISMATCH)
    return None


def verify_stream(
    conn: sqlite3.Connection, stream_id: str, *, covered: bool = False
) -> list[Finding]:
    """Walk one stream from its anchor and report every row it cannot prove.

    `covered` says whether a legal hold covers the stream, which names a gap: a hold protects
    every row in the stream, so a missing row inside it is not a retention effect.

    The hash input is the chain pointer: the anchor hash at the entry point, then the hash of the
    row before. A stored `previous_hash` that disagrees with the pointer means the row was written
    from a different predecessor, which is what a gap or a modified row shows.
    """
    anchor = conn.execute(_SELECT_ANCHOR, (stream_id,)).fetchone()
    start = int(anchor[0]) if anchor is not None else 0
    pointer = str(anchor[1]) if anchor is not None else ""
    findings: list[Finding] = []
    rows = [_row_dict(row) for row in conn.execute(_SELECT_ROWS, (stream_id, start))]
    expected_seq = start + 1
    for index, row in enumerate(rows):
        seq = int(row["event_seq"])
        stored_previous = str(row["previous_hash"])
        if seq != expected_seq:
            # The finding names the missing sequence, the row the walk expected and cannot
            # report as a stored row.
            findings.append(Finding(stream_id, expected_seq, _gap_reason(covered)))
            pointer = str(row["record_hash"])
            expected_seq = seq + 1
            continue
        if stored_previous != pointer:
            findings.append(
                Finding(
                    stream_id,
                    seq,
                    REASON_ANCHOR_MISMATCH if index == 0 else REASON_HASH_MISMATCH,
                )
            )
        elif recompute_from_stored_row(row, pointer) != str(row["record_hash"]):
            findings.append(Finding(stream_id, seq, REASON_HASH_MISMATCH))
        pointer = str(row["record_hash"])
        expected_seq = seq + 1
    if rows:
        head = _head_finding(conn, stream_id, rows[-1])
        if head is not None:
            findings.append(head)
    return findings


def verify_all(conn: sqlite3.Connection) -> list[Finding]:
    """Verify every stream that has retained rows; one run reports all findings."""
    scopes = [str(row[0]) for row in conn.execute(_SELECT_HOLD_SCOPES)]
    findings: list[Finding] = []
    for stream_id in [str(row[0]) for row in conn.execute(_SELECT_STREAMS)]:
        findings.extend(
            verify_stream(conn, stream_id, covered=covered_by_hold(scopes, stream_id))
        )
    return findings


def verify_recent(conn: sqlite3.Connection, *, startup_depth: int) -> None:
    """Bounded startup check: the steps inside the window per stream plus head consistency.

    The window does not reach the anchor, so the pointer starts at the oldest row inside it and
    the first row of the window is not provable: only the steps inside the window are checked. The
    depth is the caller's configuration value (row 15), not a request field. Raises
    `IntegrityError` on the first finding, which is what makes startup refuse to serve.
    """
    scopes = [str(row[0]) for row in conn.execute(_SELECT_HOLD_SCOPES)]
    for stream_id in [str(row[0]) for row in conn.execute(_SELECT_STREAMS)]:
        covered = covered_by_hold(scopes, stream_id)
        window = [
            _row_dict(row)
            for row in conn.execute(_SELECT_ROWS_IN_WINDOW, (stream_id, startup_depth))
        ]
        window.reverse()
        for previous, row in zip(window, window[1:], strict=False):
            seq = int(row["event_seq"])
            if seq != int(previous["event_seq"]) + 1:
                # Same as the full walk: the error names the missing sequence.
                raise IntegrityError(
                    stream_id, int(previous["event_seq"]) + 1, _gap_reason(covered)
                )
            if recompute_from_stored_row(row, str(previous["record_hash"])) != str(
                row["record_hash"]
            ):
                raise IntegrityError(stream_id, seq, REASON_HASH_MISMATCH)
        if window:
            head = _head_finding(conn, stream_id, window[-1])
            if head is not None:
                raise IntegrityError(head.stream_id, head.event_seq, head.reason)
