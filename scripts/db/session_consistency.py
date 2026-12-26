#!/usr/bin/env python3
"""scripts/db/session_consistency.py — Session domain logical consistency verification.

Mirrors rag_consistency.py's three-part shape:
  - frozen report dataclass (counts + affected-identifier tuples, None when not applicable)
  - check_session_consistency(db) collector with per-group try/except isolation
  - is_consistent(report) predicate

Canonical group: _check_canonical_relations and _check_canonical_values
are added beside the referential group.
"""

import math
import sqlite3
import struct
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from itertools import groupby

import orjson
from shared.episodic_values import (
    EVENT_TYPE_VALUES,
    RELATION_TYPE_VALUES,
    RESOLUTION_STATE_VALUES,
)
from shared.schema_fingerprint import assert_matches
from shared.vector_validation import get_embedding_dims, validate_embedding_blob

from db.helper import SQLiteHelper
from db.models import SessionConsistencyReport
from db.schema_sql import canonical_ddl

#: The enum values come from `shared.episodic_values`, the contract home that both layers
#: import because the import-layer contract forbids db → agent; the pins live in
#: `tests/db/test_session_consistency.py`. The canonical DDL CHECK constraints, composed
#: from the same shared values, stay the SSOT for the canonical shape. The importance
#: bounds are numeric mirrors that remain local definitions in this module.
_IMPORTANCE_MIN = 0.0
_IMPORTANCE_MAX = 1.0

#: Report fields that indicate a canonical inconsistency, as opposed to the plain row
#: counts the report also carries. The recovery verification summary labels the same
#: fields, so this is the predicate's view of the canonical group.
_CANONICAL_FINDING_FIELDS: tuple[str, ...] = (
    "canonical_fts_gap",
    "canonical_fts_orphan_count",
    "canonical_vec_orphan_count",
    "canonical_relation_orphan_count",
    "invalid_event_type_count",
    "invalid_resolution_state_count",
    "invalid_relation_type_count",
    "importance_out_of_range_count",
    "embedding_dimension_mismatch_count",
    "non_finite_embedding_count",
)


@dataclass(frozen=True)
class _CanonicalRelations:
    """Canonical row counts and orphans; field names are the report's."""

    canonical_events: int = 0
    canonical_fts: int = 0
    canonical_vec: int = 0
    canonical_relations: int = 0
    canonical_fts_gap: int = 0
    canonical_fts_orphan_count: int = 0
    canonical_vec_orphan_count: int = 0
    canonical_relation_orphan_count: int = 0


@dataclass(frozen=True)
class _CanonicalValues:
    """Canonical value violations; field names are the report's."""

    invalid_event_type_count: int = 0
    invalid_resolution_state_count: int = 0
    invalid_relation_type_count: int = 0
    importance_out_of_range_count: int = 0
    embedding_dimension_mismatch_count: int = 0
    non_finite_embedding_count: int = 0


def is_valid_tool_calls(value: object) -> bool:
    """Return True for a list of objects that each carry an id and a function name."""
    if not isinstance(value, list):
        return False
    for call in value:
        if not isinstance(call, Mapping):
            return False
        function = call.get("function")
        if not isinstance(call.get("id"), str) or not call["id"]:
            return False
        if not isinstance(function, Mapping) or not isinstance(
            function.get("name"), str
        ):
            return False
    return True


def unpaired_tool_rows(rows: Sequence[Mapping[str, object]]) -> list[int]:
    """Return the indexes of the tool rows that no preceding call declares.

    A tool row is paired when it belongs to the run of tool rows directly after a
    message whose ``tool_calls`` (parsed, valid shape) declare its
    ``tool_call_id``; each declaration answers one row.
    """
    unpaired: list[int] = []
    pending: Counter[object] = Counter()
    for index, row in enumerate(rows):
        if row.get("role") == "tool":
            call_id = row.get("tool_call_id")
            if pending[call_id] > 0:
                pending[call_id] -= 1
            else:
                unpaired.append(index)
            continue
        calls = row.get("tool_calls")
        pending = (
            Counter(call["id"] for call in calls)
            if row.get("role") == "assistant" and isinstance(calls, list)
            else Counter()
        )
    return unpaired


def _parsed_tool_calls(raw: str) -> list[object] | None:
    """Return the stored ``tool_calls`` value, or None when it is unreadable."""
    try:
        value = orjson.loads(raw)
    except orjson.JSONDecodeError:
        return None
    return value if is_valid_tool_calls(value) else None


def _collect_tool_row_damage(db: SQLiteHelper) -> tuple[int, int]:
    """Return (invalid tool_calls values, unpaired tool rows), as a load sees them."""
    invalid = unpaired = 0
    rows = db.execute(
        "SELECT session_id, role, tool_calls, tool_call_id FROM messages"
        " WHERE NOT (role = 'system' AND content LIKE '[Memory position]%')"
        " ORDER BY session_id, message_id"
    )
    for _, group in groupby(rows, key=lambda r: r[0]):
        parsed: list[dict[str, object]] = []
        for _, role, raw, call_id in group:
            calls = _parsed_tool_calls(raw) if raw else None
            invalid += bool(raw) and calls is None
            parsed.append({"role": role, "tool_calls": calls, "tool_call_id": call_id})
        unpaired += len(unpaired_tool_rows(parsed))
    return invalid, unpaired


def _placeholders(values: tuple[str, ...]) -> str:
    """One `?` per value, for an `IN (...)` list."""
    return ",".join("?" * len(values))


def _collect_basic_counts(db: SQLiteHelper) -> tuple[int, int]:
    """Return (sessions_count, messages_count)."""
    sessions = db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    messages = db.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    return sessions, messages


def _collect_referential_validity(
    db: SQLiteHelper,
) -> tuple[int, tuple[int, ...] | None]:
    """Return (orphaned_message_count, affected_msg_ids)."""
    orphaned_message_count = db.execute(
        "SELECT COUNT(*) FROM messages WHERE session_id NOT IN (SELECT session_id FROM sessions)"
    ).fetchone()[0]
    affected_msg_ids: tuple[int, ...] | None = None
    if orphaned_message_count > 0:
        rows = db.execute(
            "SELECT message_id FROM messages WHERE session_id NOT IN (SELECT session_id FROM sessions) LIMIT 10"
        ).fetchall()
        affected_msg_ids = tuple(r[0] for r in rows)

    return orphaned_message_count, affected_msg_ids


def _check_canonical_relations(
    db: SQLiteHelper, *, vector_enabled: bool = True
) -> _CanonicalRelations:
    """Return the canonical row counts and orphan counts.

    Canonical entries are counted beside the referential group. Orphans are
    index or relation rows that do not resolve to a canonical event.

    There is no Vector gap counter: an event with no embedding is a valid canonical
    state (AC-04, Vector stays optional), so only orphan Vector rows are a finding.
    FTS coverage is required by the canonical save contract, so a canonical event with
    no FTS entry is the fts_gap finding.
    """
    events = db.execute("SELECT COUNT(*) FROM episodic_events").fetchone()[0]
    fts = db.execute("SELECT COUNT(*) FROM episodic_events_fts").fetchone()[0]
    vec = 0
    if vector_enabled:
        vec = db.execute("SELECT COUNT(*) FROM episodic_events_vec").fetchone()[0]
    relations = db.execute("SELECT COUNT(*) FROM episodic_relations").fetchone()[0]

    fts_orphan = db.execute(
        "SELECT COUNT(*) FROM episodic_events_fts WHERE event_id NOT IN (SELECT event_id FROM episodic_events)"
    ).fetchone()[0]
    vec_orphan = 0
    if vector_enabled:
        vec_orphan = db.execute(
            "SELECT COUNT(*) FROM episodic_events_vec WHERE event_id NOT IN (SELECT event_id FROM episodic_events)"
        ).fetchone()[0]
    relation_orphan = db.execute(
        "SELECT COUNT(*) FROM episodic_relations WHERE source_event_id NOT IN (SELECT event_id FROM episodic_events) OR target_event_id NOT IN (SELECT event_id FROM episodic_events)"
    ).fetchone()[0]

    return _CanonicalRelations(
        canonical_events=events,
        canonical_fts=fts,
        canonical_vec=vec,
        canonical_relations=relations,
        canonical_fts_gap=max(0, events - fts),
        canonical_fts_orphan_count=fts_orphan,
        canonical_vec_orphan_count=vec_orphan,
        canonical_relation_orphan_count=relation_orphan,
    )


def _check_canonical_values(
    db: SQLiteHelper, *, vector_enabled: bool = True
) -> _CanonicalValues:
    """Return the canonical value violation counts."""
    invalid_event_type = db.execute(
        f"SELECT COUNT(*) FROM episodic_events WHERE event_type NOT IN ({_placeholders(EVENT_TYPE_VALUES)})",  # nosec B608 — only "?" placeholders are interpolated
        EVENT_TYPE_VALUES,
    ).fetchone()[0]
    invalid_resolution_state = db.execute(
        f"SELECT COUNT(*) FROM episodic_events WHERE resolution_state NOT IN ({_placeholders(RESOLUTION_STATE_VALUES)})",  # nosec B608 — only "?" placeholders are interpolated
        RESOLUTION_STATE_VALUES,
    ).fetchone()[0]
    invalid_relation_type = db.execute(
        f"SELECT COUNT(*) FROM episodic_relations WHERE relation_type NOT IN ({_placeholders(RELATION_TYPE_VALUES)})",  # nosec B608 — only "?" placeholders are interpolated
        RELATION_TYPE_VALUES,
    ).fetchone()[0]
    importance_out_of_range = db.execute(
        "SELECT COUNT(*) FROM episodic_events WHERE importance < ? OR importance > ?",
        (_IMPORTANCE_MIN, _IMPORTANCE_MAX),
    ).fetchone()[0]

    # One pass over the Vector rows: the dimension rule is the shared one in
    # shared.vector_validation, and a non-finite value can only be read from a blob whose
    # dimension already matches, so the two counters share the loop.
    dimension_mismatch = non_finite_embedding = 0
    unpack_format = f"<{get_embedding_dims()}f"
    vector_rows = (
        db.execute("SELECT embedding FROM episodic_events_vec").fetchall()
        if vector_enabled
        else []
    )
    for row in vector_rows:
        blob = row[0]
        try:
            validate_embedding_blob(blob)
        except TypeError, ValueError:
            dimension_mismatch += 1
            continue
        if any(
            not math.isfinite(value) for value in struct.unpack(unpack_format, blob)
        ):
            non_finite_embedding += 1

    return _CanonicalValues(
        invalid_event_type_count=invalid_event_type,
        invalid_resolution_state_count=invalid_resolution_state,
        invalid_relation_type_count=invalid_relation_type,
        importance_out_of_range_count=importance_out_of_range,
        embedding_dimension_mismatch_count=dimension_mismatch,
        non_finite_embedding_count=non_finite_embedding,
    )


def _check_read_smoke_test(db: SQLiteHelper) -> bool:
    """Verify each required table can be read without raising."""
    required_tables = [
        "sessions",
        "messages",
        "session_diagnostics",
    ]
    for table in required_tables:
        try:
            db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()  # nosec B608 — table names are hardcoded constants from required_tables, not user-controlled
        except sqlite3.Error:
            return False
    return True


def _check_schema_fingerprint(db: SQLiteHelper, vector_enabled: bool = True) -> None:
    """Assert the live schema matches the canonical session DDL.

    Replaces the existence-only required_tables check: any column, index,
    constraint, foreign-key, or trigger deviation raises the fingerprint
    refusal (RuntimeError), which carries the archive-and-recreate guidance.
    Virtual tables are required by name only for the ``vec0`` module; an FTS5
    definition is compared by text (UNK-01). The database is only inspected.
    """
    conn = db.conn
    if conn is None:
        raise RuntimeError("session_consistency: database connection is not open")
    assert_matches(
        conn,
        canonical_ddl("session", vector_enabled=vector_enabled),
        label="session.sqlite",
    )


# Result of the referential check before it has run: a count and no affected ids
_NO_ORPHANS: tuple[int, tuple[int, ...] | None] = (0, None)


def _probe[T](label: str, errors: list[str], default: T, probe: Callable[[], T]) -> T:
    """Run one check group; on a database error record it and return `default`."""
    try:
        return probe()
    except sqlite3.Error as e:
        errors.append(f"{label} failed: {e}")
        return default


def _session_diagnostics_readable(db: SQLiteHelper) -> bool:
    """Whether the session_diagnostics table can be read."""
    try:
        db.execute("SELECT COUNT(*) FROM session_diagnostics").fetchone()
    except sqlite3.Error:
        return False
    return True


def check_session_consistency(
    db: SQLiteHelper, *, vector_enabled: bool = True
) -> SessionConsistencyReport:
    """Return a SessionConsistencyReport for the given database connection.

    Every query is read-only. The canonical fingerprint is asserted first: a
    schema mismatch raises RuntimeError (archive-and-recreate) instead of
    passing an existence-only check. `vector_enabled` selects the schema mode the
    fingerprint expects; in the vector-disabled mode no Vector query runs and the
    Vector counters stay zero. Orphan detection uses the same pattern as
    check_rag_consistency(): per-group try/except isolation so one failing check
    group does not abort the others. The canonical groups are added beside the
    referential group, which now covers messages only; the predicate is unchanged.
    """
    diagnostic_errors: list[str] = []

    # Shape gate first: drift raises, it is not reportable.
    _check_schema_fingerprint(db, vector_enabled)

    sessions, messages = _probe(
        "Basic counts collection",
        diagnostic_errors,
        (0, 0),
        lambda: _collect_basic_counts(db),
    )
    orphaned_message_count, affected_orphaned_message_ids = _probe(
        "Referential validity check",
        diagnostic_errors,
        _NO_ORPHANS,
        lambda: _collect_referential_validity(db),
    )

    session_diagnostics_readable = _session_diagnostics_readable(db)

    read_smoke_test_ok = _probe(
        "Read smoke test",
        diagnostic_errors,
        False,
        lambda: _check_read_smoke_test(db),
    )

    # Canonical relation integrity (added group; the groups above are unchanged).
    # Canonical group defaults (amem003 REQ-011): counts only, no row content.
    relations = _probe(
        "Canonical relation check",
        diagnostic_errors,
        _CanonicalRelations(),
        lambda: _check_canonical_relations(db, vector_enabled=vector_enabled),
    )

    # Canonical value validation (added group)
    values = _probe(
        "Canonical value check",
        diagnostic_errors,
        _CanonicalValues(),
        lambda: _check_canonical_values(db, vector_enabled=vector_enabled),
    )

    # Warnings only: damaged content must not fail a recovery verification.
    invalid_tool_calls, unpaired_tools = _probe(
        "Tool row check",
        diagnostic_errors,
        (0, 0),
        lambda: _collect_tool_row_damage(db),
    )

    report = SessionConsistencyReport(
        invalid_tool_calls_count=invalid_tool_calls,
        unpaired_tool_row_count=unpaired_tools,
        sessions=sessions,
        messages=messages,
        orphaned_message_count=orphaned_message_count,
        session_diagnostics_readable=session_diagnostics_readable,
        read_smoke_test_ok=read_smoke_test_ok,
        affected_orphaned_message_ids=affected_orphaned_message_ids,
        diagnostic_errors=tuple(diagnostic_errors) if diagnostic_errors else None,
        **asdict(relations),
        **asdict(values),
    )
    return report


def _has_canonical_findings(report: SessionConsistencyReport) -> bool:
    """Return True when any canonical finding count in the report is above zero."""
    return any(getattr(report, name) > 0 for name in _CANONICAL_FINDING_FIELDS)


def is_consistent(report: SessionConsistencyReport) -> bool:
    """Return True only when all consistency checks pass.

    Consistent requires: no orphaned messages,
    session diagnostics readable, read smoke test passes, no diagnostic errors,
    and no canonical finding counts above zero.
    """
    consistent: bool = (
        report.orphaned_message_count == 0
        and report.session_diagnostics_readable
        and report.read_smoke_test_ok
        and not report.diagnostic_errors
        and not _has_canonical_findings(report)
    )
    return consistent
