#!/usr/bin/env python3
"""scripts/agent/memory/store.py

Canonical Episodic read accessors. The store opens the session connection the canonical event
reads run on (REQ-005). The retired shape's read path and the maintenance write path are gone,
so this class is no longer the single owner of a Memory maintenance run.

Responsibilities:
  - iter_events()      : Walk every canonical event in the scope in ordered batches
"""

from __future__ import annotations

from collections.abc import Iterator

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
        configuration file; the store resolves no path itself. `embed_dim` is the
        expected embedding length: ingestion passes it to `save_event`, which validates
        each stored vector against it.
        """
        self._db_config = db_config
        # Expected embedding length: ingestion validates stored vectors against it.
        self._embed_dim = embed_dim

    @property
    def embed_dim(self) -> int | None:
        """The embedding dimension configured at construction, or None when unset."""
        return self._embed_dim

    # ── Canonical read API ───────────────────────────────────────────────────

    def iter_events(
        self,
        repository: str | None = None,
        branch: str | None = None,
        *,
        batch_size: int = 200,
    ) -> Iterator[EpisodicEvent]:
        """Yield every canonical event in the scope, one batch at a time.

        The accessor covers the whole scope with no ranking limit, so a walk reaches rows
        older than any ranked window. The hard `repository` and `branch` filters match the
        row value exactly when not None. Rows are ordered `event_time DESC, event_id DESC`,
        a total order that keeps the keyset cursor stable under concurrent inserts; the next
        batch is fetched only after the current one is consumed.
        """
        where_clauses: list[str] = []
        base_params: list[object] = []
        if repository is not None:
            where_clauses.append("repository = ?")
            base_params.append(repository)
        if branch is not None:
            where_clauses.append("branch = ?")
            base_params.append(branch)
        cursor: tuple[str, str] | None = None
        while True:
            clauses = list(where_clauses)
            params = list(base_params)
            if cursor is not None:
                clauses.append("(event_time < ? OR (event_time = ? AND event_id < ?))")
                params.extend([cursor[0], cursor[0], cursor[1]])
            where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
            sql = f"""SELECT {_EVENT_COLUMNS}
                      FROM episodic_events
                      {where}
                      ORDER BY event_time DESC, event_id DESC
                      LIMIT ?"""  # nosec B608 — where clause uses only literal strings; params via ?
            params.append(batch_size)
            with SQLiteHelper("session", db_config=self._db_config).open(
                row_factory=True
            ) as db:
                rows = db.fetchall(sql, tuple(params))
            if not rows:
                return
            for r in rows:
                yield row_to_event(dict(r))
            if len(rows) < batch_size:
                return
            last = dict(rows[-1])
            cursor = (last["event_time"], last["event_id"])
