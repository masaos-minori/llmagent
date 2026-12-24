#!/usr/bin/env python3
"""scripts/agent/session_message_repo.py

Session and message persistence repository.

"""

import logging
from collections.abc import Sequence

import orjson
from db.config import DbConfig
from db.helper import SQLiteHelper
from shared.json_utils import dumps as _json_dumps
from shared.types import LLMMessage

from agent.message_schema import is_ephemeral_message

logger = logging.getLogger(__name__)

_DEFAULT_VALID_ROLES: frozenset[str] = frozenset(
    {"user", "assistant", "tool", "system"}
)

_INSERT_MESSAGE_SQL = (
    "INSERT INTO messages (session_id, role, content, tool_calls, tool_call_id)"
    " VALUES (?, ?, ?, ?, ?)"
)

# Restore-path variant: re-inserts captured rows with their explicit message_id
# and created_at so ids and timestamps survive a compensation restore.
_INSERT_MESSAGE_SQL_WITH_IDS = (
    "INSERT INTO messages (message_id, session_id, role, content, tool_calls,"
    " tool_call_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)"
)

# Pre-image row captured by capture_session_image: the columns the restore
# re-inserts verbatim, ordered by message_id.
type SessionImageRow = tuple[int, str, str, str | None, str | None, str]
# Captured session pre-image: rows ordered by message_id.
type SessionImage = list[SessionImageRow]

# Insert row built by SessionMessageRepository._build_message_rows: the
# (session_id, role, content, tool_calls_json, tool_call_id) tuple of
# _INSERT_MESSAGE_SQL, with content already normalized and tool_calls already
# serialized.
type MessageRow = tuple[int, str, str, str | None, str | None]


def _tool_calls_json(tool_calls: object | None) -> str | None:
    """Return tool_calls serialized to JSON, or None when empty/absent."""
    return _json_dumps(tool_calls) if tool_calls else None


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

        Rule stated once here (REQ-005):
        - The default-role rule is confined to ``replace_messages()``: only
          that dict-shaped entry point defaults a missing role to
          ``"user"`` (defensive - ``LLMMessage`` always requires ``role``);
          the other entry points take ``role`` positionally and apply no
          default.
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
            db.execute(_INSERT_MESSAGE_SQL, rows[0])
            db.commit()
        # sqlite3.Error propagates to caller
        return 1

    def replace_messages(
        self, session_id: int, messages: list[LLMMessage]
    ) -> int | None:
        """Atomically clear and re-insert all messages for a session.

        Used after history compression to persist the compressed snapshot.
        Runs in a single transaction: DELETE + executemany INSERT. Returns the
        largest stored message_id, or None when nothing was persisted. Invalid roles are skipped with a warning.
        """
        if not messages:
            return None
        # Ephemeral/memory-injected filter first, silent (REQ-004): this is
        # the entry point's own rule and stays out of the shared helper.
        entries = [
            (
                msg.get("role", "user"),
                msg.get("content") or "",
                msg.get("tool_calls"),
                msg.get("tool_call_id"),
            )
            for msg in messages
            if not is_ephemeral_message(msg)
        ]
        rows, invalid_roles = self._build_message_rows(session_id, entries)
        for role in invalid_roles:
            logger.warning("replace_messages: skipping invalid role %r", role)
        if not rows:
            # Nothing to persist: clear nothing and report None, matching
            # the "nothing persisted" contract of the other writers.
            return None
        with SQLiteHelper("session", db_config=self._db_config).open(
            write_mode=True
        ) as db:
            db.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
            db.executemany(_INSERT_MESSAGE_SQL, rows)
            last_id = db.execute(
                "SELECT COALESCE(MAX(message_id), 0) FROM messages WHERE session_id = ?",
                (session_id,),
            ).fetchone()[0]
            db.commit()
        return int(last_id)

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
                "DELETE FROM messages WHERE session_id = ? AND message_id > ?",
                (session_id, marker),
            ).rowcount
            db.commit()
        # sqlite3.Error propagates to the boundary, which wraps and compensates
        return int(deleted)

    def capture_session_image(self, session_id: int | None) -> SessionImage:
        """Capture the session's whole row image.

        Read-only, same connection pattern as ``fetch_messages``. Returns a
        :data:`SessionImage`: the session's rows (``message_id``, ``role``,
        ``content``, ``tool_calls``, ``tool_call_id``, ``created_at``) ordered
        by ``message_id``. The boundary captures this image immediately before a
        compression rewrite so the compensation can restore the turn-start state.
        Raises ``sqlite3.Error`` on DB failure.
        """
        if session_id is None:
            return []
        with SQLiteHelper("session", db_config=self._db_config).open() as db:
            rows = db.fetchall(
                "SELECT message_id, role, content, tool_calls, tool_call_id,"
                " created_at FROM messages WHERE session_id = ?"
                " ORDER BY message_id",
                (session_id,),
            )
        return rows

    def restore_session_image(
        self,
        session_id: int | None,
        image: SessionImage,
        marker: int,
    ) -> int:
        """Restore a captured pre-image in one ``begin_immediate`` transaction.

        Deletes every row of the session, re-inserts the captured rows whose
        ``message_id`` is at or below ``marker`` with their original
        ``message_id`` and ``created_at``.
        Rows above ``marker`` (this turn's partial rows) are discarded; rows at
        or below it are restored, so the turn-start content survives even when
        ``replace_messages`` rewrote the session earlier in the turn. Returns
        the number of rows deleted. Raises ``sqlite3.Error`` on DB failure;
        the failure rolls the whole transaction back, leaving existing rows
        untouched (AC-4).
        """
        if session_id is None:
            return 0
        with (
            SQLiteHelper("session", db_config=self._db_config).open(
                write_mode=True
            ) as db,
            db.begin_immediate(),
        ):
            deleted = db.execute(
                "DELETE FROM messages WHERE session_id = ?",
                (session_id,),
            ).rowcount
            db.executemany(
                _INSERT_MESSAGE_SQL_WITH_IDS,
                [
                    (
                        message_id,
                        session_id,
                        role,
                        content,
                        tool_calls,
                        tool_call_id,
                        created_at,
                    )
                    for message_id, role, content, tool_calls, tool_call_id, created_at in image
                    if message_id <= marker
                ],
            )
        # sqlite3.Error propagates: the failed transaction rolls back atomically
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
        with (
            SQLiteHelper("session", db_config=self._db_config).open(
                write_mode=True
            ) as db,
            db.begin_immediate(),
        ):
            db.executemany(_INSERT_MESSAGE_SQL, rows)
        # sqlite3.Error propagates to the boundary, which wraps and compensates
        return len(rows)

    def get_valid_roles(self) -> frozenset[str]:
        """Return the currently active valid roles set."""
        return _DEFAULT_VALID_ROLES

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
                    " FROM messages WHERE session_id = ? ORDER BY message_id",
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
        self, session_id: int, marker: int
    ) -> tuple[list[LLMMessage], int]:
        """Fetch the persisted rows strictly above ``marker`` in message_id order.

        The read-side sibling of the `> marker` boundary queries
        (`turn_start_marker`, `delete_messages_from`). Returns
        (messages, high-water message_id of the rows), with 0 when no rows
        exist beyond the marker. Raises sqlite3.Error on DB failure.
        """
        with SQLiteHelper("session", db_config=self._db_config).open(
            row_factory=True
        ) as db:
            rows = db.fetchall(
                "SELECT message_id, role, content, tool_calls, tool_call_id"
                " FROM messages WHERE session_id = ? AND message_id > ?"
                " ORDER BY message_id",
                (session_id, marker),
            )
        messages = [self._parse_row(session_id, r) for r in rows]
        return (messages, rows[-1]["message_id"] if rows else 0)

    def _parse_row(self, session_id: int, r: dict) -> LLMMessage:
        """Parse one message row into an LLMMessage dict, warning on corrupt JSON."""
        msg: LLMMessage = {"role": r["role"], "content": r["content"]}
        if r["tool_calls"]:
            try:
                msg["tool_calls"] = orjson.loads(r["tool_calls"])
            except orjson.JSONDecodeError as e:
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
