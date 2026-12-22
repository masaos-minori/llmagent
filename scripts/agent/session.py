#!/usr/bin/env python3
"""scripts/agent/session.py

AgentSession facade — delegates to domain-specific repository modules.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from db.config import DbConfig
from shared.types import LLMMessage

from agent.services.models import DeletedRow, SessionRow, SessionTarget
from agent.session_message_repo import SessionMessageRepository
from agent.session_store_repo import SessionStoreRepository
from agent.turn_persistence import TurnPersistence

if TYPE_CHECKING:
    from agent.context import ConversationState
    from agent.session_message_repo import SessionImage

logger = logging.getLogger(__name__)


SESSION_TITLE_DISPLAY_MAX_CHARS = 32


class AgentSession:
    """Manages REPL session and message persistence in SQLite.

    Owns session-identity state only: the sessions-table statements live in
    :class:`SessionStoreRepository` and the message statements in
    :class:`SessionMessageRepository`; every DB operation here is a
    delegation. Imported by REPLAgent to decouple persistence from REPL logic.
    """

    _repo: SessionMessageRepository | None = None
    _session_id: int | None = None  # current session DB row ID
    _generation: int = 0
    _degraded: bool = False

    @property
    def _message_repo(self) -> SessionMessageRepository:
        """Return the cached message repo, rebuilding it when its bound session_id
        no longer matches the current session_id (e.g. after a session restore)."""
        if self._repo is None or self._repo.session_id != self.session_id:
            self._repo = SessionMessageRepository(
                self.session_id,
                strict_mode=self._strict_mode,
                db_config=self._db_config,
            )
        return self._repo

    @_message_repo.setter
    def _message_repo(self, value: SessionMessageRepository) -> None:
        self._repo = value

    @property
    def session_id(self) -> int | None:
        """Return the current session DB row ID (None before ``start``)."""
        return self._session_id

    @session_id.setter
    def session_id(self, value: int | None) -> None:
        """Assign the session id; any change of id advances the generation."""
        if value != self._session_id:
            self._generation += 1
        self._session_id = value

    @property
    def generation(self) -> int:
        """Return the monotonically increasing session generation."""
        return self._generation

    def capture_target(self) -> SessionTarget:
        """Return the immutable (session id, generation) pair of the live session."""
        return SessionTarget(self._session_id, self._generation)

    def is_current_target(self, target: SessionTarget) -> bool:
        """Return True when ``target`` still names the live session and generation."""
        return (
            target.session_id == self._session_id
            and target.generation == self._generation
        )

    @property
    def is_degraded(self) -> bool:
        """True while the session is degraded (REQ-004, AC-3).

        Process-lifetime session state, not DB state: set by the turn boundary
        when a compensation fails and read at the turn entry. Clearing criteria
        are undefined (UNK-01 seam); a session transition starts a fresh,
        non-degraded session because ``switch_session`` advances the generation.
        """
        return self._degraded

    def mark_degraded(self) -> None:
        """Mark the session degraded (called by the turn boundary on a
        compensation failure)."""
        self._degraded = True

    def clear_degraded(self) -> None:
        """Clearing seam defined by UNK-01's resolution: resets the flag only.

        The clearing criteria (command or health check) are deferred to the
        follow-up work item; no caller exists yet.
        """
        self._degraded = False

    def memory_finalized_marker(self, session_id: int) -> int:
        """Return the high-water ``message_id`` boundary finalized for ``session_id``.

        The record is a per-session boundary marker, not a length: message ids
        are monotonic across compression re-inserts and re-entry, so a finalized
        session is not finalized again until persisted rows exist beyond this
        boundary (0 when the session was never finalized).
        """
        return self._memory_finalized.get(session_id, 0)

    def record_memory_finalized_marker(self, session_id: int, marker: int) -> None:
        """Record the high-water ``message_id`` boundary finalized for ``session_id``.

        ``marker`` is the highest persisted message_id finalized for the session.
        """
        self._memory_finalized[session_id] = marker

    def switch_session(self, session_id: int | None) -> None:
        """Make ``session_id`` current and always advance the generation.

        Used by the transition commit so tasks bound to the previous generation
        are rejected even when the same session id is loaded again.

        The generation gates task and snapshot freshness; the memory-finalized
        marker map gates finalization by content position. Both express
        monotonic session progress, and neither covers the other's map.
        """
        self._session_id = session_id
        self._generation += 1

    def restore_identity(self, session_id: int | None, generation: int) -> None:
        """Put back a previously captured identity (transition rollback only).

        The generation is set to ``generation`` exactly; the caller guarantees
        ``generation`` was captured from this session, so it never moves backwards
        past a value another task already observed.
        """
        self._session_id = session_id
        self._generation = generation

    def __init__(
        self,
        *,
        strict_mode: bool = False,
        db_config: DbConfig,
    ) -> None:
        """Initialize the session manager with optional strict mode and message repository."""
        self._db_config = db_config
        self._session_id = None
        self._generation = 0
        self._strict_mode = strict_mode
        self._title_pending_ids: set[int | None] = set()
        # session_id -> high-water message_id finalized for that session.
        self._memory_finalized: dict[int, int] = {}
        self._store_repo = SessionStoreRepository(db_config=db_config)

    # ── SessionMessageRepository delegation ──────────────────────────────────

    def save(
        self,
        role: str,
        content: str | None,
        tool_calls: list[dict] | None = None,
        tool_call_id: str | None = None,
    ) -> int:
        """Persist a single message under the current session.

        Returns the number of rows actually inserted by the repo.
        """
        return self._message_repo.save(role, content, tool_calls, tool_call_id)

    def save_many(
        self,
        messages: list[tuple[str, str | None, list[dict] | None, str | None]],
    ) -> int:
        """Persist multiple messages in a single DB transaction.

        Returns the number of rows actually inserted by the repo.
        """
        return self._message_repo.save_many(messages)

    def save_phase_grouped(
        self,
        messages: list[tuple[str, str | None, list[dict] | None, str | None]],
    ) -> int:
        """Delegate to the message repo: persist one phase group in a transaction."""
        return self._message_repo.save_phase_grouped(messages)

    def get_valid_roles(self) -> frozenset[str]:
        """Delegate to the message repo: return the active valid roles set."""
        return self._message_repo.get_valid_roles()

    def capture_session_image(self, session_id: int | None) -> SessionImage:
        """Delegate to the message repo: capture the session's row image."""
        return self._message_repo.capture_session_image(session_id)

    def restore_session_image(
        self,
        session_id: int | None,
        image: SessionImage,
        undo_floor: int,
        marker: int,
    ) -> int:
        """Delegate to the message repo: restore a captured pre-image."""
        return self._message_repo.restore_session_image(
            session_id, image, undo_floor, marker
        )

    def delete_messages_from(self, session_id: int, marker: int) -> int:
        """Delegate to the message repo: delete every message after the marker."""
        return self._message_repo.delete_messages_from(session_id, marker)

    def replace_session_messages(
        self, session_id: int, messages: list[LLMMessage]
    ) -> int | None:
        """Delegate to the message repo: replace a session's messages by session id.

        Unlike :meth:`replace_messages` this takes no current-session guard, so the
        turn-persistence boundary can rewrite the session it was given.
        """
        return self._message_repo.replace_messages(session_id, messages)

    def replace_messages(self, messages: list[LLMMessage]) -> int | None:
        """Persist compressed history snapshot back to DB.

        Skips silently if session_id is None (before session.start()).
        Returns the persisted /undo compression boundary (int) on success,
        or None when nothing was persisted.
        """
        if self.session_id is None:
            logger.warning(
                "replace_messages called before session.start(); skipping persist"
            )
            return None
        return self._message_repo.replace_messages(self.session_id, messages)

    @property
    def skipped_no_session_count(self) -> int:
        """Number of save calls skipped due to missing session_id."""
        return self._message_repo.stat_skipped_no_session

    @property
    def skipped_invalid_role_count(self) -> int:
        """Number of save calls skipped due to invalid role."""
        return self._message_repo.stat_skipped_invalid_role

    def fetch_messages(self, session_id: int) -> tuple[list[LLMMessage], bool, int]:
        """Fetch messages for a session from DB.

        Returns a 3-tuple of (messages, session_found, undo_floor_message_id).
        - messages: list of message dicts in insertion order. Empty list if none.
        - session_found: True if session exists in the sessions table, False otherwise.
        - undo_floor_message_id: the persisted /undo compression boundary (0 when none).
        """
        return self._message_repo.fetch_messages(session_id)

    def fetch_messages_after(
        self, session_id: int, marker: int
    ) -> tuple[list[LLMMessage], int]:
        """Delegate to the message repo: persisted rows strictly above ``marker``.

        Returns (messages, high-water message_id of the rows), 0 when no rows
        exist beyond the marker.
        """
        return self._message_repo.fetch_messages_after(session_id, marker)

    def count_messages_up_to(self, session_id: int, message_id: int) -> int:
        """Delegate to the message repo (row 10): snapshot count at the boundary."""
        return self._message_repo.count_messages_up_to(session_id, message_id)

    async def turn_boundary(self, conv: ConversationState) -> TurnPersistence:
        """Materialize the persistence boundary for one write scope (a turn or ``/compact``).

        Call it before the scope mutates history: compensation restores memory from
        the snapshot taken here. Captures the turn-start ``message_id`` marker (``MAX(message_id)``,
        ``0`` when the session has no rows yet) and takes a memory snapshot via
        :meth:`ConversationState.snapshot_messages`, then returns the
        :class:`TurnPersistence` boundary that owns every write of the turn.

        Refuses the turn entry while the session is degraded (AC-3): raises
        before constructing the boundary so a degraded session cannot start a
        write.
        """
        if self._degraded:
            raise RuntimeError("Cannot start a turn: session is degraded")
        marker = self._message_repo.turn_start_marker(self.session_id)
        snapshot = await conv.snapshot_messages()
        return TurnPersistence(self, conv, marker, snapshot)

    # ── Session lifecycle ────────────────────────────────────────────────────

    def start(self) -> None:
        """Create a new session record via the store owner and store its ID.

        Raises the store owner's schema-missing error when the sessions table
        is absent, then rebinds the message repository to the new session id.
        """
        self.session_id = self._store_repo.create_session()
        logger.info("Session started: id=%s", self.session_id)
        self._message_repo = SessionMessageRepository(
            self.session_id, strict_mode=self._strict_mode, db_config=self._db_config
        )

    def is_title_pending(self, session_id: int | None = None) -> bool:
        """Return True if title generation is in progress for a session.

        Without ``session_id`` the current session is checked.
        """
        key = self._session_id if session_id is None else session_id
        return key in self._title_pending_ids

    def set_title_pending(self, pending: bool, session_id: int | None = None) -> None:
        """Set title generation pending state for a session.

        Without ``session_id`` the current session is updated.
        """
        key = self._session_id if session_id is None else session_id
        if pending:
            self._title_pending_ids.add(key)
        else:
            self._title_pending_ids.discard(key)

    def set_title(self, title: str, *, target: SessionTarget | None = None) -> bool:
        """Set a session title (the store owner truncates it at its storage cap).

        With no ``target`` the current session is written. With a ``target`` the
        write happens only while the target still names the live session and
        generation; a stale target returns False without any write.

        Returns True when the title was persisted, False when there is no active
        session or the target is stale. Raises sqlite3.Error on DB failure.
        """
        if target is not None and not self.is_current_target(target):
            self.set_title_pending(False, target.session_id)
            return False
        self.set_title_pending(False)
        if self._session_id is None:
            return False
        self._store_repo.set_title(self._session_id, title)
        return True

    def list_sessions(self, limit: int = 20) -> list[SessionRow]:
        """Return the most recent sessions as typed SessionRow values.

        The store owner returns the raw rows; the DTO is built here and
        is_current is injected from the live session id (identity rule).
        created_at passes through unchanged (the sessions DDL is NOT NULL).
        Raises sqlite3.Error on DB failure.
        """
        return [
            SessionRow(
                session_id=row["session_id"],
                title=row["title"],
                created_at=row["created_at"],
                is_current=row["session_id"] == self.session_id,
                message_count=row["message_count"],
            )
            for row in self._store_repo.list_sessions(limit)
        ]

    def undo_last_turn(self) -> list[DeletedRow]:
        """Delete the last turn, gated by the /undo compression boundary.

        Delegates to SessionMessageRepository.undo_deleted_rows: the repo reads the
        persisted boundary (sessions.undo_floor_message_id), walks back to the last
        'user' role message, and deletes every message from that row onwards
        (message_id >= last_user_id) in one transaction, returning those rows
        ascending by message_id. Returns [] when nothing is undoable (no user
        message, or the last user turn is at/before the boundary). The deleted-row
        identity crosses to the service layer so memory trims to the same set.
        """
        if self.session_id is None:
            return []
        return self._message_repo.undo_deleted_rows(self.session_id)

    def delete_session(self, session_id: int) -> bool:
        """Delete a session and all its messages from DB.

        ON DELETE CASCADE removes messages automatically.
        Returns True when found and deleted, False when not found.
        """
        if not self._store_repo.delete_session(session_id):
            return False
        logger.info("Session %s deleted", session_id)
        return True
