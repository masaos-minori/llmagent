#!/usr/bin/env python3
"""scripts/agent/memory/sql_constants.py — SQL constants and helpers for memory tables."""

import sqlite3

from db.helper import SQLiteHelper

from agent.memory.exceptions import MemoryConsistencyError


def _count_fts(db: SQLiteHelper) -> int:
    """Return row count in memories_fts; try MATCH predicate, fall back to plain COUNT.

    Raises MemoryConsistencyError when neither query succeeds.
    """
    try:
        rows = db.fetchall(
            "SELECT COUNT(*) FROM memories_fts WHERE memories_fts MATCH '*'"
        )
        return int(rows[0][0]) if rows else 0
    except sqlite3.OperationalError:
        pass
    try:
        rows = db.fetchall("SELECT COUNT(*) FROM memories_fts")
        return int(rows[0][0]) if rows else 0
    except sqlite3.OperationalError as e:
        raise MemoryConsistencyError(f"Cannot count memories_fts: {e}") from e


_INSERT_SQL = (
    "INSERT INTO memories"
    " (memory_id, memory_type, source_type, session_id, turn_id,"
    "  project, repo, branch, content, summary, tags,"
    "  importance, pinned, created_at, updated_at)"
    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
)

_UPSERT_SQL = (
    "INSERT INTO memories"
    " (memory_id, memory_type, source_type, session_id, turn_id,"
    "  project, repo, branch, content, summary, tags,"
    "  importance, pinned, created_at, updated_at)"
    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
    " ON CONFLICT(memory_id) DO UPDATE SET"
    "   memory_type=excluded.memory_type,"
    "   source_type=excluded.source_type,"
    "   content=excluded.content,"
    "   summary=excluded.summary,"
    "   tags=excluded.tags,"
    "   importance=excluded.importance,"
    "   pinned=excluded.pinned,"
    "   updated_at=excluded.updated_at"
)

# Canonical Episodic statements (amem003 REQ-007). The legacy constants above stay declared
# until the amem008 cutover, so the write path chooses the shape by which constant it uses.
_EPISODIC_INSERT_SQL = (
    "INSERT INTO episodic_events"
    " (event_id, event_type, resolution_state, repository, branch,"
    "  session_id, turn_id, tool_call_id, content, summary, entities,"
    "  recurrence, importance, event_time, created_at, updated_at)"
    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
)

_EPISODIC_UPSERT_SQL = (
    "INSERT INTO episodic_events"
    " (event_id, event_type, resolution_state, repository, branch,"
    "  session_id, turn_id, tool_call_id, content, summary, entities,"
    "  recurrence, importance, event_time, created_at, updated_at)"
    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
    " ON CONFLICT(event_id) DO UPDATE SET"
    "   event_type=excluded.event_type,"
    "   resolution_state=excluded.resolution_state,"
    "   content=excluded.content,"
    "   summary=excluded.summary,"
    "   entities=excluded.entities,"
    "   recurrence=excluded.recurrence,"
    "   importance=excluded.importance,"
    "   updated_at=excluded.updated_at"
)

# The FTS entry is required by REQ-007, so it is part of every canonical save.
_EPISODIC_FTS_INSERT_SQL = "INSERT INTO episodic_events_fts (event_id, content, summary, entities) VALUES (?,?,?,?)"

# The Vector entry is optional: it is used only when the caller has an embedding, so an
# FTS-only event survives an embedding failure.
_EPISODIC_VEC_INSERT_SQL = (
    "INSERT OR REPLACE INTO episodic_events_vec (event_id, embedding) VALUES (?,?)"
)

# The relation table carries the two event references, the relation kind, and its own timestamp.
# The event type, resolution state, importance, and provenance values named by REQ-007 belong to
# episodic_events and are read from there, not inserted through the relation statement.
_RELATION_INSERT_SQL = (
    "INSERT INTO episodic_relations (source_event_id, target_event_id, relation_type, created_at)"
    " VALUES (?,?,?,?)"
)
