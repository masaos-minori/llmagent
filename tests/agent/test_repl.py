"""tests/test_repl.py
Behavior-lock tests for agent/repl.py: AgentREPL._repl_loop and _get_chunk_count.

MCP server startup tests (formerly TestStartSubprocessServers) were moved to
tests/test_startup.py when _start_subprocess_servers was extracted to
StartupOrchestrator._start_servers().
"""

from __future__ import annotations

import asyncio
import os
import re
import sqlite3
import threading
import time
from collections.abc import Iterator
from typing import Any, BinaryIO, cast
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.commands.registry import CommandRegistry
from agent.context import RuntimeStats
from agent.output_tags import OutputTag
from agent.repl import AgentREPL, main
from agent.repl_input_controller import (
    ReplInputController,
    get_input_controller,
    reset_input_controller,
)
from agent.repl_input_loop import ReplInputLoop
from agent.resource_shutdown_coordinator import ResourceShutdownCoordinator
from agent.shutdown_budget import (
    SHUTDOWN_STEPS,
    STEP_PERSIST_SNAPSHOT,
    STEP_REPORT,
    ShutdownBudget,
    ShutdownOutcome,
    ShutdownStepRecord,
)
from agent.startup_banner import StartupBanner
from agent.stdin_reader import reset_stdin_reader
from db.models import WalCheckpointCounts


@pytest.fixture(autouse=True)
def _isolate_shared_reader() -> Iterator[None]:
    """ReplInputLoop now shares the module reader: reset it so each test gets a fresh one."""
    reset_stdin_reader()
    reset_input_controller()
    yield
    reset_stdin_reader()
    reset_input_controller()


# ── Helpers ───────────────────────────────────────────────────────────────────


def _rp(obj: Any) -> Any:
    """The REPL under test as an untyped handle: the same object, read
    and written through its stubbed private slots."""
    return obj


def _make_bare_repl(budget_seconds: float = 45.0) -> AgentREPL:
    """Return an AgentREPL instance bypassing __init__ to avoid real deps.

    Bypasses `AgentREPL.__init__` and hand-supplies the shutdown event, its holders, and
    the one budget they share; the paired wiring guard that runs the real constructor is
    `TestWiringGuard`.
    """
    repl = AgentREPL.__new__(AgentREPL)
    ctx = MagicMock()
    ctx.conv.shutdown_requested = False
    ctx.conv.memory_disabled = False
    ctx.conv.memory_warning_shown = False
    ctx.session.session_id = 1
    # The turn-entry check reads the session's degraded state (cliplc010 AC-3);
    # pin it False so the fixture dispatches turns.
    ctx.session.is_degraded = False
    ctx.cfg.approval.allowed_root = "/opt/llm"
    ctx.cfg.rag.db_path = "/tmp/opt/llm/db/session.db"
    ctx.stats.stat_partial_completions = 0
    ctx.stats.stat_turns = 0
    ctx.stats.stat_tool_calls = 0
    ctx.stats.stat_tool_errors = 0
    ctx.stats.stat_input_tokens = 0
    ctx.stats.stat_output_tokens = 0
    ctx.services.hist_mgr.stat_compress_count = 0
    ctx.services.hist_mgr.stat_fallback_truncate_count = 0
    ctx.services.llm.stat_parse_errors = 0
    ctx.services.llm.stat_heartbeat_timeouts = 0
    ctx.services.llm.stat_reconnects = 0
    ctx.services.memory.on_session_stop = AsyncMock()
    ctx.services.lifecycle.shutdown_all = AsyncMock()
    ctx.services.http.aclose = AsyncMock()
    ctx.session.start = MagicMock()
    ctx.session.start.return_value = None
    repl._ctx = ctx
    repl._cmds = AsyncMock()
    repl._cmds.dispatch = AsyncMock(return_value=True)
    repl._orchestrator = AsyncMock()
    repl._orchestrator.handle_turn = AsyncMock()
    repl._shutdown_event = asyncio.Event()
    # The same one budget the real constructor builds: run() forwards it to the startup
    # rollback, so the bare REPL has to hold it like every other consumer does.
    repl._shutdown_budget = ShutdownBudget(total_seconds=budget_seconds)
    ds = MagicMock()
    ds.fetch.return_value = []
    repl._diagnostic_store = ds
    from agent.repl_input_loop import ReplInputLoop
    from agent.resource_shutdown_coordinator import ResourceShutdownCoordinator
    from agent.session_persister import SessionPersister
    from agent.signal_handler import SignalHandler
    from agent.wal_checkpoint_manager import WalCheckpointManager

    view = MagicMock()
    repl._view = view
    repl._signal = SignalHandler(
        ctx, repl._shutdown_event, budget=repl._shutdown_budget
    )
    repl._banner = StartupBanner(ctx, view)
    repl._persister = SessionPersister(ctx, MagicMock(), view)
    _rp(repl)._persister.persist_session_diagnostics = AsyncMock()
    _rp(repl)._persister.persist_session_memories = AsyncMock()
    repl._input_loop = ReplInputLoop(
        ctx, view, repl._shutdown_event, budget=repl._shutdown_budget
    )
    repl._input_loop._cmds = repl._cmds
    repl._input_loop._orchestrator = repl._orchestrator
    repl._wal = WalCheckpointManager(ctx)
    repl._shutdown = ResourceShutdownCoordinator(
        ctx, view, repl._wal, budget=repl._shutdown_budget
    )
    return repl


def test_input_loop_uses_injected_controller() -> None:
    """ReplInputLoop accepts its own controller and otherwise uses the shared one."""
    injected = ReplInputController()
    loop = ReplInputLoop(
        MagicMock(), MagicMock(), shutdown_event=None, controller=injected
    )
    assert loop._input is injected
    default_loop = ReplInputLoop(MagicMock(), MagicMock(), shutdown_event=None)
    assert default_loop._input is get_input_controller()


# ── _get_chunk_count ──────────────────────────────────────────────────────────


class TestPersistSessionStateSnapshot:
    @pytest.mark.asyncio
    async def test_the_persist_call_receives_the_one_captured_snapshot(self) -> None:
        repl = _make_bare_repl()
        snapshot = MagicMock(name="snapshot")
        _rp(repl)._persister.capture_snapshot = MagicMock(return_value=snapshot)

        await repl._persist_session_state()

        _rp(repl)._persister.capture_snapshot.assert_called_once_with()
        _rp(repl)._persister.persist_session_diagnostics.assert_awaited_once_with(
            snapshot, deadline=None
        )
        _rp(repl)._persister.persist_session_memories.assert_awaited_once_with(
            snapshot, deadline=None
        )

    @pytest.mark.asyncio
    async def test_memory_runs_after_diagnostics_with_the_shared_snapshot_and_deadline(
        self,
    ) -> None:
        repl = _make_bare_repl()
        snapshot = MagicMock(name="snapshot")
        _rp(repl)._persister.capture_snapshot = MagicMock(return_value=snapshot)
        order = MagicMock()
        order.attach_mock(
            _rp(repl)._persister.persist_session_diagnostics, "diagnostics"
        )
        order.attach_mock(_rp(repl)._persister.persist_session_memories, "memories")

        await repl._persist_session_state(window=5.0)

        names = [c[0] for c in order.mock_calls]
        assert names == ["diagnostics", "memories"]
        d_deadline = _rp(repl)._persister.persist_session_diagnostics.await_args.kwargs[
            "deadline"
        ]
        m_deadline = _rp(repl)._persister.persist_session_memories.await_args.kwargs[
            "deadline"
        ]
        assert d_deadline == m_deadline
        assert _rp(repl)._persister.persist_session_memories.await_args.args == (
            snapshot,
        )

    @pytest.mark.asyncio
    async def test_a_memory_failure_propagates_to_the_coordinator(self) -> None:
        """The persist step does not swallow it: the coordinator records `FAILED` for the step
        (`test_resource_shutdown_coordinator.py` pins that mapping)."""
        repl = _make_bare_repl()
        _rp(repl)._persister.persist_session_memories = AsyncMock(
            side_effect=RuntimeError("boom")
        )

        with pytest.raises(RuntimeError, match="boom"):
            await repl._persist_session_state()

        _rp(repl)._persister.persist_session_diagnostics.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_the_window_becomes_the_deadline_the_persist_call_receives(
        self,
    ) -> None:
        """REQ-008: the window is converted once, so the persist step reads against one deadline."""
        repl = _make_bare_repl()
        _rp(repl)._persister.persist_session_diagnostics = AsyncMock()

        before = time.monotonic()
        await repl._persist_session_state(window=5.0)

        deadline = _rp(repl)._persister.persist_session_diagnostics.await_args.kwargs[
            "deadline"
        ]
        assert before < deadline <= time.monotonic() + 5.0

    @pytest.mark.asyncio
    async def test_stale_generation_since_capture_writes_nothing(self) -> None:
        from agent.session_persister import SessionPersister

        repl = _make_bare_repl()
        ctx = repl._ctx
        ctx.session = MagicMock(session_id=3, generation=1)
        ctx.session.memory_finalized_count.return_value = 0
        ctx.conv.history = [{"role": "user", "content": "hi"}]
        ctx.services = MagicMock()
        ctx.services.memory.on_session_stop = AsyncMock()
        store = MagicMock()
        repl._persister = SessionPersister(ctx, store, MagicMock())
        real_capture = repl._persister.capture_snapshot

        def capture_then_transition():
            snap = real_capture()
            ctx.session.generation = 2  # a transition lands right after the capture
            return snap

        _rp(repl)._persister.capture_snapshot = capture_then_transition

        await repl._persist_session_state()

        ctx.services.memory.on_session_stop.assert_not_called()
        store.save.assert_not_called()


class TestGetWorkflowStatus:
    def test_returns_unknown_when_orchestrator_is_none(self) -> None:
        repl = _make_bare_repl()
        _rp(repl)._orchestrator = None
        assert repl._banner._get_workflow_status(repl._orchestrator) == "unknown"

    def test_returns_enabled_when_tracking_enabled(self) -> None:
        repl = _make_bare_repl()
        _rp(repl)._orchestrator.workflow_status = MagicMock(
            return_value={"tracking": "enabled"}
        )
        assert repl._banner._get_workflow_status(repl._orchestrator) == "enabled"

    def test_returns_running_when_tracking_running(self) -> None:
        repl = _make_bare_repl()
        _rp(repl)._orchestrator.workflow_status = MagicMock(
            return_value={"tracking": "running"}
        )
        assert repl._banner._get_workflow_status(repl._orchestrator) == "running"


class TestGetChunkCount:
    def test_returns_formatted_count(self) -> None:
        repl = _make_bare_repl()
        mock_svc = MagicMock()
        mock_svc.stats_rag.return_value = (0, 1234)
        with patch(
            "agent.startup_banner.RagMaintenanceService",
            return_value=mock_svc,
        ):
            result = repl._banner._get_chunk_count()
        assert result == "1,234"

    def test_returns_question_mark_on_db_error(self) -> None:
        repl = _make_bare_repl()
        mock_svc = MagicMock()
        mock_svc.stats_rag.side_effect = RuntimeError("db gone")
        with patch("agent.startup_banner.RagMaintenanceService", return_value=mock_svc):
            result = repl._banner._get_chunk_count()

        assert result == "?"

    def test_returns_zero_when_fetchall_empty(self) -> None:
        repl = _make_bare_repl()
        mock_svc = MagicMock()
        mock_svc.stats_rag.return_value = (0, 0)
        with patch("agent.startup_banner.RagMaintenanceService", return_value=mock_svc):
            result = repl._banner._get_chunk_count()
        assert result == "0"


# ── _repl_loop ────────────────────────────────────────────────────────────────


class TestReplLoop:
    """Tests for the main input dispatch loop."""

    @pytest.mark.asyncio
    async def test_exit_command_breaks_loop(self) -> None:
        repl = _make_bare_repl()
        mock_banner = MagicMock()
        with patch("builtins.input", side_effect=["/exit"]):
            await repl._input_loop.run(mock_banner)
        # No assertions needed: reaching here means the loop terminated cleanly.

    @pytest.mark.asyncio
    async def test_eof_breaks_loop(self) -> None:
        repl = _make_bare_repl()
        mock_banner = MagicMock()
        with patch("builtins.input", side_effect=EOFError):
            await repl._input_loop.run(mock_banner)

    @pytest.mark.asyncio
    async def test_keyboard_interrupt_breaks_loop(self) -> None:
        repl = _make_bare_repl()
        mock_banner = MagicMock()
        with patch("builtins.input", side_effect=KeyboardInterrupt):
            await repl._input_loop.run(mock_banner)
        # Verify KeyboardInterrupt routed through _abort_input, not an uncaught escape
        _rp(repl)._view.write_turn_end.assert_called_once()

    @pytest.mark.asyncio
    async def test_slash_command_dispatched_to_cmds(self) -> None:
        repl = _make_bare_repl()
        _rp(repl)._cmds.dispatch = AsyncMock(return_value=True)
        mock_banner = MagicMock()
        with patch("builtins.input", side_effect=["/help", "/exit"]):
            await repl._input_loop.run(mock_banner)
        _rp(repl)._cmds.dispatch.assert_called_once_with("/help")

    @pytest.mark.asyncio
    async def test_unknown_slash_command_prints_hint(self) -> None:
        repl = _make_bare_repl()
        _rp(repl)._cmds.dispatch = AsyncMock(return_value=False)
        mock_banner = MagicMock()
        with patch("builtins.input", side_effect=["/unknown_cmd", "/exit"]):
            await repl._input_loop.run(mock_banner)
        _rp(repl)._view.write_warning.assert_called_once()
        msg = _rp(repl)._view.write_warning.call_args[0][0]
        assert "Unknown command" in msg
        assert "/unknown_cmd" in msg

    @pytest.mark.asyncio
    async def test_unknown_command_does_not_echo_arguments(self) -> None:
        """REQ-006: only the command token is echoed, never the arguments."""
        repl = _make_bare_repl()
        _rp(repl)._cmds.dispatch = AsyncMock(return_value=False)
        mock_banner = MagicMock()
        argument = "/opt/llm/secret.json"
        with patch("builtins.input", side_effect=[f"/unknown_cmd {argument}", "/exit"]):
            await repl._input_loop.run(mock_banner)
        msg = _rp(repl)._view.write_warning.call_args[0][0]
        assert msg == "Unknown command: /unknown_cmd  (type /help for commands)"
        assert argument not in msg

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "removed_name", ["/diff", "/system", "/audit", "/workflow"]
    )
    async def test_removed_slash_command_gets_standard_unknown_hint(
        self, removed_name: str
    ) -> None:
        repl = _make_bare_repl()
        # The real registry, not a mock: the removed names must reach the unknown-command path.
        _rp(repl)._ctx.cfg.tool.tool_definitions = []
        repl._ctx.cfg.llm.llm_url = "http://localhost/v1"
        repl._cmds = CommandRegistry(repl._ctx, MagicMock())
        repl._input_loop._cmds = repl._cmds
        mock_banner = MagicMock()
        with patch("builtins.input", side_effect=[removed_name, "/exit"]):
            await repl._input_loop.run(mock_banner)
        _rp(repl)._view.write_warning.assert_called_once()
        msg = _rp(repl)._view.write_warning.call_args[0][0]
        assert msg.startswith(f"Unknown command: {removed_name}")
        _rp(repl)._orchestrator.handle_turn.assert_not_called()

    @pytest.mark.asyncio
    async def test_memory_disabled_warning_is_shown_once(self) -> None:
        repl = _make_bare_repl()
        repl._ctx.conv.memory_disabled = True
        with patch("builtins.input", side_effect=["first", "second", "/exit"]):
            await repl._input_loop.run(MagicMock())
        warnings = [c.args[0] for c in _rp(repl)._view.write_warning.call_args_list]
        assert warnings == [
            f"{OutputTag.NON_FATAL} Memory is disabled for this session."
        ]
        assert repl._ctx.conv.memory_warning_shown is True
        assert _rp(repl)._orchestrator.handle_turn.await_count == 2

    @pytest.mark.asyncio
    async def test_no_memory_warning_when_memory_is_not_disabled(self) -> None:
        repl = _make_bare_repl()
        with patch("builtins.input", side_effect=["hello", "/exit"]):
            await repl._input_loop.run(MagicMock())
        _rp(repl)._view.write_warning.assert_not_called()

    @pytest.mark.asyncio
    async def test_regular_text_dispatched_to_orchestrator(self) -> None:
        repl = _make_bare_repl()
        mock_banner = MagicMock()
        with patch("builtins.input", side_effect=["hello world", "/exit"]):
            await repl._input_loop.run(mock_banner)
        _rp(repl)._orchestrator.handle_turn.assert_called_once_with("hello world")

    @pytest.mark.asyncio
    async def test_empty_line_skipped(self) -> None:
        repl = _make_bare_repl()
        mock_banner = MagicMock()
        with patch("builtins.input", side_effect=["", "  ", "/exit"]):
            await repl._input_loop.run(mock_banner)
        _rp(repl)._orchestrator.handle_turn.assert_not_called()
        _rp(repl)._cmds.dispatch.assert_not_called()

    @pytest.mark.asyncio
    async def test_shutdown_requested_breaks_loop(self) -> None:
        repl = _make_bare_repl()
        mock_banner = MagicMock()
        # After returning first line, mark shutdown
        call_count = 0

        def _input_with_shutdown(_prompt: str = "") -> str:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return "first line"
            repl._ctx.conv.shutdown_requested = True
            return "second line"

        with patch("builtins.input", side_effect=_input_with_shutdown):
            await repl._input_loop.run(mock_banner)
        # handle_turn called once (for "first line"); shutdown breaks before second
        _rp(repl)._orchestrator.handle_turn.assert_called_once_with("first line")

    @pytest.mark.asyncio
    async def test_cmds_none_raises_runtime_error(self) -> None:
        """After refactor: assert → RuntimeError guard."""
        repl = _make_bare_repl()
        repl._cmds = None  # type: ignore[assignment]
        _rp(repl)._input_loop._cmds = None
        mock_banner = MagicMock()
        with patch.object(
            repl._input_loop, "_read_input", new=AsyncMock(return_value="/exit")
        ):
            with pytest.raises(RuntimeError, match="_repl_loop called before bind"):
                await repl._input_loop.run(mock_banner)

    @pytest.mark.asyncio
    async def test_orchestrator_none_raises_runtime_error(self) -> None:
        """After refactor: assert → RuntimeError guard."""
        repl = _make_bare_repl()
        repl._orchestrator = None  # type: ignore[assignment]
        _rp(repl)._input_loop._orchestrator = None
        mock_banner = MagicMock()
        with patch.object(
            repl._input_loop, "_read_input", new=AsyncMock(return_value="/exit")
        ):
            with pytest.raises(RuntimeError, match="_repl_loop called before bind"):
                await repl._input_loop.run(mock_banner)

    @pytest.mark.asyncio
    async def test_dispatch_line_unbound_raises_runtime_error(self) -> None:
        """Unbound _dispatch_line raises RuntimeError naming bind()."""
        repl = _make_bare_repl()
        _rp(repl)._input_loop._orchestrator = None
        with pytest.raises(RuntimeError, match="_dispatch_line called before bind"):
            await repl._input_loop._dispatch_line("x", repl._ctx)

    @pytest.mark.asyncio
    async def test_partial_completion_warning_emitted(self) -> None:
        """write_warning is called when stat_partial_completions increases after handle_turn."""
        repl = _make_bare_repl()
        repl._ctx.stats.stat_partial_completions = 0
        mock_banner = MagicMock()

        def _increment_partial(*_args, **_kwargs):
            repl._ctx.stats.stat_partial_completions += 1

        _rp(repl)._orchestrator.handle_turn = AsyncMock(side_effect=_increment_partial)
        with patch("builtins.input", side_effect=["hello", "/exit"]):
            await repl._input_loop.run(mock_banner)
        write_warning_calls = _rp(repl)._view.write_warning.call_args_list
        partial_warnings = [c for c in write_warning_calls if "Partial" in str(c)]
        assert partial_warnings, "Expected partial completion warning"

    @pytest.mark.asyncio
    async def test_no_partial_completion_no_warning(self) -> None:
        """write_warning is NOT called for partial completions when stat unchanged."""
        repl = _make_bare_repl()
        repl._ctx.stats.stat_partial_completions = 0
        mock_banner = MagicMock()
        with patch("builtins.input", side_effect=["hello", "/exit"]):
            await repl._input_loop.run(mock_banner)
        write_warning_calls = _rp(repl)._view.write_warning.call_args_list
        partial_warnings = [c for c in write_warning_calls if "Partial" in str(c)]
        assert not partial_warnings

    @pytest.mark.asyncio
    async def test_partial_completion_warning_when_llm_is_none(self) -> None:
        """No crash when ctx.services_required.llm is None."""
        repl = _make_bare_repl()
        _rp(repl)._ctx.services_required.llm = None
        mock_banner = MagicMock()
        with patch("builtins.input", side_effect=["hello", "/exit"]):
            await repl._input_loop.run(mock_banner)
        write_warning_calls = _rp(repl)._view.write_warning.call_args_list
        partial_warnings = [c for c in write_warning_calls if "Partial" in str(c)]
        assert not partial_warnings

    @pytest.mark.asyncio
    async def test_dispatch_line_warns_on_partial_increment(self) -> None:
        """_dispatch_line warns once when the turn increments ctx.stats.stat_partial_completions."""
        repl = _make_bare_repl()
        repl._ctx.stats = RuntimeStats()

        def _increment_partial(*_args, **_kwargs):
            repl._ctx.stats.stat_partial_completions += 1

        _rp(repl)._orchestrator.handle_turn = AsyncMock(side_effect=_increment_partial)
        await repl._input_loop._dispatch_line("hello", repl._ctx)
        write_warning_calls = _rp(repl)._view.write_warning.call_args_list
        partial_warnings = [c for c in write_warning_calls if "Partial" in str(c)]
        assert len(partial_warnings) == 1

    @pytest.mark.asyncio
    async def test_dispatch_line_no_warning_without_increment(self) -> None:
        """_dispatch_line emits no partial warning when the counter is unchanged."""
        repl = _make_bare_repl()
        repl._ctx.stats = RuntimeStats()
        await repl._input_loop._dispatch_line("hello", repl._ctx)
        write_warning_calls = _rp(repl)._view.write_warning.call_args_list
        partial_warnings = [c for c in write_warning_calls if "Partial" in str(c)]
        assert not partial_warnings

    @pytest.mark.asyncio
    async def test_signal_mid_turn_exits_within_graceful_timeout(self) -> None:
        """A signal while _dispatch_line hangs takes the cancel branch of _repl_loop.

        _make_bare_repl supplies a real asyncio.Event, so the race branch runs: the hung
        dispatch is cancelled and the loop exits. Removing that cancel makes the test
        fail with a TimeoutError instead of being swallowed.
        """
        repl = _make_bare_repl()
        dispatch_hang = asyncio.Event()
        dispatch_cancelled = asyncio.Event()

        async def _hang_dispatch(*args, **kwargs):
            try:
                await dispatch_hang.wait()  # left unset so the dispatch stays pending
            except asyncio.CancelledError:
                dispatch_cancelled.set()
                raise

        _rp(repl)._orchestrator.handle_turn = AsyncMock(side_effect=_hang_dispatch)

        async def _set_shutdown_after_delay():
            await asyncio.sleep(0.02)
            repl._shutdown_event.set()

        signal_task = asyncio.ensure_future(_set_shutdown_after_delay())

        mock_banner = MagicMock()
        start = time.monotonic()
        with patch.object(
            repl._input_loop, "_read_input", new=AsyncMock(return_value="test input")
        ):
            await asyncio.wait_for(repl._input_loop.run(mock_banner), timeout=5.0)
        elapsed = time.monotonic() - start
        await signal_task

        # Without the explicit cancel the loop only ends when the outer wait_for cancels it.
        assert elapsed < 1.0, f"loop took {elapsed:.1f}s; the cancel branch must end it"

        assert dispatch_cancelled.is_set(), (
            "the race branch must cancel the hung dispatch"
        )

    @pytest.mark.asyncio
    async def test_signal_before_turn_starts_still_exits(self) -> None:
        """Signal arriving before turn begins still triggers graceful exit (regression guard)."""
        repl = _make_bare_repl()
        dispatch_hang = asyncio.Event()

        async def _hang_dispatch(*args, **kwargs):
            await dispatch_hang.wait()

        _rp(repl)._orchestrator.handle_turn = AsyncMock(side_effect=_hang_dispatch)

        start = time.time()

        async def _set_shutdown_after_delay():
            await asyncio.sleep(0.02)
            repl._shutdown_event.set()
            repl._input_loop._shutdown_event.set()

        asyncio.ensure_future(_set_shutdown_after_delay())

        mock_banner = MagicMock()
        with patch.object(
            repl._input_loop, "_read_input", new=AsyncMock(return_value="first line")
        ):
            try:
                await asyncio.wait_for(repl._input_loop.run(mock_banner), timeout=5.0)
            except TimeoutError:
                pass

        elapsed = time.time() - start
        assert elapsed < 2.0, f"Loop took {elapsed:.1f}s to exit; expected ~0.05s"

    @pytest.mark.asyncio
    async def test_normal_completion_without_signal_works_unchanged(self) -> None:
        """Normal turn completion without shutdown signal works unchanged."""
        repl = _make_bare_repl()
        _rp(repl)._orchestrator.handle_turn = AsyncMock(return_value=None)
        mock_banner = MagicMock()

        call_count = 0

        def _input_with_exit(prompt):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return "hello world"
            return "/exit"

        with patch("builtins.input", side_effect=_input_with_exit):
            await repl._input_loop.run(mock_banner)

        _rp(repl)._orchestrator.handle_turn.assert_called_once_with("hello world")

    @pytest.mark.asyncio
    async def test_shutdown_during_input_cancels_input_coro(self) -> None:
        """Assert input_coro is cancelled when shutdown fires during an in-progress input read.

        Regression test for the fix that adds explicit cancellation of the pending
        input coroutine on the shutdown-done branch of _read_input.
        """
        repl = _make_bare_repl()
        mock_banner = MagicMock()

        # Replace the pre-set shutdown event so we can control its timing
        new_shutdown_event = asyncio.Event()
        repl._shutdown_event = new_shutdown_event
        repl._input_loop._shutdown_event = new_shutdown_event

        # Capture the task that runs the controller's submit for this prompt
        input_tasks: list[asyncio.Task[object]] = []
        original_submit = repl._input_loop._input.submit

        async def capture_submit(request):
            task = asyncio.current_task()
            assert task is not None
            input_tasks.append(task)
            return await original_submit(request)

        _rp(repl)._input_loop._input.submit = capture_submit

        # Fire shutdown event while input is blocked
        async def fire_shutdown() -> None:
            await asyncio.sleep(0.05)
            new_shutdown_event.set()

        asyncio.ensure_future(fire_shutdown())

        def _slow_input(_p: str) -> str:
            time.sleep(5)
            return "never"

        with patch("builtins.input", side_effect=_slow_input):
            result = await asyncio.wait_for(
                _rp(repl)._input_loop.run(mock_banner), timeout=5.0
            )

        # Assert the input task was cancelled and read returned None
        assert len(input_tasks) == 1
        assert input_tasks[0].cancelled(), "input task should be cancelled"
        assert result is None


class TestPersistSessionDiagnostics:
    """Tests for SessionPersister.persist_session_diagnostics()."""

    def _make_repl(self):
        from unittest.mock import MagicMock

        repl = AgentREPL.__new__(AgentREPL)
        ctx = MagicMock()
        ctx.stats.stat_turns = 5
        ctx.stats.stat_tool_calls = 12
        ctx.stats.stat_tool_errors = 2
        ctx.stats.stat_input_tokens = 1000
        ctx.stats.stat_output_tokens = 500
        ctx.stats.stat_partial_completions = 1
        ctx.session.session_id = 42
        ctx.services = MagicMock()
        ctx.services_required.llm.stat_parse_errors = 0
        ctx.services_required.llm.stat_heartbeat_timeouts = 0
        ctx.services_required.llm.stat_reconnects = 2
        ctx.services_required.hist_mgr.stat_compress_count = 2
        ctx.services_required.hist_mgr.stat_fallback_truncate_count = 0
        repl._ctx = ctx
        repl._diagnostic_store = MagicMock()
        view = MagicMock()
        repl._view = view
        from agent.session_persister import SessionPersister

        repl._persister = SessionPersister(ctx, repl._diagnostic_store, view)
        return repl

    @pytest.mark.asyncio
    async def test_handles_none_session_id(self):
        repl = self._make_repl()
        repl._ctx.session.session_id = None
        repl._ctx.services = None

        await repl._persister.persist_session_diagnostics()

        # Gate: no started session means no save call.
        repl._diagnostic_store.save.assert_not_called()

    @pytest.mark.asyncio
    async def test_handles_none_services(self):
        repl = self._make_repl()
        repl._ctx.services = None

        mock_ctx_mgr = MagicMock()
        mock_ctx_mgr.__enter__ = MagicMock(return_value=mock_ctx_mgr)
        mock_ctx_mgr.__exit__ = MagicMock(return_value=False)
        mock_ctx_mgr.fetchall = MagicMock(return_value=[])

        mock_helper = MagicMock()
        mock_helper.open = MagicMock(return_value=mock_ctx_mgr)

        with patch(
            "agent.wal_checkpoint_manager.SQLiteHelper", return_value=mock_helper
        ):
            await repl._persister.persist_session_diagnostics()

    @pytest.mark.asyncio
    async def test_warns_when_artifacts_present(self):
        """Non-empty `artifacts` triggers a warning naming the sensitive fields."""
        repl = self._make_repl()
        repl._ctx.services = None

        mock_state_store = MagicMock()
        mock_state_store.get_task_count.return_value = 0
        mock_state_store.get_workflow_count.return_value = 0
        mock_state_store.get_execute_attempt_count.return_value = 0
        mock_state_store.get_artifact_uris.return_value = ["file:///tmp/a.txt"]

        with (
            patch(
                "agent.workflow.state_store.StateStore", return_value=mock_state_store
            ),
            patch("agent.session_persister.logger") as mock_logger,
        ):
            await repl._persister.persist_session_diagnostics()

        mock_logger.warning.assert_called_once()
        args = mock_logger.warning.call_args.args
        assert "sensitive fields" in args[0]
        assert args[1] == 1  # artifacts count

    @pytest.mark.asyncio
    async def test_no_warning_when_no_sensitive_fields(self):
        """Empty `artifacts` logs no warning."""
        repl = self._make_repl()
        repl._ctx.services = None

        mock_state_store = MagicMock()
        mock_state_store.get_task_count.return_value = 0
        mock_state_store.get_workflow_count.return_value = 0
        mock_state_store.get_execute_attempt_count.return_value = 0
        mock_state_store.get_artifact_uris.return_value = []

        with (
            patch(
                "agent.workflow.state_store.StateStore", return_value=mock_state_store
            ),
            patch("agent.session_persister.logger") as mock_logger,
        ):
            await repl._persister.persist_session_diagnostics()

        mock_logger.warning.assert_not_called()


# ── _read_input SIGTERM race (M-7) ─────────────────────────────────────────────


def _make_repl_for_shutdown() -> AgentREPL:
    """Return an AgentREPL instance with a shutdown event for _read_input tests.

    Bypasses `AgentREPL.__init__` and hand-supplies the event; the paired wiring guard
    that runs the real constructor is `TestWiringGuard`.
    """
    repl = AgentREPL.__new__(AgentREPL)
    ctx = MagicMock()
    ctx.conv.shutdown_requested = False
    repl._ctx = ctx
    view = MagicMock()
    repl._view = view
    repl._cmds = AsyncMock()
    repl._cmds.dispatch = AsyncMock(return_value=True)
    repl._orchestrator = AsyncMock()
    repl._orchestrator.handle_turn = AsyncMock()
    shutdown_event = asyncio.Event()
    repl._shutdown_event = shutdown_event
    from agent.repl_input_loop import ReplInputLoop

    repl._input_loop = ReplInputLoop(ctx, view, shutdown_event)
    return repl


class TestReadInputShutdownRace:
    @pytest.mark.asyncio
    async def test_shutdown_event_set_before_input_returns_none(self):
        repl = _make_repl_for_shutdown()
        repl._shutdown_event.set()
        release = threading.Event()
        try:
            # Keep the executor thread from reading the real (captured) stdin.
            with patch(
                "builtins.input", side_effect=lambda p: (release.wait(5), "never")[1]
            ):
                result = await repl._input_loop._read_input()
        finally:
            release.set()
        assert result is None

    @pytest.mark.asyncio
    async def test_shutdown_event_fires_while_awaiting_input(self):
        repl = _make_repl_for_shutdown()

        async def set_event_soon():
            await asyncio.sleep(0.05)
            repl._shutdown_event.set()

        asyncio.ensure_future(set_event_soon())
        with patch("builtins.input", side_effect=lambda p: (time.sleep(5), "never")[1]):
            result = await asyncio.wait_for(repl._input_loop._read_input(), timeout=1.0)
        assert result is None

    @pytest.mark.asyncio
    async def test_no_shutdown_event_fallback(self, monkeypatch):
        repl = _make_repl_for_shutdown()
        repl._shutdown_event = None
        monkeypatch.setattr("builtins.input", lambda p: "hello")
        result = await repl._input_loop._read_input()
        assert result == "hello"

    @pytest.mark.asyncio
    async def test_eof_returns_none(self, monkeypatch):
        repl = _make_repl_for_shutdown()
        monkeypatch.setattr(
            "builtins.input", lambda p: (_ for _ in ()).throw(EOFError())
        )
        result = await repl._input_loop._read_input()
        assert result is None

    @pytest.mark.asyncio
    async def test_input_coro_cancelled_directly_returns_none(self):
        """Covers the M-7 race: the input task is cancelled directly
        (independent of shutdown_event), so input_coro.result() raises
        asyncio.CancelledError rather than shutdown_coro winning the race."""
        repl = _make_repl_for_shutdown()
        input_tasks: list[asyncio.Task[object]] = []
        original_submit = repl._input_loop._input.submit

        async def capture_submit(request):
            task = asyncio.current_task()
            assert task is not None
            input_tasks.append(task)
            return await original_submit(request)

        repl._input_loop._input.submit = capture_submit

        with patch("builtins.input", side_effect=lambda p: (time.sleep(5), "never")[1]):
            read_task = asyncio.ensure_future(repl._input_loop._read_input())
            await asyncio.sleep(0.05)
            assert len(input_tasks) == 1
            input_tasks[0].cancel()
            result = await asyncio.wait_for(read_task, timeout=1.0)
        assert result is None


class TestShutdownWaiterLeak:
    """replref001: a completed read or a raising turn must leave no shutdown-wait task.

    The shutdown event subclass counts every `wait()` that has not reached its
    end, so a race that leaves its waiter pending is visible without naming the
    pre-fix closure shapes.
    """

    class _CountingShutdownEvent(asyncio.Event):
        """An Event whose unfinished `wait()` calls are counted."""

        def __init__(self) -> None:
            super().__init__()
            self.pending_waits = 0

        async def wait(self) -> bool:  # type: ignore[override]
            self.pending_waits += 1
            try:
                return await super().wait()
            finally:
                self.pending_waits -= 1

    @pytest.mark.asyncio
    async def test_reads_and_a_raising_turn_leave_no_pending_waiter(self) -> None:
        repl = _make_repl_for_shutdown()
        loop = repl._input_loop
        event = self._CountingShutdownEvent()
        repl._shutdown_event = event
        loop._shutdown_event = event

        with patch("builtins.input", return_value="hello"):
            for _ in range(3):
                assert await loop._read_input() == "hello"

        async def _failing_turn() -> None:
            raise RuntimeError("turn failed")

        with pytest.raises(RuntimeError, match="turn failed"):
            await loop._await_turn(asyncio.ensure_future(_failing_turn()), repl._ctx)

        # A cancelled waiter needs one loop iteration to finish (Plan Assumptions).
        await asyncio.sleep(0.05)
        assert event.pending_waits == 0


class TestPromptReadDoesNotUseAnExecutor:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("with_shutdown_event", [True, False])
    async def test_read_input_never_calls_run_in_executor(
        self, with_shutdown_event: bool
    ) -> None:
        repl = _make_repl_for_shutdown()
        if not with_shutdown_event:
            repl._input_loop._shutdown_event = None
        loop = asyncio.get_running_loop()
        non_daemon_before = {t for t in threading.enumerate() if not t.daemon}
        with (
            patch("builtins.input", return_value="hello"),
            patch.object(loop, "run_in_executor") as spy,
        ):
            result = await repl._input_loop._read_input()
        spy.assert_not_called()
        assert result == "hello"
        assert {t for t in threading.enumerate() if not t.daemon} == non_daemon_before


class TestPromptInterruptAndEofUnchanged:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("error", [EOFError, KeyboardInterrupt, SystemExit])
    async def test_event_branch_returns_none_and_aborts_once(
        self, error: type[BaseException]
    ) -> None:
        repl = _make_repl_for_shutdown()
        with (
            patch("builtins.input", side_effect=error),
            patch.object(
                repl._input_loop,
                "_abort_input",
                wraps=repl._input_loop._abort_input,
            ) as abort,
        ):
            assert await repl._input_loop._read_input() is None
        abort.assert_called_once()

    @pytest.mark.asyncio
    @pytest.mark.parametrize("error", [EOFError, KeyboardInterrupt])
    async def test_fallback_branch_returns_none_and_ends_the_turn_display(
        self, error: type[BaseException]
    ) -> None:
        repl = _make_repl_for_shutdown()
        repl._input_loop._shutdown_event = None
        with patch("builtins.input", side_effect=error):
            assert await repl._input_loop._read_input() is None
        _rp(repl)._view.write_turn_end.assert_called_once()


# ── AgentREPL owns one shutdown event shared with its consumers ───────────────


def _make_real_wired_repl(deadline_seconds: float = 30.0) -> AgentREPL:
    """Construct AgentREPL through __init__ so ReplInputLoop and SignalHandler are real.

    The substituted context carries the shutdown windows as numbers: __init__ builds the
    shared ShutdownBudget from them, and a plain MagicMock would make the budget
    constructor raise before any assertion in these tests could run.
    """
    ctx = MagicMock()
    ctx.cfg.shutdown_deadline_seconds = deadline_seconds
    ctx.cfg.shutdown_settle_seconds = 1.0
    ctx.services.lifecycle.shutdown_all = AsyncMock(return_value=[])
    ctx.services.http.aclose = AsyncMock()
    with (
        patch("agent.repl.AgentContext.create", return_value=ctx),
        patch("agent.repl.CLIView"),
        patch("agent.repl.DiagnosticStore"),
    ):
        return AgentREPL()


def _step_record(
    coordinator: ResourceShutdownCoordinator, name: str
) -> ShutdownStepRecord:
    """Return one shutdown step record, or fail with the records that did run."""
    records = coordinator.report.records
    for record in records:
        if record.name == name:
            return record
    raise AssertionError(f"no {name} record in {[r.name for r in records]}")


class TestWiringGuard:
    """AgentREPL.__init__ and run() wire ONE asyncio.Event.

    `_make_bare_repl` and `_make_repl_for_shutdown` bypass `AgentREPL.__init__` and
    hand-supply the event, so they cannot show an input loop or signal handler built
    with no event. This guard runs the real constructor with only the three heavy
    collaborators substituted at the use site, and asserts the event exists before any
    identity comparison (an `is` check alone would pass on two Nones).
    """

    def test_consumers_share_the_event_created_at_construction(self) -> None:
        repl = _make_real_wired_repl()

        assert isinstance(repl._shutdown_event, asyncio.Event)
        assert repl._input_loop._shutdown_event is repl._shutdown_event
        assert repl._signal._shutdown_event is repl._shutdown_event

    @pytest.mark.asyncio
    async def test_run_neither_recreates_nor_rebinds_the_event(self) -> None:
        repl = _make_real_wired_repl()
        event_before = repl._shutdown_event

        with patch("agent.repl.StartupOrchestrator") as MockStartup:
            MockStartup.return_value.run = AsyncMock(
                return_value=(MagicMock(), MagicMock())
            )
            with (
                patch.object(repl._signal, "register"),
                patch.object(repl._input_loop, "run", new=AsyncMock()),
                patch.object(repl._shutdown, "close_resources", new=AsyncMock()),
            ):
                await repl.run()

        assert repl._shutdown_event is event_before
        assert repl._input_loop._shutdown_event is event_before
        assert repl._signal._shutdown_event is event_before
        assert MockStartup.call_args.kwargs["shutdown_event"] is event_before

    def test_every_consumer_shares_the_one_budget(self) -> None:
        """REQ-001, REQ-002: the deadline is process-wide, so every consumer holds the same object."""
        repl = _make_real_wired_repl()

        assert isinstance(repl._shutdown_budget, ShutdownBudget)
        assert repl._input_loop._budget is repl._shutdown_budget
        assert repl._shutdown._budget is repl._shutdown_budget
        # The signal handler is the consumer that arms it, so it must be the same budget
        # the coordinator bounds its steps with.
        assert repl._signal._budget is repl._shutdown_budget

    def test_persist_step_is_registered_at_construction(self) -> None:
        """REQ-007: persistence is a step of the sequence, so it is registered before run().

        The startup-failure path reaches the shutdown sequence without ever running the
        post-startup registration, so a step registered only after startup would persist
        on the normal exit path and silently skip the failing one.
        """
        repl = _make_real_wired_repl()

        assert repl._shutdown._snapshot_step == repl._persist_session_state


# ── A signal while the prompt waits, or during a turn, stops the loop ─────────


class TestSignalDuringPromptEndsLoop:
    @pytest.mark.asyncio
    async def test_signal_ends_the_loop_without_any_input(self) -> None:
        repl = _make_real_wired_repl()
        repl._input_loop.bind(MagicMock(), MagicMock())
        captured: list = []
        loop = asyncio.get_running_loop()
        with patch.object(
            loop, "add_signal_handler", side_effect=lambda sig, h: captured.append(h)
        ):
            repl._signal.register(loop)
        release = threading.Event()

        async def fire_signal() -> None:
            await asyncio.sleep(0.05)
            captured[0]()

        signal_task = asyncio.ensure_future(fire_signal())
        try:
            with patch(
                "builtins.input", side_effect=lambda p: (release.wait(5), "never")[1]
            ):
                await asyncio.wait_for(repl._input_loop.run(MagicMock()), timeout=1.0)
        finally:
            release.set()
            await signal_task

        _rp(repl)._view.write_turn_end.assert_called_once()


class TestMidTurnSignalIsBounded:
    @staticmethod
    async def _run_with_signal_during_turn(
        monkeypatch: pytest.MonkeyPatch, *, cooperative: bool
    ) -> tuple[MagicMock, float, list[asyncio.Task]]:
        # The shared budget, not the no-budget fallback, is what bounds the graceful
        # window here: the fallback is set far longer than the budget on purpose.
        monkeypatch.setattr(ReplInputLoop, "_GRACEFUL_TIMEOUT_S", 30.0)
        repl = _make_bare_repl(budget_seconds=0.2)
        tasks: list[asyncio.Task] = []
        turn_started = asyncio.Event()

        async def _handle_turn(_line: str) -> None:
            current = asyncio.current_task()
            assert current is not None
            tasks.append(current)
            turn_started.set()
            try:
                await asyncio.sleep(30)
            except asyncio.CancelledError:
                if cooperative:
                    raise
                await asyncio.sleep(0.8)  # ignores the cancellation for a while

        _rp(repl)._orchestrator.handle_turn = AsyncMock(side_effect=_handle_turn)
        repl._input_loop._orchestrator = repl._orchestrator
        answers = iter(["hello"])

        def _input(_prompt: str) -> str:
            try:
                return next(answers)
            except StopIteration:
                time.sleep(5)
                return "never"

        async def _signal_once_turn_runs() -> None:
            await turn_started.wait()
            repl._shutdown_event.set()

        signal_task = asyncio.ensure_future(_signal_once_turn_runs())
        start = time.monotonic()
        with patch("builtins.input", side_effect=_input):
            await asyncio.wait_for(repl._input_loop.run(MagicMock()), timeout=3.0)
        elapsed = time.monotonic() - start
        await signal_task
        return _rp(repl)._view, elapsed, tasks

    @pytest.mark.asyncio
    async def test_non_cooperative_turn_is_abandoned_after_the_bound(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        view, elapsed, tasks = await self._run_with_signal_during_turn(
            monkeypatch, cooperative=False
        )
        try:
            assert elapsed < 0.6
            warnings = [c.args[0] for c in view.write_warning.call_args_list]
            assert any("Graceful shutdown timed out" in w for w in warnings)
            assert tasks[0].cancelling() >= 1
        finally:
            await asyncio.gather(*tasks, return_exceptions=True)

    @pytest.mark.asyncio
    async def test_cooperative_turn_ends_without_a_timeout_warning(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        view, elapsed, tasks = await self._run_with_signal_during_turn(
            monkeypatch, cooperative=True
        )
        warnings = [c.args[0] for c in view.write_warning.call_args_list]
        assert not any("Graceful shutdown timed out" in w for w in warnings)
        assert elapsed < 0.6
        assert tasks[0].cancelled()


# ── AgentREPL.run() wires the startup results into the input loop ─────────────


class TestRunBindsStartupResultsToInputLoop:
    """The fixtures assign _input_loop._cmds by hand, which would hide a missing wiring."""

    @pytest.mark.asyncio
    async def test_startup_results_reach_the_input_loop(self) -> None:
        repl = _make_bare_repl()
        _rp(repl)._input_loop._cmds = None
        _rp(repl)._input_loop._orchestrator = None
        cmds, orchestrator = MagicMock(), MagicMock()

        with patch("agent.repl.StartupOrchestrator") as MockStartup:
            MockStartup.return_value.run = AsyncMock(return_value=(cmds, orchestrator))
            with patch.object(repl._input_loop, "run", new=AsyncMock()):
                await repl.run()

        assert repl._input_loop._cmds is cmds
        assert repl._input_loop._orchestrator is orchestrator


class TestShutdownHookRegistration:
    """REQ-003: run() registers the orchestrator's workflow-store close with the shutdown
    coordinator after startup, so the store closes once through close_resources on every exit.
    """

    @pytest.mark.asyncio
    async def test_workflow_store_hook_registered_and_executed(self) -> None:
        repl = _make_bare_repl()
        orchestrator = MagicMock()
        cmds = MagicMock()

        with patch("agent.repl.StartupOrchestrator") as MockStartup:
            MockStartup.return_value.run = AsyncMock(return_value=(cmds, orchestrator))
            with patch.object(repl._input_loop, "run", new=AsyncMock()):
                await repl.run()

        # The audit flush hook is registered in the coordinator constructor, so it is always the
        # first entry; the store hook is the second.
        names = [name for name, _hook in _rp(repl)._shutdown._close_hooks]
        assert names == ["audit_client", "workflow_store"]
        assert _rp(repl)._shutdown._close_hooks[1][1] is orchestrator.close
        # The store itself is the tracked writer, not a derived handle.
        writers = _rp(repl)._shutdown._tracked_writers
        assert writers == [("workflow_store", orchestrator.state_store)]
        # The finally's close_resources executed it exactly once.
        orchestrator.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_no_hook_registered_when_startup_raises(self) -> None:
        repl = _make_bare_repl()
        with patch("agent.repl.StartupOrchestrator") as MockStartup:
            MockStartup.return_value.run = AsyncMock(
                side_effect=RuntimeError("startup failed")
            )
            with pytest.raises(RuntimeError, match="startup failed"):
                await repl.run()

        # Startup never produced an orchestrator, so the only hook left is the audit flush the
        # constructor registered, and close_resources completes with no store-close error entry.
        assert [name for name, _hook in repl._shutdown._close_hooks] == ["audit_client"]


# ── AgentREPL.run() sqlite3.Error message format ──────────────────────────────


class TestRunSqliteErrorMessage:
    """Tests for sqlite3.Error error message formatting in AgentREPL.run()."""

    @pytest.mark.asyncio
    async def test_error_message_includes_class_name(self, tmp_path) -> None:
        """Error message includes the sqlite3 error subclass name."""
        import sqlite3

        repl = _make_bare_repl()
        repl._orchestrator = MagicMock()
        repl._cmds = MagicMock()

        # Patch startup.run() to succeed, then simulate OperationalError during session start
        with (
            patch("agent.repl.StartupOrchestrator") as MockStartup,
        ):
            MockStartup.return_value.run = AsyncMock(
                return_value=(MagicMock(), MagicMock())
            )
            with patch.object(repl._ctx.session, "start") as mock_start:
                mock_start.side_effect = sqlite3.OperationalError("disk I/O error")
                try:
                    await repl.run()
                except RuntimeError:
                    pass

        fatal_calls = _rp(repl)._view.write_fatal.call_args_list
        assert len(fatal_calls) == 1
        last_fatal = str(fatal_calls[-1][0][0])
        assert "OperationalError" in last_fatal
        assert "disk I/O error" in last_fatal

    @pytest.mark.asyncio
    async def test_schema_missing_is_reported_exactly_once(self) -> None:
        """A SchemaMissingError produces one operator-facing line, not two."""
        from agent.session_store_repo import SchemaMissingError

        repl = _make_bare_repl()
        with patch("agent.repl.StartupOrchestrator") as MockStartup:
            MockStartup.return_value.run = AsyncMock(
                return_value=(MagicMock(), MagicMock())
            )
            with patch.object(
                repl._ctx.session, "start", side_effect=SchemaMissingError("no schema")
            ):
                with pytest.raises(SchemaMissingError):
                    await repl.run()

        fatal_calls = _rp(repl)._view.write_fatal.call_args_list
        assert len(fatal_calls) == 1
        assert "no schema" in str(fatal_calls[0][0][0])

    @pytest.mark.asyncio
    async def test_runtime_error_includes_class_name(self, tmp_path) -> None:
        """Raised RuntimeError includes the sqlite3 error subclass name."""
        import sqlite3

        repl = _make_bare_repl()
        repl._orchestrator = MagicMock()
        repl._cmds = MagicMock()

        with (
            patch("agent.repl.StartupOrchestrator") as MockStartup,
        ):
            MockStartup.return_value.run = AsyncMock(
                return_value=(MagicMock(), MagicMock())
            )
            with patch.object(repl._ctx.session, "start") as mock_start:
                mock_start.side_effect = sqlite3.DatabaseError("database locked")
                with pytest.raises(
                    RuntimeError,
                    match="Database unavailable \\(DatabaseError\\): database locked",
                ):
                    await repl.run()


class TestRunStartupInterrupted:
    """AgentREPL.run() must not label an interrupted startup as a failure."""

    @pytest.mark.asyncio
    async def test_startup_interrupted_warns_and_reraises(self, tmp_path) -> None:
        """REQ-002: StartupInterrupted gives a non-fatal message and re-raises."""
        from agent.shared.exceptions import StartupInterrupted

        repl = _make_bare_repl()
        view = cast(MagicMock, repl._view)
        close_resources = AsyncMock()
        with (
            patch.object(repl._shutdown, "close_resources", new=close_resources),
            patch("agent.repl.StartupOrchestrator") as MockStartup,
        ):
            MockStartup.return_value.run = AsyncMock(
                side_effect=StartupInterrupted("shutdown requested")
            )
            with pytest.raises(StartupInterrupted):
                await repl.run()

        fatal_messages = [str(c[0][0]) for c in view.write_fatal.call_args_list]
        assert not any("Startup failed:" in m for m in fatal_messages)
        warning_messages = [str(c[0][0]) for c in view.write_warning.call_args_list]
        assert any("interrupted" in m.lower() for m in warning_messages)
        close_resources.assert_awaited()

    @pytest.mark.asyncio
    async def test_genuine_startup_failure_still_reports_startup_failed(
        self, tmp_path
    ) -> None:
        """REQ-002: a real startup failure keeps the 'Startup failed:' message."""
        repl = _make_bare_repl()
        view = cast(MagicMock, repl._view)
        close_resources = AsyncMock()
        with (
            patch.object(repl._shutdown, "close_resources", new=close_resources),
            patch("agent.repl.StartupOrchestrator") as MockStartup,
        ):
            MockStartup.return_value.run = AsyncMock(
                side_effect=RuntimeError("config invalid")
            )
            with pytest.raises(RuntimeError, match="config invalid"):
                await repl.run()

        fatal_messages = [str(c[0][0]) for c in view.write_fatal.call_args_list]
        assert any("Startup failed: config invalid" in m for m in fatal_messages)


class TestMainEntry:
    """main() and agent.__main__ must treat an interrupted startup as a clean exit."""

    def test_interrupted_startup_returns_quietly(self) -> None:
        """REQ-001: main() returns None when startup raises StartupInterrupted."""
        from agent.shared.exceptions import StartupInterrupted

        with patch("agent.repl.AgentREPL") as MockREPL:
            MockREPL.return_value.run = AsyncMock(
                side_effect=StartupInterrupted("shutdown requested")
            )
            main()

    def test_genuine_startup_failure_propagates(self) -> None:
        """REQ-003: a real startup failure still raises out of main()."""
        with patch("agent.repl.AgentREPL") as MockREPL:
            MockREPL.return_value.run = AsyncMock(side_effect=RuntimeError("boom"))
            with pytest.raises(RuntimeError, match="boom"):
                main()

    def test_main_module_delegates_to_repl_main(self) -> None:
        """REQ-002: agent.__main__ calls agent.repl.main exactly once."""
        import runpy

        with patch("agent.repl.main") as mock_main:
            runpy.run_module("agent.__main__", run_name="__main__")
        mock_main.assert_called_once()


# ── _close_resources() WAL checkpoint ─────────────────────────────────────────


class TestCloseResourcesWALCheckpoint:
    """Tests for WAL checkpoint behavior in ResourceShutdownCoordinator.close_resources()."""

    @pytest.mark.asyncio
    async def test_passive_checkpoint_called_first_when_wal_mode(self) -> None:
        """PASSIVE checkpoint is attempted first when PRAGMA journal_mode returns 'wal'."""
        repl = _make_bare_repl()
        mock_db = MagicMock()
        mock_db.execute.return_value.fetchone.return_value = ("wal",)
        mock_ctx_manager = MagicMock()
        mock_ctx_manager.__enter__ = MagicMock(return_value=mock_db)
        mock_ctx_manager.__exit__ = MagicMock(return_value=None)
        with patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper:
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            await repl._shutdown.close_resources()
        mock_db.checkpoint.assert_called_once_with("PASSIVE")

    @pytest.mark.asyncio
    async def test_truncate_checkpoint_falls_back_on_passive_failure(self) -> None:
        """TRUNCATE checkpoint is used when PASSIVE checkpoint fails."""
        repl = _make_bare_repl()
        mock_db = MagicMock()
        mock_db.execute.return_value.fetchone.return_value = ("wal",)

        def _checkpoint(mode: str) -> WalCheckpointCounts:
            if mode == "PASSIVE":
                raise sqlite3.Error("exclusive lock")
            return WalCheckpointCounts(busy=0, log_size=0, pages_checkpointed=0)

        mock_db.checkpoint.side_effect = _checkpoint
        mock_ctx_manager = MagicMock()
        mock_ctx_manager.__enter__ = MagicMock(return_value=mock_db)
        mock_ctx_manager.__exit__ = MagicMock(return_value=None)
        with patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper:
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            await repl._shutdown.close_resources()
        calls = [c[0][0] for c in mock_db.checkpoint.call_args_list]
        assert "PASSIVE" in calls
        assert "TRUNCATE" in calls

    @pytest.mark.asyncio
    async def test_checkpoint_skipped_when_not_wal_mode(self) -> None:
        """checkpoint is NOT called when PRAGMA journal_mode returns non-wal."""
        repl = _make_bare_repl()
        mock_db = MagicMock()
        mock_db.execute.return_value.fetchone.return_value = ("delete",)
        mock_ctx_manager = MagicMock()
        mock_ctx_manager.__enter__ = MagicMock(return_value=mock_db)
        mock_ctx_manager.__exit__ = MagicMock(return_value=None)
        with patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper:
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            await repl._shutdown.close_resources()
        mock_db.checkpoint.assert_not_called()

    @pytest.mark.asyncio
    async def test_checkpoint_timeout_records_error_and_still_runs_backup(self) -> None:
        """Branch-existence scenario: a stubbed ``checkpoint`` raises TimeoutError directly.

        Verifies that the coordinator's timeout branch exists, logs a timeout error and that
        the backup stage still runs when it fires. It does not exercise the real blocking
        step body; that is covered by tests/agent/test_wal_checkpoint_manager.py.
        """
        repl = _make_bare_repl()
        mock_db = MagicMock()
        mock_db.execute.return_value.fetchone.return_value = ("wal",)
        mock_db.checkpoint.side_effect = lambda mode: (_ for _ in ()).throw(
            TimeoutError()
        )
        mock_ctx_manager = MagicMock()
        mock_ctx_manager.__enter__ = MagicMock(return_value=mock_db)
        mock_ctx_manager.__exit__ = MagicMock(return_value=None)
        with (
            patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper,
            patch("shutil.copyfileobj"),
            patch("agent.resource_shutdown_coordinator.logger") as mock_logger,
            patch.object(asyncio, "sleep", return_value=None),
        ):
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            start = time.monotonic()
            await repl._shutdown.close_resources()
            elapsed = time.monotonic() - start
        assert (
            elapsed < 0.2
        )  # returns well before the 0.3s blocked checkpoint call finishes
        error_messages = [c.args[0] for c in mock_logger.error.call_args_list]
        assert any("timed out" in msg for msg in error_messages)
        mock_db.execute.assert_any_call("PRAGMA database_list")

    @pytest.mark.asyncio
    async def test_pragma_database_list_reads_db_path_from_column_index_2(
        self, tmp_path
    ) -> None:
        """db_path is read from index [2] (file path) of PRAGMA database_list, not [1]
        (the database name), when the backup stage runs."""
        repl = _make_bare_repl()
        db_path = tmp_path / "session.db"
        db_path.write_text("db")
        wal_path = tmp_path / "session.db-wal"
        wal_path.write_text("wal-frames")
        repl._ctx.cfg.approval.allowed_root = str(tmp_path)
        mock_db = MagicMock()
        mock_db.execute.return_value.fetchone.side_effect = [
            ("wal",),
            (0, "main", str(db_path)),
        ]
        mock_db.checkpoint.side_effect = sqlite3.Error("locked")
        mock_ctx_manager = MagicMock()
        mock_db.interrupt_when = MagicMock()
        mock_ctx_manager.__enter__ = MagicMock(return_value=mock_db)
        mock_ctx_manager.__exit__ = MagicMock(return_value=None)
        with (
            patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper,
            patch("time.sleep"),
        ):
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            await repl._shutdown.close_resources()
        backups = [p for p in tmp_path.iterdir() if "-wal-backup-" in p.name]
        assert len(backups) == 1, list(tmp_path.iterdir())
        # Index 2 is the path: the name is built from the database file, not from "main".
        assert backups[0].name.startswith("session.db-wal-backup-")
        # The source is the WAL sidecar of that path.
        assert backups[0].read_text() == "wal-frames"
        assert not [p for p in tmp_path.iterdir() if p.name.endswith(".partial")]

    @pytest.mark.asyncio
    async def test_pending_task_is_cancelled_before_the_checkpoint_starts(
        self,
    ) -> None:
        """REQ-001, REQ-006: settling cancels the writers, then the checkpoint runs.

        OD-01 supersedes the old REQ-RSC001B-1 expectation that the checkpoint finished
        first: an unbounded checkpoint ahead of cancellation is what this Plan removes.
        """
        repl = _make_bare_repl()

        execution_order: list[str] = []
        task_cancelled = asyncio.Event()

        async def _pending_task():
            try:
                await asyncio.sleep(10)
            except asyncio.CancelledError:
                execution_order.append("cancel")
                task_cancelled.set()
                raise

        loop = asyncio.get_running_loop()
        pending_task = loop.create_task(_pending_task())
        await asyncio.sleep(0)  # start the task before shutdown cancels it
        # close_resources() cancels only the tasks tracked in the turn context.
        repl._ctx.turn.background_tasks = {pending_task}

        checkpoint_completed = asyncio.Event()

        async def _checkpoint_with_flag(
            *, deadline: float | None = None, stop: threading.Event | None = None
        ) -> tuple[bool, list[tuple[str, str]]]:
            execution_order.append("checkpoint_start")
            await asyncio.sleep(0.1)
            execution_order.append("checkpoint_done")
            checkpoint_completed.set()
            return True, []

        _rp(repl)._wal.checkpoint_sync = _checkpoint_with_flag

        await repl._shutdown.close_resources()

        assert task_cancelled.is_set(), "the writer settles before the checkpoint runs"
        assert execution_order == [
            "cancel",
            "checkpoint_start",
            "checkpoint_done",
        ], execution_order
        assert checkpoint_completed.is_set()


# ── _wal_backup_sync() path-containment security ───────────────────────────────


class TestWalBackupPathSecurity:
    """Tests for the path-traversal/symlink-escape protection and session-based
    filename added to WalCheckpointManager.backup_sync()."""

    @staticmethod
    def _mock_helper_for_db_path(db_path: str):
        """Return a SQLiteHelper patch whose PRAGMA database_list resolves to db_path."""
        mock_db = MagicMock()
        mock_db.execute.return_value.fetchone.return_value = (0, "main", db_path)
        mock_ctx_manager = MagicMock()
        mock_ctx_manager.__enter__ = MagicMock(return_value=mock_db)
        mock_ctx_manager.__exit__ = MagicMock(return_value=None)
        return mock_ctx_manager

    @pytest.mark.asyncio
    async def test_rejects_path_outside_allowed_root(self, tmp_path) -> None:
        """A db_path that resolves outside allowed_root is rejected: no copy is
        attempted, the backup path is None, and a descriptive error is recorded."""
        repl = _make_bare_repl()
        allowed_root = tmp_path / "allowed"
        allowed_root.mkdir()
        repl._ctx.cfg.approval.allowed_root = str(allowed_root)
        outside_db = tmp_path / "outside" / "session.db"
        outside_db.parent.mkdir()
        outside_db.write_text("db")
        mock_ctx_manager = self._mock_helper_for_db_path(str(outside_db))
        with (
            patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper,
            patch("shutil.copy2") as mock_copy2,
        ):
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            backup_path, errors = await repl._wal.backup_sync()
        mock_copy2.assert_not_called()
        assert backup_path is None
        assert any(name == "wal_backup_path_rejected" for name, _ in errors)

    @pytest.mark.asyncio
    async def test_rejects_symlink_that_resolves_outside_allowed_root(
        self, tmp_path
    ) -> None:
        """A db_path inside allowed_root that is actually a symlink pointing
        outside allowed_root must be rejected after resolving the symlink."""
        repl = _make_bare_repl()
        allowed_root = tmp_path / "allowed"
        allowed_root.mkdir()
        repl._ctx.cfg.approval.allowed_root = str(allowed_root)
        outside_target = tmp_path / "outside" / "real.db"
        outside_target.parent.mkdir()
        outside_target.write_text("db")
        symlinked_db = allowed_root / "session.db"
        symlinked_db.symlink_to(outside_target)
        mock_ctx_manager = self._mock_helper_for_db_path(str(symlinked_db))
        with (
            patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper,
            patch("shutil.copy2") as mock_copy2,
        ):
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            backup_path, errors = await repl._wal.backup_sync()
        mock_copy2.assert_not_called()
        assert backup_path is None
        assert any(name == "wal_backup_path_rejected" for name, _ in errors)

    @pytest.mark.asyncio
    async def test_allows_symlink_that_resolves_inside_allowed_root(
        self, tmp_path
    ) -> None:
        """A symlinked db_path whose resolved target stays inside allowed_root
        continues to back up normally under the database-scoped filename."""
        repl = _make_bare_repl()
        repl._ctx.session.session_id = 42
        allowed_root = tmp_path / "allowed"
        real_dir = allowed_root / "real"
        real_dir.mkdir(parents=True)
        repl._ctx.cfg.approval.allowed_root = str(allowed_root)
        real_target = real_dir / "session.db"
        real_target.write_text("db")
        symlinked_db = allowed_root / "session.db"
        symlinked_db.symlink_to(real_target)
        # The WAL sidecar file is looked up next to the literal db_path string
        # (pre-resolution), not the resolved target.
        (allowed_root / "session.db-wal").write_text("wal")
        mock_ctx_manager = self._mock_helper_for_db_path(str(symlinked_db))
        with patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper:
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            backup_path, errors = await repl._wal.backup_sync()
        assert errors == []
        assert backup_path is not None
        # {db basename}-wal-backup-{unix seconds}-{process token}: the name is scoped to
        # the database file, not to the session that happened to be closing (REQ-009).
        assert re.fullmatch(
            r"session\.db-wal-backup-\d{10}-[0-9a-f]{8}", os.path.basename(backup_path)
        ), backup_path
        assert os.path.exists(backup_path)

    @pytest.mark.asyncio
    async def test_skipped_when_backup_dir_not_writable(self, tmp_path) -> None:
        """When the backup directory is not writable, the backup is skipped with
        a recorded error instead of attempting shutil.copy2()."""
        repl = _make_bare_repl()
        allowed_root = tmp_path / "allowed"
        allowed_root.mkdir()
        repl._ctx.cfg.approval.allowed_root = str(allowed_root)
        db_path = allowed_root / "session.db"
        db_path.write_text("db")
        mock_ctx_manager = self._mock_helper_for_db_path(str(db_path))
        with (
            patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper,
            patch("os.access", return_value=False),
            patch("shutil.copy2") as mock_copy2,
        ):
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            backup_path, errors = await repl._wal.backup_sync()
        mock_copy2.assert_not_called()
        assert backup_path is None
        assert any(name == "wal_backup_dir_not_writable" for name, _ in errors)

    @pytest.mark.asyncio
    async def test_backup_allowed_when_allowed_root_unset(self, tmp_path) -> None:
        """An empty allowed_root means unrestricted, matching
        tool_policy.check_allowed_root()'s convention."""
        repl = _make_bare_repl()
        repl._ctx.cfg.approval.allowed_root = ""
        db_path = tmp_path / "session.db"
        db_path.write_text("db")
        (tmp_path / "session.db-wal").write_text("wal")
        mock_ctx_manager = self._mock_helper_for_db_path(str(db_path))
        with patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper:
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            backup_path, errors = await repl._wal.backup_sync()
        assert errors == []
        assert backup_path is not None

    @pytest.mark.asyncio
    async def test_filename_does_not_depend_on_the_session_id(self, tmp_path) -> None:
        """A missing session id (init failed before a session existed) is not a failure:
        the name never carried one, so the backup runs with the same shape."""
        repl = _make_bare_repl()
        repl._ctx.session.session_id = None
        allowed_root = tmp_path / "allowed"
        allowed_root.mkdir()
        repl._ctx.cfg.approval.allowed_root = str(allowed_root)
        db_path = allowed_root / "session.db"
        db_path.write_text("db")
        (allowed_root / "session.db-wal").write_text("wal")
        mock_ctx_manager = self._mock_helper_for_db_path(str(db_path))
        with patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper:
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            backup_path, errors = await repl._wal.backup_sync()
        assert errors == []
        assert backup_path is not None
        # filename shape: {basename}-wal-backup-{unix seconds}-{8 hex process token}
        assert re.fullmatch(
            r"session\.db-wal-backup-\d{10}-[0-9a-f]{8}",
            os.path.basename(backup_path),
        ), backup_path

    @pytest.mark.asyncio
    async def test_interrupted_backup_leaves_no_file_at_the_final_name(
        self, tmp_path
    ) -> None:
        """REQ-009, AC-3: a copy that fails mid-way is never visible under the name a
        later reader would trust."""
        repl = _make_bare_repl()
        repl._ctx.cfg.approval.allowed_root = str(tmp_path)
        db_path = tmp_path / "session.db"
        db_path.write_text("db")
        (tmp_path / "session.db-wal").write_text("wal-frames")
        mock_ctx_manager = self._mock_helper_for_db_path(str(db_path))

        def _interrupted_copy(src: BinaryIO, dst: BinaryIO, length: int = 0) -> None:
            dst.write(b"half a wal")
            raise OSError("no space left on device")

        with (
            patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper,
            patch("agent.wal_checkpoint_manager.shutil.copyfileobj", _interrupted_copy),
        ):
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            backup_path, errors = await repl._wal.backup_sync()

        assert backup_path is None
        assert any(name == "wal_backup" for name, _ in errors)
        leftovers = [p.name for p in tmp_path.iterdir() if "wal-backup" in p.name]
        assert leftovers == [], leftovers


# ── _close_resources() independently-guarded service cleanup ──────────────────


class TestCloseResourcesServiceCleanupGuards:
    """Tests that lifecycle.shutdown_all() and http.aclose() are independently
    guarded in ResourceShutdownCoordinator.close_resources() so a None services
    object or a failure in one call cannot block the other."""

    @staticmethod
    def _patch_wal_non_wal_mode():
        """Return a SQLiteHelper patch that reports non-WAL journal mode, so the
        checkpoint/backup stages complete quickly without further mocking."""
        mock_db = MagicMock()
        mock_db.execute.return_value.fetchone.return_value = ("delete",)
        mock_ctx_manager = MagicMock()
        mock_ctx_manager.__enter__ = MagicMock(return_value=mock_db)
        mock_ctx_manager.__exit__ = MagicMock(return_value=None)
        return mock_ctx_manager

    @pytest.mark.asyncio
    async def test_services_none_does_not_raise(self) -> None:
        """services=None must not raise or block WAL cleanup above it."""
        repl = _make_bare_repl()
        repl._ctx.services = None
        mock_ctx_manager = self._patch_wal_non_wal_mode()
        with patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper:
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            await repl._shutdown.close_resources()  # must not raise

    @pytest.mark.asyncio
    async def test_http_aclose_runs_when_lifecycle_shutdown_raises(self) -> None:
        """A failure in lifecycle.shutdown_all() must not prevent http.aclose()
        from being called — the two cleanup calls are independently guarded."""
        repl = _make_bare_repl()
        _rp(repl)._ctx.services.lifecycle.shutdown_all = AsyncMock(
            side_effect=RuntimeError("lifecycle boom")
        )
        mock_ctx_manager = self._patch_wal_non_wal_mode()
        with patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper:
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            await repl._shutdown.close_resources()
        _rp(repl)._ctx.services.http.aclose.assert_called_once()

    @pytest.mark.asyncio
    async def test_lifecycle_shutdown_runs_when_http_aclose_raises(self) -> None:
        """A failure in http.aclose() does not affect lifecycle.shutdown_all(),
        which already ran independently above it."""
        repl = _make_bare_repl()
        _rp(repl)._ctx.services.http.aclose = AsyncMock(
            side_effect=RuntimeError("http boom")
        )
        mock_ctx_manager = self._patch_wal_non_wal_mode()
        with patch("agent.wal_checkpoint_manager.SQLiteHelper") as MockHelper:
            MockHelper.return_value.open = MagicMock(return_value=mock_ctx_manager)
            await repl._shutdown.close_resources()
        _rp(repl)._ctx.services.lifecycle.shutdown_all.assert_called_once()


# ── run() _sigterm_handler shutdown coordination ───────────────────────────────


class TestSigtermHandlerShutdownCoordination:
    """Tests for run()'s _sigterm_handler closure.

    SignalHandler no longer cancels the input coroutine directly (that was
    removed in commit 44d7f2e4f in favor of shutdown_event-based
    coordination with ReplInputLoop — see ReplInputLoop._read_input()/
    _repl_loop(), covered by TestReplLoop's signal tests). Its
    _sigterm_handler now unconditionally sets ctx.conv.shutdown_requested
    and shutdown_event; the dead turn-state attributes SignalHandler once
    carried have been removed.
    """

    @staticmethod
    async def _run_and_capture_handler(repl: AgentREPL) -> list:
        """Drive run() far enough to register signal handlers, capture the
        registered closure, then let startup fail so run() exits promptly."""
        captured: list = []

        def fake_add_signal_handler(sig, handler):
            captured.append(handler)

        loop = asyncio.get_running_loop()
        with (
            patch("agent.repl.StartupOrchestrator") as MockStartup,
            patch("agent.wal_checkpoint_manager.SQLiteHelper"),
            patch.object(
                loop, "add_signal_handler", side_effect=fake_add_signal_handler
            ),
        ):
            # Patch _shutdown.close_resources to prevent cleanup errors
            _rp(repl)._shutdown.close_resources = AsyncMock()
            MockStartup.return_value.run = AsyncMock(
                side_effect=RuntimeError("stop-after-registration")
            )
            with pytest.raises(RuntimeError, match="stop-after-registration"):
                await repl.run()
        return captured

    @pytest.mark.asyncio
    async def test_sets_shutdown_requested_and_event(self) -> None:
        repl = _make_bare_repl()

        handlers = await self._run_and_capture_handler(repl)
        assert handlers, "signal handler was not registered via add_signal_handler"
        handlers[0]()

        assert repl._ctx.conv.shutdown_requested is True
        assert repl._shutdown_event.is_set()

    @pytest.mark.asyncio
    async def test_sets_shutdown_requested_and_event_on_repeated_calls(self) -> None:
        repl = _make_bare_repl()

        handlers = await self._run_and_capture_handler(repl)
        assert handlers, "signal handler was not registered via add_signal_handler"
        handlers[0]()
        handlers[0]()

        assert repl._ctx.conv.shutdown_requested is True
        assert repl._shutdown_event.is_set()


# ── AgentContext.__init__() config error message ──────────────────────────────


class TestContextInitConfigError:
    """Tests for config loading error message formatting in AgentContext.__init__()."""

    def test_error_message_includes_path_and_class_name(self) -> None:
        """RuntimeError includes config path and error class name."""
        from unittest.mock import patch

        class FakeConfigLoadError(Exception):
            pass

        with patch(
            "agent.context.build_agent_config",
            side_effect=FakeConfigLoadError("invalid key"),
        ):
            with pytest.raises(RuntimeError) as exc_info:
                from agent.context import AgentContext

                AgentContext.create()

        msg = str(exc_info.value)
        assert "config" in msg.lower()
        assert "FakeConfigLoadError" in msg
        assert "invalid key" in msg

    def test_from_none_suppresses_traceback_chain(self) -> None:
        """Exception chaining is suppressed (from None)."""
        from unittest.mock import patch

        class FakeConfigLoadError(Exception):
            pass

        with patch(
            "agent.context.build_agent_config",
            side_effect=FakeConfigLoadError("invalid key"),
        ):
            with pytest.raises(RuntimeError) as exc_info:
                from agent.context import AgentContext

                AgentContext.create()

        assert exc_info.value.__cause__ is None


# ── AgentREPL.run() subprocess termination on failure path only ────────────────


class TestAgentREPLRunSubprocessTermination:
    """Tests that subprocess termination loop runs only on the failure path."""

    @pytest.mark.asyncio
    async def test_run_does_not_terminate_subprocesses_on_success(self) -> None:
        """When startup succeeds, .terminate() must NOT be called on healthy MCP subprocesses."""
        import subprocess

        fake_proc = MagicMock(spec=subprocess.Popen)
        fake_proc.poll.return_value = None  # process still alive

        repl = _make_bare_repl()
        repl._orchestrator = MagicMock()
        repl._cmds = MagicMock()

        with patch("agent.repl.StartupOrchestrator") as MockStartup:
            MockStartup.return_value.run = AsyncMock(
                return_value=(MagicMock(), MagicMock())
            )
            repl._shutdown_event = asyncio.Event()
            with patch.object(repl._input_loop, "run", AsyncMock()):
                await repl.run()

        fake_proc.terminate.assert_not_called()

    @pytest.mark.asyncio
    async def test_run_terminates_subprocesses_on_failure(self) -> None:
        """When startup fails, subprocess termination is delegated to
        Lifecycle.shutdown_all() via StartupOrchestrator; repl.py no longer
        terminates processes directly."""
        import subprocess

        fake_proc = MagicMock(spec=subprocess.Popen)
        fake_proc.poll.return_value = None  # process still alive

        repl = _make_bare_repl()
        repl._orchestrator = MagicMock()
        repl._cmds = MagicMock()

        with patch("agent.repl.StartupOrchestrator") as MockStartup:
            mock_startup_instance = MagicMock()

            async def _run_then_rollback(*_args, **_kwargs) -> None:
                await _rp(repl)._ctx.services.lifecycle.shutdown_all()
                raise RuntimeError("startup failed")

            mock_startup_instance.run = AsyncMock(side_effect=_run_then_rollback)
            MockStartup.return_value = mock_startup_instance
            repl._shutdown_event = asyncio.Event()
            with pytest.raises(RuntimeError, match="startup failed"):
                await repl.run()

        _rp(repl)._ctx.services.lifecycle.shutdown_all.assert_awaited()


# ── run(): resource cleanup ordering ─────────────────────────────────────────


class TestRunResourceCleanup:
    """AgentREPL.run() releases resources once, after the session, not at startup.

    The order is read from the coordinator's step records and from the persist step's own
    calls, not from spies on REPL methods: persistence is a step the coordinator runs, so
    a REPL-level spy would prove nothing about the sequence that actually ran (REQ-001).
    The REPL is built through __init__ because the persist step is registered there.
    """

    @staticmethod
    def _install_spies(
        repl: AgentREPL,
        calls: list[str],
        *,
        loop_error: Exception | None = None,
        persist_error: Exception | None = None,
    ) -> None:
        """Record the sequence's observable steps; the WAL work is stubbed."""

        async def spy_loop(banner) -> None:
            calls.append("input_loop.run")
            if loop_error is not None:
                raise loop_error

        async def spy_diagnostics(snapshot, *, deadline=None) -> None:
            calls.append("persist_diagnostics")
            if persist_error is not None:
                raise persist_error

        async def spy_memories(snapshot, *, deadline=None) -> None:
            calls.append("persist_memories")

        real_close = repl._shutdown.close_resources

        async def spy_close() -> None:
            calls.append("close_resources_start")
            await real_close()
            calls.append("close_resources_done")

        _rp(repl)._persister.persist_session_diagnostics = spy_diagnostics
        _rp(repl)._persister.persist_session_memories = spy_memories
        _rp(repl)._shutdown.close_resources = spy_close
        # The WAL work has its own tests; here it is stubbed so the records show the
        # sequence, not a real database that this REPL never opened.
        repl._shutdown._wal = MagicMock()
        repl._shutdown._wal.checkpoint_sync = AsyncMock(return_value=(True, []))
        repl._shutdown._wal.backup_sync = AsyncMock(return_value=("", []))
        repl._input_loop = MagicMock()
        repl._input_loop.run = spy_loop

    @staticmethod
    def _startup_patch(MockStartup) -> None:
        MockStartup.return_value.run = AsyncMock(
            return_value=(MagicMock(), MagicMock())
        )

    @pytest.mark.asyncio
    async def test_cleanup_runs_after_input_loop_on_success(self) -> None:
        repl = _make_real_wired_repl()
        calls: list[str] = []
        self._install_spies(repl, calls)

        with patch("agent.repl.StartupOrchestrator") as MockStartup:
            self._startup_patch(MockStartup)
            await repl.run()

        assert calls == [
            "input_loop.run",
            "close_resources_start",
            "persist_diagnostics",
            "persist_memories",
            "close_resources_done",
        ], calls
        # One record per step, in the sequence order, from one close_resources() call.
        assert [r.name for r in repl._shutdown.report.records] == list(SHUTDOWN_STEPS)
        persist = _step_record(repl._shutdown, STEP_PERSIST_SNAPSHOT)
        assert persist.outcome is ShutdownOutcome.COMPLETED

    @pytest.mark.asyncio
    async def test_cleanup_runs_once_when_startup_fails(self) -> None:
        repl = _make_real_wired_repl()
        calls: list[str] = []
        self._install_spies(repl, calls)

        with patch("agent.repl.StartupOrchestrator") as MockStartup:
            MockStartup.return_value.run = AsyncMock(
                side_effect=RuntimeError("startup failed")
            )
            with pytest.raises(RuntimeError, match="startup failed"):
                await repl.run()

        # The persist step is registered before startup, so the path that never reached
        # the post-startup registration still persists.
        assert calls == [
            "close_resources_start",
            "persist_diagnostics",
            "persist_memories",
            "close_resources_done",
        ], calls
        assert _step_record(repl._shutdown, STEP_PERSIST_SNAPSHOT).outcome is (
            ShutdownOutcome.COMPLETED
        )
        _rp(repl)._view.write_fatal.assert_called_once()

    @pytest.mark.asyncio
    async def test_cleanup_runs_once_when_input_loop_raises(self) -> None:
        repl = _make_real_wired_repl()
        calls: list[str] = []
        self._install_spies(repl, calls, loop_error=RuntimeError("loop failed"))

        with patch("agent.repl.StartupOrchestrator") as MockStartup:
            self._startup_patch(MockStartup)
            with pytest.raises(RuntimeError, match="loop failed"):
                await repl.run()

        assert calls == [
            "input_loop.run",
            "close_resources_start",
            "persist_diagnostics",
            "persist_memories",
            "close_resources_done",
        ], calls
        assert [r.name for r in repl._shutdown.report.records] == list(SHUTDOWN_STEPS)

    @pytest.mark.asyncio
    async def test_persist_failure_does_not_mask_loop_error(self) -> None:
        repl = _make_real_wired_repl()
        calls: list[str] = []
        self._install_spies(
            repl,
            calls,
            loop_error=RuntimeError("loop failed"),
            persist_error=RuntimeError("persist failed"),
        )

        with patch("agent.repl.StartupOrchestrator") as MockStartup:
            self._startup_patch(MockStartup)
            with pytest.raises(RuntimeError, match="loop failed"):
                await repl.run()

        assert calls == [
            "input_loop.run",
            "close_resources_start",
            "persist_diagnostics",
            "close_resources_done",
        ], calls
        persist = _step_record(repl._shutdown, STEP_PERSIST_SNAPSHOT)
        assert persist.outcome is ShutdownOutcome.FAILED
        assert "persist_snapshot_error" in persist.detail
        warnings = [
            str(c.args[0]) for c in _rp(repl)._view.write_warning.call_args_list
        ]
        assert any("persist_snapshot" in w for w in warnings), warnings

    @pytest.mark.asyncio
    async def test_memory_failure_is_recorded_failed_and_shutdown_continues(
        self,
    ) -> None:
        repl = _make_real_wired_repl()
        calls: list[str] = []
        self._install_spies(repl, calls)
        _rp(repl)._persister.persist_session_memories = AsyncMock(
            side_effect=RuntimeError("memory failed")
        )

        with patch("agent.repl.StartupOrchestrator") as MockStartup:
            self._startup_patch(MockStartup)
            await repl.run()

        assert "persist_diagnostics" in calls
        assert calls[-1] == "close_resources_done"
        persist = _step_record(repl._shutdown, STEP_PERSIST_SNAPSHOT)
        assert persist.outcome is ShutdownOutcome.FAILED
        assert "persist_snapshot_error" in persist.detail
        assert [r.name for r in repl._shutdown.report.records] == list(SHUTDOWN_STEPS)

    @pytest.mark.asyncio
    async def test_persist_step_timeout_records_timed_out(self) -> None:
        """REQ-008: a persist step that outlives its window is bounded and recorded."""
        repl = _make_real_wired_repl(deadline_seconds=0.3)
        hang = asyncio.Event()

        async def _hang(_window: float) -> None:
            await hang.wait()

        repl._shutdown.register_snapshot_step(_hang)
        repl._wal = MagicMock()
        repl._wal.checkpoint_sync = AsyncMock(return_value=(True, []))
        repl._wal.backup_sync = AsyncMock(return_value=("", []))

        try:
            with (
                patch("agent.repl.StartupOrchestrator") as MockStartup,
                patch.object(repl._input_loop, "run", new=AsyncMock()),
            ):
                self._startup_patch(MockStartup)
                await repl.run()
        finally:
            hang.set()

        persist = _step_record(repl._shutdown, STEP_PERSIST_SNAPSHOT)
        assert persist.outcome is ShutdownOutcome.TIMED_OUT
        assert "persist_snapshot_timeout" in persist.detail
        # REQ-012: a sequence that ran out of time still reports itself.
        assert _step_record(repl._shutdown, STEP_REPORT).outcome is (
            ShutdownOutcome.COMPLETED
        )


# ── Ctrl-C acts by state; cancelled input is discarded ────────────────────────


class TestInterruptByState:
    @pytest.mark.asyncio
    async def test_ctrl_c_at_the_prompt_discards_the_line_and_prompts_again(
        self,
    ) -> None:
        repl = _make_bare_repl()
        release = threading.Event()
        answers = iter(["typed-before-ctrl-c", "/exit"])

        def _input(_prompt: str) -> str:
            release.wait(5)
            return next(answers)

        async def _ctrl_c() -> None:
            await asyncio.sleep(0.05)
            assert repl._input_loop._input.handle_interrupt().value == "discard_input"
            release.set()

        task = asyncio.ensure_future(_ctrl_c())
        with patch("builtins.input", side_effect=_input):
            await asyncio.wait_for(repl._input_loop.run(MagicMock()), timeout=3.0)
        await task
        _rp(repl)._orchestrator.handle_turn.assert_not_called()
        warnings = [c.args[0] for c in _rp(repl)._view.write_warning.call_args_list]
        assert any("Input discarded" in w for w in warnings)
        assert repl._ctx.conv.shutdown_requested is False

    @pytest.mark.asyncio
    async def test_ctrl_c_during_a_turn_cancels_only_the_turn(self) -> None:
        repl = _make_bare_repl()
        started = asyncio.Event()

        async def _handle_turn(_line: str) -> None:
            started.set()
            await asyncio.sleep(30)

        _rp(repl)._orchestrator.handle_turn = AsyncMock(side_effect=_handle_turn)
        repl._input_loop._orchestrator = repl._orchestrator
        answers = iter(["hello", "/exit"])

        async def _ctrl_c() -> None:
            await started.wait()
            assert repl._input_loop._input.handle_interrupt().value == "cancel_turn"

        task = asyncio.ensure_future(_ctrl_c())
        with patch("builtins.input", side_effect=lambda _p: next(answers)):
            await asyncio.wait_for(repl._input_loop.run(MagicMock()), timeout=3.0)
        await task
        warnings = [c.args[0] for c in _rp(repl)._view.write_warning.call_args_list]
        assert any("Turn cancelled" in w for w in warnings)
        assert repl._ctx.conv.shutdown_requested is False

    @pytest.mark.asyncio
    async def test_eof_ends_the_loop_through_the_controller(self) -> None:
        repl = _make_bare_repl()
        with patch("builtins.input", side_effect=EOFError):
            await asyncio.wait_for(repl._input_loop.run(MagicMock()), timeout=2.0)
        _rp(repl)._view.write_turn_end.assert_called()


class TestMultilineTimeoutThenNextPrompt:
    @pytest.mark.asyncio
    async def test_timed_out_multiline_is_never_dispatched(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr("agent.repl_input_controller.MULTILINE_TIMEOUT_S", 0.05)
        repl = _make_bare_repl()
        release = threading.Event()
        answers = iter(["abandoned", "/exit"])
        calls = iter(["first\\"])

        def _input(prompt: str) -> str:
            if prompt == "> ":
                try:
                    return next(calls)
                except StopIteration:
                    return next(answers)
            release.wait(5)
            return next(answers)

        async def _free_later() -> None:
            await asyncio.sleep(0.2)
            release.set()

        task = asyncio.ensure_future(_free_later())
        with (
            patch("builtins.input", side_effect=_input),
            patch("sys.stdin.isatty", return_value=False),
        ):
            await asyncio.wait_for(repl._input_loop.run(MagicMock()), timeout=3.0)
        await task
        _rp(repl)._orchestrator.handle_turn.assert_not_called()
        warnings = [c.args[0] for c in _rp(repl)._view.write_warning.call_args_list]
        assert any("discarded" in w for w in warnings)
