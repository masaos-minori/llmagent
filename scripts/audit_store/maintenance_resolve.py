"""scripts/audit_store/maintenance_resolve.py — The one-record resolution path of the audit store.

Resolve records the operator's decision about one uncertain write: it checks that the named
operation exists with one fixed, parameterized statement, then appends exactly one
`maintenance_op` record through the normal append path (REQ-003). The record is a link to the
original operation, not a completion: `operation_id` and `idempotency_key_hash` stay the
contract defaults (empty), so retention's completion lookup never reads it as the completion
of the intent record and a purge after a resolution still protects that row (REQ-005). A
request for an operation that does not exist is refused before anything is written.

No statement, table, or column name comes from the caller: the only statement text in the
module is `_SELECT_OPERATION`, and the operation value is a bound parameter. The link key
`resolved_operation` is the entry `scripts/audit_store/events.py` registers for this event
type only.
"""

from __future__ import annotations

import sqlite3
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass

from audit_store.events import AuditEvent, detail_value
from audit_store.maintenance_protocol import MaintenanceRequest, ProtocolError

# Source value the resolution record carries; the identity fields are stamped by the append path.
SOURCE = "maintenance"
OP_RESOLVE = "resolve"

# The only statement text in the module: one fixed, parameterized existence check (REQ-003).
_SELECT_OPERATION = "SELECT event_seq FROM audit_events WHERE operation_id = ? LIMIT 1"


@dataclass(frozen=True)
class ResolveResult:
    """One resolution run: its run id, the linked operation, and the appended count."""

    run_id: str = ""
    operation_id: str = ""
    resolved: int = 0


def find_operation(conn: sqlite3.Connection, operation_id: str) -> bool:
    """Return whether one operation exists in the store (REQ-003).

    The operation value enters only as a bound parameter of `_SELECT_OPERATION`; the
    unindexed lookup stays bounded by `LIMIT 1` and the Writer's request timeout.
    """
    return conn.execute(_SELECT_OPERATION, (operation_id,)).fetchone() is not None


def run_resolve(
    conn: sqlite3.Connection,
    *,
    append: Callable[[AuditEvent], str],
    request: MaintenanceRequest,
    run_id: str,
) -> ResolveResult:
    """Resolve one operation: refuse before appending, then append the link record (REQ-003).

    `request` is the parsed maintenance request; only its `operation_id` argument is read
    here, and the value is never part of statement text. The appended record keeps
    `operation_id` and `idempotency_key_hash` empty, so retention cannot read it as a
    completion (REQ-005), and each request appends its own record.
    """
    operation_id = request.arguments["operation_id"]
    if not find_operation(conn, operation_id):
        raise ProtocolError(f"no operation to resolve: {operation_id!r}")
    append(
        AuditEvent(
            event_id=str(uuid.uuid4()),
            event_type="maintenance_op",
            occurred_at=time.time(),
            source=SOURCE,
            outcome="ok",
            details_json={
                "op": detail_value(OP_RESOLVE),
                "resolved_operation": detail_value(operation_id),
            },
        )
    )
    return ResolveResult(run_id=run_id, operation_id=operation_id, resolved=1)
