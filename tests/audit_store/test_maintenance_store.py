"""
tests/audit_store/test_maintenance_store.py
Unit tests for audit_store/maintenance_store.py (implementation procedure 8).

Covers: each granted action passes on its granted table and is refused on a table the grant
map does not name; read is granted on `store_meta` while the other actions on it are refused;
DDL codes are refused; the runtime authorizer still denies DELETE and UPDATE on audit_events;
the durability pragmas match the runtime connection; no statement text is built in the module
(REQ-001, REQ-006, AC-1, AC-8).
"""

from __future__ import annotations

import ast
import pathlib
import sqlite3

import pytest
from audit_store import maintenance_store as mod
from audit_store import store as runtime_mod

DB = "audit.sqlite"


def _maintenance(tmp_path) -> mod.MaintenanceStore:
    """Open the maintenance connection on a store created by the canonical DDL."""
    return mod.MaintenanceStore(str(tmp_path / DB))


class TestGrantMap:
    def test_grants_cover_only_the_audit_tables(self) -> None:
        assert set(mod.AUDIT_TABLES) == {
            "audit_events",
            "audit_stream_heads",
            "audit_retention_state",
            "audit_retention_anchors",
            "audit_legal_holds",
        }
        assert set(mod._MUTABLE_TABLES) <= set(mod.AUDIT_TABLES)
        # `store_meta` stays outside the audit-table boundary; the read grant on it is a
        # separate set (REQ-006, owner decision of 2026-12-08).
        assert "store_meta" not in mod.AUDIT_TABLES
        assert mod.IDENTITY_READ_TABLES == mod.AUDIT_TABLES | {"store_meta"}

    def test_read_is_granted_on_store_meta_and_the_other_actions_are_refused(
        self,
    ) -> None:
        # REQ-006: a backup generation's identity row is read through the granted
        # connection; the identity row still cannot be written through it.
        assert "store_meta" in mod.MAINTENANCE_GRANTS[sqlite3.SQLITE_READ]
        for code in (
            sqlite3.SQLITE_INSERT,
            sqlite3.SQLITE_UPDATE,
            sqlite3.SQLITE_DELETE,
        ):
            assert "store_meta" not in mod.MAINTENANCE_GRANTS[code]
        assert set(mod.MAINTENANCE_GRANTS[sqlite3.SQLITE_READ]) == set(
            mod.IDENTITY_READ_TABLES
        )

    def test_delete_is_granted_on_audit_events(self) -> None:
        assert "audit_events" in mod.MAINTENANCE_GRANTS[sqlite3.SQLITE_DELETE]

    def test_insert_and_update_and_delete_are_granted_on_the_retention_tables(
        self,
    ) -> None:
        for table in mod._MUTABLE_TABLES:
            assert table in mod.MAINTENANCE_GRANTS[sqlite3.SQLITE_INSERT]
            assert table in mod.MAINTENANCE_GRANTS[sqlite3.SQLITE_UPDATE]
            assert table in mod.MAINTENANCE_GRANTS[sqlite3.SQLITE_DELETE]

    def test_no_ddl_code_is_granted(self) -> None:
        for code in (
            sqlite3.SQLITE_CREATE_INDEX,
            sqlite3.SQLITE_CREATE_TABLE,
            sqlite3.SQLITE_DROP_TABLE,
            sqlite3.SQLITE_ALTER_TABLE,
        ):
            assert code not in mod.MAINTENANCE_GRANTS


# Every action code and every table argument; the expected sets are the decisions pinned
# before the codes were named from `sqlite3` (C API values).
_ALL_CODES = range(34)
_RETENTION_TABLES = (
    "audit_retention_state",
    "audit_retention_anchors",
    "audit_legal_holds",
)
_TABLE_ARGUMENTS = (
    None,
    "audit_events",
    "audit_stream_heads",
    *_RETENTION_TABLES,
    "store_meta",
    "BEGIN",
    "COMMIT",
    "ROLLBACK",
    "unrelated",
)


class TestMaintenanceDecisionTable:
    @pytest.mark.parametrize("table", _TABLE_ARGUMENTS)
    def test_every_action_code_keeps_its_decision(self, table: str | None) -> None:
        allowed = {19, 21, 31}  # pass-through: PRAGMA, SELECT, FUNCTION
        if table in _RETENTION_TABLES:
            allowed |= {9, 18, 20, 23}
        elif table in ("audit_events", "audit_stream_heads"):
            allowed |= {9, 18, 20}
        elif table == "store_meta":
            allowed |= {20}
        elif table in ("BEGIN", "COMMIT", "ROLLBACK"):
            allowed |= {22}
        decisions = {
            code: mod.maintenance_authorizer(code, table, None, None, None)
            for code in _ALL_CODES
        }
        assert decisions == {
            code: sqlite3.SQLITE_OK if code in allowed else sqlite3.SQLITE_DENY
            for code in _ALL_CODES
        }


class TestAuthorizer:
    def test_granted_actions_pass(self, tmp_path) -> None:
        store = _maintenance(tmp_path)
        try:
            for statement in (
                "DELETE FROM audit_events WHERE event_id = 'x'",
                "DELETE FROM audit_retention_state WHERE id = 1",
                "DELETE FROM audit_retention_anchors WHERE stream_id = 's1'",
                "DELETE FROM audit_legal_holds WHERE hold_id = 'h1'",
                "SELECT count(*) FROM audit_events",
                "SELECT count(*) FROM audit_retention_anchors",
                "UPDATE audit_retention_state SET rows_deleted = 0 WHERE id = 1",
                "UPDATE audit_legal_holds SET scope = 'all' WHERE hold_id = 'h1'",
                "BEGIN",
                "COMMIT",
            ):
                store.connection.execute(statement)
        finally:
            store.close()

    def test_transaction_control_passes_through(self, tmp_path) -> None:
        # ROLLBACK needs an active transaction, so it runs after BEGIN.
        store = _maintenance(tmp_path)
        try:
            store.connection.execute("BEGIN")
            store.connection.execute("ROLLBACK")
        finally:
            store.close()

    def test_update_on_audit_events_is_refused(self, tmp_path) -> None:
        # Only the retention tables may be mutated by UPDATE; the event rows are immutable.
        store = _maintenance(tmp_path)
        try:
            with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
                store.connection.execute(
                    "UPDATE audit_events SET outcome = 'error' WHERE event_id = 'x'"
                )
        finally:
            store.close()

    def test_granted_action_on_an_unlisted_table_is_refused(self, tmp_path) -> None:
        # The allow-list denies by default, so a table outside the inventory is refused.
        store = _maintenance(tmp_path)
        try:
            with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
                store.connection.execute("DELETE FROM store_meta WHERE id = 1")
        finally:
            store.close()

    def test_read_on_store_meta_passes_and_a_write_is_refused(self, tmp_path) -> None:
        # REQ-006: the identity row of a backup generation is read through this connection,
        # while the identity row itself stays unwritable through it.
        store = _maintenance(tmp_path)
        try:
            store.connection.execute("SELECT COUNT(*) FROM store_meta")
            insert_identity = (
                "INSERT INTO store_meta (id, store_uuid, generation, "
                "schema_fingerprint, created_epoch) VALUES (1, 'x', 1, 'f', 0.0)"
            )
            for statement in (
                insert_identity,
                "UPDATE store_meta SET store_uuid = 'x' WHERE id = 1",
                "DELETE FROM store_meta WHERE id = 1",
            ):
                with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
                    store.connection.execute(statement)
        finally:
            store.close()

    def test_ddl_is_refused(self, tmp_path) -> None:
        store = _maintenance(tmp_path)
        try:
            for statement in (
                "DROP TABLE audit_legal_holds",
                "CREATE TABLE unauthorized (id INTEGER PRIMARY KEY)",
                "ALTER TABLE audit_stream_heads ADD COLUMN extra TEXT",
                "CREATE INDEX unauthorized_index ON audit_events (task_id)",
            ):
                with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
                    store.connection.execute(statement)
        finally:
            store.close()

    def test_no_statement_text_is_built_in_the_module(self) -> None:
        # AC-8: the caller passes typed arguments, so this module holds no statement text.
        module = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "audit_store"
        tree = ast.parse((module / "maintenance_store.py").read_text(encoding="utf-8"))
        statements = [
            node.value
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and node.value.startswith(
                ("SELECT ", "INSERT INTO", "UPDATE ", "DELETE FROM")
            )
        ]
        assert statements == []


class TestRuntimeAuthorizerUnchanged:
    def test_runtime_connection_still_denies_delete_and_update(self, tmp_path) -> None:
        # AC-1: the append-only denial holds while maintenance is running.
        runtime = runtime_mod.AuditStore(str(tmp_path / "runtime.sqlite"))
        maintenance = _maintenance(tmp_path)
        try:
            for statement in (
                "DELETE FROM audit_events WHERE event_id = 'x'",
                "UPDATE audit_events SET outcome = 'error' WHERE event_id = 'x'",
            ):
                with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
                    runtime._conn.execute(statement)
            # The maintenance connection performs the same DELETE.
            maintenance.connection.execute(
                "DELETE FROM audit_events WHERE event_id = 'x'"
            )
        finally:
            runtime.close()
            maintenance.close()


class TestPragmas:
    def test_durability_pragmas_match_the_runtime_connection(self, tmp_path) -> None:
        store = _maintenance(tmp_path)
        try:
            assert (
                store.connection.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
            )
            assert store.connection.execute("PRAGMA synchronous").fetchone()[0] == 2
            assert store.connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
            assert (
                store.connection.execute("PRAGMA busy_timeout").fetchone()[0]
                == runtime_mod.BUSY_TIMEOUT_MS
            )
            assert mod.BUSY_TIMEOUT_MS == runtime_mod.BUSY_TIMEOUT_MS
        finally:
            store.close()
