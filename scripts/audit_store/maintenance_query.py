"""scripts/audit_store/maintenance_query.py — The bounded read path of the audit store.

Query is the store's only read path for an operator question (REQ-002). The statement is a
fixed template: the projection is a literal, the filter column is taken from a closed
whitelist, and every value is a bound parameter, so no SQL text, table name or column name
comes from the caller. The period is mandatory and bounded by `query_max_period_days`, and
the result is bounded by `query_row_cap`; a request argument cannot widen either.

The row payload is the projection the reply contract owns (`QUERY_ROW_FIELDS` in
`scripts/audit_store/maintenance_protocol.py`): `details_json` and the hash-chain fields are
not read, so the reply shape stays inside the configured maintenance frame limit.

One `maintenance_op` record is appended per completed run through the normal append path, as
`scripts/audit_store/retention.py` does, so its chain position is the store's and not this
module's. A refused request appends nothing: the run never started. `audit_events` is the only
query target, the table the maintenance read grant covers.
"""

from __future__ import annotations

import math
import sqlite3
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from audit_store.events import AuditEvent, detail_value
from audit_store.maintenance_protocol import MaintenanceRequest
from audit_store.writer_config import WriterConfig

# Source value the run record carries; the identity fields are stamped by the append path.
SOURCE = "maintenance"
OP_QUERY = "query"

# Filter columns REQ-002 lists. Names only: a value that looks like a statement is refused
# before any statement is built.
FILTER_COLUMNS = frozenset(
    {
        "event_type",
        "service",
        "stream_id",
        "session_id",
        "turn_id",
        "workflow_id",
        "task_id",
        "operation_id",
        "request_id",
        "tool_name",
        "outcome",
        "error_code",
        "actor_id_hash",
        "target_id",
        "idempotency_key_hash",
    }
)

# The projection in contract field order. The tests pin that these names are the reply
# contract's 17 identification fields plus the two outcome fields the Writer outage rule
# reads, so the statement's column list and the reply shape cannot drift apart.
ROW_FIELDS = (
    "event_id",
    "schema_version",
    "event_type",
    "occurred_at",
    "recorded_at",
    "service",
    "stream_id",
    "event_seq",
    "source",
    "actor_type",
    "actor_id_hash",
    "session_id",
    "turn_id",
    "workflow_id",
    "task_id",
    "operation_id",
    "request_id",
    "outcome",
    "write_outcome",
)

# Fixed statement template (AC-8). The projection list is a literal built from `ROW_FIELDS`,
# the period predicate is a literal, and the only substituted name is a whitelist column, so
# the statement structure is the same for every run and the row limit stays a bound parameter.
_SELECT_ROW = (
    "SELECT {projection} FROM audit_events WHERE occurred_at >= ? AND occurred_at <= ?"
)
_SELECT_WITH_FILTER = f"{_SELECT_ROW} AND {{column}} = ? LIMIT ?"
_SELECT_WITHOUT_FILTER = f"{_SELECT_ROW} LIMIT ?"

SECONDS_PER_DAY = 86400.0


class QueryError(RuntimeError):
    """A query request that the closed statement set cannot serve."""


@dataclass(frozen=True)
class QueryResult:
    """One run's rows and the truncation flag the reply reports."""

    rows: list[dict[str, Any]] = field(default_factory=list)
    truncated: bool = False


def resolve_period(
    arguments: dict[str, str], config: WriterConfig
) -> tuple[float, float]:
    """Resolve the mandatory period from the request's named arguments.

    The protocol keeps every argument a non-empty string, so the numbers are read here; a
    value that is not a finite number is refused before any statement is built. The bound is
    the configured one, never the request's.
    """
    values: list[float] = []
    for name in ("period_start", "period_end"):
        text = arguments.get(name, "")
        if not text:
            raise QueryError(f"missing period argument: {name}")
        try:
            value = float(text)
        except ValueError as exc:
            raise QueryError(f"period argument is not a number: {name}") from exc
        if not math.isfinite(value) or value < 0.0:
            raise QueryError(f"period argument is not a usable number: {name}")
        values.append(value)
    start, end = values
    if start > end:
        raise QueryError("period is reversed")
    if end - start > config.query_max_period_days * SECONDS_PER_DAY:
        raise QueryError(
            f"period exceeds the configured bound of {config.query_max_period_days} days"
        )
    return start, end


def resolve_row_cap(arguments: dict[str, str], config: WriterConfig) -> int:
    """The requested row limit, refused when it would widen the configured cap."""
    text = arguments.get("limit", "")
    if not text:
        return config.query_row_cap
    try:
        limit = int(text)
    except ValueError as exc:
        raise QueryError("limit is not an integer") from exc
    if limit <= 0:
        raise QueryError("limit must be a positive integer")
    if limit > config.query_row_cap:
        raise QueryError(f"limit exceeds the configured cap of {config.query_row_cap}")
    return limit


def build_statement(
    filter_column: str, projection: tuple[str, ...] = ROW_FIELDS
) -> str:
    """One closed statement, with the filter column taken from the whitelist only.

    Raises `QueryError` for a column outside the whitelist, before any statement text exists.
    The row limit is not part of the statement text: it is a bound parameter. The projection
    is a literal column list, so a caller cannot name a column it wants read.
    """
    if filter_column and filter_column not in FILTER_COLUMNS:
        raise QueryError(f"filter column outside the whitelist: {filter_column!r}")
    columns = ", ".join(projection)
    template = _SELECT_WITH_FILTER.format(projection=columns, column=filter_column)
    if not filter_column:
        template = _SELECT_WITHOUT_FILTER.format(projection=columns)
    return template


def read_rows(
    conn: sqlite3.Connection,
    *,
    projection: tuple[str, ...],
    period: tuple[float, float],
    filter_column: str,
    filter_value: str,
    cap: int,
) -> list[dict[str, Any]]:
    """Read one bounded run through the granted maintenance connection.

    This is the single read path for every maintenance kind, so the export writer cannot
    reach a column the query projection does not name plus its own added fields.
    """
    statement = build_statement(filter_column, projection)
    parameters: list[Any] = [period[0], period[1]]
    if filter_column:
        if not filter_value:
            raise QueryError("a filter column needs its value")
        parameters.append(filter_value)
    parameters.append(cap)
    return [dict(zip(projection, row)) for row in conn.execute(statement, parameters)]


def run_query(
    conn: sqlite3.Connection,
    *,
    append: Callable[[AuditEvent], str],
    config: WriterConfig,
    request: MaintenanceRequest,
) -> QueryResult:
    """Run one bounded query and append the record for it (REQ-002, REQ-003, REQ-008).

    `request` is the parsed maintenance request; only its named arguments are read here, and
    the values stay bound parameters. The projection excludes `details_json` and the
    hash-chain fields, so the reply shape is the reply contract's.
    """
    arguments = request.arguments
    period = resolve_period(arguments, config)
    column = arguments.get("filter_column", "")
    cap = resolve_row_cap(arguments, config)
    rows = read_rows(
        conn,
        projection=ROW_FIELDS,
        period=period,
        filter_column=column,
        filter_value=arguments.get("filter_value", ""),
        cap=cap,
    )
    result = QueryResult(rows=rows, truncated=len(rows) == cap)
    append(
        AuditEvent(
            event_id=str(uuid.uuid4()),
            event_type="maintenance_op",
            occurred_at=time.time(),
            source=SOURCE,
            outcome="ok",
            details_json={
                "op": detail_value(OP_QUERY),
                "rows_returned": detail_value(len(rows)),
                "truncated": detail_value(result.truncated),
                # No file is written by a query run, so the path key stays the empty value.
                "path_hash": detail_value(""),
            },
        )
    )
    return result
