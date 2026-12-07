"""scripts/audit_store/ddl.py — Canonical DDL for the audit store and the INSERT-only guard.

The only place the audit store shape is written (REQ-004). `tools/check_db_separation.py`
and `tools/generate_reference_table.py` read `AUDIT_CANONICAL_DDL` and `AUDIT_USER_VERSION`;
renaming them breaks two gates at once. Column names follow the normalized contract
field names from `scripts/audit_store/events.py` (REQ-003).

The six tables are the issue's canonical set: `audit_events`, `audit_stream_heads`,
`audit_retention_state`, `audit_retention_anchors`, `audit_legal_holds`, `store_meta`.
No FTS or virtual tables, so the fingerprint's virtual-statement handling does not apply.

`PRAGMA user_version` is stamped at creation only; the first value is 2 and drift is
refused, not migrated (`rules/persisted-schema-change.md`). The INSERT-only guard is
enforced in code, not by triggers, because deletion is exercised only by the maintenance
connection of the retention work (`scripts/audit_store/maintenance_store.py`).
"""

from __future__ import annotations

import sqlite3

AUDIT_USER_VERSION = 2

AUDIT_CANONICAL_DDL = """
CREATE TABLE IF NOT EXISTS audit_events (
    event_id            TEXT PRIMARY KEY,
    schema_version      INTEGER NOT NULL,
    event_type          TEXT NOT NULL,
    occurred_at         REAL NOT NULL,
    recorded_at         REAL NOT NULL,
    service             TEXT NOT NULL,
    service_instance_id TEXT NOT NULL,
    stream_id           TEXT NOT NULL,
    event_seq           INTEGER NOT NULL,
    source              TEXT NOT NULL,
    actor_type          TEXT NOT NULL,
    actor_id_hash       TEXT NOT NULL,
    session_id          TEXT NOT NULL,
    turn_id             TEXT NOT NULL,
    workflow_id         TEXT NOT NULL,
    task_id             TEXT NOT NULL,
    operation_id        TEXT NOT NULL,
    request_id          TEXT NOT NULL,
    idempotency_key_hash TEXT NOT NULL,
    args_hash           TEXT NOT NULL,
    tool_name           TEXT NOT NULL,
    target_type         TEXT NOT NULL,
    target_id           TEXT NOT NULL,
    outcome             TEXT NOT NULL,
    write_outcome       TEXT NOT NULL,
    error_code          TEXT NOT NULL,
    details_json        TEXT NOT NULL,
    previous_hash       TEXT NOT NULL,
    record_hash         TEXT NOT NULL,
    UNIQUE (stream_id, event_seq)
);

CREATE INDEX IF NOT EXISTS idx_audit_events_task_id ON audit_events (task_id);
CREATE INDEX IF NOT EXISTS idx_audit_events_stream_seq ON audit_events (stream_id, event_seq);

CREATE TABLE IF NOT EXISTS audit_stream_heads (
    stream_id           TEXT PRIMARY KEY,
    service_instance_id TEXT NOT NULL,
    last_event_seq      INTEGER NOT NULL,
    last_record_hash    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_retention_state (
    id                     INTEGER PRIMARY KEY CHECK (id = 1),
    rows_deleted           INTEGER NOT NULL DEFAULT 0,
    rows_blocked           INTEGER NOT NULL DEFAULT 0,
    batches_failed         INTEGER NOT NULL DEFAULT 0,
    legal_hold             INTEGER NOT NULL DEFAULT 0,
    last_retention_result  TEXT,
    last_retention_at      TEXT
);

CREATE TABLE IF NOT EXISTS audit_retention_anchors (
    stream_id            TEXT PRIMARY KEY,
    anchor_seq           INTEGER NOT NULL,
    anchor_record_hash   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_legal_holds (
    hold_id    TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    scope      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS store_meta (
    id                 INTEGER PRIMARY KEY CHECK (id = 1),
    store_uuid         TEXT NOT NULL,
    generation         INTEGER NOT NULL,
    schema_fingerprint TEXT NOT NULL,
    created_epoch      REAL NOT NULL
);
"""

_ALLOWED_STATEMENT_PREFIXES = ("INSERT", "PRAGMA user_version")


def ensure_insert_only(conn: sqlite3.Connection, statement: str) -> None:
    """Guard for the append-only rule (REQ-007).

    Raises RuntimeError before executing any statement other than INSERT and the
    identity stamp (PRAGMA user_version) at creation. Call this before every
    statement the store runs against the audit tables.
    """
    stmt = statement.strip()
    if not stmt:
        return
    if not stmt.startswith(_ALLOWED_STATEMENT_PREFIXES):
        raise RuntimeError(f"audit store is INSERT-only: rejected statement: {stmt!r}")


def assert_insert_only_script(conn: sqlite3.Connection, script: str) -> None:
    """Check every statement in a multi-statement script before executing it.

    Used by tests and by the store at creation; the creation path additionally
    stamps PRAGMA user_version, so any CREATE statement is refused here even
    though the DDL itself creates the tables.
    """
    for raw in script.split(";"):
        stmt = raw.strip()
        if not stmt:
            continue
        if not stmt.startswith("INSERT"):
            raise RuntimeError(
                f"audit store is INSERT-only after creation: rejected statement: {stmt!r}"
            )
