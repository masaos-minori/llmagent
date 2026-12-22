"""scripts/audit_store/store.py — Append-only store connection for the audit store.

`append(event)` is the only write path (REQ-007). Durability: WAL,
`synchronous=FULL`, `foreign_keys=ON`, bounded `busy_timeout` (REQ-006, AC-4).
The runtime connection carries `sqlite3.Connection.set_authorizer` denying
DELETE, UPDATE, and DDL: the DDL alone cannot enforce append-only, so the
authorizer is the enforcement point (AC-5).

`append` runs `BEGIN IMMEDIATE`; the insert and the stream-head update share one
transaction so the sequence is never ahead of the row (REQ-008). The hash chain
is `record_hash = SHA-256(canonical_json(event without record_hash) ||
previous_hash)` with `orjson` `OPT_SORT_KEYS`, recomputable from the stored rows
with the fixed canonical serialization.

The identity check from `scripts/audit_store/identity.py` runs on open before any
statement. Committed events remain visible after the connection is reopened
without a clean close (AC-6).

The connection ships the documented cross-thread exception (`docs/41_db/db_04`, Threading
boundary, auditrev001): it is opened `check_same_thread=False` and used sequentially under one
per-instance operation lock, held for the full public connection operation, so the append path can
reach the store from `agent.tool_audit`'s dedicated append worker without crossing the lock.
"""

from __future__ import annotations

import hashlib
import sqlite3
import threading
from dataclasses import asdict

import orjson

from audit_store.events import AuditEvent, validate_event
from audit_store.identity import StoreIdentity, verify_identity

BUSY_TIMEOUT_MS = 5000

# SQLITE_AUTH action codes from the SQLite C API (include/sqlite3.h); the Python
# authorizer callback receives these as ints.
_AUTH_CREATE_INDEX = 1
_AUTH_CREATE_TABLE = 2
_AUTH_CREATE_TEMP_TABLE = 3
_AUTH_CREATE_TEMP_TRIGGER = 4
_AUTH_CREATE_TEMP_VIEW = 5
_AUTH_CREATE_TRIGGER = 6
_AUTH_CREATE_VIEW = 7
_AUTH_DELETE = 8
_AUTH_DROP_INDEX = 9
_AUTH_DROP_TABLE = 10
_AUTH_DROP_TEMP_INDEX = 11
_AUTH_DROP_TEMP_TABLE = 12
_AUTH_DROP_TEMP_TRIGGER = 13
_AUTH_DROP_TEMP_VIEW = 14
_AUTH_DROP_TRIGGER = 15
_AUTH_DROP_VIEW = 16
_AUTH_INSERT = 18
_AUTH_SELECT = 20
_AUTH_TRANSACTION = 21
_AUTH_UPDATE = 22
_AUTH_ALTER_TABLE = 26
_AUTH_PRAGMA = 19
_AUTH_REINDEX = 23
_AUTH_READ = 31

# Actions the runtime authorizer denies on the audit tables (AC-5). The
# maintenance connection for retention (issue 005) is out of scope and must not
# share this connection. UPDATE is denied on audit_events; the stream-head
# bookkeeping row is the only row the store itself mutates.
_DENIED_ACTIONS = frozenset(
    {
        _AUTH_CREATE_INDEX,
        _AUTH_CREATE_TABLE,
        _AUTH_CREATE_TEMP_TABLE,
        _AUTH_CREATE_TEMP_TRIGGER,
        _AUTH_CREATE_TEMP_VIEW,
        _AUTH_CREATE_TRIGGER,
        _AUTH_CREATE_VIEW,
        _AUTH_DELETE,
        _AUTH_DROP_INDEX,
        _AUTH_DROP_TABLE,
        _AUTH_DROP_TEMP_INDEX,
        _AUTH_DROP_TEMP_TABLE,
        _AUTH_DROP_TEMP_TRIGGER,
        _AUTH_DROP_TEMP_VIEW,
        _AUTH_DROP_TRIGGER,
        _AUTH_DROP_VIEW,
        _AUTH_ALTER_TABLE,
    }
)


class AuditStoreError(RuntimeError):
    """Append refused by the store: duplicate event, sequence conflict, or authorizer denial."""


class AuditPersistedDuplicateError(AuditStoreError):
    """Duplicate `event_id` whose contract content matches the stored row.

    Nothing was written: the event is already persisted. Carries the stored
    `record_hash` so the caller can acknowledge the resend as persisted
    (REQ-002, AC-2).
    """

    def __init__(self, record_hash: str) -> None:
        super().__init__(f"duplicate event_id already persisted: {record_hash}")
        self.record_hash = record_hash


# The statement lists the contract fields literally; the test suite asserts it
# matches the dataclass field order, so no string construction is involved.
_INSERT_AUDIT_EVENT = "INSERT INTO audit_events (event_id, schema_version, event_type, occurred_at, recorded_at, service, service_instance_id, stream_id, event_seq, source, actor_type, actor_id_hash, session_id, turn_id, workflow_id, task_id, operation_id, request_id, idempotency_key_hash, args_hash, tool_name, target_type, target_id, outcome, write_outcome, error_code, details_json, previous_hash, record_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"


def canonical_json(event: AuditEvent) -> bytes:
    """Canonical serialization of an event without `record_hash` (the hash input)."""
    data = asdict(event)
    data.pop("record_hash")
    return orjson.dumps(data, option=orjson.OPT_SORT_KEYS)


def compute_record_hash(event: AuditEvent, previous_hash: str) -> str:
    """SHA-256(canonical_json(event without record_hash) || previous_hash)."""
    digest = hashlib.sha256(canonical_json(event) + previous_hash.encode("utf-8"))
    return digest.hexdigest()


def _stored_content_matches(row: dict[str, object], event: AuditEvent) -> bool:
    """Compare the stored row with the incoming event on the contract content.

    The four fields the store stamps (`recorded_at`, `event_seq`,
    `previous_hash`, `record_hash`) are excluded (REQ-002); `details_json` is
    compared as canonical text, the same form the row is stored in.
    """
    excluded = {"recorded_at", "event_seq", "previous_hash", "record_hash"}
    incoming = {
        key: value for key, value in asdict(event).items() if key not in excluded
    }
    incoming["details_json"] = orjson.dumps(
        event.details_json, option=orjson.OPT_SORT_KEYS
    ).decode("utf-8")
    return all(str(row[key]) == str(value) for key, value in incoming.items())


def recompute_from_stored_row(row: dict[str, object], previous_hash: str) -> str:
    """Recompute a stored row's record_hash from its stored values.

    The stored `details_json` TEXT is parsed back to a dict so the canonical
    serialization is identical to the one the hash was computed from; the chain
    is recomputable from the stored rows with the fixed canonical serialization.
    """
    data = {key: value for key, value in row.items() if key != "record_hash"}
    data["details_json"] = orjson.loads(str(data["details_json"]))
    return hashlib.sha256(
        orjson.dumps(data, option=orjson.OPT_SORT_KEYS) + previous_hash.encode("utf-8")
    ).hexdigest()


def _authorizer(
    code: int,
    table_name: str | None,
    _column_name: str | None,
    _database_name: str | None,
    _trigger_name: str | None,
) -> int:
    """Runtime authorizer: INSERT-only on the audit tables, everything else denied."""
    if code in _DENIED_ACTIONS:
        return 1
    # CPython's sqlite3 reports BEGIN, COMMIT, and ROLLBACK under the UPDATE
    # code, and the ON CONFLICT DO UPDATE clause under the REINDEX code; the
    # transaction itself must not be denied. The stream-head bookkeeping row is
    # the only mutable row.
    if table_name in ("BEGIN", "COMMIT", "ROLLBACK"):
        return 0
    if code in (_AUTH_UPDATE, _AUTH_REINDEX):
        return 0 if table_name == "audit_stream_heads" else 1
    if code == _AUTH_INSERT and table_name in ("audit_events", "audit_stream_heads"):
        return 0
    # PRAGMA carries no table argument: it is connection policy, not a data
    # mutation, and the durability pragmas must survive the authorizer.
    if code in (_AUTH_SELECT, _AUTH_TRANSACTION, _AUTH_READ, _AUTH_PRAGMA):
        return 0
    return 1


class AuditStore:
    """Append-only store connection; `append` is the only write path."""

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        # Cross-thread exception instance (auditrev001): opened `check_same_thread=False`
        # and used sequentially under the operation lock below, never concurrently.
        self._conn = sqlite3.connect(
            db_path, isolation_level=None, check_same_thread=False
        )
        self._op_lock = threading.Lock()
        # Identity check runs on open before any statement (procedure 4); the
        # authorizer is installed after it so the creation stamp can run.
        self._identity = verify_identity(self._conn, db_path)
        # Close the creation transaction before the authorizer and pragmas run.
        self._conn.commit()
        self._conn.set_authorizer(_authorizer)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=FULL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")

    @property
    def identity(self) -> StoreIdentity:
        """Identity verified at open."""
        return self._identity

    def close(self) -> None:
        """Close the connection under the operation lock."""
        with self._op_lock:
            self._conn.close()

    def _execute(self, sql: str, params: tuple[object, ...] = ()) -> sqlite3.Cursor:
        """Single execution point for the append path (the test suite patches it).

        Lock-free: called under the lock held by the public entry point, so one append
        transaction is never interleaved with another writer's statements.
        """
        return self._conn.execute(sql, params)

    def append(self, event: AuditEvent) -> str:
        """Append one validated event; returns its record_hash.

        Rejects an event failing `validate_event`, a duplicate `event_id`, and a
        stream-sequence conflict. The insert and the stream-head update share one
        `BEGIN IMMEDIATE` transaction.

        `previous_hash` is the pointer the store resolves from the stream head, not the value
        the event carried. The hash input is that pointer, so the stored row has to carry it for
        the chain to be recomputable from stored rows. A carried value that disagrees with the
        head is replaced by the resolved pointer.
        """
        validate_event(event)
        # The lock is held for the whole transaction: entry-point granularity keeps the
        # insert and head update atomic against another append (auditrev001).
        with self._op_lock:
            self._execute("BEGIN IMMEDIATE")
            try:
                head = self._execute(
                    "SELECT last_event_seq, last_record_hash FROM audit_stream_heads "
                    "WHERE stream_id = ?",
                    (event.stream_id,),
                ).fetchone()
                if head is None:
                    previous_hash = ""
                    next_seq = 1
                else:
                    stored_seq, previous_hash = int(head[0]), str(head[1])
                    next_seq = stored_seq + 1
                if event.event_seq not in (0, next_seq):
                    raise AuditStoreError(
                        f"stream-sequence conflict: event_seq {event.event_seq} "
                        f"does not match the allocated {next_seq} for stream "
                        f"{event.stream_id!r}"
                    )
                # The stored `previous_hash` is the resolved pointer, so the row and the hash input
                # agree for every append, including one that carried an empty value.
                event = event.__class__(
                    **{
                        **asdict(event),
                        "event_seq": next_seq,
                        "previous_hash": previous_hash,
                    }
                )
                record_hash = compute_record_hash(event, previous_hash)
                # details_json is stored as canonical TEXT; the chain input is the
                # same canonical serialization (the stored form must be fixed).
                row = {
                    **asdict(event),
                    "details_json": orjson.dumps(
                        event.details_json, option=orjson.OPT_SORT_KEYS
                    ).decode("utf-8"),
                    "record_hash": record_hash,
                }
                try:
                    self._execute(_INSERT_AUDIT_EVENT, tuple(row.values()))
                except sqlite3.IntegrityError as exc:
                    # A duplicate with identical contract content is a resend, not a
                    # defect: the stored hash is returned as it is, with no head
                    # write (REQ-002, AC-2). A content mismatch stays a refusal.
                    stored_cursor = self._execute(
                        "SELECT * FROM audit_events WHERE event_id = ?",
                        (event.event_id,),
                    )
                    stored = stored_cursor.fetchone()
                    if stored is not None:
                        stored_row = dict(
                            zip((name[0] for name in stored_cursor.description), stored)
                        )
                        if _stored_content_matches(stored_row, event):
                            raise AuditPersistedDuplicateError(
                                str(stored_row["record_hash"])
                            ) from exc
                    raise AuditStoreError(
                        f"duplicate event_id rejected: {exc}"
                    ) from exc
                self._execute(
                    "INSERT INTO audit_stream_heads (stream_id, service_instance_id, "
                    "last_event_seq, last_record_hash) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(stream_id) DO UPDATE SET last_event_seq = excluded.last_event_seq, "
                    "last_record_hash = excluded.last_record_hash",
                    (event.stream_id, event.service_instance_id, next_seq, record_hash),
                )
                self._execute("COMMIT")
            except Exception:
                self._execute("ROLLBACK")
                raise
            return record_hash
