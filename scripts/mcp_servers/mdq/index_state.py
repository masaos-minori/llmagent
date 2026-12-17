#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/index_state.py

Recorded-state reads for the mdq indexer — what the index already holds for a path: the
`index_state` rows, the `documents` row's size and source hash, and whether a recorded key still
names a file on disk.

Split out of mcp_servers.mdq.indexer: the indexer owns connections, tallies and the index/refresh
flow; this module owns only the read side of what was recorded and the key decision, and writes
nothing.

Dependency direction: index_state → none at runtime
Import from here:  from mcp_servers.mdq.index_state import load_index_state, is_stale_index_key, stored_document_snapshot
"""

from __future__ import annotations

import sqlite3
from pathlib import Path


def load_index_state(conn: sqlite3.Connection) -> dict[str, str]:
    """Load current index_state key/value records for staleness comparison."""
    state_rows = conn.execute("SELECT key, value FROM index_state").fetchall()
    current_state: dict[str, str] = {}
    for row in state_rows:
        current_state[row["key"]] = row["value"]
    return current_state


MCP_STATE_KEY_PREFIX: str = "mtime:"


def index_state_key_for_path(path: Path) -> str:
    """Build the canonical `index_state` key for one path (a key definition, not a write)."""
    return f"{MCP_STATE_KEY_PREFIX}{path}"


def path_from_index_state_key(key: str) -> str | None:
    """Return the path a canonical key encodes, or None when the key is not a file record."""
    if not key.startswith(MCP_STATE_KEY_PREFIX):
        return None
    return key[len(MCP_STATE_KEY_PREFIX) :]


def is_stale_index_key(
    path_str_key: str, current_md_files: set[str], dir_path: Path
) -> bool:
    """True when an index_state mtime key names a file under dir_path that is gone.

    Keys that are not `mtime:` entries are not file records and never match.
    """
    file_path = path_from_index_state_key(path_str_key)
    if file_path is None:
        return False
    return file_path not in current_md_files and dir_path in Path(file_path).parents


def stored_document_snapshot(
    conn: sqlite3.Connection, file_path: Path
) -> tuple[int, str] | None:
    """Read the stored size and source hash for one path.

    Returns None when the path has no `documents` row. That is what makes a file that was deleted
    from the index and recreated read again even when `index_state` still names its mtime.
    """
    row = conn.execute(
        "SELECT size_bytes, source_content_hash FROM documents WHERE source_path = ?",
        (str(file_path),),
    ).fetchone()
    if row is None:
        return None
    return int(row[0]), str(row[1])
