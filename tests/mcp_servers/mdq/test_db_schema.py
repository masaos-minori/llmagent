"""tests/mcp_servers/mdq/test_db_schema.py
Characterization tests for scripts/mcp_servers/mdq/db_schema.py.

Locks current behavior of create_production_tables() before refactoring:
- production table/FTS5/trigger creation
- error logging + re-raise on sqlite3.OperationalError

The added cases are new behavior, not characterization: a plain table named `chunks_fts` and a no-op
trigger body are refused through the entry point, which is the refusal the name-only comparison accepted
before (REQ-001, AC-2).
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from unittest.mock import patch

import pytest
from mcp_servers.mdq.db_schema import create_production_tables

pytestmark = pytest.mark.characterization


def _table_names(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    return {row[0] for row in rows}


def _trigger_names(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='trigger'"
    ).fetchall()
    return {row[0] for row in rows}


class TestCreateProductionTablesFreshDb:
    """Behavior when creating tables on a brand-new database file."""

    def test_creates_expected_tables(self, tmp_path: Path) -> None:
        db_path = str(tmp_path / "fresh.sqlite")
        conn = sqlite3.connect(db_path)
        try:
            create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
            names = _table_names(conn)
            assert {"documents", "chunks", "chunks_fts", "index_state"} <= names
        finally:
            conn.close()

    def test_creates_expected_triggers(self, tmp_path: Path) -> None:
        db_path = str(tmp_path / "fresh.sqlite")
        conn = sqlite3.connect(db_path)
        try:
            create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
            names = _trigger_names(conn)
            assert {"chunks_ai", "chunks_ad", "chunks_au"} <= names
        finally:
            conn.close()

    def test_chunks_table_uses_chunk_id_primary_key(self, tmp_path: Path) -> None:
        db_path = str(tmp_path / "fresh.sqlite")
        conn = sqlite3.connect(db_path)
        try:
            create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
            cols = conn.execute("PRAGMA table_info(chunks)").fetchall()
            pk_cols = [c[1] for c in cols if c[5] > 0]  # index 5 = pk rank
            assert pk_cols == ["chunk_id"]
        finally:
            conn.close()

    def test_creates_parent_directory_if_missing(self, tmp_path: Path) -> None:
        nested_path = str(tmp_path / "nested" / "dir" / "mdq.sqlite")
        conn = sqlite3.connect(":memory:")
        try:
            create_production_tables(conn, nested_path, sqlite_busy_timeout=5000)
            assert Path(nested_path).parent.is_dir()
        finally:
            conn.close()

    def test_is_idempotent_on_repeated_calls(self, tmp_path: Path) -> None:
        db_path = str(tmp_path / "fresh.sqlite")
        conn = sqlite3.connect(db_path)
        try:
            create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
            create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
            names = _table_names(conn)
            assert {"documents", "chunks", "chunks_fts", "index_state"} <= names
        finally:
            conn.close()


class TestRerunOnCurrentShape:
    """Behavior when create_production_tables() runs against a current-shape database."""

    def test_rerun_preserves_existing_rows(self, tmp_path: Path) -> None:
        """Re-running against a chunk_id PRIMARY KEY database keeps its rows."""
        db_path = str(tmp_path / "already_new.sqlite")
        conn = sqlite3.connect(db_path)
        try:
            create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
            conn.execute(
                "INSERT INTO documents (doc_id, source_path, mtime_ns, size_bytes, "
                "path_mtime_fingerprint, source_content_hash, indexed_at) VALUES "
                "('d1', '/p', 1, 1, 'f', 'h', 1.0)"
            )
            conn.execute(
                "INSERT INTO chunks (chunk_id, doc_id, source_path, heading, "
                "start_line, end_line, content, section_content_hash, content_hash, "
                "indexed_at) VALUES "
                "('c1', 'd1', '/p', 'h', 1, 2, 'body', 'h', 'h', 1.0)"
            )
            conn.commit()

            # Re-run against the same (already new-schema) database.
            create_production_tables(conn, db_path, sqlite_busy_timeout=5000)

            rows = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()
            assert rows[0] == 1
        finally:
            conn.close()


class TestFingerprintGate:
    """ADR-008: an existing mdq database is fingerprint-validated on open."""

    def test_drifted_documents_table_is_refused(self, tmp_path: Path) -> None:
        db_path = str(tmp_path / "drift.sqlite")
        conn = sqlite3.connect(db_path)
        try:
            create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
            conn.execute("ALTER TABLE documents DROP COLUMN source_content_hash")
            conn.commit()
            with pytest.raises(
                RuntimeError, match="mdq.sqlite.documents: columns differ"
            ):
                create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
        finally:
            conn.close()

    def test_missing_table_is_refused(self, tmp_path: Path) -> None:
        db_path = str(tmp_path / "partial.sqlite")
        conn = sqlite3.connect(db_path)
        try:
            conn.execute(
                "CREATE TABLE documents (doc_id TEXT PRIMARY KEY, source_path TEXT NOT NULL)"
            )
            conn.commit()
            with pytest.raises(
                RuntimeError, match="mdq.sqlite: missing table 'chunks' defined"
            ):
                create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
        finally:
            conn.close()

    def test_extra_table_is_refused(self, tmp_path: Path) -> None:
        db_path = str(tmp_path / "extra.sqlite")
        conn = sqlite3.connect(db_path)
        try:
            create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
            conn.execute("CREATE TABLE legacy_mdq_extra (k TEXT)")
            conn.commit()
            with pytest.raises(
                RuntimeError, match="unexpected table 'legacy_mdq_extra'"
            ):
                create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
        finally:
            conn.close()

    def test_plain_table_named_chunks_fts_is_refused(self, tmp_path: Path) -> None:
        """AC-1: the name matches while the shape is a plain table, which names cannot show (REQ-001)."""
        db_path = str(tmp_path / "fts_drift.sqlite")
        conn = sqlite3.connect(db_path)
        try:
            create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
            conn.execute("DROP TABLE chunks_fts")
            conn.execute(
                "CREATE TABLE chunks_fts (rowid INTEGER PRIMARY KEY, normalized_content TEXT)"
            )
            conn.commit()
            with pytest.raises(
                RuntimeError, match="mdq.sqlite.chunks_fts: definition differ"
            ):
                create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
        finally:
            conn.close()

    def test_noop_trigger_body_is_refused(self, tmp_path: Path) -> None:
        """AC-2: the trigger name stays and only the body differs, so the refusal names `chunks`."""
        db_path = str(tmp_path / "trigger_drift.sqlite")
        conn = sqlite3.connect(db_path)
        try:
            create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
            conn.execute("DROP TRIGGER chunks_ai")
            conn.execute(
                "CREATE TRIGGER chunks_ai AFTER INSERT ON chunks BEGIN SELECT 1; END"
            )
            conn.commit()
            with pytest.raises(
                RuntimeError, match="mdq.sqlite.chunks: triggers differ"
            ):
                create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
        finally:
            conn.close()

    def test_refusal_leaves_existing_rows_intact(self, tmp_path: Path) -> None:
        db_path = str(tmp_path / "intact.sqlite")
        conn = sqlite3.connect(db_path)
        try:
            conn.execute(
                "CREATE TABLE documents (doc_id TEXT PRIMARY KEY, source_path TEXT NOT NULL)"
            )
            conn.execute("INSERT INTO documents VALUES ('d1', '/p')")
            conn.commit()
            with pytest.raises(RuntimeError, match="does not match the current schema"):
                create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
            rows = conn.execute("SELECT doc_id FROM documents").fetchall()
            assert rows == [("d1",)]
        finally:
            conn.close()

    def test_current_shape_database_passes_the_gate(self, tmp_path: Path) -> None:
        db_path = str(tmp_path / "clean.sqlite")
        conn = sqlite3.connect(db_path)
        try:
            create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
            conn.close()
            conn = sqlite3.connect(db_path)
            create_production_tables(conn, db_path, sqlite_busy_timeout=5000)
        finally:
            conn.close()


class TestErrorHandling:
    """Behavior when a sqlite3.OperationalError occurs during table creation."""

    def test_operational_error_is_logged_and_reraised(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        db_path = str(tmp_path / "broken.sqlite")
        conn = sqlite3.connect(db_path)
        try:
            with (
                patch(
                    "mcp_servers.mdq.db_schema.apply_connection_pragmas",
                    side_effect=sqlite3.OperationalError("disk I/O error"),
                ),
                caplog.at_level(logging.ERROR, logger="mcp_servers.mdq.db_schema"),
                pytest.raises(sqlite3.OperationalError, match="disk I/O error"),
            ):
                create_production_tables(conn, db_path, sqlite_busy_timeout=5000)

            assert any(
                "Failed to create production tables" in record.message
                for record in caplog.records
            )
        finally:
            conn.close()

    def test_non_operational_error_propagates_without_the_error_log(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Only sqlite3.OperationalError is caught; other exceptions pass through untouched."""
        db_path = str(tmp_path / "broken2.sqlite")
        conn = sqlite3.connect(db_path)
        try:
            with (
                patch(
                    "mcp_servers.mdq.db_schema.apply_connection_pragmas",
                    side_effect=ValueError("unexpected"),
                ),
                caplog.at_level(logging.ERROR, logger="mcp_servers.mdq.db_schema"),
                pytest.raises(ValueError, match="unexpected"),
            ):
                create_production_tables(conn, db_path, sqlite_busy_timeout=5000)

            assert not any(
                "Failed to create production tables" in record.message
                for record in caplog.records
            )
        finally:
            conn.close()
