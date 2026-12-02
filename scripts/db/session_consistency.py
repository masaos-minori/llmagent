#!/usr/bin/env python3
"""scripts/db/session_consistency.py — Session domain logical consistency verification.

Mirrors rag_consistency.py's three-part shape:
  - frozen report dataclass (counts + affected-identifier tuples, None when not applicable)
  - check_session_consistency(db) collector with per-group try/except isolation
  - is_consistent(report) predicate

Canonical group: _check_canonical_relations and _check_canonical_values
are added beside the existing groups, so the legacy orphan memory_links count stays reported.
"""

import math
import sqlite3
import struct

from shared.schema_fingerprint import assert_matches

from db.helper import SQLiteHelper
from db.models import SessionConsistencyReport
from db.schema_sql import build_session_schema_sql
from db.store_protocols import get_embedding_dims, validate_embedding_blob

#: Enum and importance bounds mirror the canonical DDL CHECK constraints, which are the
#: SSOT for the canonical shape. The enums themselves live in `agent/memory/enums.py`, and the
#: import-layer contract forbids db → agent, so these counters read the same literals
#: from the db side rather than importing the DTO contract.
_EVENT_TYPE_VALUES: tuple[str, ...] = (
    "failure",
    "resolution",
    "review_finding",
    "investigation_result",
    "work_result",
    "decision_history",
)
_RESOLUTION_STATE_VALUES: tuple[str, ...] = ("unresolved", "resolved", "verified")
_RELATION_TYPE_VALUES: tuple[str, ...] = (
    "duplicate_of",
    "resolution_of",
    "evidence_of",
)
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


def _collect_basic_counts(db: SQLiteHelper) -> tuple[int, int, int]:
    """Return (sessions_count, messages_count, memories_count)."""
    sessions = db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    messages = db.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    memories = db.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
    return sessions, messages, memories


def _collect_referential_validity(
    db: SQLiteHelper,
) -> tuple[int, int, tuple[int, ...] | None, tuple[tuple[str, str], ...] | None]:
    """Return (orphaned_message_count, orphaned_memory_link_count, affected_msg_ids, affected_mem_links)."""
    orphaned_message_count = db.execute(
        "SELECT COUNT(*) FROM messages WHERE session_id NOT IN (SELECT session_id FROM sessions)"
    ).fetchone()[0]
    affected_msg_ids: tuple[int, ...] | None = None
    if orphaned_message_count > 0:
        rows = db.execute(
            "SELECT message_id FROM messages WHERE session_id NOT IN (SELECT session_id FROM sessions) LIMIT 10"
        ).fetchall()
        affected_msg_ids = tuple(r[0] for r in rows)

    orphaned_memory_link_count = db.execute(
        "SELECT COUNT(*) FROM memory_links WHERE src_id NOT IN (SELECT memory_id FROM memories) OR dst_id NOT IN (SELECT memory_id FROM memories)"
    ).fetchone()[0]
    affected_mem_links: tuple[tuple[str, str], ...] | None = None
    if orphaned_memory_link_count > 0:
        rows = db.execute(
            "SELECT src_id, dst_id FROM memory_links WHERE src_id NOT IN (SELECT memory_id FROM memories) OR dst_id NOT IN (SELECT memory_id FROM memories) LIMIT 10"
        ).fetchall()
        affected_mem_links = tuple((r[0], r[1]) for r in rows)

    return (
        orphaned_message_count,
        orphaned_memory_link_count,
        affected_msg_ids,
        affected_mem_links,
    )


def _check_canonical_relations(
    db: SQLiteHelper,
) -> tuple[int, int, int, int, int, int, int, int]:
    """Return (events, fts, vec, relations, fts_gap, fts_orphan, vec_orphan, relation_orphan).

    Canonical entries are counted beside the legacy referential group, so the orphan
    memory_links count stays part of the report until the amem008 cutover. Orphans are
    index or relation rows that do not resolve to a canonical event.

    There is no Vector gap counter: an event with no embedding is a valid canonical
    state (AC-04, Vector stays optional), so only orphan Vector rows are a finding.
    FTS coverage is required by the canonical save contract, so a canonical event with
    no FTS entry is the fts_gap finding.
    """
    events = db.execute("SELECT COUNT(*) FROM episodic_events").fetchone()[0]
    fts = db.execute("SELECT COUNT(*) FROM episodic_events_fts").fetchone()[0]
    vec = db.execute("SELECT COUNT(*) FROM episodic_events_vec").fetchone()[0]
    relations = db.execute("SELECT COUNT(*) FROM episodic_relations").fetchone()[0]

    fts_orphan = db.execute(
        "SELECT COUNT(*) FROM episodic_events_fts WHERE event_id NOT IN (SELECT event_id FROM episodic_events)"
    ).fetchone()[0]
    vec_orphan = db.execute(
        "SELECT COUNT(*) FROM episodic_events_vec WHERE event_id NOT IN (SELECT event_id FROM episodic_events)"
    ).fetchone()[0]
    relation_orphan = db.execute(
        "SELECT COUNT(*) FROM episodic_relations WHERE source_event_id NOT IN (SELECT event_id FROM episodic_events) OR target_event_id NOT IN (SELECT event_id FROM episodic_events)"
    ).fetchone()[0]

    return (
        events,
        fts,
        vec,
        relations,
        max(0, events - fts),
        fts_orphan,
        vec_orphan,
        relation_orphan,
    )


def _check_canonical_values(db: SQLiteHelper) -> tuple[int, int, int, int, int, int]:
    """Return (invalid_event_type, invalid_resolution_state, invalid_relation_type,
    importance_out_of_range, dimension_mismatch, non_finite_embedding) counts.
    """
    invalid_event_type = db.execute(
        "SELECT COUNT(*) FROM episodic_events WHERE event_type NOT IN (?,?,?,?,?,?)",
        _EVENT_TYPE_VALUES,
    ).fetchone()[0]
    invalid_resolution_state = db.execute(
        "SELECT COUNT(*) FROM episodic_events WHERE resolution_state NOT IN (?,?,?)",
        _RESOLUTION_STATE_VALUES,
    ).fetchone()[0]
    invalid_relation_type = db.execute(
        "SELECT COUNT(*) FROM episodic_relations WHERE relation_type NOT IN (?,?,?)",
        _RELATION_TYPE_VALUES,
    ).fetchone()[0]
    importance_out_of_range = db.execute(
        "SELECT COUNT(*) FROM episodic_events WHERE importance < ? OR importance > ?",
        (_IMPORTANCE_MIN, _IMPORTANCE_MAX),
    ).fetchone()[0]

    # One pass over the Vector rows: the dimension rule is the shared one in
    # store_protocols, and a non-finite value can only be read from a blob whose
    # dimension already matches, so the two counters share the loop.
    dimension_mismatch = non_finite_embedding = 0
    unpack_format = f"<{get_embedding_dims()}f"
    for row in db.execute("SELECT embedding FROM episodic_events_vec").fetchall():
        blob = row[0]
        try:
            validate_embedding_blob(blob)
        except (TypeError, ValueError):
            dimension_mismatch += 1
            continue
        if any(
            not math.isfinite(value) for value in struct.unpack(unpack_format, blob)
        ):
            non_finite_embedding += 1

    return (
        invalid_event_type,
        invalid_resolution_state,
        invalid_relation_type,
        importance_out_of_range,
        dimension_mismatch,
        non_finite_embedding,
    )


def _check_read_smoke_test(db: SQLiteHelper) -> bool:
    """Verify each required table can be read without raising."""
    required_tables = [
        "sessions",
        "messages",
        "memories",
        "memories_fts",
        "memory_links",
        "session_diagnostics",
        "memories_vec",
    ]
    for table in required_tables:
        try:
            db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()  # nosec B608 — table names are hardcoded constants from required_tables, not user-controlled
        except sqlite3.Error:
            return False
    return True


def _check_schema_fingerprint(db: SQLiteHelper) -> None:
    """Assert the live schema matches the canonical session DDL.

    Replaces the existence-only required_tables check: any column, index,
    constraint, foreign-key, or trigger deviation raises the fingerprint
    refusal (RuntimeError), which carries the archive-and-recreate guidance.
    Virtual tables (``memories_vec``, ``memories_fts``) are required by name
    only; their shape is excluded (UNK-01). The database is only inspected.
    """
    conn = db.conn
    if conn is None:
        raise RuntimeError("session_consistency: database connection is not open")
    assert_matches(
        conn, build_session_schema_sql(get_embedding_dims()), label="session.sqlite"
    )


def check_session_consistency(db: SQLiteHelper) -> SessionConsistencyReport:
    """Return a SessionConsistencyReport for the given database connection.

    Every query is read-only. The canonical fingerprint is asserted first: a
    schema mismatch raises RuntimeError (archive-and-recreate) instead of
    passing an existence-only check. Orphan detection uses the same pattern as
    check_rag_consistency(): per-group try/except isolation so one failing check
    group does not abort the others. The canonical groups are added beside the
    existing ones; the existing groups and the predicate are unchanged.
    """
    diagnostic_errors: list[str] = []

    # Shape gate first: drift raises, it is not reportable.
    _check_schema_fingerprint(db)

    # Initialize default values
    sessions = messages = memories = 0
    orphaned_message_count = orphaned_memory_link_count = 0
    session_diagnostics_readable = False
    read_smoke_test_ok = False
    affected_orphaned_message_ids: tuple[int, ...] | None = None
    affected_orphaned_memory_link_pairs: tuple[tuple[str, str], ...] | None = None

    # Canonical group defaults (amem003 REQ-011): counts only, no row content.
    (
        canonical_events,
        canonical_fts,
        canonical_vec,
        canonical_relations,
        canonical_fts_gap,
        canonical_fts_orphan_count,
        canonical_vec_orphan_count,
        canonical_relation_orphan_count,
    ) = (0,) * 8
    (
        invalid_event_type_count,
        invalid_resolution_state_count,
        invalid_relation_type_count,
        importance_out_of_range_count,
        embedding_dimension_mismatch_count,
        non_finite_embedding_count,
    ) = (0,) * 6

    # Collect basic counts
    try:
        sessions, messages, memories = _collect_basic_counts(db)
    except sqlite3.Error as e:
        diagnostic_errors.append(f"Basic counts collection failed: {e}")

    # Check referential validity
    try:
        (
            orphaned_message_count,
            orphaned_memory_link_count,
            affected_orphaned_message_ids,
            affected_orphaned_memory_link_pairs,
        ) = _collect_referential_validity(db)
    except sqlite3.Error as e:
        diagnostic_errors.append(f"Referential validity check failed: {e}")

    # Check session diagnostics readable
    try:
        db.execute("SELECT COUNT(*) FROM session_diagnostics").fetchone()
        session_diagnostics_readable = True
    except sqlite3.Error:
        pass

    # Read smoke test
    try:
        read_smoke_test_ok = _check_read_smoke_test(db)
    except sqlite3.Error as e:
        diagnostic_errors.append(f"Read smoke test failed: {e}")

    # Canonical relation integrity (added group; the groups above are unchanged)
    try:
        (
            canonical_events,
            canonical_fts,
            canonical_vec,
            canonical_relations,
            canonical_fts_gap,
            canonical_fts_orphan_count,
            canonical_vec_orphan_count,
            canonical_relation_orphan_count,
        ) = _check_canonical_relations(db)
    except sqlite3.Error as e:
        diagnostic_errors.append(f"Canonical relation check failed: {e}")

    # Canonical value validation (added group)
    try:
        (
            invalid_event_type_count,
            invalid_resolution_state_count,
            invalid_relation_type_count,
            importance_out_of_range_count,
            embedding_dimension_mismatch_count,
            non_finite_embedding_count,
        ) = _check_canonical_values(db)
    except sqlite3.Error as e:
        diagnostic_errors.append(f"Canonical value check failed: {e}")

    report = SessionConsistencyReport(
        sessions=sessions,
        messages=messages,
        memories=memories,
        orphaned_message_count=orphaned_message_count,
        orphaned_memory_link_count=orphaned_memory_link_count,
        session_diagnostics_readable=session_diagnostics_readable,
        read_smoke_test_ok=read_smoke_test_ok,
        affected_orphaned_message_ids=affected_orphaned_message_ids,
        affected_orphaned_memory_link_pairs=affected_orphaned_memory_link_pairs,
        diagnostic_errors=tuple(diagnostic_errors) if diagnostic_errors else None,
        canonical_events=canonical_events,
        canonical_fts=canonical_fts,
        canonical_vec=canonical_vec,
        canonical_relations=canonical_relations,
        canonical_fts_gap=canonical_fts_gap,
        canonical_fts_orphan_count=canonical_fts_orphan_count,
        canonical_vec_orphan_count=canonical_vec_orphan_count,
        canonical_relation_orphan_count=canonical_relation_orphan_count,
        invalid_event_type_count=invalid_event_type_count,
        invalid_resolution_state_count=invalid_resolution_state_count,
        invalid_relation_type_count=invalid_relation_type_count,
        importance_out_of_range_count=importance_out_of_range_count,
        embedding_dimension_mismatch_count=embedding_dimension_mismatch_count,
        non_finite_embedding_count=non_finite_embedding_count,
    )
    return report


def _has_canonical_findings(report: SessionConsistencyReport) -> bool:
    """Return True when any canonical finding count in the report is above zero."""
    return any(getattr(report, name) > 0 for name in _CANONICAL_FINDING_FIELDS)


def is_consistent(report: SessionConsistencyReport) -> bool:
    """Return True only when all consistency checks pass.

    Consistent requires: no orphaned messages, no orphaned memory links,
    session diagnostics readable, read smoke test passes, no diagnostic errors,
    and no canonical finding counts above zero.
    """
    consistent: bool = (
        report.orphaned_message_count == 0
        and report.orphaned_memory_link_count == 0
        and report.session_diagnostics_readable
        and report.read_smoke_test_ok
        and not report.diagnostic_errors
        and not _has_canonical_findings(report)
    )
    return consistent
