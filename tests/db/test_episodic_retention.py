#!/usr/bin/env python3
"""tests/db/test_episodic_retention.py — Contract tests for the Episodic retention engine.

Covers eligibility by event type, protection precedence, recurrence extension, relation
protection, fail-closed unmapped types, the batch and per-cycle bounds, interrupted runs,
and post-run consistency (REQ-003 to REQ-010, REQ-015; AC-02, AC-03, AC-04, AC-05, AC-10)
against `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`.

Structure follows tests/db/test_session_consistency.py: a real in-memory connection behind
the helper wrapper, the schema derived from the canonical DDL SSOT with vec0 replaced by
plain stand-ins, and one class per concern group. Protection decisions are asserted as the
surviving row set, not only as a delete count.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Any, cast

import pytest
from agent.memory.enums import ResolutionState
from db.episodic_retention import (
    _EXPIRING_STATES,
    EpisodicRetentionPolicy,
    count_blocked_events,
    delete_event_rows,
    run_retention,
    select_deletable_events,
)
from db.helper import SQLiteHelper
from db.schema_sql import build_session_schema_sql
from db.session_consistency import check_session_consistency, is_consistent
from shared.episodic_values import (
    EXPIRING_RESOLUTION_STATES,
    RESOLUTION_STATE_DEFAULT,
    RESOLUTION_STATE_VALUES,
    STATEFUL_EVENT_TYPES,
)

from tests.shared.vec0_ddl_helpers import plainize_vec0

pytestmark = pytest.mark.contract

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

    @contextmanager
    def begin_immediate(self):
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            yield
        except Exception:
            self.conn.rollback()
            raise
        self.conn.commit()


# ── Schema (derived from the canonical DDL SSOT; vec0 replaced by plain
# stand-in so the fixture builds without the sqlite-vec extension) ─────────────

EMBED_DIMS = 1024

_VEC0_PLAIN_SUBSTITUTES: dict[str, str] = {
    "memories_vec": (
        "CREATE TABLE memories_vec (memory_id TEXT PRIMARY KEY, embedding BLOB)"
    ),
    "episodic_events_vec": (
        "CREATE TABLE episodic_events_vec (event_id TEXT PRIMARY KEY, embedding BLOB)"
    ),
}


def _fallback_from_canonical(ddl: str) -> str:
    """Canonical DDL with each vec0 table replaced by this file's plain stand-in."""
    return cast(str, plainize_vec0(ddl, _VEC0_PLAIN_SUBSTITUTES))


_SESSION_SCHEMA = _fallback_from_canonical(build_session_schema_sql(EMBED_DIMS))

# ── Fixture helpers ───────────────────────────────────────────────────────────

#: The policy the cases read as explicit test values. The periods are the approved
#: defaults the Plan records, so each case names the rule it exercises; the recurrence
#: step is a test value, not the unapproved candidate recorded by UNK-001.
POLICY = EpisodicRetentionPolicy(
    periods={
        "failure": 180,
        "resolution": 180,
        "review_finding": 180,
        "investigation_result": 90,
        "work_result": 90,
        "decision_history": 365,
    },
    batch_size=500,
    max_rows_per_cycle=1000,
    importance_threshold=0.8,
    recurrence_step=0,
)


def _policy(**overrides: Any) -> EpisodicRetentionPolicy:
    """Return the test policy with the given fields replaced."""
    values = {
        "periods": POLICY.periods,
        "batch_size": POLICY.batch_size,
        "max_rows_per_cycle": POLICY.max_rows_per_cycle,
        "importance_threshold": POLICY.importance_threshold,
        "recurrence_step": POLICY.recurrence_step,
    }
    values.update(overrides)
    return EpisodicRetentionPolicy(**cast("dict[str, Any]", values))


def _make_session_db() -> SQLiteHelper:
    """Create an in-memory SQLite database with the session schema."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(_SESSION_SCHEMA)
    conn.commit()
    return cast(SQLiteHelper, _FakeSQLiteHelper(conn))


def _insert_event(
    db: SQLiteHelper,
    event_id: str,
    *,
    event_type: str = "work_result",
    resolution_state: str = "resolved",
    importance: float = 0.5,
    age_days: int = 400,
    recurrence: int = 1,
) -> None:
    """Insert one canonical event row with its FTS and Vector entries."""
    db.execute(
        "INSERT INTO episodic_events (event_id, event_type, resolution_state, content, "
        "importance, recurrence, event_time) VALUES (?, ?, ?, ?, ?, ?, "
        "strftime('%Y-%m-%dT%H:%M:%SZ', 'now', ?))",
        (
            event_id,
            event_type,
            resolution_state,
            "canonical content",
            importance,
            recurrence,
            f"-{age_days} days",
        ),
    )
    db.execute(
        "INSERT INTO episodic_events_fts (event_id, content, summary, entities) "
        "VALUES (?, 'canonical content', '', '[]')",
        (event_id,),
    )
    db.execute(
        "INSERT INTO episodic_events_vec (event_id, embedding) VALUES (?, ?)",
        (event_id, bytes(EMBED_DIMS * 4)),
    )
    db.commit()


def _insert_relation(
    db: SQLiteHelper,
    source_id: str,
    target_id: str,
    relation_type: str = "evidence_of",
) -> None:
    """Insert an active relation between two canonical events."""
    db.execute(
        "INSERT INTO episodic_relations (source_event_id, target_event_id, relation_type) "
        "VALUES (?, ?, ?)",
        (source_id, target_id, relation_type),
    )
    db.commit()


def _surviving_ids(db: SQLiteHelper) -> set[str]:
    """Return the canonical event ids still present after a run."""
    return {row[0] for row in db.fetchall("SELECT event_id FROM episodic_events")}


class _StopAfterFirstBatch:
    """Cancellation event that reports set on the second check between batches."""

    def __init__(self) -> None:
        self._checks = 0

    def is_set(self) -> bool:
        self._checks += 1
        return self._checks > 1


# ── Eligibility by event type period (REQ-003) ────────────────────────────────


class TestEligibilityByEventTypePeriod:
    def test_event_past_its_type_period_is_deletable(self) -> None:
        db = _make_session_db()
        _insert_event(db, "work-old", event_type="work_result", age_days=95)
        assert select_deletable_events(db, POLICY) == ["work-old"]

    def test_event_within_its_type_period_is_not_deletable(self) -> None:
        db = _make_session_db()
        _insert_event(db, "work-recent", event_type="work_result", age_days=85)
        assert select_deletable_events(db, POLICY) == []

    def test_each_type_uses_its_own_period(self) -> None:
        db = _make_session_db()
        # Both rows are 120 days old: the 90-day type is past its period and the
        # 180-day type is inside it, so the same age decides differently per type.
        _insert_event(
            db, "investigation", event_type="investigation_result", age_days=120
        )
        _insert_event(db, "failure", event_type="failure", age_days=120)
        assert select_deletable_events(db, POLICY) == ["investigation"]

    def test_age_clock_is_event_time_not_created_at(self) -> None:
        db = _make_session_db()
        # The row is created now with an event_time in the past, which is what the
        # policy is stated against.
        db.execute(
            "INSERT INTO episodic_events (event_id, event_type, resolution_state, "
            "content, event_time) VALUES ('clock', 'work_result', 'resolved', "
            "'canonical content', strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-120 days'))"
        )
        db.commit()
        assert select_deletable_events(db, POLICY) == ["clock"]

    def test_empty_event_time_is_never_deletable(self) -> None:
        db = _make_session_db()
        _insert_event(db, "populated", event_type="work_result", age_days=120)
        # An empty event_time makes julianday() NULL, so the age clause never selects it.
        db.execute(
            "INSERT INTO episodic_events (event_id, event_type, resolution_state, "
            "content, event_time) VALUES ('empty', 'work_result', 'resolved', "
            "'canonical content', '')"
        )
        db.commit()
        assert select_deletable_events(db, POLICY) == ["populated"]

    def test_run_deletes_the_eligible_row_set(self) -> None:
        db = _make_session_db()
        _insert_event(db, "work-old", event_type="work_result", age_days=95)
        _insert_event(db, "decision-recent", event_type="decision_history", age_days=95)
        result = run_retention(db, POLICY)
        assert result.deleted_ids == ("work-old",)
        assert _surviving_ids(db) == {"decision-recent"}


# ── Protection precedence (REQ-004, REQ-005) ──────────────────────────────────


class TestProtectionPrecedence:
    def test_unresolved_state_is_protected_before_age(self) -> None:
        db = _make_session_db()
        _insert_event(
            db,
            "open-failure",
            event_type="failure",
            resolution_state="unresolved",
            age_days=400,
        )
        assert select_deletable_events(db, POLICY) == []

    def test_resolved_and_verified_states_reach_the_age_rule(self) -> None:
        db = _make_session_db()
        _insert_event(db, "resolved", resolution_state="resolved", age_days=100)
        _insert_event(db, "verified", resolution_state="verified", age_days=100)
        assert set(select_deletable_events(db, POLICY)) == {"resolved", "verified"}

    def test_importance_at_the_threshold_is_protected(self) -> None:
        db = _make_session_db()
        _insert_event(db, "high", importance=POLICY.importance_threshold, age_days=120)
        assert select_deletable_events(db, POLICY) == []

    def test_importance_below_the_threshold_reaches_the_age_rule(self) -> None:
        db = _make_session_db()
        _insert_event(db, "low", importance=0.79, age_days=120)
        assert select_deletable_events(db, POLICY) == ["low"]

    def test_state_and_importance_protection_are_reported_as_blocked(self) -> None:
        db = _make_session_db()
        _insert_event(
            db,
            "open",
            event_type="failure",
            resolution_state="unresolved",
            age_days=400,
        )
        _insert_event(db, "high", importance=0.9, age_days=400)
        _insert_event(db, "gone", importance=0.1, age_days=400)
        blocked, _ = count_blocked_events(db, POLICY)
        assert blocked == 2

    def test_recurrence_extends_the_period_for_a_resolved_event(self) -> None:
        db = _make_session_db()
        # 205 days old against a 180-day period. The extension is period + recurrence x
        # step for a resolved row, so the same row is protected by the extended window
        # and deletable without it, which is what shows the extension is the deciding rule.
        _insert_event(
            db,
            "recurring",
            event_type="failure",
            resolution_state="resolved",
            recurrence=3,
            age_days=205,
        )
        assert select_deletable_events(db, POLICY) == ["recurring"]
        assert select_deletable_events(db, _policy(recurrence_step=15)) == []

    def test_recurrence_extension_does_not_apply_to_an_unresolved_row(self) -> None:
        db = _make_session_db()
        _insert_event(
            db,
            "recurring-open",
            event_type="failure",
            resolution_state="unresolved",
            recurrence=4,
            age_days=400,
        )
        assert select_deletable_events(db, _policy(recurrence_step=15)) == []


# ── Relation protection (REQ-007) ─────────────────────────────────────────────


class TestRelationProtection:
    def test_event_referenced_by_an_active_relation_is_protected(self) -> None:
        db = _make_session_db()
        _insert_event(db, "referenced", age_days=400)
        _insert_event(db, "referrer", age_days=400)
        _insert_event(db, "unrelated", age_days=400)
        _insert_relation(db, "referrer", "referenced")
        # Both participants are protected by the relation rule; only the row with no
        # relation reaches the delete.
        assert select_deletable_events(db, POLICY) == ["unrelated"]

    @pytest.mark.parametrize("relation_type", ["duplicate_of", "resolution_of"])
    def test_history_relations_do_not_protect_and_leave_no_orphan(
        self, relation_type: str
    ) -> None:
        db = _make_session_db()
        # The production write connection enforces foreign keys; the cascade needs them.
        db.execute("PRAGMA foreign_keys=ON")
        _insert_event(db, "newer", age_days=400)
        _insert_event(db, "older", age_days=400)
        _insert_relation(db, "newer", "older", relation_type)

        result = run_retention(db, POLICY)

        assert result.deleted == 2
        assert db.fetchall("SELECT * FROM episodic_relations") == []

    def test_relation_rows_follow_the_canonical_delete(self) -> None:
        db = _make_session_db()
        _insert_event(db, "source", age_days=400)
        _insert_event(db, "protected", importance=0.9, age_days=400)
        _insert_relation(db, "protected", "source")
        # The relation protects both rows, so the run removes nothing.
        result = run_retention(db, POLICY)
        assert result.deleted == 0
        assert _surviving_ids(db) == {"source", "protected"}

    def test_run_deletes_derived_state_for_the_removed_ids(self) -> None:
        db = _make_session_db()
        _insert_event(db, "gone", age_days=400)
        run_retention(db, POLICY)
        assert db.fetchall("SELECT event_id FROM episodic_events_fts") == []
        assert db.fetchall("SELECT event_id FROM episodic_events_vec") == []
        assert _surviving_ids(db) == set()


# ── Fail-closed on unmapped types (REQ-008) ───────────────────────────────────


class TestFailClosedUnmappedTypes:
    def test_type_absent_from_the_mapping_is_never_deletable(self) -> None:
        db = _make_session_db()
        # The row is old enough and passes every other rule; its type simply has no
        # approved period in the policy, so the age comparison never becomes true.
        _insert_event(db, "no-period", event_type="work_result", age_days=900)
        assert select_deletable_events(db, _policy(periods={"failure": 180})) == []

    def test_unmapped_type_is_reported_as_blocked(self) -> None:
        db = _make_session_db()
        _insert_event(db, "no-period", event_type="work_result", age_days=900)
        blocked, blocked_types = count_blocked_events(
            db, _policy(periods={"failure": 180})
        )
        assert blocked == 1
        assert blocked_types == ("work_result",)

    def test_empty_mapping_deletes_nothing(self) -> None:
        db = _make_session_db()
        _insert_event(db, "old", age_days=900)
        result = run_retention(db, _policy(periods={}))
        assert result.deleted == 0
        assert result.blocked == 1
        assert result.blocked_types == ("work_result",)
        assert _surviving_ids(db) == {"old"}


# ── Batch and per-cycle bounds (REQ-009, REQ-010) ─────────────────────────────


class TestBatchAndCycleBounds:
    def test_selection_stops_at_the_batch_bound(self) -> None:
        db = _make_session_db()
        for index in range(4):
            _insert_event(db, f"row-{index}", age_days=400)
        assert len(select_deletable_events(db, _policy(batch_size=3))) == 3

    def test_run_deletes_no_more_than_the_cycle_bound(self) -> None:
        db = _make_session_db()
        for index in range(5):
            _insert_event(db, f"row-{index}", age_days=400)
        result = run_retention(db, _policy(batch_size=2, max_rows_per_cycle=4))
        assert result.deleted == 4
        assert result.hit_cycle_bound is True
        assert len(_surviving_ids(db)) == 1

    def test_run_does_not_continue_past_the_cycle_bound(self) -> None:
        db = _make_session_db()
        for index in range(3):
            _insert_event(db, f"row-{index}", age_days=400)
        result = run_retention(db, _policy(batch_size=1, max_rows_per_cycle=2))
        assert result.deleted == 2
        assert result.hit_cycle_bound is True
        # The bound is reached, so the third eligible row is left in the store.
        assert len(_surviving_ids(db)) == 1

    def test_interrupted_run_reports_partial_counts(self) -> None:
        db = _make_session_db()
        for index in range(4):
            _insert_event(db, f"row-{index}", age_days=400)
        result = run_retention(
            db, _policy(batch_size=2), stop=cast(Any, _StopAfterFirstBatch())
        )
        assert result.interrupted is True
        assert result.deleted == 2
        assert len(_surviving_ids(db)) == 2


# ── Post-run consistency (REQ-010, AC-05) ─────────────────────────────────────


class TestPostRunConsistency:
    def test_completed_run_leaves_no_orphan_rows(self) -> None:
        db = _make_session_db()
        _insert_event(db, "gone", age_days=400)
        _insert_event(db, "kept", importance=0.9, age_days=400)
        run_retention(db, POLICY)
        report = check_session_consistency(db)
        assert is_consistent(report)
        assert report.canonical_fts_orphan_count == 0
        assert report.canonical_vec_orphan_count == 0
        assert report.canonical_relation_orphan_count == 0

    def test_interrupted_run_reports_no_verification_claim(self) -> None:
        db = _make_session_db()
        _insert_event(db, "gone", age_days=400)
        _insert_event(db, "later", age_days=400)
        result = run_retention(
            db, _policy(batch_size=1), stop=cast(Any, _StopAfterFirstBatch())
        )
        assert result.interrupted is True
        assert not hasattr(result, "verified")
        # The rows the run left behind keep their derived state, so no orphan is left.
        report = check_session_consistency(db)
        assert is_consistent(report)


# ── Vector-disabled schema mode (ADR-008 DD-09, DD-24) ────────────────────────


def _make_disabled_session_db() -> SQLiteHelper:
    """In-memory session database built from the vector-disabled DDL (no vec table)."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(build_session_schema_sql(EMBED_DIMS, vector_enabled=False))
    conn.commit()
    return cast(SQLiteHelper, _FakeSQLiteHelper(conn))


def _insert_event_without_vector(db: SQLiteHelper, event_id: str, **kw: Any) -> None:
    """Insert a canonical event and its FTS entry only (the disabled mode has no Vector)."""
    age_days = kw.get("age_days", 400)
    db.execute(
        "INSERT INTO episodic_events (event_id, event_type, resolution_state, content, "
        "importance, recurrence, event_time) VALUES (?, 'work_result', 'resolved', "
        "'canonical content', ?, 1, strftime('%Y-%m-%dT%H:%M:%SZ', 'now', ?))",
        (event_id, kw.get("importance", 0.5), f"-{age_days} days"),
    )
    db.execute(
        "INSERT INTO episodic_events_fts (event_id, content, summary, entities) "
        "VALUES (?, 'canonical content', '', '[]')",
        (event_id,),
    )
    db.commit()


class TestVectorDisabledRetention:
    """Retention runs on a database that has no Episodic Vector table."""

    def test_eligible_events_are_deleted_with_their_fts_rows(self) -> None:
        db = _make_disabled_session_db()
        _insert_event_without_vector(db, "old")
        _insert_event_without_vector(db, "fresh", age_days=1)

        result = run_retention(db, POLICY)

        assert result.deleted == 1
        assert _surviving_ids(db) == {"fresh"}
        assert db.fetchall("SELECT event_id FROM episodic_events_fts") == [("fresh",)]

    def test_protected_rows_survive_in_the_disabled_mode(self) -> None:
        db = _make_disabled_session_db()
        _insert_event_without_vector(db, "important", importance=0.9)

        result = run_retention(db, POLICY)

        assert result.deleted == 0
        assert _surviving_ids(db) == {"important"}


class TestExpiringStatePins:
    """Drift pin for the retention-side expiring subset (REQ-005): the module alias, the
    shared contract-home tuple, and the protected-state complement must stay equal. Static
    comparisons only; no database is created. The full-set pin lives in
    `tests/db/test_session_consistency.py`, because the DDL `CHECK` set includes the
    protected default state."""

    def test_alias_equals_the_shared_contract_home(self) -> None:
        assert _EXPIRING_STATES == EXPIRING_RESOLUTION_STATES

    def test_expiring_states_equal_the_canonical_set_minus_the_default(self) -> None:
        assert set(EXPIRING_RESOLUTION_STATES) == set(RESOLUTION_STATE_VALUES) - {
            RESOLUTION_STATE_DEFAULT
        }

    def test_expiring_order_follows_the_enum_declaration_order(self) -> None:
        assert EXPIRING_RESOLUTION_STATES == tuple(
            state for state in ResolutionState if state != RESOLUTION_STATE_DEFAULT
        )


# ── State rule limited to stateful types (memlife001 REQ-001, REQ-002) ────────

_STATELESS_TYPES = tuple(t for t in POLICY.periods if t not in STATEFUL_EVENT_TYPES)


class TestStateRuleAppliesToStatefulTypesOnly:
    def test_only_failure_is_stateful(self) -> None:
        assert STATEFUL_EVENT_TYPES == ("failure",)

    @pytest.mark.parametrize("event_type", sorted(POLICY.periods))
    def test_an_expired_row_of_each_configured_type_is_deleted(
        self, event_type: str
    ) -> None:
        db = _make_session_db()
        state = "resolved" if event_type in STATEFUL_EVENT_TYPES else "unresolved"
        _insert_event(db, "old", event_type=event_type, resolution_state=state)
        _insert_event(
            db, "young", event_type=event_type, resolution_state=state, age_days=1
        )

        result = run_retention(db, POLICY)

        assert result.deleted_ids == ("old",)
        assert _surviving_ids(db) == {"young"}

    def test_an_unresolved_failure_is_still_protected(self) -> None:
        db = _make_session_db()
        _insert_event(db, "open", event_type="failure", resolution_state="unresolved")

        assert run_retention(db, POLICY).deleted == 0
        assert _surviving_ids(db) == {"open"}

    @pytest.mark.parametrize("event_type", sorted(_STATELESS_TYPES))
    def test_the_other_protections_still_cover_stateless_types(
        self, event_type: str
    ) -> None:
        db = _make_session_db()
        for event_id, importance in (
            ("important", 0.8),
            ("evidence", 0.5),
            ("claim", 0.9),
        ):
            _insert_event(
                db,
                event_id,
                event_type=event_type,
                resolution_state="unresolved",
                importance=importance,
            )
        _insert_relation(db, "evidence", "claim")

        assert run_retention(db, POLICY).deleted == 0
        assert _surviving_ids(db) == {"important", "evidence", "claim"}

    def test_an_unmapped_type_stays_protected_and_is_counted_as_blocked(self) -> None:
        db = _make_session_db()
        _insert_event(
            db, "kept", event_type="work_result", resolution_state="unresolved"
        )

        policy = _policy(periods={"failure": 180})

        assert run_retention(db, policy).deleted == 0
        assert count_blocked_events(db, policy) == (1, ("work_result",))


class TestDeleteEventRows:
    def test_removes_only_the_named_events_and_their_derived_rows(self) -> None:
        db = _make_session_db()
        _insert_event(db, "gone")
        _insert_event(db, "kept")

        with db.begin_immediate():
            removed = delete_event_rows(db, ["gone", "unknown"])

        assert removed == ["gone"]
        for table in ("episodic_events", "episodic_events_fts", "episodic_events_vec"):
            rows = db.fetchall(f"SELECT event_id FROM {table}")  # noqa: S608 — table is a literal from the tuple above
            assert [row[0] for row in rows] == ["kept"]

    def test_an_empty_id_list_deletes_nothing(self) -> None:
        db = _make_session_db()
        _insert_event(db, "kept")

        assert delete_event_rows(db, []) == []
        assert _surviving_ids(db) == {"kept"}
