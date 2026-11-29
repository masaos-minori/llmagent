#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/db_schema.py

Database schema creation for MdqService.

On open: create the tables when absent; when the mdq tables already exist,
validate them against the canonical shape with the shared fingerprint and refuse
a mismatch with the archive-and-recreate message (ADR-008: no automatic migration,
no version stamping). The canonical shape is owned by `shared/mdq_schema.py`; this
module holds no DDL text, so the create path and the identity cannot drift apart.

Dependency direction: db_schema → models, shared
Import from here:  from mcp_servers.mdq.db_schema import create_production_tables, mdq_schema_id
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

from db.helper import apply_connection_pragmas
from shared.mdq_schema import MDQ_CANONICAL_DDL, MDQ_CREATE_STATEMENTS, mdq_schema_id
from shared.schema_fingerprint import assert_matches

logger = logging.getLogger(__name__)

__all__ = ["create_production_tables", "mdq_schema_id"]

# Single source of the mdq shape: executed on create and passed to the
# fingerprint validator on open (the two can never drift apart). The text is the
# shared module's canonical statements, so this file holds no DDL literal (row 1).
_CREATE_STATEMENTS: tuple[str, ...] = MDQ_CREATE_STATEMENTS


def create_production_tables(
    conn: sqlite3.Connection,
    db_path: str,
    sqlite_busy_timeout: int,
) -> None:
    """Create the production tables, or fingerprint-validate an existing database."""
    db_dir = Path(db_path).parent
    db_dir.mkdir(parents=True, exist_ok=True)
    try:
        apply_connection_pragmas(
            conn, busy_timeout_ms=sqlite_busy_timeout, write_mode=True
        )
        existing = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='documents'"
        ).fetchone()
        if existing is None:
            for ddl in _CREATE_STATEMENTS:
                conn.execute(ddl)
        else:
            # Present-but-different shape is refused, not repaired (ADR-008).
            assert_matches(conn, MDQ_CANONICAL_DDL, label="mdq.sqlite")
        conn.commit()
    except sqlite3.OperationalError as e:
        logger.error("Failed to create production tables: %s", e)
        raise
