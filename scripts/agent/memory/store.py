#!/usr/bin/env python3
"""scripts/agent/memory/store.py

Canonical Episodic read accessors. The store opens the session connection the canonical event
reads run on (REQ-005). The retired shape's read path and the maintenance write path are gone,
so this class is no longer the single owner of a Memory maintenance run.

Responsibilities:
  - get_event()        : Return one canonical event as the canonical DTO
  - search_events()    : Select canonical events for the hard repository and branch filters
"""

from __future__ import annotations

from db.config import DbConfig
from db.helper import SQLiteHelper

from agent.memory.mapper import row_to_event
from agent.memory.models import EpisodicEvent

_EVENT_COLUMNS = """event_id, event_type, resolution_state, repository, branch,
                    session_id, turn_id, tool_call_id, content, summary, entities,
                    recurrence, importance, event_time, created_at, updated_at"""


class MemoryStore:
    """Canonical event read accessors on the store's connection."""

    def __init__(self, embed_dim: int | None = None, *, db_config: DbConfig) -> None:
        """Initialize the store with the typed DB configuration and an optional embedding dimension.

        `db_config` is the typed configuration supplied by the process that owns the
        configuration file; the store resolves no path itself. `embed_dim` stays as the accessor
        the companion test asserts; the write path that validated embeddings against it is gone,
        so no retained consumer reads it.
        """
        self._db_config = db_config
        # Kept as the accessor the companion test asserts; no retained write reads it.
        self._embed_dim = embed_dim

    @property
    def embed_dim(self) -> int | None:
        """The embedding dimension configured at construction, or None when unset."""
        return self._embed_dim

    # ── Canonical read API ───────────────────────────────────────────────────

    def get_event(self, event_id: str) -> EpisodicEvent | None:
        """Return one EpisodicEvent by event_id, or None if not found."""
        with SQLiteHelper("session", db_config=self._db_config).open(
            row_factory=True
        ) as db:
            rows = db.fetchall(
                f"""SELECT {_EVENT_COLUMNS}
                   FROM episodic_events WHERE event_id=?""",  # nosec B608 — _EVENT_COLUMNS is a static module constant, no user input; params via ?
                (event_id,),
            )
        return row_to_event(rows[0]) if rows else None

    def search_events(
        self,
        event_type: str | None = None,
        *,
        repository: str | None = None,
        branch: str | None = None,
        exclude_session_id: int | None = None,
        limit: int = 10,
    ) -> list[EpisodicEvent]:
        """Return canonical events for the hard repository and branch filters.

        The filters themselves are defined by the retrieval row; this accessor only selects the
        rows they pick. A value that is not None must match the row exactly, so an event from
        another repository or branch is never returned, and `exclude_session_id` removes the
        current session. Rows are selected, not ranked: ordering is `event_time DESC` and the
        score is added by the scoring and retrieval rows.
        """
        where_clauses = []
        params: list[object] = []
        if event_type:
            where_clauses.append("event_type = ?")
            params.append(event_type)
        if repository is not None:
            where_clauses.append("repository = ?")
            params.append(repository)
        if branch is not None:
            where_clauses.append("branch = ?")
            params.append(branch)
        if exclude_session_id is not None:
            where_clauses.append("session_id != ?")
            params.append(exclude_session_id)
        where = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""
        params.append(limit)
        sql = f"""SELECT {_EVENT_COLUMNS}
                  FROM episodic_events
                  {where}
                  ORDER BY event_time DESC
                  LIMIT ?"""  # nosec B608 — where clause uses only literal strings; params via ?
        with SQLiteHelper("session", db_config=self._db_config).open(
            row_factory=True
        ) as db:
            rows = db.fetchall(sql, tuple(params))
        return [row_to_event(dict(r)) for r in rows]
