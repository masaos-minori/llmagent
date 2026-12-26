#!/usr/bin/env python3
"""scripts/agent/session.py

AgentSession facade — delegates to domain-specific repository modules.
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from typing import TYPE_CHECKING

from db.config import DbConfig
from db.helper import SQLiteHelper
from shared.session_lock import SessionLock, SessionLockedError, acquire
from shared.types import LLMMessage

from agent.services.models import SessionRow, SessionTarget
from agent.session_message_repo import SessionMessageRepository
from agent.session_store_repo import SessionStoreRepository
from agent.turn_persistence import TurnPersistence
from agent.workflow.task_ops import detach_session_tasks

if TYPE_CHECKING:
    from agent.context import ConversationState

logger = logging.getLogger(__name__)


class AgentSession:
    """Manages REPL session and message persistence in SQLite.

    Owns session-identity state only: the sessions-table statements live in
    :class:`SessionStoreRepository` and the message statements in
    :class:`SessionMessageRepository`; every DB operation here is a
    delegation. Imported by REPLAgent to decouple persistence from REPL logic.
    """

    _session_id: int | None  # current session DB row ID
    _generation: int
    _degraded_generation: int | None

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
        when a compensation fails and read at the turn entry. The mark records the
        generation it was set at, so it holds only while that generation is
        current: a session transition advances the generation and starts a
        non-degraded session, and a transition rollback (``restore_identity``)
        makes the old mark current again. Same-session clearing criteria are
        undefined (UNK-01 seam).
        """
        return self._degraded_generation == self._generation

    def mark_degraded(self) -> None:
        """Mark the session degraded (called by the turn boundary on a
        compensation failure)."""
        self._degraded_generation = self._generation

    def memory_finalized_marker(self, session_id: int) -> int:
        """Return the high-water ``message_id`` boundary finalized for ``session_id``.

        The record is a per-session boundary marker, not a length: message ids
        are monotonic across compression re-inserts and re-entry, so a finalized
        session is not finalized again until persisted rows exist beyond this
        boundary (0 when the session was never finalized). It is the larger of the
        stored position, which survives a restart, and the in-process one, which
        covers a failed write.
        """
        try:
            stored = self._message_repo.memory_position(session_id)
        except sqlite3.Error, RuntimeError:
            logger.warning(
                "Memory position of session %s not read", session_id, exc_info=True
            )
            stored = 0
        return max(stored, self._memory_finalized.get(session_id, 0))

    def record_memory_finalized_marker(self, session_id: int, marker: int) -> None:
        """Record the high-water ``message_id`` boundary finalized for ``session_id``.

        ``marker`` is the highest persisted message_id finalized for the session.
        A position is stored only when it advances, so an unchanged session writes
        nothing.
        """
        advanced = marker > self.memory_finalized_marker(session_id)
        self._memory_finalized[session_id] = marker
        if not advanced:
            return
        try:
            self._message_repo.save_memory_position(session_id, marker)
        except sqlite3.Error, RuntimeError:
            logger.warning(
                "Memory position of session %s not stored", session_id, exc_info=True
            )

    def switch_session(self, session_id: int | None) -> None:
        """Make ``session_id`` current and always advance the generation.

        Used by the transition commit so tasks bound to the previous generation
        are rejected even when the same session id is loaded again.

        The generation gates task and snapshot freshness; the memory-finalized
        marker map gates finalization by content position. Both express
        monotonic session progress, and neither covers the other's map.

        Raises SessionLockedError, changing nothing, when the session is in use.
        """
        if session_id is not None:
            self.claim(session_id)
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
        db_config: DbConfig,
    ) -> None:
        """Initialize the session manager."""
        self._db_config = db_config
        self._session_id = None
        self._generation = 0
        self._degraded_generation = None
        self._title_pending_ids: set[int | None] = set()
        # session_id -> high-water message_id finalized for that session.
        self._memory_finalized: dict[int, int] = {}
        # session_id -> held lock: the current session, plus a transition's target.
        self._locks: dict[int, SessionLock] = {}
        self._store_repo = SessionStoreRepository(db_config=db_config)
        self._message_repo = SessionMessageRepository(db_config=db_config)

    # ── Single-writer lock ───────────────────────────────────────────────────

    def claim(self, session_id: int) -> None:
        """Take the lock of ``session_id``; a no-op when already held.

        Raises SessionLockedError when another holder has it.
        """
        if session_id in self._locks:
            return
        lock = acquire(self._db_config.session_db_path, session_id)
        if lock is None:
            raise SessionLockedError(session_id)
        self._locks[session_id] = lock

    def release_claims(self, keep: int | None = None) -> None:
        """Release every held lock except the one of ``keep``."""
        for session_id in [sid for sid in self._locks if sid != keep]:
            self._locks.pop(session_id).close()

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
        return self._message_repo.save(
            self.session_id, role, content, tool_calls, tool_call_id
        )

    def save_phase_grouped(
        self,
        messages: list[tuple[str, str | None, list[dict] | None, str | None]],
    ) -> int:
        """Delegate to the message repo: persist one phase group in a transaction."""
        return self._message_repo.save_phase_grouped(self.session_id, messages)

    def get_valid_roles(self) -> frozenset[str]:
        """Delegate to the message repo: return the active valid roles set."""
        return self._message_repo.get_valid_roles()

    def delete_messages_from(self, session_id: int, marker: int) -> int:
        """Delegate to the message repo: delete every message after the marker."""
        return self._message_repo.delete_messages_from(session_id, marker)

    def fetch_messages(self, session_id: int) -> tuple[list[LLMMessage], bool]:
        """Fetch messages for a session from DB.

        Returns a 2-tuple of (messages, session_found).
        - messages: list of message dicts in insertion order. Empty list if none.
        - session_found: True if session exists in the sessions table, False otherwise.
        """
        return self._message_repo.fetch_messages(session_id)

    def fetch_messages_after(
        self, session_id: int, marker: int, upto: int | None = None
    ) -> tuple[list[LLMMessage], int]:
        """Delegate to the message repo: persisted rows strictly above ``marker``.

        Returns (messages, high-water message_id of the rows), 0 when no rows
        exist beyond the marker.
        """
        return self._message_repo.fetch_messages_after(session_id, marker, upto)

    def fetch_message_ids_after(
        self, session_id: int, marker: int, upto: int | None = None
    ) -> list[int]:
        """Delegate to the message repo: the ids of `fetch_messages_after`'s rows."""
        return self._message_repo.fetch_message_ids_after(session_id, marker, upto)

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
        if self.is_degraded:
            raise RuntimeError("Cannot start a turn: session is degraded")
        marker = self._message_repo.turn_start_marker(self.session_id)
        snapshot = await conv.snapshot_messages()
        return TurnPersistence(self, conv, marker, snapshot)

    # ── Session lifecycle ────────────────────────────────────────────────────

    def start(self) -> None:
        """Create a new session record via the store owner, claim it, and store its ID.

        Raises the store owner's schema-missing error when the sessions table
        is absent.
        """
        session_id = self._store_repo.create_session()
        self.claim(session_id)
        self._detach_earlier_tasks(session_id)
        self.session_id = session_id
        logger.info("Session started: id=%s", self.session_id)

    def _detach_earlier_tasks(self, session_id: int) -> None:
        """Detach workflow tasks left under a reissued session id (best effort)."""
        if not Path(self._db_config.workflow_db_path).is_file():
            return
        try:
            with SQLiteHelper("workflow", db_config=self._db_config).open(
                write_mode=True
            ) as db:
                detached = detach_session_tasks(db, str(session_id))
                db.commit()
        except (sqlite3.Error, RuntimeError, OSError) as exc:
            logger.warning(
                "Earlier workflow tasks of session id %s not detached: %s",
                session_id,
                type(exc).__name__,
            )
            return
        if detached:
            logger.info(
                "Detached %d workflow tasks of an earlier session %s",
                detached,
                session_id,
            )

    def reset_memory_finalized_markers(self) -> None:
        """Forget the in-process markers, which describe the replaced database."""
        self._memory_finalized.clear()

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
        """Set a session title (the store owner truncates it at its length cap).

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

    def needs_title(self, session_id: int) -> bool:
        """Return True when the session has no title of its own.

        Raises sqlite3.Error on DB failure.
        """
        return self._store_repo.needs_title(session_id)

    def set_generated_title(self, title: str, *, target: SessionTarget) -> bool:
        """Set an automatically generated title, never replacing an existing one.

        Returns False without a write when the target is stale or the session
        already has a title. Raises sqlite3.Error on DB failure.
        """
        if not self.is_current_target(target):
            self.set_title_pending(False, target.session_id)
            return False
        self.set_title_pending(False)
        if self._session_id is None:
            return False
        return self._store_repo.set_title_if_untitled(self._session_id, title)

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

    def delete_session(self, session_id: int) -> bool:
        """Delete a session and all its messages from DB.

        ON DELETE CASCADE removes messages automatically.
        Returns True when found and deleted, False when not found. Raises
        SessionLockedError when another holder has the session.
        """
        probe: SessionLock | None = None
        if session_id not in self._locks:
            probe = acquire(self._db_config.session_db_path, session_id)
            if probe is None:
                raise SessionLockedError(session_id)
        try:
            if not self._store_repo.delete_session(session_id):
                return False
        finally:
            if probe is not None:
                probe.close()
        logger.info("Session %s deleted", session_id)
        return True
