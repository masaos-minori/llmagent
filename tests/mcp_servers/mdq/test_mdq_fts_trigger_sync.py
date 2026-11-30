"""tests/mcp_servers/mdq/test_mdq_fts_trigger_sync.py

The trigger bodies are proven functionally, not by name, with insert, update, and delete probes (REQ-002,
AC-2).

Each probe applies the canonical statements to its own in-memory connection, so a no-op trigger body is
shown by the probe failing rather than by a definition text differing. The live store is never written:
the probes run against the fixture's own connection, the same rule `health_check.py` follows.
"""

from __future__ import annotations

import sqlite3

import pytest
from shared.mdq_schema import MDQ_CREATE_STATEMENTS

pytestmark = pytest.mark.contract

# The same trigger names with no-op bodies: the shape the definition comparison refuses (row 2).
NOOP_TRIGGERS = (
    "CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN SELECT 1; END",
    "CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks BEGIN SELECT 1; END",
    "CREATE TRIGGER IF NOT EXISTS chunks_au AFTER UPDATE ON chunks BEGIN SELECT 1; END",
)

# The NOT NULL columns of the canonical `chunks` statement; the parent `documents` row is required by
# its foreign key.
_DOCUMENT_INSERT = (
    "INSERT INTO documents (doc_id, source_path, mtime_ns, size_bytes, path_mtime_fingerprint, "
    "source_content_hash, indexed_at) VALUES ('d1', 'p1', 1, 1, 'f1', 'h1', 0.0)"
)

_CHUNK_INSERT = (
    "INSERT INTO chunks (chunk_id, doc_id, source_path, heading, heading_path, content, "
    "normalized_content, start_line, end_line, section_content_hash, content_hash, indexed_at) "
    "VALUES ('c1', 'd1', 'p1', 'h1', '', 'alpha beta', 'alpha beta', 1, 2, 'sh', 'ch', 0.0)"
)


# The implicit rowid of the `chunks` table with its TEXT primary key, the rowid every trigger body uses.
_ROWID_QUERY = "SELECT rowid FROM chunks WHERE chunk_id = 'c1'"


def _apply(statements: tuple[str, ...]) -> sqlite3.Connection:
    """Apply the statements to a fresh in-memory connection.

    `apply_ddl_in_memory` cannot be used here: it strips virtual-table statements, so the FTS5 table the
    triggers write to would not exist. The statements are executed as written instead, and the caller
    closes the returned connection.
    """
    conn = sqlite3.connect(":memory:")
    for statement in statements:
        conn.execute(statement)
    return conn


def _noop_statements() -> tuple[str, ...]:
    """The canonical statements with every trigger body replaced by a no-op body."""
    kept = [s for s in MDQ_CREATE_STATEMENTS if "CREATE TRIGGER" not in s]
    return tuple(kept) + NOOP_TRIGGERS


def _noop_trigger(name: str) -> tuple[str, ...]:
    """The canonical statements with only `name`'s trigger body replaced by a no-op body.

    The other two bodies stay canonical, so a failure here is that one body, not the fixture.
    """
    replacement = next(s for s in NOOP_TRIGGERS if name in s)
    return tuple(
        replacement if name in statement else statement
        for statement in MDQ_CREATE_STATEMENTS
    )


def _fts_row(conn: sqlite3.Connection, rowid: int) -> tuple[int, list[tuple[str, ...]]]:
    """The FTS row for `rowid`: how many rows carry it and what a match query returns for it."""
    count = conn.execute(
        "SELECT COUNT(*) FROM chunks_fts WHERE rowid = ?", (rowid,)
    ).fetchone()[0]
    rows = conn.execute(
        "SELECT content, normalized_content, content_hash FROM chunks_fts WHERE rowid = ?",
        (rowid,),
    ).fetchall()
    return count, rows


def _insert_probe(statements: tuple[str, ...]) -> tuple[int, list[tuple[str, ...]]]:
    """Insert one `chunks` row and read the FTS row for the same rowid."""
    conn = _apply(statements)
    try:
        conn.execute(_DOCUMENT_INSERT)
        conn.execute(_CHUNK_INSERT)
        rowid = conn.execute(_ROWID_QUERY).fetchone()[0]
        return _fts_row(conn, rowid)
    finally:
        conn.close()


def _update_probe(statements: tuple[str, ...]) -> tuple[int, list[tuple[str, ...]]]:
    """Insert one `chunks` row, change its content, and read the FTS row for the same rowid."""
    conn = _apply(statements)
    try:
        conn.execute(_DOCUMENT_INSERT)
        conn.execute(_CHUNK_INSERT)
        rowid = conn.execute(_ROWID_QUERY).fetchone()[0]
        conn.execute(
            "UPDATE chunks SET content = 'gamma delta', normalized_content = 'gamma delta' "
            "WHERE chunk_id = 'c1'"
        )
        return _fts_row(conn, rowid)
    finally:
        conn.close()


def _delete_probe(statements: tuple[str, ...]) -> tuple[int, list[tuple[str, ...]]]:
    """Insert one `chunks` row, delete it, and read the FTS row for the same rowid."""
    conn = _apply(statements)
    try:
        conn.execute(_DOCUMENT_INSERT)
        conn.execute(_CHUNK_INSERT)
        rowid = conn.execute(_ROWID_QUERY).fetchone()[0]
        conn.execute("DELETE FROM chunks WHERE chunk_id = 'c1'")
        return _fts_row(conn, rowid)
    finally:
        conn.close()


class TestTriggerSyncProbes:
    """AC-2: the trigger bodies synchronize the FTS row with the `chunks` row (REQ-002)."""

    def test_insert_probe_syncs_the_row(self) -> None:
        """The FTS row exists with the inserted values, so the body is not a no-op."""
        count, rows = _insert_probe(MDQ_CREATE_STATEMENTS)
        assert count == 1
        assert rows == [("alpha beta", "alpha beta", "ch")]

    def test_update_probe_replaces_the_row(self) -> None:
        """The FTS row carries the new values and keeps the same rowid."""
        count, rows = _update_probe(MDQ_CREATE_STATEMENTS)
        assert count == 1
        assert rows == [("gamma delta", "gamma delta", "ch")]

    def test_delete_probe_removes_the_row(self) -> None:
        """The FTS row is gone with the `chunks` row."""
        count, rows = _delete_probe(MDQ_CREATE_STATEMENTS)
        assert count == 0
        assert rows == []


class TestNoopTriggerBodiesDoNotSync:
    """The same probes against no-op bodies fail, which is what readiness refuses (AC-2)."""

    def test_every_probe_fails_when_every_body_is_noop(self) -> None:
        """No body can write to the FTS table, so no probe finds a row for its rowid."""
        statements = _noop_statements()
        assert _insert_probe(statements) == (0, [])
        assert _update_probe(statements) == (0, [])
        assert _delete_probe(statements) == (0, [])

    def test_insert_probe_fails_on_a_noop_insert_body(self) -> None:
        """Only the insert body is no-op, so the row never reaches the FTS table."""
        assert _insert_probe(_noop_trigger("chunks_ai")) == (0, [])

    def test_update_probe_fails_on_a_noop_update_body(self) -> None:
        """The row keeps the values the insert body wrote, so replacement is not happening."""
        assert _update_probe(_noop_trigger("chunks_au")) == (
            1,
            [("alpha beta", "alpha beta", "ch")],
        )

    def test_delete_probe_fails_on_a_noop_delete_body(self) -> None:
        """The `chunks` row is gone while the FTS row stays: the orphan the readiness condition names."""
        assert _delete_probe(_noop_trigger("chunks_ad")) == (
            1,
            [("alpha beta", "alpha beta", "ch")],
        )
