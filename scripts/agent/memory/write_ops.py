#!/usr/bin/env python3
"""scripts/agent/memory/write_ops.py — Canonical event write path.

The retired entry shape's manual-write APIs (add, upsert, delete) are gone, so this module writes
only canonical events, their FTS and Vector rows, and their relations.
"""

import logging
import sqlite3

from db.config import DbConfig
from db.helper import SQLiteHelper
from shared.capacity_metrics import CapacityLevel, RevalidationTracker
from shared.json_utils import dumps, now_iso

from agent.memory.enums import RelationType
from agent.memory.exceptions import MemoryStorageError
from agent.memory.mapper import _floats_to_blob
from agent.memory.models import EpisodicEvent

logger = logging.getLogger(__name__)

# Store key the revalidation tracker records for the memory tables, the `session` key of
# `db.config.CAPACITY_STORE_PATH_KEYS`. Only the write entries in this module refuse at
# critical; the read and retention paths keep running so a critical store stays recoverable.
MEMORY_STORE_KEY = "session"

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

# The FTS entry is required, so it is part of every canonical save. FTS5 has no upsert, so
# the entry is synced by deleting the old row and inserting the new one.
_EPISODIC_FTS_DELETE_SQL = "DELETE FROM episodic_events_fts WHERE event_id = ?"
_EPISODIC_FTS_INSERT_SQL = (
    "INSERT INTO episodic_events_fts (event_id, content, summary, entities)"
    " VALUES (?,?,?,?)"
)

# The Vector entry is optional: it is used only when the caller has an embedding, so an
# FTS-only event survives an embedding failure.
_EPISODIC_VEC_INSERT_SQL = (
    "INSERT OR REPLACE INTO episodic_events_vec (event_id, embedding) VALUES (?,?)"
)

# The relation table carries the two event references, the relation kind, and its own
# timestamp; the other event attributes are read from episodic_events.
_RELATION_INSERT_SQL = (
    "INSERT INTO episodic_relations"
    " (source_event_id, target_event_id, relation_type, created_at)"
    " VALUES (?,?,?,?)"
)


def _refuse_if_critical(operation: str, capacity: RevalidationTracker | None) -> None:
    """Raise when the memory store reports `critical` capacity (REQ-005).

    `None` capacity means the caller has no tracker for this process, so nothing is refused.
    The refusal is raised through `MemoryStorageError`, the module's write-failure type, so a
    caller cannot read a refused write as a completed one, and no new exception type is introduced.
    """
    if capacity is None:
        return
    level = capacity.level(MEMORY_STORE_KEY)
    if level is not CapacityLevel.CRITICAL:
        return
    logger.warning(
        "write_ops.%s refused: the memory store reports %s capacity", operation, level
    )
    raise MemoryStorageError(
        f"{operation} refused: the memory store reports "
        f"{CapacityLevel.CRITICAL} capacity"
    )


def _build_event_params(event: EpisodicEvent) -> tuple[object, ...]:
    """Return the param tuple for a canonical event INSERT statement.

    The tuple carries `event_time`, `created_at`, and `updated_at` exactly as the event holds
    them; stamping them is the caller's job (the extractor stamps one value at construction).
    """
    return (
        event.event_id,
        event.event_type.value,
        event.resolution_state.value,
        event.repository,
        event.branch,
        event.session_id,
        event.turn_id,
        event.tool_call_id,
        event.content,
        event.summary,
        dumps(event.entities),
        event.recurrence,
        event.importance,
        event.event_time,
        event.created_at,
        event.updated_at,
    )


def save_event(
    event: EpisodicEvent,
    embedding: list[float] | None = None,
    embed_dim: int | None = None,
    *,
    db_config: DbConfig,
    db: SQLiteHelper | None = None,
    capacity: RevalidationTracker | None = None,
) -> None:
    """Insert or replace one canonical event and sync its required FTS entry.

    The Vector entry is optional: without an embedding, or in the vector-disabled
    session mode, the FTS-only event is still saved.
    On a conflicting `event_id` the upsert refreshes `updated_at` together with the event type,
    resolution state, content, summary, entities, recurrence, and importance, and preserves the
    stored `event_time` and `created_at`.
    Uses BEGIN IMMEDIATE for atomicity across episodic_events + episodic_events_fts, and the
    postcondition is measured on the canonical tables.
    `capacity` is the revalidation tracker; the write is refused with `MemoryStorageError` when the
    memory store reports `critical`, before any connection is opened (REQ-005).
    """
    _refuse_if_critical("save_event", capacity)
    if db is not None:
        _insert_event(db, event, embedding, embed_dim)
        return
    with SQLiteHelper("session", db_config=db_config).open(write_mode=True) as own:
        with own.begin_immediate():
            _insert_event(own, event, embedding, embed_dim)
    logger.debug("write_ops.save_event event_id=%r", event.event_id)


def _vector_enabled(db: SQLiteHelper) -> bool:
    """Return whether the session database is in the vector-enabled schema mode.

    A drop-in without the `session_vector_enabled` property (a test double) is treated
    as vector-enabled, which is the behavior before the mode existed.
    """
    return bool(getattr(db, "session_vector_enabled", True))


def _insert_event(
    db: SQLiteHelper,
    event: EpisodicEvent,
    embedding: list[float] | None,
    embed_dim: int | None,
) -> None:
    """Run one event's statements on the caller's connection inside its transaction."""
    db.execute(_EPISODIC_UPSERT_SQL, _build_event_params(event))
    # FTS5 has no upsert, so the required entry is synced by deleting the old row then re-inserting
    # it.
    db.execute(_EPISODIC_FTS_DELETE_SQL, (event.event_id,))
    db.execute(
        _EPISODIC_FTS_INSERT_SQL,
        (event.event_id, event.content, event.summary, dumps(event.entities)),
    )
    if embedding is not None:
        if _vector_enabled(db):
            db.execute(
                _EPISODIC_VEC_INSERT_SQL,
                (event.event_id, _floats_to_blob(embedding, embed_dim)),
            )
        else:
            # Vector-disabled session mode: the Vector index is optional derived data.
            logger.debug(
                "write_ops: embedding ignored for %r (vector mode disabled)",
                event.event_id,
            )
    if not _event_postcondition(db, event.event_id):
        raise MemoryStorageError(
            f"event {event.event_id} is not in episodic_events after the write"
        )


def _event_postcondition(db: SQLiteHelper, event_id: str) -> bool:
    """Measure the committed state for the canonical row the save reported as written."""
    rows = db.fetchall(
        "SELECT COUNT(*) FROM episodic_events WHERE event_id = ?", (event_id,)
    )
    return bool(rows) and int(rows[0][0]) == 1


def write_relation(
    source_event_id: str,
    target_event_id: str,
    relation_type: RelationType,
    *,
    db_config: DbConfig,
    db: SQLiteHelper | None = None,
) -> None:
    """Record one canonical relation between two events.

    A failure raises `MemoryStorageError` with the relation kind and the pair, so the caller
    reports a relation failure without inspecting the database. The event row is not part of the
    transaction, so a relation failure does not roll back the event (REQ-008).
    """
    params = (source_event_id, target_event_id, relation_type.value, now_iso())
    try:
        if db is not None:
            db.execute(_RELATION_INSERT_SQL, params)
        else:
            with SQLiteHelper("session", db_config=db_config).open(
                write_mode=True
            ) as own:
                with own.begin_immediate():
                    own.execute(_RELATION_INSERT_SQL, params)
    except sqlite3.Error as exc:
        raise MemoryStorageError(
            f"relation write failed ({relation_type.value}): "
            f"{source_event_id} -> {target_event_id}: {exc}"
        ) from exc


def increment_recurrence(
    event_id: str,
    *,
    db_config: DbConfig,
    db: SQLiteHelper | None = None,
) -> None:
    """Increment the recurrence counter of one canonical event."""
    sql = "UPDATE episodic_events SET recurrence = recurrence + 1 WHERE event_id = ?"
    if db is not None:
        db.execute(sql, (event_id,))
        return
    with SQLiteHelper("session", db_config=db_config).open(write_mode=True) as own:
        with own.begin_immediate():
            own.execute(sql, (event_id,))
