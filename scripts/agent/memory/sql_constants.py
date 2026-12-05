#!/usr/bin/env python3
"""scripts/agent/memory/sql_constants.py — SQL constants for the canonical event tables."""

# Canonical Episodic statements (amem003 REQ-007).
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
