"""scripts/mcp_servers/audit_reconciler.py — Audit-backed reconciler: a read-only consumer of the query contract.

One lookup per logical call: the module asks the Writer for the rows of one call key over
a bounded period that starts at the ledger row's creation time, supplied by the injected
lookup, and classifies the reply with the documented Writer outage evidence table in
`docs/41_db/db_10_audit_store.md`. It defines no vocabulary of its own: the four outcomes
are the reconcile vocabulary of `scripts/shared/mcp_call_state_contract.py`, the
applied-type values are read from `scripts/shared/write_outcome.py`, and the row fields
are the reply contract's.

The module has no write path: it never calls a tool handler, never opens the dedup store,
and never appends a record itself; the only record a run causes is the query's own
`maintenance_op` record inside the Writer. Every failure to ask or to read the answer is
`unverifiable`: the period start comes from the injected lookup, so an unknown creation
time is unverifiable before the socket is touched, and an unreachable Writer, a refused
query, or a truncated reply are the other unverifiable cases (REQ-003). The reconcile
path is the maintenance socket through `run_command`, one connection per call (Plan D-4);
the period and the row count are arguments that can only narrow the Writer's bounds, so a
small row limit keeps the reply far from the frame cap.
"""

from __future__ import annotations

import hashlib
import logging
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

from audit_store import ipc_protocol
from audit_store.ipc_protocol import ProtocolError
from audit_store.maintenance_cli import MaintenanceUnreachableError, run_command
from audit_store.maintenance_protocol import KIND_QUERY, parse_maintenance_request
from audit_store.writer_server import INTENT_EVENT_TYPES, INTENT_OUTCOME
from shared.logger import attach_redaction_filter
from shared.mcp_call_state_contract import ReconcileEvidence
from shared.write_outcome import APPLIED, CONFIRMED_NOT_APPLIED, PARTIALLY_APPLIED

from mcp_servers import control_api
from mcp_servers.audit import idempotency_key_hash

logger = logging.getLogger(__name__)
attach_redaction_filter(logger)

# The intent/completion split is the documented one: an intent row is an intent-type
# event with outcome `allowed`, read through `is_intent` of `audit_store.writer_server`
# (Plan D-5); anything else in a reply is a completion row.
_APPLIED_TYPES = frozenset({APPLIED, PARTIALLY_APPLIED})

# The declared policies this helper registers; `not_required` tools are reported
# `not_reconcilable` by the control API and are never registered here.
_RECONCILIABLE_POLICIES = frozenset({"local_state", "external_state"})

# A small row count so the reply stays far from the maintenance frame cap (REQ-003).
DEFAULT_RECONCILE_ROW_LIMIT = 64

CreatedEpochLookup = Callable[[str], float | None]


def _row_claim(row: Mapping[str, Any]) -> bool | None:
    """What one completion row says about whether the write landed.

    `True` for an applied-type outcome, `False` for a confirmed non-application, and
    `None` when the documented table names no case for the row.
    """
    if row.get("outcome") != "ok":
        return None
    if row.get("write_outcome") in _APPLIED_TYPES:
        return True
    if row.get("write_outcome") == CONFIRMED_NOT_APPLIED:
        return False
    return None


def classify_rows(rows: Sequence[Mapping[str, Any]]) -> str:
    """Map the reply rows of one call to one reconcile outcome (REQ-002).

    Intent rows only or no rows give `no_evidence`; completion rows that all say the
    write landed give `evidence_found`; completion rows that disagree on whether the
    write landed give `ambiguous`; any other combination the documented table does not
    name gives `unverifiable`.
    """
    completion = [
        row
        for row in rows
        if row.get("event_type") not in INTENT_EVENT_TYPES
        or row.get("outcome") != INTENT_OUTCOME
    ]
    if not completion:
        return "no_evidence"
    claims = [_row_claim(row) for row in completion]
    if any(claim is None for claim in claims):
        return "unverifiable"
    if len(set(claims)) > 1:
        return "ambiguous"
    if claims[0] is True:
        return "evidence_found"
    return "unverifiable"


def _rows_digest(rows: Sequence[Mapping[str, Any]]) -> str:
    """sha256 hex of the sorted `event_seq` values of the rows used, never a row value."""
    ordered = ",".join(
        str(row["event_seq"]) for row in sorted(rows, key=lambda row: row["event_seq"])
    )
    return hashlib.sha256(ordered.encode("utf-8")).hexdigest()


def _unverifiable(rows: Sequence[Mapping[str, Any]] = ()) -> ReconcileEvidence:
    """The one answer for every failure to ask or to read the answer (REQ-003)."""
    return ReconcileEvidence(outcome="unverifiable", digest=_rows_digest(rows))


class AuditReconciler:
    """The audit-backed reconciler for one logical call (REQ-002, REQ-003).

    `created_epoch_lookup` supplies the period start from the ledger row; it is the
    lookup exposed by `scripts/mcp_servers/control_api.py` (Plan D-3), bound by the
    registration helper. `row_limit` keeps the reply far from the maintenance frame cap,
    and `timeout` and `socket_path` reach the maintenance socket.
    """

    def __init__(
        self,
        created_epoch_lookup: CreatedEpochLookup,
        *,
        row_limit: int = DEFAULT_RECONCILE_ROW_LIMIT,
        timeout: float = ipc_protocol.DEFAULT_REQUEST_TIMEOUT_SECONDS,
        socket_path: str | None = None,
    ) -> None:
        self._created_epoch_lookup = created_epoch_lookup
        self._row_limit = row_limit
        self._timeout = timeout
        self._socket_path = socket_path

    def reconcile(
        self, tool_name: str, call_key: str, snapshot: Mapping[str, str]
    ) -> ReconcileEvidence:
        """Return evidence for one call whose response was lost; never re-execute."""
        start = self._created_epoch_lookup(call_key)
        if start is None:
            # The period cannot be built, so the query cannot be made (REQ-003).
            return _unverifiable()
        now = time.time()
        try:
            request = parse_maintenance_request(
                {
                    "kind": KIND_QUERY,
                    "arguments": {
                        "period_start": str(int(start)),
                        "period_end": str(int(now)),
                        "filter_column": "idempotency_key_hash",
                        "filter_value": idempotency_key_hash(call_key),
                        "limit": str(self._row_limit),
                    },
                }
            )
            reply = run_command(
                request, socket_path=self._socket_path, timeout=self._timeout
            )
        except (ProtocolError, MaintenanceUnreachableError):
            # The redaction filter keeps the socket path out of the line; the failure is
            # reported without the exception text, which can carry the path.
            logger.warning(
                f"audit reconciler could not reach the maintenance socket "
                f"(tool={tool_name}, key_hash={idempotency_key_hash(call_key)})"
            )
            return _unverifiable()
        if not reply.get("ok") or reply.get("truncated"):
            # A refused query or a truncated reply is an answer that cannot be read.
            return _unverifiable()
        rows = reply.get("rows") or ()
        return ReconcileEvidence(outcome=classify_rows(rows), digest=_rows_digest(rows))


def register_audit_reconcilers(
    entries: Iterable[Mapping[str, Any]],
    created_epoch_lookup: CreatedEpochLookup,
) -> int:
    """Register this process's audit reconcilers (bootstrap seam, REQ-004).

    For every tool entry whose declared `reconciliation_policy` is `local_state` or
    `external_state` and that has no entry in the control-API registry yet, register the
    audit reconciler bound to `created_epoch_lookup`. Entries without a name or policy
    are skipped, matching the fail-safe shape of `configure_tool_retry_policies`, and an
    existing registration (the dispatch reconciler) is left in place. Returns the number
    of registrations made.
    """
    already = set(control_api.reconciled_tools())
    registered = 0
    for entry in entries:
        name = entry.get("name")
        if (
            not name
            or entry.get("reconciliation_policy") not in _RECONCILIABLE_POLICIES
        ):
            continue
        if name in already:
            continue
        control_api.register_reconciler(
            str(name), AuditReconciler(created_epoch_lookup)
        )
        registered += 1
    return registered
