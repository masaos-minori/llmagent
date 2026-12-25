#!/usr/bin/env python3
"""scripts/agent/session_store_repo.py

Sessions-table lifecycle owner — holds the create, set-title, list, and delete
statements moved verbatim from ``AgentSession.start()``, ``set_title()``,
``list_sessions()``, ``delete_session()``, plus the two names those statements
exist for: :class:`SchemaMissingError` and ``SESSION_TITLE_MAX_CHARS``.
The ``AgentSession`` facade keeps session-identity state and delegates every
statement here. The
module imports nothing from ``agent.session`` (cycle rule).
"""

from __future__ import annotations

from db.config import DbConfig
from db.helper import SQLiteHelper


class SchemaMissingError(RuntimeError):
    """Raised when required SQLite schema tables are missing."""


SESSION_TITLE_MAX_CHARS = 32

# The title the program writes for a session nobody has named yet.
UNTITLED_SESSION_PLACEHOLDER = "(New Session)"


class SessionStoreRepository:
    """Repository for sessions-table lifecycle statements.

    Stateless with respect to session identity: methods take ``session_id``
    explicitly or return a freshly created row id.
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

        Raises :class:`SchemaMissingError` when the ``sessions`` table is absent;
        any ``sqlite3.OperationalError`` from the insert propagates unchanged.
        Raises ``RuntimeError`` if the INSERT produces no row id (the store's
        ``-> int`` contract).
        """
        with self._open(write_mode=True) as db:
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
            new_id = cur.lastrowid
            if new_id is None:
                raise RuntimeError("create_session: INSERT did not produce a lastrowid")
            db.commit()
        return new_id

    def set_title(self, session_id: int, title: str) -> None:
        """Persist a session title, truncated to ``SESSION_TITLE_MAX_CHARS``.

        The truncation rule lives with the statement it feeds (Plan design
        decision 3); identity checks (target staleness, title-pending) stay on
        the facade. Raises ``sqlite3.Error`` on DB failure.
        """
        with self._open(write_mode=True) as db:
            db.execute(
                "UPDATE sessions SET title = ? WHERE session_id = ?",
                (title[:SESSION_TITLE_MAX_CHARS], session_id),
            )
            db.commit()

    def needs_title(self, session_id: int) -> bool:
        """Return True when the session exists and has no title of its own.

        Raises ``sqlite3.Error`` on DB failure.
        """
        with self._open(row_factory=True) as db:
            rows = db.fetchall(
                "SELECT 1 FROM sessions WHERE session_id = ?"
                " AND (title IS NULL OR title = '' OR title = ?)",
                (session_id, UNTITLED_SESSION_PLACEHOLDER),
            )
        return bool(rows)

    def set_title_if_untitled(self, session_id: int, title: str) -> bool:
        """Write ``title`` only while the session is untitled; True when written.

        One conditional UPDATE, so a title written concurrently is kept. The same
        length cap as ``set_title`` applies. Raises ``sqlite3.Error`` on DB failure.
        """
        with self._open(write_mode=True) as db:
            cur = db.execute(
                "UPDATE sessions SET title = ? WHERE session_id = ?"
                " AND (title IS NULL OR title = '' OR title = ?)",
                (
                    title[:SESSION_TITLE_MAX_CHARS],
                    session_id,
                    UNTITLED_SESSION_PLACEHOLDER,
                ),
            )
            db.commit()
        return cur.rowcount == 1

    def list_sessions(self, limit: int) -> list[dict]:
        """Return the most recent sessions as raw joined rows, newest first.

        Each dict carries exactly ``session_id``, ``created_at``, ``title``,
        ``message_count`` — no ``is_current``: that is a facade identity rule
        (Question 2 decision). The raw row shape is the sessrev004
        ``SessionRow`` hand-off. Raises ``sqlite3.Error`` on DB failure.
        """
        with self._open(row_factory=True) as db:
            rows = db.fetchall(
                "SELECT s.session_id, s.created_at, s.title, COUNT(m.message_id) AS message_count FROM sessions s LEFT JOIN messages m ON m.session_id = s.session_id AND m.role != 'system' GROUP BY s.session_id, s.created_at, s.title ORDER BY s.session_id DESC LIMIT ?",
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
