#!/usr/bin/env python3
"""scripts/agent/session_message_repo.py

Session and message persistence repository.

"""

import logging
import sqlite3
from collections.abc import Sequence

import orjson
from db.config import DbConfig
from db.helper import SQLiteHelper
from db.session_consistency import is_valid_tool_calls
from shared.json_utils import dumps as _json_dumps
from shared.types import LLMMessage

logger = logging.getLogger(__name__)

_DEFAULT_VALID_ROLES: frozenset[str] = frozenset(
    {"user", "assistant", "tool", "system"}
)

_INSERT_MESSAGE_SQL = (
    "INSERT INTO messages (session_id, role, content, tool_calls, tool_call_id)"
    " VALUES (?, ?, ?, ?, ?)"
)

# Stored memory extraction position: an appended system row, latest wins. It is
# bookkeeping, never conversation, so every read and the compensation delete skip it.
_MEMORY_POSITION_PREFIX = "[Memory position]\n"
_NOT_POSITION_SQL = " AND NOT (role = 'system' AND content LIKE '[Memory position]%')"

# Insert row built by SessionMessageRepository._build_message_rows: the
# (session_id, role, content, tool_calls_json, tool_call_id) tuple of
# _INSERT_MESSAGE_SQL, with content already normalized and tool_calls already
# serialized.
type MessageRow = tuple[int, str, str, str | None, str | None]


def _tool_calls_json(tool_calls: object | None) -> str | None:
    """Return tool_calls serialized to JSON, or None when empty/absent."""
    return _json_dumps(tool_calls) if tool_calls else None


class SessionMissingError(sqlite3.IntegrityError):
    """A write targeted a session whose row no longer exists."""

    def __init__(self, session_id: int) -> None:
        super().__init__(
            f"Session {session_id} no longer exists; start a new session with "
            "/clear new."
        )


class SessionMessageRepository:
    """Repository for session message operations."""

    def __init__(self, *, db_config: DbConfig) -> None:
        """Initialize the repository with the DB configuration for every connection."""
        self._db_config = db_config

    def _build_message_rows(
        self,
        session_id: int,
        entries: Sequence[tuple[str, str | None, object | None, str | None]],
    ) -> tuple[list[MessageRow], tuple[str, ...]]:
        """Build the insert rows for one batch of message entries.

        The single row-building step of the four public entry points: it
        validates each role against ``_DEFAULT_VALID_ROLES``, normalizes
        ``content`` (``None`` is stored as ``""``), serializes ``tool_calls``
        via :func:`_tool_calls_json`, and returns ``(rows, invalid_roles)``.
        Invalid-role entries are excluded from ``rows`` and reported in
        ``invalid_roles`` in input order; warning on a skip stays with each
        entry point.

        Entry points take ``role`` positionally and apply no default.
        """
        rows: list[MessageRow] = []
        invalid_roles: list[str] = []
        for role, content, tool_calls, tool_call_id in entries:
            if role not in _DEFAULT_VALID_ROLES:
                invalid_roles.append(role)
                continue
            rows.append(
                (
                    session_id,
                    role,
                    content if content is not None else "",
                    _tool_calls_json(tool_calls),
                    tool_call_id,
                )
            )
        return rows, tuple(invalid_roles)

    def save(
        self,
        session_id: int | None,
        role: str,
        content: str | None,
        tool_calls: list[dict] | None = None,
        tool_call_id: str | None = None,
    ) -> int:
        """Persist a single message to DB under ``session_id``.

        Normalizes ``content`` before insert: ``None`` is stored as ``""``.
        Returns the number of rows actually inserted (0 when a guard path
        skipped the write, so a skipped row is visible to the caller).
        """
        if session_id is None:
            logger.warning("Persistence skipped: no session_id (role=%r)", role)
            return 0
        rows, invalid_roles = self._build_message_rows(
            session_id, [(role, content, tool_calls, tool_call_id)]
        )
        if invalid_roles:
            logger.warning("Invalid role %r; message not saved", role)
            return 0
        with SQLiteHelper("session", db_config=self._db_config).open(
            write_mode=True
        ) as db:
            try:
                db.execute(_INSERT_MESSAGE_SQL, rows[0])
                db.commit()
            except sqlite3.IntegrityError as exc:
                self._raise_if_session_missing(db, session_id, exc)
                raise
        # sqlite3.Error propagates to caller
        return 1

    def _raise_if_session_missing(
        self, db: SQLiteHelper, session_id: int, cause: sqlite3.IntegrityError
    ) -> None:
        """Raise SessionMissingError when the failed insert's session row is absent."""
        if not db.fetchall(
            "SELECT 1 FROM sessions WHERE session_id = ?", (session_id,)
        ):
            raise SessionMissingError(session_id) from cause

    def turn_start_marker(self, session_id: int | None) -> int:
        """Return the largest ``message_id`` for a session (``0`` when none yet).

        Used as the turn-start marker: compensation deletes rows strictly after
        this id, so a fresh session (no rows) yields ``0``. Raises ``sqlite3.Error``
        on DB failure.
        """
        if session_id is None:
            return 0
        with SQLiteHelper("session", db_config=self._db_config).open() as db:
            row = db.execute(
                "SELECT COALESCE(MAX(message_id), 0) FROM messages WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        return int(row[0])

    def delete_messages_from(self, session_id: int, marker: int) -> int:
        """Compensation delete: remove every message strictly after ``marker`` for a session.

        One transaction. Returns the number of rows deleted. Used by the
        turn-persistence boundary to roll back a failed turn; earlier rows
        (at/below ``marker``, i.e. prior turns) are left intact (AC-002). The
        marker is ``MAX(message_id)`` at turn start, so ``> marker`` deletes
        exactly this turn's rows and never a prior turn's row. Raises
        ``sqlite3.Error`` on DB failure; the boundary wraps it into
        ``ConversationPersistenceError`` and compensates.
        """
        if session_id is None:
            return 0
        with SQLiteHelper("session", db_config=self._db_config).open(
            write_mode=True
        ) as db:
            deleted = db.execute(
                "DELETE FROM messages WHERE session_id = ? AND message_id > ?"
                + _NOT_POSITION_SQL,  # nosec B608 — constant SQL fragment; values are bound
                (session_id, marker),
            ).rowcount
            db.commit()
        # sqlite3.Error propagates to the boundary, which wraps and compensates
        return int(deleted)

    def save_phase_grouped(
        self,
        session_id: int | None,
        messages: list[tuple[str, str | None, list[dict] | None, str | None]],
    ) -> int:
        """Persist a phase-group of messages in one BEGIN IMMEDIATE transaction.

        This runs the
        whole group in a single ``begin_immediate`` transaction on a single
        connection, so a single injected failure leaves either all or none of
        the round's rows (AC-005). Invalid roles are skipped and reported with one
        aggregate warning before the connection opens. The
        ``begin_immediate`` block rolls back on failure and re-raises
        ``sqlite3.Error``; the boundary wraps it into
        ``ConversationPersistenceError`` and compensates.
        Returns the number of rows written in the transaction, so a zero-row
        write from a non-empty group is distinguishable from a committed write.
        """
        if session_id is None or not messages:
            return 0
        rows, invalid_roles = self._build_message_rows(session_id, messages)
        if invalid_roles:
            logger.warning(
                "Persistence skipped: %d messages had invalid roles",
                len(invalid_roles),
            )
        if not rows:
            return 0
        with SQLiteHelper("session", db_config=self._db_config).open(
            write_mode=True
        ) as db:
            try:
                with db.begin_immediate():
                    db.executemany(_INSERT_MESSAGE_SQL, rows)
            except sqlite3.IntegrityError as exc:
                self._raise_if_session_missing(db, session_id, exc)
                raise
        # sqlite3.Error propagates to the boundary, which wraps and compensates
        return len(rows)

    def get_valid_roles(self) -> frozenset[str]:
        """Return the currently active valid roles set."""
        return _DEFAULT_VALID_ROLES

    def memory_position(self, session_id: int) -> int:
        """Return the stored memory extraction position (``0`` when none).

        An unreadable row yields ``0`` with a warning, which repeats one
        extraction instead of skipping one. Raises ``sqlite3.Error`` on DB failure.
        """
        with SQLiteHelper("session", db_config=self._db_config).open() as db:
            row = db.execute(
                "SELECT content FROM messages WHERE session_id = ? AND role = 'system'"
                " AND content LIKE '[Memory position]%'"
                " ORDER BY message_id DESC LIMIT 1",
                (session_id,),
            ).fetchone()
        if row is None:
            return 0
        try:
            return int(str(row[0]).removeprefix(_MEMORY_POSITION_PREFIX))
        except ValueError:
            logger.warning("Unreadable memory position in session %s", session_id)
            return 0

    def save_memory_position(self, session_id: int, marker: int) -> None:
        """Append the memory extraction position of a session."""
        self.save(session_id, "system", f"{_MEMORY_POSITION_PREFIX}{marker}")

    def fetch_messages(self, session_id: int) -> tuple[list[LLMMessage], bool]:
        """Fetch and parse messages for a session from DB.

        Returns a 2-tuple of (messages, session_found).
        - messages: list of message dicts (role/content/tool_calls) in insertion order.
          Empty list if no messages exist for this session.
        - session_found: True if session exists in the sessions table, False otherwise.
        Returns ([], False) when session does not exist.
        Returns ([], True) when session exists but has no messages.
        Raises sqlite3.Error on DB failure.
        """
        with SQLiteHelper("session", db_config=self._db_config).open(
            row_factory=True
        ) as db:
            session_rows = db.fetchall(
                "SELECT session_id FROM sessions WHERE session_id = ?",
                (session_id,),
            )
            session_found = len(session_rows) > 0
            # Query inside the block: the connection is closed on exit.
            rows = (
                db.fetchall(
                    "SELECT message_id, role, content, tool_calls, tool_call_id"
                    " FROM messages WHERE session_id = ?"
                    + _NOT_POSITION_SQL  # nosec B608 — constant SQL fragment; values are bound
                    + " ORDER BY message_id",
                    (session_id,),
                )
                if session_found
                else []
            )
        if not session_found:
            return ([], False)
        if not rows:
            return ([], True)
        messages = [self._parse_row(session_id, r) for r in rows]
        return (messages, True)

    def fetch_messages_after(
        self, session_id: int, marker: int, upto: int | None = None
    ) -> tuple[list[LLMMessage], int]:
        """Fetch the persisted rows strictly above ``marker`` in message_id order.

        The read-side sibling of the `> marker` boundary queries
        (`turn_start_marker`, `delete_messages_from`). Returns
        (messages, high-water message_id of the rows), with 0 when no rows
        exist beyond the marker. ``upto`` excludes rows above that message_id.
        Raises sqlite3.Error on DB failure.
        """
        with SQLiteHelper("session", db_config=self._db_config).open(
            row_factory=True
        ) as db:
            rows = db.fetchall(
                "SELECT message_id, role, content, tool_calls, tool_call_id"
                " FROM messages WHERE session_id = ? AND message_id > ?"
                " AND (? IS NULL OR message_id <= ?)"
                + _NOT_POSITION_SQL  # nosec B608 — constant SQL fragment; values are bound
                + " ORDER BY message_id",
                (session_id, marker, upto, upto),
            )
        messages = [self._parse_row(session_id, r) for r in rows]
        return (messages, rows[-1]["message_id"] if rows else 0)

    def fetch_message_ids_after(
        self, session_id: int, marker: int, upto: int | None = None
    ) -> list[int]:
        """Return the message ids of the rows `fetch_messages_after` returns, in order.

        Raises sqlite3.Error on DB failure.
        """
        with SQLiteHelper("session", db_config=self._db_config).open() as db:
            rows = db.fetchall(
                "SELECT message_id FROM messages WHERE session_id = ?"
                " AND message_id > ? AND (? IS NULL OR message_id <= ?)"
                + _NOT_POSITION_SQL  # nosec B608 — constant SQL fragment; values are bound
                + " ORDER BY message_id",
                (session_id, marker, upto, upto),
            )
        return [int(row[0]) for row in rows]

    def _parse_row(self, session_id: int, r: dict) -> LLMMessage:
        """Parse one message row into an LLMMessage dict, warning on corrupt JSON."""
        msg: LLMMessage = {"role": r["role"], "content": r["content"]}
        if r["tool_calls"]:
            try:
                tool_calls = orjson.loads(r["tool_calls"])
                if not is_valid_tool_calls(tool_calls):
                    raise ValueError("tool_calls has an unexpected shape")
                msg["tool_calls"] = tool_calls
            except ValueError as e:
                logger.warning(
                    "Invalid tool_calls JSON in session %s: %s",
                    session_id,
                    e,
                )
                logger.warning(
                    _json_dumps(
                        {
                            "event": "corrupt_record",
                            "session_id": session_id,
                            "message_id": r["message_id"],
                        }
                    )
                )
        if r["tool_call_id"]:
            msg["tool_call_id"] = r["tool_call_id"]
        return msg
