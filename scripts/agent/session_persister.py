#!/usr/bin/env python3
"""scripts/agent/session_persister.py

SessionPersister — session data persistence at shutdown.

Responsibilities:
  - Persisting session diagnostics summary

The step skips (logging the reason) when ctx.session.session_id is None, i.e. no
session was started; otherwise it writes before resource close. Failures are
contained and reported as non-fatal.

The step accepts one ``SessionPersistenceSnapshot`` so shutdown and the
pre-transition finalization evaluate the same state; a snapshot whose generation no
longer matches the live session is rejected without any write. When a snapshot is
supplied it is never re-captured: the persist call reads only from it.

The synchronous store reads take an optional monotonic deadline. A read group that
cannot start before the deadline is skipped and named in the result, so a bounded
shutdown step produces a labeled partial summary instead of an unbounded wait.
"""

from __future__ import annotations

import logging
import sqlite3
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, Protocol, cast

import orjson
from shared.json_utils import format_iso_utc

if TYPE_CHECKING:
    from shared.types import LLMMessage

    from agent.context import AgentContext
    from agent.memory.models import HistoryMessage
    from agent.workflow.state_store import StateStore

from shared.capacity_metrics import CapacityLevel, RevalidationTracker

from agent.diagnostic_store import DiagnosticStore
from agent.message_schema import unexpected_message_keys
from agent.output_tags import OutputTag
from agent.wal_checkpoint_manager import format_sqlite_error

logger = logging.getLogger(__name__)

# StateStore stays a lazy import: importing agent.workflow.state_store at module
# level initializes the agent.workflow package through its __init__ re-exports
# (workflow_engine pulls agent.tool_preparation), and StateStore is only needed
# when a workflow read group runs.

# Store key the revalidation tracker records for the Session store, the same key as the
# `session` entry in `db.config.CAPACITY_STORE_PATH_KEYS`.
SESSION_STORE_KEY = "session"

# Summary keys whose counters are process-lifetime: the LLMClient/HistoryManager
# owners accumulate them across sessions, so session transitions carry them over
# and the persisted summary labels them (REQ-004).
PROCESS_LIFETIME_COUNTER_KEYS = [
    "parse_errors",
    "heartbeat_timeouts",
    "reconnects",
    "compress_count",
    "fallback_truncate_count",
]


class WarningSink(Protocol):
    """Where non-fatal persistence warnings are written (``CLIView`` satisfies it)."""

    def write_warning(self, msg: str) -> None:
        """Write one warning line."""
        ...


class LogWarningSink:
    """Logs session-finalization warnings when no presentation port is available.

    Satisfies the ``WarningSink`` protocol above; it never raises.
    """

    def write_warning(self, msg: str) -> None:
        """Log the warning (never raises)."""
        logger.warning("Session finalization: %s", msg)


@dataclass(frozen=True)
class SessionStatsSnapshot:
    """Immutable copy of the session statistics the persisted summary reads."""

    turns: int
    tool_calls: int
    tool_errors: int
    partial_completions: int
    input_tokens: int | None
    output_tokens: int | None


@dataclass(frozen=True)
class SessionPersistenceSnapshot:
    """Immutable view of the session state taken once for persistence.

    ``history`` is a tuple of per-message copies, so later mutation of the live
    history cannot change what a persist step reads.
    """

    session_id: int | None
    generation: int
    history: tuple[LLMMessage, ...]
    turn_id: str | None
    stats: SessionStatsSnapshot


def _deadline_spent(deadline: float | None) -> bool:
    """Return True when a monotonic deadline has already passed (None is no deadline)."""
    return deadline is not None and time.monotonic() >= deadline


class SessionPersister:
    """Handles persistence of session-level data at shutdown.

    Encapsulates ``_persist_session_diagnostics``, extracted from AgentREPL. It skips
    when no session was started (``ctx.session.session_id is None``) and otherwise
    writes before resource close.
    """

    def __init__(
        self,
        ctx: AgentContext,
        diagnostic_store: DiagnosticStore,
        view: WarningSink,
        *,
        capacity: RevalidationTracker | None = None,
    ) -> None:
        """Initialize with AgentContext, DiagnosticStore, a warning sink, and the tracker.

        ``capacity`` is the revalidation tracker the collector feeds; `None` means no
        capacity state is available for this process, so admission reports no level and the
        persist paths behave as before.
        """
        self._ctx = ctx
        self._diagnostic_store = diagnostic_store
        self._view = view
        self._capacity = capacity

    def _capacity_refuses_write(self, step: str) -> bool:
        """Return True (and report) when the Session store reports `critical` (REQ-005).

        The level is read from the tracker, so a store that has not revalidated stays critical
        here. The refusal is reported through the path's existing failure reporting, so a caller
        cannot read a refused persist as a successful one. A tracker that is not supplied, or a
        store with no recorded level, refuses nothing.
        """
        if self._capacity is None:
            return False
        if self._capacity.level(SESSION_STORE_KEY) is not CapacityLevel.CRITICAL:
            return False
        logger.warning(
            "Skipping %s: the Session store reports %s capacity",
            step,
            CapacityLevel.CRITICAL,
        )
        self._view.write_warning(
            f"{OutputTag.NON_FATAL} Session {step} were not persisted: "
            f"the Session store reports {CapacityLevel.CRITICAL} capacity"
        )
        return True

    def capture_snapshot(self) -> SessionPersistenceSnapshot:
        """Read session id, generation, history, turn id and statistics once."""
        ctx = self._ctx
        stats = ctx.stats
        return SessionPersistenceSnapshot(
            session_id=ctx.session.session_id,
            generation=ctx.session.generation,
            history=tuple(cast("LLMMessage", dict(m)) for m in ctx.conv.history),
            turn_id=ctx.turn.current_turn_id,
            stats=SessionStatsSnapshot(
                turns=stats.stat_turns,
                tool_calls=stats.stat_tool_calls,
                tool_errors=stats.stat_tool_errors,
                partial_completions=stats.stat_partial_completions,
                input_tokens=stats.stat_input_tokens,
                output_tokens=stats.stat_output_tokens,
            ),
        )

    def _snapshot_is_live(
        self, snapshot: SessionPersistenceSnapshot, step: str
    ) -> bool:
        """Return False (and log) when the session generation changed."""
        if snapshot.generation == self._ctx.session.generation:
            return True
        logger.warning(
            "Skipping %s: snapshot generation %s no longer matches the live session",
            step,
            snapshot.generation,
        )
        return False

    def _workflow_counts(
        self, session_id: int, deadline: float | None = None
    ) -> tuple[int, int, int, list[str], bool]:
        """Return (workflow, task, retry counts, artifact URIs, skipped) from the state store.

        ``skipped`` is True when the section was not read: the deadline had already
        passed or the read failed: the counts are then absent, not zero, and the
        summary says which sections it does not hold. The deadline is checked before
        the read group starts, never inside a query.
        """
        if _deadline_spent(deadline):
            return 0, 0, 0, [], True
        workflow_count = 0
        task_count = 0
        retry_count = 0
        artifacts: list[str] = []
        skipped = False
        store: StateStore | None = None
        try:
            from agent.workflow.state_store import StateStore

            store = StateStore(db_config=self._ctx.cfg.db)
            sid = str(session_id)
            task_count = store.get_task_count(sid)
            workflow_count = store.get_workflow_count(sid)
            execute_attempts = store.get_execute_attempt_count(sid)
            retry_count = max(0, execute_attempts - task_count)
            artifacts = store.get_artifact_uris(sid)
        except (RuntimeError, sqlite3.Error) as exc:
            skipped = True
            logger.warning(
                "Failed to read workflow_counts for session %s: %s",
                session_id,
                format_sqlite_error(exc),
            )
        finally:
            if store is not None:
                try:
                    store.close()
                except (sqlite3.Error, OSError) as exc:
                    logger.warning(
                        "Failed to close workflow StateStore for session %s: %s",
                        session_id,
                        format_sqlite_error(exc),
                    )
        return workflow_count, task_count, retry_count, artifacts, skipped

    @staticmethod
    def _history_messages(messages: list[LLMMessage]) -> list[HistoryMessage]:
        """Convert message rows to memory-layer messages, warning on odd keys."""
        from agent.memory.models import (
            HistoryMessage,
        )  # lazy: keeps startup free of memory

        history: list[HistoryMessage] = []
        for m in messages:
            unexpected = unexpected_message_keys(dict(m))
            if unexpected:
                logger.warning(
                    "Unexpected keys in history message for role '%s': %s",
                    m.get("role"),
                    sorted(unexpected),
                )
            history.append(
                HistoryMessage(role=m["role"], content=m.get("content") or "")
            )
        return history

    async def persist_session_memories(
        self,
        snapshot: SessionPersistenceSnapshot | None = None,
        *,
        deadline: float | None = None,
    ) -> None:
        """Extract and persist session memories before compression or resource close.

        Reads session id, history and turn id from ``snapshot``, which is never
        re-captured when one is supplied. Finalizes only the persisted rows beyond the
        recorded boundary marker. Skips (logging the reason) when no session was
        started, the snapshot generation is stale, no persisted rows exist beyond the
        recorded finalized boundary, or ``deadline`` (a monotonic instant) has already
        passed, in which case the skip is reported rather than started. The write is
        refused when the Session store reports `critical` capacity. A failure is
        contained as a warning. The finalized marker advances past each processed source
        message and reaches the last row only after success. A run that the deadline
        stopped part way (the memory call reports it did not complete) is reported as a
        warning and is not recorded as finalized as a whole.
        """
        snap = snapshot if snapshot is not None else self.capture_snapshot()
        if snap.session_id is None:
            logger.info("Skipping session memories: no started session")
            return
        if not self._snapshot_is_live(snap, "session memories"):
            return
        if _deadline_spent(deadline):
            logger.warning(
                "Skipping session memories: the persist step deadline of %s is spent",
                deadline,
            )
            self._view.write_warning(
                f"{OutputTag.NON_FATAL} Session memories were not persisted: "
                "the shutdown deadline was spent"
            )
            return
        try:
            marker = self._ctx.session.memory_finalized_marker(snap.session_id)
            suffix, high_water = self._ctx.session.fetch_messages_after(
                snap.session_id, marker
            )
            if marker and not suffix:
                logger.info(
                    "Skipping session memories: session %s already finalized",
                    snap.session_id,
                )
                return
            if self._capacity_refuses_write("memories"):
                return
            services = self._ctx.services
            if services is None or services.memory is None:
                return
            completed = await services.memory.on_session_stop(
                session_id=snap.session_id,
                history=self._history_messages(suffix),
                turn_id=snap.turn_id,
                deadline_spent=lambda: _deadline_spent(deadline),
                resumed=marker > 0,
                on_processed=self._progress_recorder(snap.session_id, marker),
            )
            if not completed:
                logger.warning(
                    "Session memories were only partially persisted: the persist step "
                    "deadline of %s was spent",
                    deadline,
                )
                self._view.write_warning(
                    f"{OutputTag.NON_FATAL} Session memories were only partially "
                    "persisted: the shutdown deadline was spent"
                )
                return
            self._ctx.session.record_memory_finalized_marker(
                snap.session_id, high_water
            )
        except RuntimeError, sqlite3.Error, OSError:
            logger.exception(
                "Memory on_session_stop failed; session data may be incomplete"
            )

    def _progress_recorder(
        self, session_id: int, marker: int, upto: int | None = None
    ) -> Callable[[int], None]:
        """Return the callback that records each processed row of a suffix.

        The callback takes the index of a row in the suffix after ``marker``, so a run
        that stops part way resumes after the last processed message.
        """
        ids = self._ctx.session.fetch_message_ids_after(session_id, marker, upto)

        def record(index: int) -> None:
            self._ctx.session.record_memory_finalized_marker(session_id, ids[index])

        return record

    async def persist_rows_before_coverage(
        self, session_id: int, upto: int, turn_id: str | None
    ) -> None:
        """Extract memories from the stored rows before they leave the payload.

        Covers the rows beyond the finalized marker up to ``upto`` and advances the
        marker. A failure is contained as a warning: coverage proceeds, and the rows
        stay stored for the next extraction.
        """
        services = self._ctx.services
        if services is None or services.memory is None:
            return
        try:
            marker = self._ctx.session.memory_finalized_marker(session_id)
            suffix, high_water = self._ctx.session.fetch_messages_after(
                session_id, marker, upto
            )
            if not suffix or self._capacity_refuses_write("memories"):
                return
            completed = await services.memory.on_session_stop(
                session_id=session_id,
                history=self._history_messages(suffix),
                turn_id=turn_id,
                deadline_spent=lambda: False,
                resumed=marker > 0,
                on_processed=self._progress_recorder(session_id, marker, upto),
            )
            if completed:
                self._ctx.session.record_memory_finalized_marker(session_id, high_water)
        except RuntimeError, sqlite3.Error, OSError:
            logger.exception("Memory extraction before coverage failed")

    def _build_diagnostics_summary(
        self,
        snap: SessionPersistenceSnapshot,
        session_id: int,
        deadline: float | None,
    ) -> dict[str, Any]:
        """Collect the session-end summary from the snapshot and the live services."""
        stats = snap.stats
        llm = self._ctx.services.llm if self._ctx.services is not None else None
        services = self._ctx.services
        hist_mgr = services.hist_mgr if services is not None else None
        (
            workflow_count,
            task_count,
            retry_count,
            artifacts,
            workflow_skipped,
        ) = self._workflow_counts(session_id, deadline)

        summary = {
            "session_id": session_id,
            "timestamp": format_iso_utc(datetime.now(UTC)),
            "turns": stats.turns,
            "tool_calls": stats.tool_calls,
            "tool_errors": stats.tool_errors,
            "partial_completions": stats.partial_completions,
            "parse_errors": llm.stat_parse_errors if llm is not None else 0,
            "heartbeat_timeouts": (
                llm.stat_heartbeat_timeouts if llm is not None else 0
            ),
            "reconnects": llm.stat_reconnects if llm is not None else 0,
            "input_tokens": stats.input_tokens,
            "output_tokens": stats.output_tokens,
            "compress_count": hist_mgr.stat_compress_count
            if hist_mgr is not None
            else 0,
            "fallback_truncate_count": (
                hist_mgr.stat_fallback_truncate_count if hist_mgr is not None else 0
            ),
            "workflow_count": workflow_count,
            "task_count": task_count,
            "retry_count": retry_count,
            "artifacts": artifacts,
            "counter_scopes": PROCESS_LIFETIME_COUNTER_KEYS,
        }
        if workflow_skipped:
            # REQ-012: a bounded step says what it did not read instead of
            # presenting the shortened summary as a complete one.
            summary["partial_sections"] = ["workflow_counts"]
        return summary

    async def persist_session_diagnostics(
        self,
        snapshot: SessionPersistenceSnapshot | None = None,
        *,
        deadline: float | None = None,
    ) -> None:
        """Persist a lightweight runtime diagnostics summary at session end.

        Reads every session value from ``snapshot``, which is never re-captured when
        one is supplied (REQ-007). Skips (logging the reason) when no session was
        started or the snapshot generation is stale; any failure while building or
        saving the summary is reported as non-fatal. ``deadline`` is a monotonic
        instant: a read group that cannot start before it is skipped and named in
        the persisted summary as a partial capture.
        """
        snap = snapshot if snapshot is not None else self.capture_snapshot()
        session_id = snap.session_id
        if session_id is None:
            logger.info("Skipping session diagnostics: no started session")
            return
        if not self._snapshot_is_live(snap, "session diagnostics"):
            return
        try:
            summary = self._build_diagnostics_summary(snap, session_id, deadline)
            partial_sections = summary.get("partial_sections", [])
            artifacts = summary["artifacts"]

            if partial_sections:
                self._view.write_warning(
                    f"{OutputTag.NON_FATAL} Session diagnostics captured partially: "
                    f"{', '.join(partial_sections)}"
                )

            if artifacts:
                logger.warning(
                    "Session diagnostics contain sensitive fields (artifacts=%d) "
                    "that will be filtered before persistence",
                    len(artifacts),
                )

            try:
                self._diagnostic_store.save(
                    session_id,
                    kind="session_summary",
                    content=orjson.dumps(summary).decode(),
                )
            except (RuntimeError, sqlite3.Error) as e:
                logger.debug("DiagnosticStore.save failed: %s", format_sqlite_error(e))
                self._view.write_warning(
                    f"Diagnostics could not be saved: {format_sqlite_error(e)}"
                )

        except Exception as e:  # noqa: BLE001 — whole step is non-fatal, payload defects included
            logger.debug("Failed to persist session diagnostics", exc_info=True)
            self._view.write_warning(
                f"{OutputTag.NON_FATAL} Session persistence failed: {format_sqlite_error(e)}"
            )
