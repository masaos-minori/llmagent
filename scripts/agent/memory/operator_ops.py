#!/usr/bin/env python3
"""scripts/agent/memory/operator_ops.py — Operator list and delete of Episodic events.

The one user-facing removal of a stored memory (ADR-008 DD-24, INV-21). There is no add
or edit operation. A delete removes the event's whole `duplicate_of` chain, because
removing only the newest event would make an older duplicate retrievable again. Session
messages and database backups are not touched.
"""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass

from db.config import DbConfig
from db.episodic_retention import delete_event_rows
from db.helper import SQLiteHelper
from shared.episodic_values import RELATION_TYPE_DUPLICATE_OF

from agent.memory.exceptions import MemorySchemaError, MemoryStorageError
from agent.memory.mapper import row_to_event
from agent.memory.snippet_filter import (
    UNKNOWN_PROVENANCE,
    author_role,
    filter_pii,
    neutralize_snippet_text,
    truncate_snippet,
)

logger = logging.getLogger(__name__)

LIST_LIMIT = 50
_EXCERPT_CHARS = 80
_DELETE_BATCH = 500

# An empty query matches every row. `instr` takes the query as plain text, so it needs no
# pattern escaping.
_MATCH_SQL = (
    "(? = '' OR instr(lower(content), lower(?)) > 0"
    " OR instr(lower(coalesce(summary, '')), lower(?)) > 0)"
)

# The connected component over `duplicate_of`, followed in both directions.
_CHAIN_SQL = (
    "WITH RECURSIVE chain(event_id) AS ("
    " SELECT event_id FROM episodic_events WHERE event_id = ?"
    " UNION"
    " SELECT CASE WHEN r.source_event_id = chain.event_id"
    " THEN r.target_event_id ELSE r.source_event_id END"
    " FROM chain JOIN episodic_relations r"
    " ON r.relation_type = ?"
    " AND (r.source_event_id = chain.event_id OR r.target_event_id = chain.event_id)"
    ") SELECT event_id FROM chain ORDER BY event_id"
)


@dataclass(frozen=True)
class MemoryListEntry:
    """One event as the operator sees it: provenance and a redacted one-line excerpt."""

    event_id: str
    date: str
    event_type: str
    role: str
    excerpt: str


@dataclass(frozen=True)
class MemoryListing:
    """The newest matching events, at most `LIST_LIMIT`, and the total match count."""

    events: tuple[MemoryListEntry, ...]
    total: int


def _entry(row: sqlite3.Row) -> MemoryListEntry:
    event = row_to_event(row)
    # Redact before truncating, so a cut cannot leave part of a secret unrecognized.
    text = neutralize_snippet_text(filter_pii(event.content).text)
    return MemoryListEntry(
        event_id=event.event_id,
        date=event.event_time[:10] or UNKNOWN_PROVENANCE,
        event_type=event.event_type.value,
        role=author_role(event.entities),
        excerpt=truncate_snippet(text, _EXCERPT_CHARS).text,
    )


def list_events(db_config: DbConfig, query: str = "") -> MemoryListing:
    """Return the newest events whose content or summary contains *query*.

    Superseded duplicates are included, so that everything stored can be found.
    Raises `MemoryStorageError` when the store cannot be read.
    """
    match = (query, query, query)
    try:
        with SQLiteHelper("session", db_config=db_config).open(row_factory=True) as db:
            total = db.fetchall(
                f"SELECT COUNT(*) FROM episodic_events WHERE {_MATCH_SQL}",  # nosec B608 — a literal condition; the query binds via ? placeholders
                match,
            )[0][0]
            rows = db.fetchall(
                f"SELECT * FROM episodic_events WHERE {_MATCH_SQL}"  # nosec B608 — a literal condition; the query binds via ? placeholders
                " ORDER BY event_time DESC, rowid DESC LIMIT ?",
                (*match, LIST_LIMIT),
            )
            return MemoryListing(tuple(_entry(row) for row in rows), int(total))
    except (sqlite3.Error, MemorySchemaError) as exc:
        raise MemoryStorageError(f"listing memory events failed: {exc}") from exc


def delete_event_chain(db_config: DbConfig, event_id: str) -> tuple[str, ...]:
    """Delete *event_id* and its duplicate chain in one transaction.

    Returns the deleted ids, or an empty tuple for an unknown id. Relation, FTS, and
    Vector rows go with them. Retention protections do not apply to an operator delete.
    Raises `MemoryStorageError` when the delete fails; nothing is removed then.
    """
    try:
        with (
            SQLiteHelper("session", db_config=db_config).open(write_mode=True) as db,
            db.begin_immediate(),
        ):
            chain = [
                row[0]
                for row in db.fetchall(
                    _CHAIN_SQL, (event_id, RELATION_TYPE_DUPLICATE_OF)
                )
            ]
            removed: list[str] = []
            for start in range(0, len(chain), _DELETE_BATCH):
                removed += delete_event_rows(db, chain[start : start + _DELETE_BATCH])
    except sqlite3.Error as exc:
        raise MemoryStorageError(f"deleting memory {event_id!r} failed: {exc}") from exc
    logger.info("operator deleted %d memory event(s): %s", len(removed), removed)
    return tuple(sorted(removed))
