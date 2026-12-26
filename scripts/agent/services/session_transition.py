"""scripts/agent/services/session_transition.py

Atomic session transitions — one pipeline for ``/clear new`` and ``/session load``.

One pipeline serves both: refuse when a turn is running, snapshot the live session,
build the new state off to the side, finalize the old session (diagnostics), then
commit every field together. Any failure before or during the
commit restores the snapshot, so a transition either completes or leaves the old
session intact.

Idle check (UNK-01, resolved): no ambient field is consulted. A turn is active while
``ctx.turn.current_turn_id`` is set (cleared by the turn-end emit in its
``finally``, whether or not the audit append is accepted) or a workflow runs; slash
commands run between turns, so both are clear then.

Finalization (UNK-02): a failed old-session finalization only warns, because the old
session's rows are already persisted. The duplicate-entry guard (UNK-03) belonged to
the retired memory persist step, so this module no longer applies it.
"""

from __future__ import annotations

import copy
import dataclasses
import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING

from agent.diagnostic_store import DiagnosticStore
from agent.reduction_state import ReductionState
from agent.services.session_restore import RestoredSessionState, restore_session
from agent.session_lifecycle import refresh_session_correlation, reset_session_stats
from agent.session_persister import LogWarningSink, SessionPersister, WarningSink

if TYPE_CHECKING:
    from shared.types import LLMMessage

    from agent.context import AgentContext, RuntimeStats
    from agent.services.models import SessionRestoreResult

logger = logging.getLogger(__name__)


class SessionTransitionRefusedError(RuntimeError):
    """Raised when a transition is requested while a turn is running."""


@dataclass(frozen=True)
class SessionTransitionSnapshot:
    """Immutable copy of every field a transition commit changes."""

    session_id: int | None
    generation: int
    history: tuple[LLMMessage, ...]
    reduction: ReductionState
    stats: RuntimeStats


def _capture(ctx: AgentContext) -> SessionTransitionSnapshot:
    """Snapshot the live session fields (a synchronous, atomic read)."""
    session_id = ctx.session.session_id
    return SessionTransitionSnapshot(
        session_id=session_id,
        generation=ctx.session.generation,
        history=tuple(copy.deepcopy(m) for m in ctx.conv.history),
        reduction=ctx.conv.reduction,
        stats=copy.deepcopy(ctx.stats),
    )


def _refresh_correlation(ctx: AgentContext) -> None:
    """Re-point the MCP transport correlation id at the current session."""
    if ctx.services is not None:
        refresh_session_correlation(ctx)


class SessionTransitionService:
    """Runs ``/clear new`` and ``/session load`` as one atomic transition."""

    def __init__(self, ctx: AgentContext, persister: SessionPersister) -> None:
        """Bind the service to a context and the persister used for finalization."""
        self._ctx = ctx
        self._persister = persister

    @classmethod
    def for_context(
        cls, ctx: AgentContext, *, view: WarningSink | None = None
    ) -> SessionTransitionService:
        """Build a service whose finalization uses the context's diagnostic store."""
        store = ctx.diagnostics or DiagnosticStore(
            diagnostics_cfg=ctx.cfg.diagnostics, db_config=ctx.cfg.db
        )
        sink = view if view is not None else LogWarningSink()
        return cls(
            ctx,
            SessionPersister(ctx, store, sink, capacity=ctx.capacity_monitor.tracker),
        )

    # ── Public API ───────────────────────────────────────────────────────────

    async def load(self, session_id: int) -> SessionRestoreResult:
        """Switch to a stored session; raises and leaves the old one on failure."""
        self._ensure_idle()
        snapshot = _capture(self._ctx)
        # Before anything else: a session in use is refused with nothing changed.
        self._ctx.session.claim(session_id)
        try:
            # Read-only: validates the target before the old session is finalized.
            state = await restore_session(self._ctx, session_id)
            await self._finalize_old_session()
            await self._commit(state, session_id)
        except BaseException:
            await self._rollback(snapshot)
            raise
        self._ctx.session.release_claims(keep=session_id)
        logger.info("Session transition: loaded session %s", session_id)
        return state.result

    async def clear_new(self) -> int | None:
        """Finalize the current session and switch to a fresh, empty one."""
        self._ensure_idle()
        snapshot = _capture(self._ctx)
        new_session_id: int | None = None
        try:
            await self._finalize_old_session()
            self._ctx.session.start()
            new_session_id = self._ctx.session.session_id
            await self._commit_clear()
        except BaseException:
            await self._rollback(snapshot)
            self._discard_unused_session(new_session_id, snapshot.session_id)
            raise
        self._ctx.session.release_claims(keep=new_session_id)
        logger.info("Session transition: started new session %s", new_session_id)
        return new_session_id

    async def restart_after_restore(self) -> int | None:
        """Switch to a fresh session after the session database was restored.

        Nothing of the old session is finalized: its state describes the replaced
        database and must not be written into the restored one.
        """
        self._ensure_idle()
        snapshot = _capture(self._ctx)
        new_session_id: int | None = None
        try:
            self._ctx.session.reset_memory_finalized_markers()
            self._ctx.session.start()
            new_session_id = self._ctx.session.session_id
            await self._commit_clear()
        except BaseException:
            await self._rollback(snapshot)
            self._discard_unused_session(new_session_id, snapshot.session_id)
            raise
        self._ctx.session.release_claims(keep=new_session_id)
        logger.info("Session transition: restarted as session %s", new_session_id)
        return new_session_id

    # ── Pipeline steps ───────────────────────────────────────────────────────

    def _ensure_idle(self) -> None:
        """Refuse the transition while a turn or workflow is running (REQ-003)."""
        ctx = self._ctx
        if ctx.turn.current_turn_id is not None or ctx.workflow.active:
            raise SessionTransitionRefusedError(
                "A turn is still running; wait for it to finish before switching "
                "sessions."
            )

    async def _finalize_old_session(self) -> None:
        """Persist the old session's memory and diagnostics from one snapshot.

        Memory runs first so a session switched away from still reaches the memory layer
        (``memory_finalized_marker`` stops a session being finalized again at exit until
        persisted rows exist beyond the recorded boundary).
        A failure of either step only warns: the old session's rows are already persisted,
        and a memory failure does not skip the diagnostics.
        """
        if self._ctx.session.session_id is None:
            return
        try:
            snapshot = self._persister.capture_snapshot()
        except Exception as exc:  # noqa: BLE001 — finalization is best effort; the transition must not abort on it
            logger.warning(
                "Old-session finalization failed (%s); continuing the transition",
                type(exc).__name__,
            )
            return
        try:
            await self._persister.persist_session_memories(snapshot)
        except Exception as exc:  # noqa: BLE001 — finalization is best effort; the transition must not abort on it
            logger.warning(
                "Old-session memory finalization failed (%s); continuing the transition",
                type(exc).__name__,
            )
        try:
            await self._persister.persist_session_diagnostics(snapshot)
        except Exception as exc:  # noqa: BLE001 — finalization is best effort; the transition must not abort on it
            logger.warning(
                "Old-session finalization failed (%s); continuing the transition",
                type(exc).__name__,
            )

    async def _commit(self, state: RestoredSessionState, session_id: int) -> None:
        """Apply the built state to the context, all fields together."""
        ctx = self._ctx
        ctx.session.switch_session(session_id)
        await ctx.conv.restore_messages(list(state.history))
        ctx.conv.reduction = state.reduction
        ctx.conv.last_assembly = None
        _refresh_correlation(ctx)
        reset_session_stats(ctx)

    async def _commit_clear(self) -> None:
        """Apply the empty-history state for ``/clear new`` (new session already set)."""
        ctx = self._ctx
        await ctx.conv.restore_messages(list(ctx.conv.history[:1]))
        ctx.conv.reduction = ReductionState()
        ctx.conv.last_assembly = None
        _refresh_correlation(ctx)
        reset_session_stats(ctx)

    async def _rollback(self, snapshot: SessionTransitionSnapshot) -> None:
        """Put every snapshotted field back; never raises over the original error."""
        ctx = self._ctx
        try:
            await ctx.conv.restore_messages(list(snapshot.history))
            ctx.conv.reduction = snapshot.reduction
            ctx.session.restore_identity(snapshot.session_id, snapshot.generation)
            ctx.session.release_claims(keep=snapshot.session_id)
            for field in dataclasses.fields(snapshot.stats):
                setattr(ctx.stats, field.name, getattr(snapshot.stats, field.name))
            _refresh_correlation(ctx)
        except Exception as exc:  # noqa: BLE001 — rollback must not mask the error that triggered it
            logger.error("Session transition rollback failed: %s", type(exc).__name__)

    def _discard_unused_session(
        self, new_session_id: int | None, old_session_id: int | None
    ) -> None:
        """Delete the empty row ``clear_new`` created when its transition failed."""
        if new_session_id is None or new_session_id == old_session_id:
            return
        try:
            self._ctx.session.delete_session(new_session_id)
        except Exception as exc:  # noqa: BLE001 — cleanup of an empty row is best effort
            logger.warning(
                "Could not remove unused session %s: %s",
                new_session_id,
                type(exc).__name__,
            )
