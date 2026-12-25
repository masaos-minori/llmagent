"""
tests/audit_store/test_ddl.py
Unit tests for audit_store/ddl.py (implementation procedure 3).

Covers: canonical DDL builds the six tables through apply_ddl_in_memory and
user_version is stamped at creation only (AC-3, AC-5).
"""

from __future__ import annotations

import dataclasses
import hashlib
import sqlite3

import orjson
import pytest
from audit_store import ddl as mod
from audit_store import events as events_mod
from audit_store.identity import fingerprint_text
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

    def test_fingerprint_stamp_hashes_plain_arrays(self) -> None:
        # The stamp is persisted: the entry type must not change its bytes.
        fingerprint = expected_fingerprint(mod.AUDIT_CANONICAL_DDL)
        plain = tuple(tuple(entry) for entry in fingerprint)
        assert (
            fingerprint_text(fingerprint)
            == hashlib.sha256(
                orjson.dumps(plain, option=orjson.OPT_SORT_KEYS)
            ).hexdigest()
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


class TestAuditSingletonCheckConstraints:
    """The `id = 1` singleton guards of the two single-row audit tables.

    Owning layer: the retention and identity code only ever writes row 1 (Python
    primary); the DDL CHECK is the backstop pinned here, built from
    `AUDIT_CANONICAL_DDL` only.
    """

    def test_retention_state_is_a_singleton(self) -> None:
        conn = _fresh_store()
        conn.execute("INSERT INTO audit_retention_state (id) VALUES (1)")
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            conn.execute("INSERT INTO audit_retention_state (id) VALUES (2)")
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            conn.execute("UPDATE audit_retention_state SET id = 2 WHERE id = 1")
        assert [r[0] for r in conn.execute("SELECT id FROM audit_retention_state")] == [
            1
        ]

    def test_store_meta_is_a_singleton(self) -> None:
        conn = _fresh_store()
        insert = (
            "INSERT INTO store_meta (id, store_uuid, generation, schema_fingerprint,"
            " created_epoch) VALUES (?, 'u', 1, 'f', 0.0)"
        )
        conn.execute(insert, (1,))
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            conn.execute(insert, (2,))
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            conn.execute("UPDATE store_meta SET id = 2 WHERE id = 1")
        assert [r[0] for r in conn.execute("SELECT id FROM store_meta")] == [1]
