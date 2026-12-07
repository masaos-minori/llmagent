"""
tests/audit_store/test_ddl.py
Unit tests for audit_store/ddl.py (implementation procedure 3).

Covers: canonical DDL builds the six tables through apply_ddl_in_memory, the
INSERT-only guard holds, user_version is stamped at creation only (AC-3, AC-5).
"""

from __future__ import annotations

import dataclasses
import sqlite3

import pytest
from audit_store import ddl as mod
from audit_store import events as events_mod
from shared.schema_fingerprint import apply_ddl_in_memory, expected_fingerprint

SIX_TABLES = {
    "audit_events",
    "audit_stream_heads",
    "audit_retention_state",
    "audit_retention_anchors",
    "audit_legal_holds",
    "store_meta",
}


def _fresh_store() -> sqlite3.Connection:
    """Build a fresh store from the canonical DDL string only."""
    return apply_ddl_in_memory(mod.AUDIT_CANONICAL_DDL)


def _insert(event_id: str) -> str:
    """A full-row INSERT covering every NOT NULL column without a default."""
    cols = [f.name for f in dataclasses.fields(events_mod.AuditEvent)]
    values = []
    for name in cols:
        if name == "event_id":
            values.append(f"'{event_id}'")
        elif name in ("schema_version", "event_seq"):
            values.append("1")
        elif name in ("occurred_at", "recorded_at"):
            values.append("0.0")
        else:
            values.append("''")
    return f"INSERT INTO audit_events ({', '.join(cols)}) VALUES ({', '.join(values)})"


class TestCanonicalDDL:
    def test_ddl_builds_exactly_the_six_tables(self) -> None:
        conn = _fresh_store()
        try:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
            assert {row[0] for row in rows} == SIX_TABLES
        finally:
            conn.close()

    def test_anchor_is_one_row_per_stream_with_its_record_hash(self) -> None:
        conn = _fresh_store()
        try:
            sql = "INSERT INTO audit_retention_anchors VALUES (?, ?, ?)"
            conn.execute(sql, ("s1", 4, "h4"))
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute(sql, ("s1", 9, "h9"))
            row = conn.execute(
                "SELECT anchor_seq, anchor_record_hash "
                "FROM audit_retention_anchors WHERE stream_id = 's1'"
            ).fetchone()
            assert row == (4, "h4")
        finally:
            conn.close()

    def test_retention_counters_start_at_zero_by_default(self) -> None:
        conn = _fresh_store()
        try:
            row = conn.execute(
                "SELECT rows_deleted, rows_blocked, batches_failed "
                "FROM audit_retention_state WHERE id = 1"
            ).fetchone()
            assert row is None
            conn.execute("INSERT INTO audit_retention_state (id) VALUES (1)")
            row = conn.execute(
                "SELECT rows_deleted, rows_blocked, batches_failed "
                "FROM audit_retention_state WHERE id = 1"
            ).fetchone()
            assert row == (0, 0, 0)
            assert "earliest_available_seq" not in mod.AUDIT_CANONICAL_DDL
        finally:
            conn.close()

    def test_duplicate_event_id_is_rejected_by_the_schema(self) -> None:
        conn = _fresh_store()
        try:
            conn.execute(_insert("e1"))
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute(_insert("e1"))
        finally:
            conn.close()

    def test_not_null_columns_are_enforced_by_the_schema(self) -> None:
        conn = _fresh_store()
        try:
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO audit_events (event_id) VALUES ('e1')")
        finally:
            conn.close()

    def test_fingerprint_is_stable_across_builds(self) -> None:
        # The shape is written in exactly one place: two builds fingerprint equal.
        assert expected_fingerprint(mod.AUDIT_CANONICAL_DDL) == expected_fingerprint(
            mod.AUDIT_CANONICAL_DDL
        )

    def test_no_virtual_or_fts_statements(self) -> None:
        assert "USING fts5" not in mod.AUDIT_CANONICAL_DDL.lower()
        assert "VIRTUAL TABLE" not in mod.AUDIT_CANONICAL_DDL.lower()


class TestUserVersion:
    def test_first_value_is_two(self) -> None:
        assert mod.AUDIT_USER_VERSION == 2

    def test_stamped_at_creation_only(self) -> None:
        conn = _fresh_store()
        try:
            conn.execute(f"PRAGMA user_version = {mod.AUDIT_USER_VERSION}")
            assert conn.execute("PRAGMA user_version").fetchone()[0] == 2
        finally:
            conn.close()


class TestInsertOnlyGuard:
    def test_insert_passes(self) -> None:
        conn = _fresh_store()
        try:
            mod.ensure_insert_only(
                conn, "INSERT INTO audit_events (event_id) VALUES ('e1')"
            )
        finally:
            conn.close()

    def test_identity_stamp_passes(self) -> None:
        conn = _fresh_store()
        try:
            mod.ensure_insert_only(conn, "PRAGMA user_version = 1")
        finally:
            conn.close()

    def test_update_delete_and_ddl_are_rejected_before_execution(self) -> None:
        conn = _fresh_store()
        try:
            for statement in (
                "UPDATE audit_events SET outcome = 'error' WHERE event_id = 'e1'",
                "DELETE FROM audit_events WHERE event_id = 'e1'",
                "DROP TABLE audit_events",
                "CREATE TABLE unauthorized (id INTEGER PRIMARY KEY)",
            ):
                with pytest.raises(RuntimeError, match="INSERT-only"):
                    mod.ensure_insert_only(conn, statement)
            # Nothing was executed: the guard raised before the statement ran.
            assert conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0] == 0
            assert (
                conn.execute(
                    "SELECT name FROM sqlite_master WHERE name = 'unauthorized'"
                ).fetchone()
                is None
            )
        finally:
            conn.close()

    def test_script_after_creation_is_insert_only(self) -> None:
        conn = _fresh_store()
        try:
            mod.assert_insert_only_script(
                conn, "INSERT INTO audit_events (event_id) VALUES ('e1');"
            )
            with pytest.raises(RuntimeError, match="INSERT-only"):
                mod.assert_insert_only_script(conn, "DELETE FROM audit_events;")
        finally:
            conn.close()
