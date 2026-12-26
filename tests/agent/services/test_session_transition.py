"""tests/agent/services/test_session_transition.py

SessionTransitionService: atomic ``/clear new`` and ``/session load``.

The context is a real ``AgentSession`` on a shared in-memory DB plus the real
conversation, turn, and statistics state, so rollback completeness is asserted
against actual field values rather than mock bookkeeping.
"""

from __future__ import annotations

import logging
import sqlite3
import time
from collections.abc import Callable, Generator
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.audit_event_emitter import AuditEventEmitter
from agent.capacity_monitor import CapacityMonitor
from agent.context import ConversationState, RuntimeStats, TurnState
from agent.reduction_state import ReductionState
from agent.services.exceptions import SessionNotFoundError
from agent.services.session_transition import (
    SessionTransitionRefusedError,
    SessionTransitionService,
)
from agent.session import AgentSession
from audit_store.client import AuditUnavailableError
from db.config import CapacityThresholds
from shared.session_lock import SessionLockedError
from shared.types import LLMMessage

from tests.agent._config_test_defaults import MIN_DB_CONFIG
from tests.agent._session_test_store import FakeSQLiteHelper as _FakeSQLiteHelper
from tests.agent._session_test_store import session_ddl

_SCHEMA_SQL = session_ddl()

SYSTEM = {"role": "system", "content": "Canonical prompt."}
OLD_HISTORY = [
    SYSTEM,
    {"role": "user", "content": "old question"},
    {"role": "assistant", "content": "old answer"},
]


@pytest.fixture
def conn() -> Generator[sqlite3.Connection]:
    c = sqlite3.connect(":memory:")
    c.executescript(_SCHEMA_SQL)
    # Target session 200 to load.
    c.execute("INSERT INTO sessions (session_id) VALUES (200)")
    c.executemany(
        "INSERT INTO messages (session_id, role, content) VALUES (200, ?, ?)",
        [("user", "stored question"), ("assistant", "stored answer")],
    )
    c.commit()
    yield c


@pytest.fixture
def ctx(conn: sqlite3.Connection) -> Generator[SimpleNamespace]:
    def _make(target: str = "session", db_config=None) -> _FakeSQLiteHelper:  # noqa: ARG001 — factory-signature parity, unused
        return _FakeSQLiteHelper(conn)

    with (
        patch("agent.session_store_repo.SQLiteHelper", side_effect=_make),
        patch("agent.session_message_repo.SQLiteHelper", side_effect=_make),
    ):
        session = AgentSession(db_config=MIN_DB_CONFIG)
        session.start()
        conv = ConversationState()
        conv.system_prompt_content = SYSTEM["content"]
        conv.history = [cast("LLMMessage", dict(m)) for m in OLD_HISTORY]
        conv.reduction = ReductionState(covered_rows=1, summary="old summary")
        stats = RuntimeStats(stat_turns=4, stat_tool_calls=2)
        tools = MagicMock()
        yield SimpleNamespace(
            session=session,
            conv=conv,
            turn=TurnState(),
            stats=stats,
            workflow=SimpleNamespace(active=False),
            services=SimpleNamespace(tools=tools),
            services_required=SimpleNamespace(tools=tools),
            diagnostics=None,
            # Row 12's wiring: for_context reaches the persister through this
            # monitor's tracker. Inert here (no refresh), as in production.
            capacity_monitor=CapacityMonitor(MIN_DB_CONFIG, CapacityThresholds),
        )


def _persister(order: list[str], ctx: SimpleNamespace) -> MagicMock:
    """A persister double that records the live session id each step observes."""
    p = MagicMock()
    p.capture_snapshot.side_effect = lambda: order.append(
        f"capture:{ctx.session.session_id}"
    )
    p.persist_session_memories = AsyncMock(
        side_effect=lambda snap: order.append(f"memories:{ctx.session.session_id}")
    )
    p.persist_session_diagnostics = AsyncMock(
        side_effect=lambda snap: order.append(f"diagnostics:{ctx.session.session_id}")
    )
    return p


def _state_of(ctx: SimpleNamespace) -> tuple:
    return (
        ctx.session.session_id,
        ctx.session.generation,
        [dict(m) for m in ctx.conv.history],
        ctx.stats.stat_turns,
        ctx.stats.stat_tool_calls,
        ctx.conv.reduction,
    )


def _service(ctx: SimpleNamespace, order: list[str] | None = None):
    order = [] if order is None else order
    persister = _persister(order, ctx)
    return SessionTransitionService(cast("Any", ctx), persister), persister, order


def _seed_all_stats(ctx: SimpleNamespace) -> None:
    """Seed all seven RuntimeStats counters with distinct nonzero values."""
    stats = ctx.stats
    stats.stat_turns = 11
    stats.stat_tool_calls = 12
    stats.stat_tool_errors = 13
    stats.stat_input_tokens = 101
    stats.stat_output_tokens = 202
    stats.stat_serialization_events = [{"step": "serialize", "ms": 2.0}]
    stats.stat_partial_completions = 7


def _assert_stats_fresh(stats: RuntimeStats) -> None:
    """Assert every per-session counter is at its fresh-session default (AC-1)."""
    assert stats.stat_turns == 0
    assert stats.stat_tool_calls == 0
    assert stats.stat_tool_errors == 0
    assert stats.stat_input_tokens is None
    assert stats.stat_output_tokens is None
    assert stats.stat_serialization_events == []
    assert stats.stat_partial_completions == 0


class TestLoad:
    async def test_commits_every_field_together(self, ctx: SimpleNamespace) -> None:
        old_gen = ctx.session.generation
        service, _, _ = _service(ctx)

        result = await service.load(200)

        assert result.session_id == 200
        assert (result.fetched, result.synthesized, result.dropped) == (2, 0, 0)
        assert ctx.session.session_id == 200
        assert ctx.session.generation > old_gen
        assert [m["content"] for m in ctx.conv.history] == [
            "Canonical prompt.",
            "stored question",
            "stored answer",
        ]
        assert ctx.stats.stat_turns == 0
        assert ctx.stats.stat_tool_calls == 0
        assert ctx.conv.reduction == ReductionState()
        ctx.services.tools.set_session_id.assert_called_once_with("200")

    async def test_old_session_is_finalized_before_the_switch(
        self, ctx: SimpleNamespace
    ) -> None:
        old_id = ctx.session.session_id
        service, _, order = _service(ctx)

        await service.load(200)

        assert order == [
            f"capture:{old_id}",
            f"memories:{old_id}",
            f"diagnostics:{old_id}",
        ]

    async def test_the_same_snapshot_feeds_the_finalization_step(
        self, ctx: SimpleNamespace
    ) -> None:
        service, persister, _ = _service(ctx)
        persister.capture_snapshot.side_effect = None
        persister.capture_snapshot.return_value = "one-snapshot"

        await service.load(200)

        persister.capture_snapshot.assert_called_once_with()
        persister.persist_session_memories.assert_awaited_once_with("one-snapshot")
        persister.persist_session_diagnostics.assert_awaited_once_with("one-snapshot")

    async def test_a_memory_failure_only_warns_and_diagnostics_still_run(
        self, ctx: SimpleNamespace, caplog: pytest.LogCaptureFixture
    ) -> None:
        service, persister, _ = _service(ctx)
        persister.persist_session_memories.side_effect = RuntimeError("memory down")

        with caplog.at_level(logging.WARNING):
            result = await service.load(200)

        assert result.session_id == 200
        assert ctx.session.session_id == 200
        persister.persist_session_diagnostics.assert_awaited_once()
        assert "memory finalization failed (RuntimeError)" in caplog.text
        assert "memory down" not in caplog.text

    async def test_unknown_session_leaves_everything_and_skips_finalization(
        self, ctx: SimpleNamespace
    ) -> None:
        before = _state_of(ctx)
        service, persister, _ = _service(ctx)

        with pytest.raises(SessionNotFoundError):
            await service.load(999)

        assert _state_of(ctx) == before
        persister.persist_session_diagnostics.assert_not_called()

    async def test_build_failure_leaves_the_old_session_unchanged(
        self, ctx: SimpleNamespace
    ) -> None:
        before = _state_of(ctx)
        service, persister, _ = _service(ctx)

        with (
            patch.object(
                ctx.session, "fetch_messages", side_effect=sqlite3.OperationalError("x")
            ),
            pytest.raises(sqlite3.OperationalError),
        ):
            await service.load(200)

        assert _state_of(ctx) == before
        persister.persist_session_diagnostics.assert_not_called()

    async def test_finalization_failure_only_warns_and_the_load_completes(
        self, ctx: SimpleNamespace, caplog: pytest.LogCaptureFixture
    ) -> None:
        service, persister, _ = _service(ctx)
        persister.persist_session_diagnostics.side_effect = RuntimeError(
            "diagnostics down"
        )

        with caplog.at_level(logging.WARNING):
            result = await service.load(200)

        assert result.session_id == 200
        assert ctx.session.session_id == 200
        assert "finalization failed (RuntimeError)" in caplog.text
        assert "diagnostics down" not in caplog.text

    @pytest.mark.parametrize(
        "failing_step",
        ["switch_session", "restore_messages", "reset_stats", "correlation"],
    )
    async def test_commit_failure_restores_the_old_session_completely(
        self, ctx: SimpleNamespace, failing_step: str
    ) -> None:
        before = _state_of(ctx)
        service, _, _ = _service(ctx)
        boom = RuntimeError(f"{failing_step} failed")

        def fail_once(real: Callable) -> Callable:
            calls = {"n": 0}

            async def wrapper(*args, **kwargs):  # noqa: ANN002, ANN003 — generic passthrough
                calls["n"] += 1
                if calls["n"] == 1:
                    raise boom
                return await real(*args, **kwargs)

            return wrapper

        patches = {
            "switch_session": patch.object(
                ctx.session, "switch_session", side_effect=boom
            ),
            "restore_messages": patch.object(
                ctx.conv,
                "restore_messages",
                side_effect=fail_once(ctx.conv.restore_messages),
            ),
            "reset_stats": patch(
                "agent.services.session_transition.reset_session_stats",
                side_effect=boom,
            ),
            "correlation": patch(
                "agent.services.session_transition.refresh_session_correlation",
                side_effect=[boom, None],
            ),
        }
        with patches[failing_step], pytest.raises(RuntimeError) as excinfo:
            await service.load(200)

        assert excinfo.value is boom
        assert _state_of(ctx) == before
        # The correlation id may have moved during the commit; rollback must have
        # pointed it back at the old session as its last act.
        set_calls = ctx.services.tools.set_session_id.call_args_list
        if set_calls:
            assert set_calls[-1].args == (str(before[0]),)

    async def test_rollback_failure_does_not_mask_the_original_error(
        self, ctx: SimpleNamespace
    ) -> None:
        service, _, _ = _service(ctx)
        original = RuntimeError("commit failed")
        with (
            patch.object(ctx.session, "switch_session", side_effect=original),
            patch.object(
                ctx.session, "restore_identity", side_effect=ValueError("rollback")
            ),
            pytest.raises(RuntimeError) as excinfo,
        ):
            await service.load(200)

        assert excinfo.value is original

    async def test_all_eight_stat_fields_are_fresh_after_load(
        self, ctx: SimpleNamespace
    ) -> None:
        """Regression (sessrev007 REQ-008): load resets all eight RuntimeStats fields."""
        _seed_all_stats(ctx)
        service, _, _ = _service(ctx)

        await service.load(200)

        _assert_stats_fresh(ctx.stats)


class TestIdleCheck:
    @pytest.mark.parametrize("operation", ["load", "clear_new"])
    async def test_active_turn_is_refused_without_any_change(
        self, ctx: SimpleNamespace, operation: str
    ) -> None:
        ctx.turn.current_turn_id = "turn-1"
        before = _state_of(ctx)
        service, persister, _ = _service(ctx)

        with pytest.raises(
            SessionTransitionRefusedError, match="turn is still running"
        ):
            await (service.load(200) if operation == "load" else service.clear_new())

        assert _state_of(ctx) == before
        persister.persist_session_diagnostics.assert_not_called()

    async def test_running_workflow_is_refused(self, ctx: SimpleNamespace) -> None:
        ctx.workflow.active = True
        service, _, _ = _service(ctx)

        with pytest.raises(SessionTransitionRefusedError):
            await service.load(200)

    @pytest.mark.parametrize("operation", ["load", "clear_new"])
    async def test_transition_allowed_after_refused_turn_end_append(
        self, ctx: SimpleNamespace, operation: str
    ) -> None:
        """REQ-003 (sessrev001): the finally-clear runs on the refused-append path,
        so the transition guard no longer sees an active turn (AC-3)."""
        ctx.turn.current_turn_id = "turn-1"
        # Extend the ctx with the fields the turn_end event build reads, as the other
        # drive path in this module does.
        ctx.workflow.workflow_id = None
        ctx.workflow.current_task_id = None
        ctx.services_required.llm = None
        emitter = AuditEventEmitter(cast("Any", ctx))

        with patch(
            "agent.audit_event_emitter.append_event_async",
            side_effect=AuditUnavailableError("refused"),
        ):
            with pytest.raises(AuditUnavailableError):
                await emitter.emit_turn_end(
                    "", "", time.perf_counter(), error_kind=None
                )

        assert ctx.turn.current_turn_id is None
        service, _, _ = _service(ctx)
        result = await (
            service.load(200) if operation == "load" else service.clear_new()
        )
        assert result is not None


class TestLockedSessions:
    async def test_load_of_a_held_session_changes_nothing(
        self, ctx: SimpleNamespace
    ) -> None:
        holder = AgentSession(db_config=MIN_DB_CONFIG)
        holder.claim(200)
        before = _state_of(ctx)
        service, _, order = _service(ctx)

        with pytest.raises(SessionLockedError):
            await service.load(200)

        assert _state_of(ctx) == before
        assert order == []
        holder.release_claims()

    async def test_failed_load_releases_the_target_and_keeps_the_old_claim(
        self, ctx: SimpleNamespace
    ) -> None:
        old_id = ctx.session.session_id
        other = AgentSession(db_config=MIN_DB_CONFIG)
        service, _, _ = _service(ctx)
        ctx.conv.restore_messages = AsyncMock(side_effect=[RuntimeError("boom"), None])

        with pytest.raises(RuntimeError, match="boom"):
            await service.load(200)

        other.claim(200)
        with pytest.raises(SessionLockedError):
            other.claim(old_id)
        other.release_claims()


class TestRestartAfterRestore:
    async def test_starts_a_new_session_without_finalizing_the_old_one(
        self, ctx: SimpleNamespace
    ) -> None:
        old_id = ctx.session.session_id
        ctx.session._memory_finalized[old_id] = 9
        service, _, order = _service(ctx)

        new_id = await service.restart_after_restore()

        assert new_id == ctx.session.session_id != old_id
        assert order == []
        assert ctx.session._memory_finalized == {}
        assert ctx.conv.history == OLD_HISTORY[:1]

    async def test_failure_leaves_the_old_session(self, ctx: SimpleNamespace) -> None:
        old_id = ctx.session.session_id
        ctx.conv.restore_messages = AsyncMock(side_effect=[RuntimeError("boom"), None])
        service, _, _ = _service(ctx)

        with pytest.raises(RuntimeError, match="boom"):
            await service.restart_after_restore()

        assert ctx.session.session_id == old_id


class TestClearNew:
    async def test_finalizes_the_old_session_then_switches(
        self, ctx: SimpleNamespace
    ) -> None:
        old_id = ctx.session.session_id
        old_gen = ctx.session.generation
        service, _, order = _service(ctx)

        new_id = await service.clear_new()

        assert order == [
            f"capture:{old_id}",
            f"memories:{old_id}",
            f"diagnostics:{old_id}",
        ]
        assert new_id == ctx.session.session_id
        assert new_id != old_id
        assert ctx.session.generation > old_gen
        assert ctx.conv.history == [SYSTEM]
        assert ctx.stats.stat_turns == 0
        ctx.services.tools.set_session_id.assert_called_once_with(str(new_id))

    async def test_failure_restores_the_old_session_and_removes_the_new_row(
        self, ctx: SimpleNamespace, conn: sqlite3.Connection
    ) -> None:
        before = _state_of(ctx)
        rows_before = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        service, _, _ = _service(ctx)

        with (
            patch(
                "agent.services.session_transition.reset_session_stats",
                side_effect=RuntimeError("stats"),
            ),
            pytest.raises(RuntimeError),
        ):
            await service.clear_new()

        assert _state_of(ctx) == before
        assert (
            conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == rows_before
        )

    async def test_start_failure_leaves_the_old_session_unchanged(
        self, ctx: SimpleNamespace
    ) -> None:
        before = _state_of(ctx)
        service, _, _ = _service(ctx)

        with (
            patch.object(
                ctx.session, "start", side_effect=sqlite3.OperationalError("x")
            ),
            pytest.raises(sqlite3.OperationalError),
        ):
            await service.clear_new()

        assert _state_of(ctx) == before

    async def test_all_eight_stat_fields_are_fresh_after_clear_new(
        self, ctx: SimpleNamespace
    ) -> None:
        """Regression (sessrev007 REQ-008): clear_new resets all eight RuntimeStats fields."""
        _seed_all_stats(ctx)
        service, _, _ = _service(ctx)

        await service.clear_new()

        _assert_stats_fresh(ctx.stats)


def _mock_state_store() -> MagicMock:
    """A workflow StateStore stand-in whose count reads return zero (no real DB)."""
    store = MagicMock()
    store.get_task_count.return_value = 0
    store.get_workflow_count.return_value = 0
    store.get_execute_attempt_count.return_value = 0
    store.get_artifact_uris.return_value = []
    return store


def _diagnostics_drive_ctx(ctx: SimpleNamespace) -> MagicMock:
    """Extend the ctx with the fields the persist-diagnostics path reads.

    The diagnostics store is a spy whose ``fetch`` read succeeds (empty), so the
    only failure left in the persist path is the ``save`` each test injects.
    """
    store = MagicMock()
    store.fetch.return_value = []
    ctx.diagnostics = store
    ctx.cfg = SimpleNamespace(db=None)
    ctx.services.llm = None
    ctx.services.hist_mgr = None
    return store


async def test_for_context_view_receives_finalization_warning(
    ctx: SimpleNamespace,
) -> None:
    """AC-2 (a): a passed view is the sink - the save-failure warning reaches it."""
    store = _diagnostics_drive_ctx(ctx)
    store.save.side_effect = RuntimeError("store down")
    view = MagicMock()
    service = SessionTransitionService.for_context(cast("Any", ctx), view=view)

    with patch(
        "agent.workflow.state_store.StateStore", return_value=_mock_state_store()
    ):
        await service._persister.persist_session_diagnostics(
            service._persister.capture_snapshot()
        )

    view.write_warning.assert_called_once()
    warning = view.write_warning.call_args[0][0]
    assert warning.startswith("Diagnostics could not be saved")


async def test_for_context_without_view_logs_finalization_warning(
    ctx: SimpleNamespace, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-2 (b): with no view the logging fallback carries the same warning body."""
    store = _diagnostics_drive_ctx(ctx)
    store.save.side_effect = RuntimeError("store down")
    service = SessionTransitionService.for_context(cast("Any", ctx))

    with (
        caplog.at_level(logging.WARNING),
        patch(
            "agent.workflow.state_store.StateStore", return_value=_mock_state_store()
        ),
    ):
        await service._persister.persist_session_diagnostics(
            service._persister.capture_snapshot()
        )

    assert "Session finalization: Diagnostics could not be saved" in caplog.text
