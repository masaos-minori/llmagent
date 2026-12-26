#!/usr/bin/env python3
"""scripts/db/create_schema.py

現行スキーマをDDLのみで作成する。スキーマ変更が必要な場合はDBを再作成すること。

既存テーブルはIF NOT EXISTSで保護され、冪等再実行が可能。

SQLテンプレートはdb/schema_sql.pyに定義（正規DDLソース）。

既存 DB は従来の fail-closed 拒否を維持。自動 migration と version stamping は
サポートしない: 現行スキーマに一致する DB のみ受け付け、それ以外は書き込み前に拒否する。

Functions:
  create_rag_schema(db_config)        — rag.sqlite: documents, chunks, chunks_vec, chunks_fts, triggers
  create_session_schema(db_config)    — session.sqlite: sessions, messages, memory
  create_workflow_schema(db_config)   — workflow.sqlite: tasks, attempts, processed_events, artifacts
  create_schema(db_config)            — convenience wrapper calling all three

Configuration ownership: these functions resolve no configuration file; the typed
`DbConfig` is supplied by the caller. The `__main__` entry point is the boundary that
owns config/agent.toml, so it loads it there and passes the typed configuration down
(REQ-004, AC-004).
"""

import logging
import sqlite3
import sys

from shared.schema_fingerprint import assert_matches

from db.config import DbConfig, build_db_config
from db.helper import SQLiteHelper
from db.schema_sql import canonical_ddl

logger = logging.getLogger(__name__)


def _refuse_existing_drift(db: SQLiteHelper, expected_ddl: str, label: str) -> None:
    """Validate-first gate: fingerprint an existing database before
    executing any DDL.

    A file holding any schema object other than SQLite's internal ones is an
    existing database: its shape must equal the canonical DDL or this raises
    RuntimeError before any DDL runs, adding no schema object to the file
    (archive-and-recreate path). A file with none (empty or new) is fresh and
    returns without a check.
    """
    # The escape keeps "_" literal: an unescaped LIKE treats it as a wildcard and
    # would skip a real object such as "sqlitex_data".
    row = db.execute(
        "SELECT 1 FROM sqlite_master WHERE name NOT LIKE 'sqlite\\_%' ESCAPE '\\' LIMIT 1"
    ).fetchone()
    if row is None:
        return
    conn = db.conn
    if conn is None:
        raise RuntimeError(f"{label}: no open connection for fingerprint check")
    assert_matches(conn, expected_ddl, label=label)


def _execute_schema_ddl(db: SQLiteHelper, sql: str, error_label: str) -> None:
    """Execute schema DDL, logging and re-raising on SQLite errors.

    Args:
        db: Open SQLiteHelper connection to execute the script against.
        sql: DDL script to execute.
        error_label: Schema name used in the log message on failure (e.g. "RAG").
    """
    try:
        db.executescript(sql)
    except (sqlite3.OperationalError, sqlite3.DatabaseError) as e:
        logger.error("Failed to execute %s schema DDL: %s", error_label, e)
        raise


def _create(db_config: DbConfig, target: str, ddl: str, error_label: str) -> None:
    """Open `target` for writing, refuse a drifted database, then run the DDL."""
    with SQLiteHelper(target, db_config=db_config).open(write_mode=True) as db:
        _refuse_existing_drift(db, ddl, f"{target}.sqlite")
        _execute_schema_ddl(db, ddl, error_label)


def create_rag_schema(db_config: DbConfig) -> None:
    """Create rag.sqlite tables, virtual tables, and triggers.

    The database path comes from the supplied typed configuration; this function
    reads no configuration file.
    """
    _create(db_config, "rag", canonical_ddl("rag"), "RAG")
    logger.info("RAG schema created successfully.")


def create_session_schema(db_config: DbConfig) -> None:
    """Create session.sqlite tables for conversations and memory.

    The database path comes from the supplied typed configuration; this function
    reads no configuration file. The DDL depends on `session_vector_enabled`: a
    vector-disabled database has no Episodic Vector table, and an existing database
    of the other mode is refused by the drift check.
    """
    ddl = canonical_ddl("session", vector_enabled=db_config.session_vector_enabled)
    _create(db_config, "session", ddl, "session")
    logger.info(
        "Session schema created successfully (vector_enabled=%s).",
        db_config.session_vector_enabled,
    )


def create_workflow_schema(db_config: DbConfig) -> None:
    """Create workflow.sqlite tables (tasks, attempts, processed_events, artifacts).

    Idempotent current-schema DDL only: no version row, no ledger row, no
    baseline write. Legacy marker tables on an existing database are rejected
    by the workflow shape gate (agent/services/workflow_schema.py), not here.

    The database path comes from the supplied typed configuration; this function
    reads no configuration file.
    """
    _create(db_config, "workflow", canonical_ddl("workflow"), "workflow")
    logger.info("Workflow schema created successfully.")


def create_schema(db_config: DbConfig) -> None:
    """Create schemas for rag.sqlite, session.sqlite, and workflow.sqlite."""
    create_rag_schema(db_config)
    create_session_schema(db_config)
    create_workflow_schema(db_config)
    logger.info("All schemas created successfully.")


def cli_main() -> int:
    """CLI entry point: create all schemas from config/agent.toml; return the exit code."""
    logging.basicConfig(level=logging.INFO)
    # Entry boundary: this process owns config/agent.toml, so it loads it here and
    # passes the typed configuration down. No db/ function performs the load.
    from shared.config_loader import (
        ConfigLoader,  # noqa: PLC0415 — entry boundary only; library callers never load config
    )

    ConfigLoader.restrict_to("agent.toml")
    try:
        create_schema(build_db_config(ConfigLoader().load("agent.toml")))
    except (
        RuntimeError,
        sqlite3.OperationalError,
        sqlite3.DatabaseError,
        OSError,
    ) as e:
        logger.exception("Schema creation failed: %s", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(cli_main())
