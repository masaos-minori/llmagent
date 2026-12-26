#!/usr/bin/env python3
"""scripts/agent/turn_persistence.py

Turn-persistence boundary — makes one agent turn's session-DB persistence
all-or-nothing. On any persistence failure inside a turn the
boundary compensates (deletes the turn's partial DB rows via the repository's
compensation delete), restores ``ConversationState`` memory and reduction state
to their turn-start values, and raises
:class:`ConversationPersistenceError` wrapping the underlying ``sqlite3.Error``.

Write routing is realized at the repository: each phase-group (e.g. a
tool round's assistant + tool-result messages) is persisted in a single
``begin_immediate`` transaction on a single connection via
:meth:`SessionMessageRepository.save_phase_grouped`. The boundary delegates its
writes to the repository so every turn write flows through one object; no
turn-path component, and no ``/compact`` command path, may call
``ctx.session.save*`` directly (AC-001).
The command reaches the boundary through ``AgentSession.turn_boundary``.

The boundary itself never touches SQLite: it offloads every repository write
(and the compensation delete) to a worker thread with :func:`asyncio.to_thread`. Each repository call opens its own short-lived connection, so the
connection is used exclusively inside one worker thread; the loop-thread SQLite
usage (``session_message_repo.read*``, snapshot queries) is unaffected.

Before each write the boundary validates the phase group as a whole (invalid
role or missing session id rejects the group, decision D2) and marks the turn
committed only when the repository's inserted-row count equals the expected
count. Compensation outcomes are reported as :class:`CompensationStatus`
(REQ-003); a failed compensation marks the session degraded (REQ-004). The
public error string carries the message plus the masked exception type name
only (REQ-005).
"""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from enum import StrEnum
from typing import TYPE_CHECKING, Any, NoReturn

from agent.reduction_state import rows_to_persist
from agent.secrets_masker import mask_secrets
from agent.session_message_repo import SessionMissingError

if TYPE_CHECKING:
    from collections.abc import Callable

    from shared.types import LLMMessage

    from agent.context import ConversationState
    from agent.reduction_state import ReductionState
    from agent.session import AgentSession

logger = logging.getLogger(__name__)


class CompensationStatus(StrEnum):
    """Outcome of a turn's compensation, reported on the error and the result.

    ``NOT_NEEDED`` is the default: no write had committed, so there was nothing
    to compensate. ``COMPLETED`` is a clean rollback, ``FAILED`` a compensation
    that itself raised (the session is then degraded).
    """

    COMPLETED = "completed"
    FAILED = "failed"
    NOT_NEEDED = "not_needed"


class ConversationPersistenceError(Exception):
    """Raised when a turn's session-DB persistence fails and is compensated.

    Wraps the underlying ``sqlite3.Error``; the original is preserved on both
    ``__cause__`` (via ``raise... from``) and the public ``cause`` attribute. Subclasses the plain ``Exception`` base, matching the
    subsystem-local error placement of ``shared.llm_exceptions.LLMTransportError``.

    The public string carries the message plus the masked exception type name
    only (REQ-005): raw SQLite detail stays on ``cause`` for internal logs.
    ``compensation`` records the compensation outcome (REQ-003).
    """

    def __init__(
        self,
        message: str,
        *,
        cause: BaseException | None = None,
        compensation: CompensationStatus = CompensationStatus.NOT_NEEDED,
    ) -> None:
        if cause is None:
            super().__init__(message)
        else:
            super().__init__(f"{message}: {mask_secrets(type(cause).__name__)}")
        self.cause = cause
        self.compensation = compensation


async def _settle[T](
    func: Callable[..., T], *args: Any
) -> tuple[asyncio.Task[T], asyncio.CancelledError | None]:
    """Run *func* on a worker thread until it finishes, even across cancellation.

    The thread cannot be stopped, so abandoning it would leave a committed row
    unrecorded. The caller reads the task result, then raises the returned
    cancellation.
    """
    task = asyncio.ensure_future(asyncio.to_thread(func, *args))
    cancellation: asyncio.CancelledError | None = None
    while not task.done():
        try:
            # wait() never cancels `task`; a repeated cancel only interrupts the wait.
            await asyncio.wait({task})
        except asyncio.CancelledError as exc:
            cancellation = exc
    return task, cancellation


class TurnPersistence:
    """Owns all session-DB writes of one agent turn (all-or-nothing).

    Constructed once per turn by :meth:`AgentSession.turn_boundary`. Holds the
    turn-start ``message_id`` marker (``0`` for a fresh session), a defensive
    turn-start memory snapshot, and the owning session. Every turn write is
    delegated to the session's message repository so a whole turn is either
    fully persisted or fully compensated.
    """

    def __init__(
        self,
        session: AgentSession,
        conv: ConversationState,
        turn_start_message_id: int,
        snapshot: list[LLMMessage],
    ) -> None:
        """Bind the boundary to the session, its conversation memory, and the marker.

        Args:
            session: The :class:`AgentSession` owning the turn's message repo.
            conv: The ``ConversationState`` whose history is snapshotted at turn
                start and restored on a compensated failure.
            turn_start_message_id: ``MAX(message_id)`` for the session at turn
                start (``0`` when fresh); compensation deletes rows strictly
                after this marker — never prior-turn rows.
            snapshot: Defensive copy of ``conv.history`` captured at turn start.
        """
        self.session = session
        self.conv = conv
        self.session_id = session.session_id
        self.turn_start_message_id = turn_start_message_id
        self._snapshot = snapshot
        self._reduction_snapshot = conv.reduction
        self._write_committed = False

    def _validate_phase_group(self, roles: list[str]) -> None:
        """Reject the whole phase group before any write (REQ-001, AC-1).

        The repository keeps its per-row skip-and-warn contract for non-turn
        callers (decision D2); this is the turn-path whole-group rejection.
        Nothing has been written here, so the status is ``NOT_NEEDED``.
        """
        if self.session_id is None:
            raise ConversationPersistenceError(
                "phase group rejected: no session_id",
                compensation=CompensationStatus.NOT_NEEDED,
            )
        valid = self.session.get_valid_roles()
        invalid = [role for role in roles if role not in valid]
        if invalid:
            raise ConversationPersistenceError(
                f"phase group rejected: invalid role(s) {invalid!r}",
                compensation=CompensationStatus.NOT_NEEDED,
            )

    async def _commit_write(self, expected: int, written: int) -> None:
        """Mark the turn committed only when every expected row was inserted (AC-1).

        A zero-row write from a non-empty group is never marked committed; it
        fails through the normal failure path (decision D3).
        """
        if written != expected:
            await self._fail_from_error(
                RuntimeError(
                    f"inserted count {written} does not match expected {expected}"
                )
            )
        self._write_committed = True

    async def save(
        self,
        role: str,
        content: str | None,
        tool_calls: list[dict] | None = None,
        tool_call_id: str | None = None,
    ) -> None:
        """Persist a single turn message (one phase transaction).

        The repository call runs on a worker thread and always finishes before a
        cancellation propagates; its ``sqlite3.Error`` is handled as a
        persistence failure.
        """
        self._validate_phase_group([role])
        task, cancellation = await _settle(
            self.session.save, role, content, tool_calls, tool_call_id
        )
        try:
            written = task.result()
        except sqlite3.Error as exc:
            await self._fail_from_error(exc)
        await self._commit_write(1, written)
        if cancellation is not None:
            raise cancellation

    async def save_phase_grouped(
        self,
        messages: list[tuple[str, str | None, list[dict] | None, str | None]],
    ) -> None:
        """Persist a phase-group (e.g. an assistant message + its tool results) atomically.

        Runs in a single ``begin_immediate`` transaction on a single connection,
        so a single injected failure leaves either all or none of the round's
        rows (AC-005). The repository call runs on a worker thread and always
        finishes before a cancellation propagates; its ``sqlite3.Error`` is
        handled as a persistence failure.
        """
        self._validate_phase_group([role for role, _, _, _ in messages])
        task, cancellation = await _settle(self.session.save_phase_grouped, messages)
        try:
            written = task.result()
        except sqlite3.Error as exc:
            await self._fail_from_error(exc)
        await self._commit_write(len(messages), written)
        if cancellation is not None:
            raise cancellation

    async def save_reduction(
        self, before: ReductionState, after: ReductionState
    ) -> None:
        """Append the rows that move the stored reduction state from before to after.

        Nothing is deleted or rewritten (ADR-021): the rows are ``system`` rows of
        this turn, so compensation removes them with the turn's other rows.
        """
        rows = rows_to_persist(before, after)
        if rows:
            await self.save_phase_grouped(
                [("system", str(row.get("content")), None, None) for row in rows]
            )

    async def _compensate(self) -> int:
        """Delete the turn's rows, those strictly above the turn-start marker.

        Offloaded to a worker thread like the writes, and likewise run to the end
        before a cancellation propagates.
        """
        if self.session_id is None:
            return 0
        task, cancellation = await _settle(
            self.session.delete_messages_from,
            self.session_id,
            self.turn_start_message_id,
        )
        deleted = task.result()
        if cancellation is not None:
            raise cancellation
        return deleted

    async def _restore_memory(self) -> None:
        """Return the history and the reduction state to their turn-start values."""
        self.conv.reduction = self._reduction_snapshot
        await self.conv.restore_messages(self._snapshot)

    async def _fail_from_error(self, exc: BaseException) -> NoReturn:
        """Compensate, restore memory, and raise the persistence error.

        Deletes the turn's partial rows, restores ``conv.history`` to the
        turn-start snapshot element-wise, then raises
        :class:`ConversationPersistenceError` chaining ``exc``. A compensation-delete failure is logged and does not mask the
        original error; it also marks the session degraded (REQ-004, AC-3).

        The recorded status is ``NOT_NEEDED`` when no write had committed,
        ``COMPLETED`` on a clean rollback, and ``FAILED`` when the compensation
        itself raised (REQ-003). A session whose row is gone is marked degraded
        and its guidance stays on the raised error.
        """
        status = (
            CompensationStatus.NOT_NEEDED
            if not self._write_committed
            else CompensationStatus.COMPLETED
        )
        try:
            await self._compensate()
        except sqlite3.Error as comp_exc:
            status = CompensationStatus.FAILED
            self.session.mark_degraded()
            logger.error(
                "Turn compensation failed after persistence error: %s", comp_exc
            )
        finally:
            await self._restore_memory()
        message = "turn not persisted; history rolled back"
        if isinstance(exc, SessionMissingError):
            self.session.mark_degraded()
            message = f"{message}. {exc}"
        raise ConversationPersistenceError(
            message, cause=exc, compensation=status
        ) from exc

    async def rollback_partial_turn(self) -> bool:
        """Compensate a partial turn after a non-persistence exception escaped.

        Returns True if compensation ran (a write had committed), False otherwise
        (REQ-004). When the compensation ran but failed, True records the attempt
        only: the database may retain partial rows and the session is marked
        degraded (REQ-001). Mirrors the finally of _fail_from_error: _compensate() then
        restore_messages. Compensation runs on a worker thread
        like the writes (REQ-006).
        """
        if not self._write_committed:
            return False
        try:
            await self._compensate()
        except sqlite3.Error as comp_exc:
            self.session.mark_degraded()
            logger.error(
                "Turn compensation failed after unhandled exception: %s", comp_exc
            )
        finally:
            await self._restore_memory()
        return True
