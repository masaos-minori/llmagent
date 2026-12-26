#!/usr/bin/env python3
"""tests/db/test_session_consistency.py — Unit tests for check_session_consistency()/is_consistent().

Mirrors test_rag_consistency.py's structure: a _FakeSQLiteHelper wrapper around a real
in-memory sqlite3.Connection, a fixture schema derived from the canonical DDL SSOT
(vec0 replaced by plain stand-ins, UNK-01 name-only), and one test class per concern
group. The schema-shape gate is the shared fingerprint: drift raises RuntimeError.
"""

from __future__ import annotations

import re
import sqlite3
import struct
from typing import cast

import pytest
from agent.memory.enums import EventType, RelationType, ResolutionState
from db.recovery_verification import verify_logical
from db.schema_sql import build_session_schema_sql
from db.session_consistency import (
    check_session_consistency,
    is_consistent,
)
from shared.episodic_values import (
    EVENT_TYPE_VALUES,
    RELATION_TYPE_VALUES,
    RESOLUTION_STATE_DEFAULT,
    RESOLUTION_STATE_VALUES,
)

from tests.shared.vec0_ddl_helpers import plainize_vec0

# ── In-memory SQLite helper ───────────────────────────────────────────────────


class _FakeSQLiteHelper:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def fetchall(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        return self.conn.execute(sql, params).fetchall()

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self.conn.execute(sql, params)

    def commit(self) -> None:
        self.conn.commit()


# ── Schema (derived from the canonical DDL SSOT; vec0 replaced by a plain
# stand-in so the fixture builds without the sqlite-vec extension) ─────────────

#: Concrete embedding dimension for fixtures. Must match get_embedding_dims()
#: (Qwen3, 1024); the fingerprint compares virtual tables by name only (UNK-01),
#: so the dimension never reaches the compared shapes.
EMBED_DIMS = 1024

_VEC0_PLAIN_SUBSTITUTES: dict[str, str] = {
    # Canonical Vector stand-in (amem003 REQ-011). The shape gate compares vec0 tables by
    # name only, so a plain BLOB column is enough to read dimension and finite values.
    "episodic_events_vec": (
        "CREATE TABLE episodic_events_vec (event_id TEXT PRIMARY KEY, embedding BLOB)"
    ),
}


def _fallback_from_canonical(ddl: str) -> str:
    """Canonical DDL with each vec0 table replaced by this file's plain stand-in."""
    return cast(str, plainize_vec0(ddl, _VEC0_PLAIN_SUBSTITUTES))


_SESSION_SCHEMA = _fallback_from_canonical(build_session_schema_sql(EMBED_DIMS))


def _make_session_db() -> _FakeSQLiteHelper:
    """Create an in-memory SQLite database with the session schema."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(_SESSION_SCHEMA)
    conn.commit()
    return _FakeSQLiteHelper(conn)


# ── Canonical fixture helpers (amem003 REQ-011) ───────────────────────────────

# Float32 blobs sized for the fixture dimension: the all-zero blob is a valid embedding,
# the short one is the dimension finding, the NaN one is the finite-value finding.
VALID_EMBEDDING = bytes(EMBED_DIMS * 4)
SHORT_EMBEDDING = bytes(EMBED_DIMS * 4 - 4)
NON_FINITE_EMBEDDING = struct.pack("<f", float("nan")) + bytes(EMBED_DIMS * 4 - 4)


def _insert_event(
    db: _FakeSQLiteHelper,
    event_id: str,
    *,
    event_type: str = "work_result",
    resolution_state: str = "unresolved",
    importance: float = 0.5,
) -> None:
    """Insert one canonical event row."""
    db.execute(
        "INSERT INTO episodic_events(event_id, event_type, resolution_state, content, importance) VALUES (?, ?, ?, ?, ?)",
        (event_id, event_type, resolution_state, "canonical content", importance),
    )
    db.commit()


def _insert_event_bypassing_check(
    db: _FakeSQLiteHelper,
    *,
    event_id: str,
    event_type: str,
    resolution_state: str = "unresolved",
    importance: float = 0.5,
) -> None:
    """Insert an event whose value the canonical CHECK constraint would refuse.

    PRAGMA ignore_check_constraints corrupts the persisted rows without changing the schema,
    so the fingerprint gate still passes and the value counters are what reports the finding.
    """
    db.execute("PRAGMA ignore_check_constraints = ON")
    _insert_event(
        db,
        event_id,
        event_type=event_type,
        resolution_state=resolution_state,
        importance=importance,
    )


def _insert_fts_entry(db: _FakeSQLiteHelper, event_id: str) -> None:
    """Insert the FTS entry for a canonical event."""
    db.execute(
        "INSERT INTO episodic_events_fts(event_id, content, summary, entities) VALUES (?, ?, ?, ?)",
        (event_id, "canonical content", "", "[]"),
    )
    db.commit()


def _insert_vec_entry(db: _FakeSQLiteHelper, event_id: str, embedding: bytes) -> None:
    """Insert a Vector entry for a canonical event."""
    db.execute(
        "INSERT INTO episodic_events_vec(event_id, embedding) VALUES (?, ?)",
        (event_id, embedding),
    )
    db.commit()


def _insert_relation(
    db: _FakeSQLiteHelper,
    source: str,
    target: str,
    *,
    relation_type: str = "duplicate_of",
    bypass_check: bool = False,
) -> None:
    """Insert a canonical relation row.

    The fixture connection does not enforce foreign keys, so a relation that does not resolve
    to canonical events is representable; bypass_check does the same for the relation_type CHECK.
    """
    if bypass_check:
        db.execute("PRAGMA ignore_check_constraints = ON")
    db.execute(
        "INSERT INTO episodic_relations(source_event_id, target_event_id, relation_type) VALUES (?, ?, ?)",
        (source, target, relation_type),
    )
    db.commit()


# ── Tests ─────────────────────────────────────────────────────────────────────


class TestSessionConsistencyHealthy:
    """Tests for healthy (consistent) session database state."""

    def test_is_consistent_returns_true_on_healthy_db(self):
        db = _make_session_db()
        report = check_session_consistency(db)
        assert is_consistent(report) is True

    def test_all_checks_pass_on_healthy_db(self):
        db = _make_session_db()
        report = check_session_consistency(db)
        assert report.sessions >= 0
        assert report.messages >= 0
        assert report.orphaned_message_count == 0
        assert report.session_diagnostics_readable is True
        assert report.read_smoke_test_ok is True
        assert report.diagnostic_errors is None

    def test_no_content_leaked_in_healthy_report(self):
        """Assert no report field contains messages.content strings."""
        db = _make_session_db()
        report = check_session_consistency(db)
        all_text = ""
        if report.diagnostic_errors:
            all_text += " ".join(report.diagnostic_errors)
        if report.affected_orphaned_message_ids:
            all_text += " ".join(str(i) for i in report.affected_orphaned_message_ids)
        assert "hello" not in all_text.lower()
        assert "world" not in all_text.lower()
        assert "test" not in all_text.lower()
        assert "message" not in all_text.lower()
        assert "memory" not in all_text.lower()

    def test_check_consistency_leaves_database_unchanged(self):
        """check_session_consistency() runs no INSERT/UPDATE/DELETE/COMMIT and leaves no residue."""
        db = _make_session_db()
        before_rows = db.execute(
            "SELECT * FROM session_diagnostics ORDER BY id"
        ).fetchall()
        before_count = db.execute(
            "SELECT COUNT(*) FROM session_diagnostics"
        ).fetchone()[0]

        statements: list[str] = []
        db.conn.set_trace_callback(statements.append)
        try:
            report = check_session_consistency(db)
        finally:
            db.conn.set_trace_callback(None)

        after_rows = db.execute(
            "SELECT * FROM session_diagnostics ORDER BY id"
        ).fetchall()
        after_count = db.execute("SELECT COUNT(*) FROM session_diagnostics").fetchone()[
            0
        ]
        mutating = [
            s
            for s in statements
            if s.split()[0].upper()
            in {"INSERT", "UPDATE", "DELETE", "REPLACE", "BEGIN", "COMMIT"}
        ]

        assert report.sessions >= 0
        assert before_count == after_count
        assert before_rows == after_rows
        assert mutating == []

    def test_missing_table_raises_fingerprint_refusal(self):
        """Dropping a required table raises the fingerprint refusal (REQ-003)."""
        db = _make_session_db()
        db.execute("DROP TABLE IF EXISTS sessions")
        db.commit()
        with pytest.raises(RuntimeError, match="missing table 'sessions'"):
            check_session_consistency(db)

    def test_orphaned_messages_detected(self):
        """Inserting a messages row without a matching session should be detected."""
        db = _make_session_db()
        db.execute(
            "INSERT INTO messages(message_id, session_id, role, content) VALUES (9999, 9999, 'user', 'orphan')"
        )
        db.commit()
        report = check_session_consistency(db)
        assert report.orphaned_message_count == 1
        assert report.affected_orphaned_message_ids is not None
        assert 9999 in report.affected_orphaned_message_ids
        assert is_consistent(report) is False

    def test_extra_table_raises_fingerprint_refusal(self):
        """A table not defined by the canonical schema is a fingerprint finding."""
        db = _make_session_db()
        db.execute("CREATE TABLE schema_migrations (version INTEGER)")
        db.commit()
        with pytest.raises(RuntimeError, match="unexpected table 'schema_migrations'"):
            check_session_consistency(db)


class TestCanonicalRelationChecks:
    """Canonical event-to-FTS, event-to-Vector, and relation integrity checks (REQ-011)."""

    def test_clean_canonical_data_reports_no_canonical_finding(self):
        db = _make_session_db()
        _insert_event(db, "event_1")
        _insert_event(db, "event_2")
        _insert_fts_entry(db, "event_1")
        _insert_fts_entry(db, "event_2")
        _insert_vec_entry(db, "event_1", VALID_EMBEDDING)
        _insert_relation(db, "event_1", "event_2")
        report = check_session_consistency(db)
        assert report.canonical_events == 2
        assert report.canonical_fts == 2
        assert report.canonical_vec == 1
        assert report.canonical_relations == 1
        assert report.canonical_fts_gap == 0
        assert report.canonical_fts_orphan_count == 0
        assert report.canonical_vec_orphan_count == 0
        assert report.canonical_relation_orphan_count == 0
        assert is_consistent(report) is True

    def test_event_without_fts_entry_is_an_fts_gap(self):
        """REQ-007 requires FTS state for every canonical event, so a missing entry is a finding."""
        db = _make_session_db()
        _insert_event(db, "event_1")
        _insert_event(db, "event_2")
        _insert_fts_entry(db, "event_1")
        report = check_session_consistency(db)
        assert report.canonical_fts_gap == 1
        assert report.canonical_fts_orphan_count == 0

    def test_fts_entry_without_canonical_event_is_an_orphan(self):
        db = _make_session_db()
        _insert_fts_entry(db, "orphan_event")
        report = check_session_consistency(db)
        assert report.canonical_fts == 1
        assert report.canonical_fts_orphan_count == 1
        assert report.canonical_fts_gap == 0

    def test_event_without_vector_entry_is_not_a_finding(self):
        """AC-04: Vector stays optional, so a canonical event with no embedding stays clean."""
        db = _make_session_db()
        _insert_event(db, "event_1")
        _insert_fts_entry(db, "event_1")
        report = check_session_consistency(db)
        assert report.canonical_vec == 0
        assert report.canonical_vec_orphan_count == 0
        assert report.diagnostic_errors is None

    def test_vector_entry_without_canonical_event_is_an_orphan(self):
        db = _make_session_db()
        _insert_vec_entry(db, "orphan_event", VALID_EMBEDDING)
        report = check_session_consistency(db)
        assert report.canonical_vec == 1
        assert report.canonical_vec_orphan_count == 1

    def test_relation_that_does_not_resolve_is_an_orphan(self):
        db = _make_session_db()
        _insert_event(db, "event_1")
        _insert_relation(db, "event_1", "missing_event")
        report = check_session_consistency(db)
        assert report.canonical_relations == 1
        assert report.canonical_relation_orphan_count == 1

    def test_canonical_finding_makes_the_report_inconsistent(self):
        """A canonical-only finding fails the predicate, so the recovery summary reports it."""
        db = _make_session_db()
        _insert_fts_entry(db, "orphan_event")
        report = check_session_consistency(db)
        assert report.canonical_fts_orphan_count == 1
        assert is_consistent(report) is False


class TestCanonicalValueChecks:
    """Enum, importance-range, embedding-dimension, and finite-value validation (REQ-011)."""

    def test_clean_values_report_zero_counts(self):
        db = _make_session_db()
        _insert_event(db, "event_1", event_type="failure", importance=0.9)
        _insert_vec_entry(db, "event_1", VALID_EMBEDDING)
        _insert_relation(db, "event_1", "event_1", relation_type="evidence_of")
        report = check_session_consistency(db)
        assert report.invalid_event_type_count == 0
        assert report.invalid_resolution_state_count == 0
        assert report.invalid_relation_type_count == 0
        assert report.importance_out_of_range_count == 0
        assert report.embedding_dimension_mismatch_count == 0
        assert report.non_finite_embedding_count == 0

    def test_invalid_event_type_is_counted(self):
        db = _make_session_db()
        _insert_event_bypassing_check(db, event_id="event_1", event_type="conversation")
        report = check_session_consistency(db)
        assert report.invalid_event_type_count == 1

    def test_invalid_resolution_state_is_counted(self):
        db = _make_session_db()
        _insert_event_bypassing_check(
            db, event_id="event_1", event_type="failure", resolution_state="closed"
        )
        report = check_session_consistency(db)
        assert report.invalid_resolution_state_count == 1

    def test_invalid_relation_type_is_counted(self):
        db = _make_session_db()
        _insert_event(db, "event_1")
        _insert_relation(
            db, "event_1", "event_1", relation_type="related_to", bypass_check=True
        )
        report = check_session_consistency(db)
        assert report.invalid_relation_type_count == 1

    def test_importance_out_of_range_is_counted(self):
        db = _make_session_db()
        _insert_event_bypassing_check(
            db, event_id="event_1", event_type="failure", importance=1.5
        )
        report = check_session_consistency(db)
        assert report.importance_out_of_range_count == 1

    def test_embedding_dimension_mismatch_is_counted(self):
        db = _make_session_db()
        _insert_vec_entry(db, "event_1", SHORT_EMBEDDING)
        report = check_session_consistency(db)
        assert report.embedding_dimension_mismatch_count == 1
        assert report.non_finite_embedding_count == 0

    def test_non_finite_embedding_is_counted(self):
        db = _make_session_db()
        _insert_vec_entry(db, "event_1", NON_FINITE_EMBEDDING)
        report = check_session_consistency(db)
        assert report.embedding_dimension_mismatch_count == 0
        assert report.non_finite_embedding_count == 1


# ── Vector-disabled schema mode (ADR-008 DD-09, DD-24) ────────────────────────


def _make_disabled_session_db() -> _FakeSQLiteHelper:
    """In-memory session database built from the vector-disabled DDL (no vec table)."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(build_session_schema_sql(EMBED_DIMS, vector_enabled=False))
    conn.commit()
    return _FakeSQLiteHelper(conn)


class TestVectorDisabledMode:
    """The consistency check follows the schema mode named by `vector_enabled`."""

    def test_healthy_disabled_db_is_consistent(self):
        db = _make_disabled_session_db()
        report = check_session_consistency(db, vector_enabled=False)
        assert is_consistent(report) is True

    def test_vector_counters_stay_zero_in_the_disabled_mode(self):
        db = _make_disabled_session_db()
        _insert_event(db, "e1")
        _insert_fts_entry(db, "e1")
        report = check_session_consistency(db, vector_enabled=False)
        assert report.canonical_vec == 0
        assert report.canonical_vec_orphan_count == 0
        assert report.embedding_dimension_mismatch_count == 0
        assert is_consistent(report) is True

    def test_fts_gap_is_still_a_finding_in_the_disabled_mode(self):
        db = _make_disabled_session_db()
        _insert_event(db, "e1")
        report = check_session_consistency(db, vector_enabled=False)
        assert is_consistent(report) is False

    def test_enabled_mode_refuses_a_disabled_database(self):
        db = _make_disabled_session_db()
        with pytest.raises(RuntimeError, match="episodic_events_vec"):
            check_session_consistency(db, vector_enabled=True)

    def test_disabled_mode_refuses_an_enabled_database(self):
        db = _make_session_db()
        with pytest.raises(RuntimeError, match="episodic_events_vec"):
            check_session_consistency(db, vector_enabled=False)


class TestEpisodicVocabularyPins:
    """Drift pins for the episodic vocabularies (REQ-005): the db tuples, the built session
    DDL `CHECK` sets, the `agent.memory.enums` members, and the `shared.episodic_values`
    contract home must stay equal. Static comparisons only; no database is created."""

    def _ddl_check_set(self, table: str, column: str) -> set[str]:
        ddl = build_session_schema_sql(384)
        block = re.search(
            rf"CREATE TABLE IF NOT EXISTS {table} \((.*?)\n    \);", ddl, re.S
        )
        assert block is not None, f"table {table} not found in the built session DDL"
        check = re.search(
            rf"{column}\s+TEXT NOT NULL[^,]*?CHECK\s*\(\s*{column}\s+IN\s*\((.*?)\)\s*\)",
            block.group(1),
        )
        assert check is not None, f"CHECK on {table}.{column} not found"
        return {part.strip().strip("'") for part in check.group(1).split(",")}

    def test_shared_tuples_equal_the_enum_member_values(self) -> None:
        assert EVENT_TYPE_VALUES == tuple(EventType)
        assert RESOLUTION_STATE_VALUES == tuple(ResolutionState)
        assert RELATION_TYPE_VALUES == tuple(RelationType)

    def test_ddl_check_sets_equal_the_shared_tuples(self) -> None:
        assert self._ddl_check_set("episodic_events", "event_type") == set(
            EVENT_TYPE_VALUES
        )
        assert self._ddl_check_set("episodic_events", "resolution_state") == set(
            RESOLUTION_STATE_VALUES
        )
        assert self._ddl_check_set("episodic_relations", "relation_type") == set(
            RELATION_TYPE_VALUES
        )

    def test_default_clause_equals_the_shared_default(self) -> None:
        ddl = build_session_schema_sql(384)
        match = re.search(r"resolution_state TEXT NOT NULL DEFAULT '([^']*)'", ddl)
        assert match is not None, (
            "DEFAULT clause on episodic_events.resolution_state not found"
        )
        assert match.group(1) == RESOLUTION_STATE_DEFAULT


class TestToolRowWarnings:
    def test_damaged_content_is_counted_without_failing_the_check(self) -> None:
        db = _make_session_db()
        db.execute("INSERT INTO sessions (session_id) VALUES (1)")
        for role, tool_calls, tool_call_id in (
            ("assistant", '{"a": 1}', None),
            ("tool", None, "c1"),
            ("assistant", '[{"id": "c2", "function": {"name": "f"}}]', None),
            ("tool", None, "c2"),
        ):
            db.execute(
                "INSERT INTO messages (session_id, role, content, tool_calls,"
                " tool_call_id) VALUES (1, ?, 'x', ?, ?)",
                (role, tool_calls, tool_call_id),
            )
        db.commit()

        report = check_session_consistency(db)  # type: ignore[arg-type]  # — test-only: _make_session_db() returns a sqlite3.Connection stand-in

        assert report.invalid_tool_calls_count == 1
        assert report.unpaired_tool_row_count == 1
        assert is_consistent(report) is True
        assert verify_logical(db, "session", session_vector_enabled=True) == (  # type: ignore[arg-type]  # — test-only: _make_session_db() returns a sqlite3.Connection stand-in
            True,
            None,
        )
