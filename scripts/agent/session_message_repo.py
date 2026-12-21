#!/usr/bin/env python3
"""scripts/agent/session_message_repo.py

Session and message persistence repository.

Skipped-row account: ``stat_skipped_invalid_role`` counts invalid-role skips
only, for every entry point. The ``_memory_injected`` / ``_ephemeral`` filter
of ``replace_messages()`` runs before role validation and is uncounted, so a
row carrying both an invalid role and ``_ephemeral`` is silently skipped
rather than counted (its skip outcome is unchanged: still not written).
"""

import logging
from collections.abc import Sequence

import orjson
from db.config import DbConfig
from db.helper import SQLiteHelper
from shared.json_utils import dumps as _json_dumps
from shared.types import LLMMessage

from agent.services.models import DeletedRow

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
# Captured session pre-image: (rows ordered by message_id, persisted undo floor).
type SessionImage = tuple[list[SessionImageRow], int]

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

    def __init__(
        self,
        session_id: int | None = None,
        *,
        strict_mode: bool = False,
        roles_source: frozenset[str] | None = None,
        db_config: DbConfig,
    ) -> None:
        """Initialize the session message repository with session ID and strict mode flag.

        Args:
            session_id: The session identifier for message persistence.
            strict_mode: When True, raises RuntimeError on invalid operations instead of skipping.
            roles_source: Optional custom set of valid roles; falls back to default if None.
        """
        self._db_config = db_config
        self.session_id = session_id
        self.strict_mode = strict_mode
        self._valid_roles = (
            roles_source if roles_source is not None else _DEFAULT_VALID_ROLES
        )
        self.stat_skipped_no_session: int = 0
        self.stat_skipped_invalid_role: int = 0

    def _build_message_rows(
        self,
        session_id: int,
        entries: Sequence[tuple[str, str | None, object | None, str | None]],
    ) -> tuple[list[MessageRow], tuple[str, ...]]:
        """Build the insert rows for one batch of message entries.

        The single row-building step of the four public entry points: it
        validates each role against ``self._valid_roles``, normalizes
        ``content`` (``None`` is stored as ``""``), serializes ``tool_calls``
        via :func:`_tool_calls_json`, and returns ``(rows, invalid_roles)``.
        Invalid-role entries are excluded from ``rows`` and reported in
        ``invalid_roles`` in input order; deciding whether a skip raises,
        counts, or warns stays with each entry point.

        Rules stated once here (REQ-004, REQ-005):
        - ``stat_skipped_invalid_role`` counts invalid-role skips only;
          entry-point filters that run before this helper are uncounted (the
          consequence for the ``replace_messages()`` overlap rows is stated in
          the module docstring).
        - The default-role rule is confined to ``replace_messages()``: only
          that dict-shaped entry point defaults a missing role to
          ``"user"`` (defensive - ``LLMMessage`` always requires ``role``);
          the other entry points take ``role`` positionally and apply no
          default.
        """
        rows: list[MessageRow] = []
        invalid_roles: list[str] = []
        for role, content, tool_calls, tool_call_id in entries:
            if role not in self._valid_roles:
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
        role: str,
        content: str | None,
        tool_calls: list[dict] | None = None,
        tool_call_id: str | None = None,
    ) -> int:
        """Persist a single message to DB under the current session.

        Normalizes ``content`` before insert: ``None`` is stored as ``""``.
        Returns the number of rows actually inserted (0 when a guard path
        skipped the write, so a skipped row is visible to the caller).
        """
        if self.session_id is None:
            self.stat_skipped_no_session += 1
            logger.warning("Persistence skipped: no session_id (role=%r)", role)
            if self.strict_mode:
                raise RuntimeError("Cannot save message: no session_id (strict mode)")
            return 0
        rows, invalid_roles = self._build_message_rows(
            self.session_id, [(role, content, tool_calls, tool_call_id)]
        )
        if invalid_roles:
            self.stat_skipped_invalid_role += 1
            logger.warning("Invalid role %r; message not saved", role)
            if self.strict_mode:
                raise RuntimeError(
                    f"Cannot save message with invalid role {role!r} (strict mode)"
                )
            return 0
        with SQLiteHelper("session", db_config=self._db_config).open(
            write_mode=True
        ) as db:
            db.execute(_INSERT_MESSAGE_SQL, rows[0])
            db.commit()
        # sqlite3.Error propagates to caller
        return 1

    def save_many(
        self,
        messages: list[tuple[str, str | None, list[dict] | None, str | None]],
    ) -> int:
        """Persist multiple messages in a single DB transaction.

        Each tuple: (role, content, tool_calls, tool_call_id).
        Rows with invalid roles are skipped with a warning and counted.
        Opens exactly one DB connection regardless of the number of messages.
        Normalizes ``content`` before insert: ``None`` is stored as ``""``.
        Returns the number of rows actually inserted, so skipped rows are
        visible to the caller.
        """
        if self.session_id is None or not messages:
            if self.session_id is None and messages:
                self.stat_skipped_no_session += 1
                logger.warning(
                    "Persistence skipped: no session_id (save_many, %d messages)",
                    len(messages),
                )
                if self.strict_mode:
                    raise RuntimeError(
                        "Cannot save messages: no session_id (strict mode)"
                    )
            return 0
        rows, invalid_roles = self._build_message_rows(self.session_id, messages)
        if invalid_roles:
            self.stat_skipped_invalid_role += len(invalid_roles)
            logger.warning(
                "Persistence skipped: %d messages had invalid roles",
                len(invalid_roles),
            )
        if not rows:
            return 0
        with SQLiteHelper("session", db_config=self._db_config).open(
            write_mode=True
        ) as db:
            db.executemany(_INSERT_MESSAGE_SQL, rows)
            db.commit()
        # sqlite3.Error propagates to caller
        return len(rows)

    def replace_messages(
        self, session_id: int, messages: list[LLMMessage]
    ) -> int | None:
        """Atomically clear and re-insert all messages for a session.

        Used after history compression to persist the compressed snapshot.
        Runs in a single transaction: DELETE + executemany INSERT + UPDATE the
        /undo boundary. Returns the persisted boundary (MAX message_id), or None
        when nothing was persisted. Under strict mode an invalid role raises
        instead of being skipped; the non-strict skip-and-warn contract stays.
        """
        if not messages:
            return None
        # Ephemeral/memory-injected filter first, uncounted (REQ-004): this is
        # the entry point's own rule and stays out of the shared helper.
        entries = [
            (
                msg.get("role", "user"),
                msg.get("content") or "",
                msg.get("tool_calls"),
                msg.get("tool_call_id"),
            )
            for msg in messages
            if not (msg.get("_memory_injected") or "_ephemeral" in msg)
        ]
        rows, invalid_roles = self._build_message_rows(session_id, entries)
        for role in invalid_roles:
            if self.strict_mode:
                raise RuntimeError(
                    f"Cannot replace messages with invalid role {role!r} (strict mode)"
                )
            self.stat_skipped_invalid_role += 1
            logger.warning("replace_messages: skipping invalid role %r", role)
        if not rows:
            # Nothing to persist: clear nothing and report None, matching
            # save_many's guard ("nothing persisted" contract).
            return None
        with SQLiteHelper("session", db_config=self._db_config).open(
            write_mode=True
        ) as db:
            db.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
            db.executemany(_INSERT_MESSAGE_SQL, rows)
            boundary = db.execute(
                "SELECT COALESCE(MAX(message_id), 0) FROM messages WHERE session_id = ?",
                (session_id,),
            ).fetchone()[0]
            db.execute(
                "UPDATE sessions SET undo_floor_message_id = ? WHERE session_id = ?",
                (boundary, session_id),
            )
            db.commit()
        return int(boundary)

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
        """Capture the session's whole row image and its ``/undo`` boundary.

        Read-only, same connection pattern as ``fetch_messages``. Returns a
        :data:`SessionImage`: the session's rows (``message_id``, ``role``,
        ``content``, ``tool_calls``, ``tool_call_id``, ``created_at``) ordered
        by ``message_id``, and the persisted ``undo_floor_message_id``. The
        boundary captures this image immediately before a compression rewrite so
        the compensation can restore the turn-start state. A missing
        ``sessions`` row yields floor 0. Raises ``sqlite3.Error`` on DB failure.
        """
        if session_id is None:
            return ([], 0)
        with SQLiteHelper("session", db_config=self._db_config).open() as db:
            rows = db.fetchall(
                "SELECT message_id, role, content, tool_calls, tool_call_id,"
                " created_at FROM messages WHERE session_id = ?"
                " ORDER BY message_id",
                (session_id,),
            )
            floor_row = db.execute(
                "SELECT undo_floor_message_id FROM sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            undo_floor = floor_row[0] if floor_row else 0
        return (rows, int(undo_floor))

    def restore_session_image(
        self,
        session_id: int | None,
        image: SessionImage,
        undo_floor: int,
        marker: int,
    ) -> int:
        """Restore a captured pre-image in one ``begin_immediate`` transaction.

        Deletes every row of the session, re-inserts the captured rows whose
        ``message_id`` is at or below ``marker`` with their original
        ``message_id`` and ``created_at``, and resets
        ``sessions.undo_floor_message_id`` to ``undo_floor``.
        Rows above ``marker`` (this turn's partial rows) are discarded; rows at
        or below it are restored, so the turn-start content survives even when
        ``replace_messages`` rewrote the session earlier in the turn. Returns
        the number of rows deleted. Raises ``sqlite3.Error`` on DB failure;
        the failure rolls the whole transaction back, leaving existing rows
        untouched (AC-4).
        """
        if session_id is None:
            return 0
        rows, _ = image
        with SQLiteHelper("session", db_config=self._db_config).open(
            write_mode=True
        ) as db:
            with db.begin_immediate():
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
                        for message_id, role, content, tool_calls, tool_call_id, created_at in rows
                        if message_id <= marker
                    ],
                )
                db.execute(
                    "UPDATE sessions SET undo_floor_message_id = ?"
                    " WHERE session_id = ?",
                    (undo_floor, session_id),
                )
        # sqlite3.Error propagates: the failed transaction rolls back atomically
        return int(deleted)

    def undo_deleted_rows(self, session_id: int | None) -> list[DeletedRow]:
        """Return the rows deleted by a /undo, ascending message_id.

        One transaction: read the /undo boundary, find the last user row, gate on
        `last_user_id > undo_floor`, then SELECT and DELETE every row at/after it.
        Returns [] when there is no session, no user row, or the last user turn is
        at/before the boundary (nothing undoable). Raises sqlite3.Error on DB failure.
        """
        if session_id is None:
            return []
        with SQLiteHelper("session", db_config=self._db_config).open(
            write_mode=True, row_factory=True
        ) as db:
            floor_row = db.execute(
                "SELECT undo_floor_message_id FROM sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            undo_floor = floor_row[0] if floor_row else 0
            rows = db.fetchall(
                "SELECT message_id, role FROM messages WHERE session_id = ? "
                "ORDER BY message_id DESC",
                (session_id,),
            )
            last_user_id = None
            for r in rows:
                if r["role"] == "user":
                    last_user_id = r["message_id"]
                    break
            if last_user_id is None or last_user_id <= undo_floor:
                return []  # nothing undoable: at/before the boundary
            deleted_rows = db.fetchall(
                "SELECT message_id, role, content, tool_call_id "
                "FROM messages WHERE session_id = ? AND message_id >= ? "
                "ORDER BY message_id",
                (session_id, last_user_id),
            )
            db.execute(
                "DELETE FROM messages WHERE session_id = ? AND message_id >= ?",
                (session_id, last_user_id),
            )
            db.commit()
        return [
            DeletedRow(
                message_id=r["message_id"],
                role=r["role"],
                content=r["content"],
                tool_call_id=r["tool_call_id"],
            )
            for r in deleted_rows
        ]

    def save_phase_grouped(
        self,
        messages: list[tuple[str, str | None, list[dict] | None, str | None]],
    ) -> int:
        """Persist a phase-group of messages in one BEGIN IMMEDIATE transaction.

        Unlike :meth:`save_many` (implicit autocommit per call), this runs the
        whole group in a single ``begin_immediate`` transaction on a single
        connection, so a single injected failure leaves either all or none of
        the round's rows (AC-005). Invalid roles are skipped, counted in
        ``stat_skipped_invalid_role``, and reported with one aggregate warning
        before the connection opens. The
        ``begin_immediate`` block rolls back on failure and re-raises
        ``sqlite3.Error``; the boundary wraps it into
        ``ConversationPersistenceError`` and compensates.
        Returns the number of rows written in the transaction, so a zero-row
        write from a non-empty group is distinguishable from a committed write.
        """
        if self.session_id is None or not messages:
            return 0
        rows, invalid_roles = self._build_message_rows(self.session_id, messages)
        if invalid_roles:
            self.stat_skipped_invalid_role += len(invalid_roles)
            logger.warning(
                "Persistence skipped: %d messages had invalid roles",
                len(invalid_roles),
            )
        if not rows:
            return 0
        with SQLiteHelper("session", db_config=self._db_config).open(
            write_mode=True
        ) as db:
            with db.begin_immediate():
                db.executemany(_INSERT_MESSAGE_SQL, rows)
        # sqlite3.Error propagates to the boundary, which wraps and compensates
        return len(rows)

    def get_valid_roles(self) -> frozenset[str]:
        """Return the currently active valid roles set."""
        return self._valid_roles

    def count_messages_up_to(self, session_id: int, message_id: int) -> int:
        """Count messages for a session whose ``message_id`` is <= ``message_id``.

        Messages are stored in insertion order, so this is the number of
        snapshot messages at the /undo boundary (row 10): messages with an id at
        or below the boundary belong to the compressed snapshot; later ids are
        turns added after compression. Raises sqlite3.Error on DB failure.
        """
        with SQLiteHelper("session", db_config=self._db_config).open() as db:
            return int(
                db.execute(
                    "SELECT COUNT(*) FROM messages WHERE session_id = ? AND message_id <= ?",
                    (session_id, message_id),
                ).fetchone()[0]
            )

    def fetch_messages(self, session_id: int) -> tuple[list[LLMMessage], bool, int]:
        """Fetch and parse messages for a session from DB.

        Returns a 3-tuple of (messages, session_found, undo_floor_message_id).
        - messages: list of message dicts (role/content/tool_calls) in insertion order.
          Empty list if no messages exist for this session.
        - session_found: True if session exists in the sessions table, False otherwise.
        - undo_floor_message_id: the persisted /undo compression boundary (0 when none).
        Returns ([], False, 0) when session does not exist.
        Returns ([], True, 0) when session exists but has no messages.
        Raises sqlite3.Error on DB failure.
        """
        with SQLiteHelper("session", db_config=self._db_config).open(
            row_factory=True
        ) as db:
            session_rows = db.fetchall(
                "SELECT undo_floor_message_id FROM sessions WHERE session_id = ?",
                (session_id,),
            )
            undo_floor = session_rows[0][0] if session_rows else 0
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
            return ([], False, 0)
        if not rows:
            return ([], True, 0)
        messages = [self._parse_row(session_id, r) for r in rows]
        return (messages, True, undo_floor)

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
