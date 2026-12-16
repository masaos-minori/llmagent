#!/usr/bin/env python3
"""scripts/agent/session_store_repo.py

Sessions-table lifecycle owner — holds the create, set-title, list, and delete
statements moved verbatim from ``AgentSession.start()``, ``set_title()``,
``list_sessions()``, ``delete_session()``, plus the two names those statements
exist for: :class:`SchemaMissingError` and ``SESSION_TITLE_STORAGE_MAX_CHARS``.
The ``AgentSession`` facade keeps session-identity state and delegates every
statement here. The ``/undo``-boundary ``sessions`` statements stay in
``SessionMessageRepository`` (interleaved single-transaction writes). The
module imports nothing from ``agent.session`` (cycle rule).
"""

from __future__ import annotations

import sqlite3

from db.config import DbConfig
from db.helper import SQLiteHelper


class SchemaMissingError(RuntimeError):
    """Raised when required SQLite schema tables are missing."""


SESSION_TITLE_STORAGE_MAX_CHARS = 32


class SessionStoreRepository:
    """Repository for sessions-table lifecycle statements.

    Stateless with respect to session identity: methods take ``session_id``
    explicitly or return a freshly created row id, so no repo-rebinding
    contract (the message repo's sess001 rule) applies here.
    """

    def __init__(self, *, db_config: DbConfig) -> None:
        """Initialize the store with the DB configuration used for every connection."""
        self._db_config = db_config

    def _open(
        self, *, write_mode: bool = False, row_factory: bool = False
    ) -> SQLiteHelper:
        """Open a ``session``-store connection.

        The module's single store-name selection point: every statement below
        runs through this one ``SQLiteHelper("session", ...)`` call site.
        """
        return SQLiteHelper("session", db_config=self._db_config).open(
            write_mode=write_mode, row_factory=row_factory
        )

    def create_session(self) -> int:
        """Create a session row and return its freshly created row id.

        Moved verbatim from ``AgentSession.start()``: the ``sqlite_master``
        pre-flight, the ``except SchemaMissingError: raise`` guard, and the
        ``SQLITE_ERROR`` extended-code fallback (sess002) that maps the
        code/name/message trio to :class:`SchemaMissingError`. Unrelated
        ``sqlite3.OperationalError`` instances propagate unchanged. Raises
        ``RuntimeError`` if the INSERT produces no row id (the store's
        ``-> int`` contract; precedent: ``scripts/db/store_impl.py``).
        """
        with self._open(write_mode=True) as db:
            try:
                # Pre-flight check: verify required table exists before attempting INSERT
                cursor = db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                    ("sessions",),
                )
                if cursor.fetchone() is None:
                    raise SchemaMissingError(
                        "Session schema missing. Run: bash deploy/init_db.sh to initialize the database."
                    )
                cur = db.execute("INSERT INTO sessions (title) VALUES (NULL)")
            except SchemaMissingError:
                raise
            except sqlite3.OperationalError as e:
                # Fallback: check the real extended result code / name for SQLITE_ERROR (1)
                err_code = getattr(e, "sqlite_errorcode", None)
                err_name = getattr(e, "sqlite_errorname", "")
                if (
                    err_code == 1
                    or err_name == "SQLITE_ERROR"
                    or "no such table: sessions" in str(e)
                ):
                    raise SchemaMissingError(
                        "Session schema missing. Run: bash deploy/init_db.sh to initialize the database."
                    ) from e
                raise
            new_id = cur.lastrowid
            if new_id is None:
                raise RuntimeError("create_session: INSERT did not produce a lastrowid")
            db.commit()
        return new_id

    def set_title(self, session_id: int, title: str) -> None:
        """Persist a session title, truncated to ``SESSION_TITLE_STORAGE_MAX_CHARS``.

        The truncation rule lives with the statement it feeds (Plan design
        decision 3); identity checks (target staleness, title-pending) stay on
        the facade. Raises ``sqlite3.Error`` on DB failure.
        """
        with self._open(write_mode=True) as db:
            db.execute(
                "UPDATE sessions SET title = ? WHERE session_id = ?",
                (title[:SESSION_TITLE_STORAGE_MAX_CHARS], session_id),
            )
            db.commit()

    def list_sessions(self, limit: int) -> list[dict]:
        """Return the most recent sessions as raw joined rows, newest first.

        Each dict carries exactly ``session_id``, ``created_at``, ``title``,
        ``message_count`` — no ``is_current``: that is a facade identity rule
        (Question 2 decision). The raw row shape is the sessrev004
        ``SessionRow`` hand-off. Raises ``sqlite3.Error`` on DB failure.
        """
        with self._open(row_factory=True) as db:
            rows = db.fetchall(
                "SELECT s.session_id, s.created_at, s.title, COUNT(m.message_id) AS message_count FROM sessions s LEFT JOIN messages m ON m.session_id = s.session_id GROUP BY s.session_id, s.created_at, s.title ORDER BY s.session_id DESC LIMIT ?",
                (limit,),
            )
        return [
            {
                "session_id": r["session_id"],
                "created_at": r["created_at"],
                "title": r["title"],
                "message_count": r["message_count"],
            }
            for r in rows
        ]

    def delete_session(self, session_id: int) -> bool:
        """Delete a session row; return True when found and deleted, False when not found.

        ``ON DELETE CASCADE`` removes the messages automatically (the
        connection opens in write mode, where ``SQLiteHelper`` enforces
        ``PRAGMA foreign_keys``). Raises ``sqlite3.Error`` on DB failure.
        """
        with self._open(write_mode=True) as db:
            row = db.execute(
                "SELECT session_id FROM sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            if row is None:
                return False
            db.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            db.commit()
        return True
