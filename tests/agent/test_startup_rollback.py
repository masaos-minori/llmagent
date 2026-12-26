"""Behavior-lock tests for StartupOrchestrator.run() rollback behavior.

Tests that lifecycle.shutdown_all() is called when McpServerStarter.start_servers()
succeeds before failure, and that a shutdown request interrupts every awaited stage
and stage boundary (REQ-001, REQ-002, REQ-005).
"""

from __future__ import annotations

import asyncio
import subprocess
from collections.abc import Iterator
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.http_lifecycle_errors import TerminationOutcome
from agent.shared.exceptions import StartupInterrupted
from agent.shutdown_budget import ShutdownBudget
from agent.startup import StartupOrchestrator
from agent.startup_component_init import ComponentInitializer
from shared.mcp_config import (
    McpServerConfig,
    StartupMode,
    TransportType,
)

# ── Helpers ───────────────────────────────────────────────────────────────────


def _http_subprocess_cfg() -> McpServerConfig:
    return McpServerConfig(
        transport=TransportType.HTTP,
        url="http://127.0.0.1:9999",
        auth_token="test-token",
        startup_mode=StartupMode.SUBPROCESS,
        cmd=["echo", "hello"],
    )


def _make_rollback_startup(
    budget: ShutdownBudget | None = None,
) -> tuple[StartupOrchestrator, AsyncMock]:
    """Return (orchestrator, mock_lifecycle) for a rollback-window failure."""
    ctx = MagicMock()
    ctx.cfg.memory.memory_embed_url = "http://localhost:6000/embedding"
    mock_lifecycle = AsyncMock()
    mock_lifecycle.shutdown_all.return_value = []  # every server confirmed stopped
    ctx.services_required.lifecycle = mock_lifecycle
    view = MagicMock()
    orch = StartupOrchestrator(ctx, view, budget=budget)
    return orch, mock_lifecycle


class TestStartupRollback:
    """run() calls lifecycle.shutdown_all() iff McpServerStarter.start_servers()
    succeeded before failure."""

    @pytest.fixture(autouse=True)
    def _stub_component_init(self) -> Iterator[None]:
        """Stub the component-wiring step and the config-only validation step that run
        before the rollback window.

        run() delegates wiring to ComponentInitializer.initialize(), whose workflow
        preflight reads the real workflow DB. These tests only exercise the steps
        after wiring, so the seams are stubbed instead of relying on host DB state.
        """
        with (
            patch.object(
                ComponentInitializer,
                "initialize",
                new=AsyncMock(return_value=(MagicMock(), MagicMock())),
            ),
            patch.object(
                StartupOrchestrator, "_check_config", new=MagicMock(), create=True
            ),
        ):
            yield

    @pytest.mark.asyncio
    async def test_rollback_on_check_services_failure(self) -> None:
        orch, mock_lifecycle = _make_rollback_startup()
        setattr(orch._mcp_starter, "start_servers", AsyncMock())
        setattr(
            orch,
            "_check_services",
            AsyncMock(side_effect=RuntimeError("health check failed")),
        )
        setattr(orch._prompt_setup, "setup_prompt", AsyncMock())

        with pytest.raises(RuntimeError, match="health check failed"):
            await orch.run()

        # No budget held means no deadline forwarded: today's default call shape (REQ-010).
        mock_lifecycle.shutdown_all.assert_awaited_once_with(budget=None)

    @pytest.mark.asyncio
    async def test_rollback_carries_the_budget_the_repl_supplied(self) -> None:
        """REQ-010: a rollback cannot run past the deadline the shutdown request set."""
        budget = ShutdownBudget(total_seconds=15.0)
        budget.arm()
        orch, mock_lifecycle = _make_rollback_startup(budget=budget)
        setattr(orch._mcp_starter, "start_servers", AsyncMock())
        setattr(
            orch,
            "_check_services",
            AsyncMock(side_effect=RuntimeError("health check failed")),
        )
        setattr(orch._prompt_setup, "setup_prompt", AsyncMock())

        with pytest.raises(RuntimeError, match="health check failed"):
            await orch.run()

        mock_lifecycle.shutdown_all.assert_awaited_once_with(budget=budget)

    @pytest.mark.asyncio
    async def test_rollback_on_setup_prompt_failure(self) -> None:
        orch, mock_lifecycle = _make_rollback_startup()
        setattr(orch._mcp_starter, "start_servers", AsyncMock())
        setattr(orch, "_check_services", AsyncMock())
        setattr(
            orch._prompt_setup,
            "setup_prompt",
            AsyncMock(side_effect=RuntimeError("prompt setup failed")),
        )

        with pytest.raises(RuntimeError, match="prompt setup failed"):
            await orch.run()

        mock_lifecycle.shutdown_all.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_rollback_shutdown_failure_preserves_original_error(self) -> None:
        orch, mock_lifecycle = _make_rollback_startup()
        setattr(orch._mcp_starter, "start_servers", AsyncMock())
        setattr(
            orch,
            "_check_services",
            AsyncMock(side_effect=RuntimeError("original error")),
        )
        setattr(orch._prompt_setup, "setup_prompt", AsyncMock())
        mock_lifecycle.shutdown_all.side_effect = OSError("shutdown failed")

        with pytest.raises(RuntimeError, match="original error"):
            await orch.run()

        # REQ-004: the rollback-failure branch surfaces the failure via an
        # operator-visible console emit, in addition to the logger line above.
        cast("Any", orch._view.write_fatal).assert_called_once()
        message = cast("Any", orch._view.write_fatal).call_args[0][0]
        assert "OSError: shutdown failed" in message
        assert "original error" in message

    @pytest.mark.asyncio
    async def test_rollback_names_servers_that_could_not_be_confirmed_stopped(
        self,
    ) -> None:
        orch, mock_lifecycle = _make_rollback_startup()
        setattr(orch._mcp_starter, "start_servers", AsyncMock())
        setattr(
            orch,
            "_check_services",
            AsyncMock(side_effect=RuntimeError("original error")),
        )
        setattr(orch._prompt_setup, "setup_prompt", AsyncMock())
        mock_lifecycle.shutdown_all.return_value = [
            ("rag", TerminationOutcome.EXIT_UNCONFIRMED)
        ]

        with pytest.raises(RuntimeError, match="original error"):
            await orch.run()

        cast("Any", orch._view.write_fatal).assert_called_once()
        message = cast("Any", orch._view.write_fatal).call_args[0][0]
        assert "rag (exit_unconfirmed)" in message

    @pytest.mark.asyncio
    async def test_confirmed_rollback_emits_nothing(self) -> None:
        orch, _ = _make_rollback_startup()
        setattr(orch._mcp_starter, "start_servers", AsyncMock())
        setattr(
            orch,
            "_check_services",
            AsyncMock(side_effect=RuntimeError("original error")),
        )
        setattr(orch._prompt_setup, "setup_prompt", AsyncMock())

        with pytest.raises(RuntimeError, match="original error"):
            await orch.run()

        cast("Any", orch._view.write_fatal).assert_not_called()

    @pytest.mark.asyncio
    async def test_no_fatal_emit_on_successful_startup(self) -> None:
        """REQ-003: a successful startup produces no operator-visible rollback
        emit — the emit is scoped to the rollback-failure branch only."""
        orch, mock_lifecycle = _make_rollback_startup()
        fake_procs = [MagicMock(spec=subprocess.Popen)]
        setattr(orch._mcp_starter, "start_servers", AsyncMock(return_value=fake_procs))
        setattr(orch, "_check_services", AsyncMock())
        setattr(orch._prompt_setup, "setup_prompt", AsyncMock())

        await orch.run()

        cast("Any", orch._view.write_fatal).assert_not_called()

    @pytest.mark.asyncio
    async def test_no_rollback_on_initialize_failure(self) -> None:
        orch, mock_lifecycle = _make_rollback_startup()
        setattr(orch, "_check_services", AsyncMock())
        setattr(orch._prompt_setup, "setup_prompt", AsyncMock())

        with patch.object(
            ComponentInitializer, "initialize", side_effect=RuntimeError("init failed")
        ):
            with pytest.raises(RuntimeError, match="init failed"):
                await orch.run()

        mock_lifecycle.shutdown_all.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_rollback_on_start_servers_failure(self) -> None:
        orch, mock_lifecycle = _make_rollback_startup()
        setattr(
            orch._mcp_starter,
            "start_servers",
            AsyncMock(side_effect=RuntimeError("server start failed")),
        )
        setattr(orch, "_check_services", AsyncMock())

        with pytest.raises(RuntimeError, match="server start failed"):
            await orch.run()

        mock_lifecycle.shutdown_all.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_rollback_on_partial_multi_server_failure(self) -> None:
        """run() rolls back via shutdown_all() after a two-server startup where the
        first server starts successfully and the second fails on both the first
        attempt and the retry — the second server's retry failure makes
        `McpServerStarter.start_servers()` itself raise mid-loop (after
        `first_proc` was already appended), exercising "one subprocess already started before the failure
        that triggers rollback" from the plan's Goal.
        """
        ctx = MagicMock()
        ctx.cfg.mcp.mcp_servers = {
            "first": _http_subprocess_cfg(),
            "second": _http_subprocess_cfg(),
        }
        ctx.cfg.memory.memory_embed_url = "http://localhost:6000/embedding"
        ctx.services_required.tools = MagicMock()
        mock_lifecycle = AsyncMock()
        ctx.services_required.lifecycle = mock_lifecycle
        first_proc = MagicMock(spec=subprocess.Popen)
        mock_lifecycle.start_http_subprocess = AsyncMock(
            side_effect=[
                first_proc,
                RuntimeError("port busy"),
                RuntimeError("port busy"),
                RuntimeError("port busy"),
            ]
        )
        view = MagicMock()
        orch = StartupOrchestrator(ctx, view)
        setattr(
            orch,
            "_check_services",
            AsyncMock(side_effect=RuntimeError("downstream failure")),
        )
        setattr(orch._prompt_setup, "setup_prompt", AsyncMock())

        with pytest.raises(RuntimeError):
            await orch.run()

        mock_lifecycle.shutdown_all.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_rollback_no_op_when_no_subprocess_started(self) -> None:
        """run() still rolls back (safe no-op shutdown_all()) when
        McpServerStarter.start_servers() raises before any subprocess is spawned."""
        orch, mock_lifecycle = _make_rollback_startup()
        setattr(
            orch._mcp_starter,
            "start_servers",
            AsyncMock(side_effect=RuntimeError("no servers configured")),
        )
        setattr(orch, "_check_services", AsyncMock())

        with pytest.raises(RuntimeError, match="no servers configured"):
            await orch.run()

        mock_lifecycle.shutdown_all.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_run_returns_cmds_and_orchestrator_on_success(self) -> None:
        """Assert run() returns exactly (cmds, orchestrator); no subprocess list."""
        orch, mock_lifecycle = _make_rollback_startup()
        fake_procs = [
            MagicMock(spec=subprocess.Popen),
            MagicMock(spec=subprocess.Popen),
        ]
        setattr(orch._mcp_starter, "start_servers", AsyncMock(return_value=fake_procs))
        setattr(orch, "_check_services", AsyncMock())
        setattr(orch._prompt_setup, "setup_prompt", AsyncMock())
        pair = (MagicMock(), MagicMock())

        with patch.object(ComponentInitializer, "initialize", return_value=pair):
            result = await orch.run()

        assert result == pair

    @pytest.mark.asyncio
    async def test_startup_interrupted_triggers_rollback_like_any_other_exception(
        self,
    ) -> None:
        """StartupInterrupted flows through run()'s dedicated
        `except StartupInterrupted` rollback branch (added by the startup.py
        rebase), which calls lifecycle.shutdown_all() and re-raises; the
        generic `except Exception` no longer matches it."""
        orch, mock_lifecycle = _make_rollback_startup()
        setattr(
            orch._mcp_starter,
            "start_servers",
            AsyncMock(side_effect=StartupInterrupted("shutdown requested")),
        )

        with pytest.raises(StartupInterrupted, match="shutdown requested"):
            await orch.run()

        mock_lifecycle.shutdown_all.assert_awaited_once()


class TestConfigStageOrdering:
    """REQ-005: the config-only validation stage runs before
    McpServerStarter.start_servers(), and a config FATAL aborts before any
    subprocess start without a rollback."""

    @pytest.fixture(autouse=True)
    def _stub_component_init(self) -> Iterator[None]:
        """Stub the component-wiring step (same seam as TestStartupRollback).

        Its workflow preflight would open the real workflow DB through the mocked
        context, and these tests only assert the order of the stages run() invokes
        after wiring, so the wiring seam is stubbed here as well.
        """
        with patch.object(
            ComponentInitializer,
            "initialize",
            new=AsyncMock(return_value=(MagicMock(), MagicMock())),
        ):
            yield

    @pytest.mark.asyncio
    async def test_config_stage_runs_before_start_servers(self) -> None:
        """run() calls the config stage first; the recorded call order is
        config, start, verify, services, prompt."""
        orch, _ = _make_rollback_startup()
        order: list[str] = []

        def _config() -> None:
            order.append("config")

        def _start() -> None:
            order.append("start")

        def _verify() -> None:
            order.append("verify")

        async def _services() -> None:
            order.append("services")

        async def _prompt() -> None:
            order.append("prompt")

        setattr(orch, "_check_config", MagicMock(side_effect=_config))
        setattr(orch._mcp_starter, "start_servers", AsyncMock(side_effect=_start))
        setattr(orch._mcp_starter, "verify_health", AsyncMock(side_effect=_verify))
        setattr(orch, "_check_services", AsyncMock(side_effect=_services))
        setattr(orch._prompt_setup, "setup_prompt", AsyncMock(side_effect=_prompt))

        await orch.run()

        assert order == ["config", "start", "verify", "services", "prompt"]

    @pytest.mark.asyncio
    async def test_config_failure_aborts_before_start_without_rollback(self) -> None:
        """A config FATAL raises before McpServerStarter.start_servers() runs and
        makes no shutdown_all call, because nothing was spawned yet."""
        orch, mock_lifecycle = _make_rollback_startup()
        setattr(
            orch,
            "_check_config",
            MagicMock(
                side_effect=RuntimeError("Startup validation failed: routing drift")
            ),
        )
        setattr(orch._mcp_starter, "start_servers", AsyncMock())

        with pytest.raises(RuntimeError, match="Startup validation failed"):
            await orch.run()

        cast("Any", orch._mcp_starter.start_servers).assert_not_called()
        mock_lifecycle.shutdown_all.assert_not_awaited()


# ── Stage-interruption helpers ────────────────────────────────────────────────


def _make_interrupt_startup() -> tuple[StartupOrchestrator, AsyncMock, asyncio.Event]:
    """Return (orchestrator, mock_lifecycle, shutdown_event) with a real shutdown event.

    Mirrors `_make_rollback_startup`, but wires a real `asyncio.Event` so the
    stage-race and boundary checks in `run()` are exercised end to end.
    """
    ctx = MagicMock()
    ctx.cfg.memory.memory_embed_url = "http://localhost:6000/embedding"
    mock_lifecycle = AsyncMock()
    mock_lifecycle.shutdown_all.return_value = []  # every server confirmed stopped
    ctx.services_required.lifecycle = mock_lifecycle
    view = MagicMock()
    shutdown_event = asyncio.Event()
    orch = StartupOrchestrator(ctx, view, shutdown_event=shutdown_event)
    return orch, mock_lifecycle, shutdown_event


class TestStageInterruption:
    """REQ-001/REQ-002: run() aborts at every awaited stage and stage boundary.

    REQ-004: with no shutdown request the stage order, results and rollback
    behavior are unchanged.
    """

    @pytest.fixture(autouse=True)
    def _stub_component_init(self) -> Iterator[None]:
        """Stub the component-wiring step and the config-only validation step (same
        seams as TestStartupRollback) so only the interruptible stages run."""
        with (
            patch.object(
                ComponentInitializer,
                "initialize",
                new=AsyncMock(return_value=(MagicMock(), MagicMock())),
            ),
            patch.object(
                StartupOrchestrator, "_check_config", new=MagicMock(), create=True
            ),
        ):
            yield

    @pytest.mark.asyncio
    async def test_shutdown_during_check_services_cancels_stage_and_rolls_back(
        self,
    ) -> None:
        """An event set while the service-validation stage blocks cancels the stage
        (the stage sees CancelledError), aborts run with StartupInterrupted within a
        short bound, and rolls back via shutdown_all() once (REQ-001, AC-1)."""
        orch, mock_lifecycle, shutdown_event = _make_interrupt_startup()
        stage_cancelled = asyncio.Event()

        async def _blocked_services() -> None:
            try:
                await asyncio.Event().wait()  # never completes on its own
            except asyncio.CancelledError:
                stage_cancelled.set()
                raise

        setattr(orch._mcp_starter, "start_servers", AsyncMock())
        setattr(orch._mcp_starter, "verify_health", AsyncMock())
        setattr(orch, "_check_services", _blocked_services)
        setattr(orch._prompt_setup, "setup_prompt", AsyncMock())

        async def _set_after_delay() -> None:
            await asyncio.sleep(0.05)
            shutdown_event.set()

        setter = asyncio.ensure_future(_set_after_delay())
        try:
            with pytest.raises(StartupInterrupted, match="service validation"):
                await asyncio.wait_for(orch.run(), timeout=2.0)
        finally:
            setter.cancel()

        assert stage_cancelled.is_set()
        mock_lifecycle.shutdown_all.assert_awaited_once()
        cast("Any", orch._prompt_setup.setup_prompt).assert_not_called()

    @pytest.mark.asyncio
    async def test_shutdown_during_setup_prompt_cancels_stage_and_rolls_back(
        self,
    ) -> None:
        """The prompt-setup stage is cancelled the same way when the event fires while
        it blocks (REQ-001, AC-1)."""
        orch, mock_lifecycle, shutdown_event = _make_interrupt_startup()
        stage_cancelled = asyncio.Event()

        async def _blocked_prompt() -> None:
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                stage_cancelled.set()
                raise

        setattr(orch._mcp_starter, "start_servers", AsyncMock())
        setattr(orch._mcp_starter, "verify_health", AsyncMock())
        setattr(orch, "_check_services", AsyncMock())
        setattr(orch._prompt_setup, "setup_prompt", _blocked_prompt)

        async def _set_after_delay() -> None:
            await asyncio.sleep(0.05)
            shutdown_event.set()

        setter = asyncio.ensure_future(_set_after_delay())
        try:
            with pytest.raises(StartupInterrupted, match="prompt setup"):
                await asyncio.wait_for(orch.run(), timeout=2.0)
        finally:
            setter.cancel()

        assert stage_cancelled.is_set()
        mock_lifecycle.shutdown_all.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_event_set_during_start_servers_stops_before_next_stage(
        self,
    ) -> None:
        """A request made during McpServerStarter.start_servers() (a stage that
        returns normally after setting the event) aborts at the next boundary before
        McpServerStarter.verify_health() or _check_services runs (REQ-002, AC-2)."""
        orch, mock_lifecycle, shutdown_event = _make_interrupt_startup()
        ran: list[str] = []

        async def _setting_start() -> None:
            ran.append("start")
            shutdown_event.set()

        async def _verify() -> None:
            ran.append("verify")

        setattr(orch._mcp_starter, "start_servers", _setting_start)
        setattr(orch._mcp_starter, "verify_health", _verify)
        setattr(orch, "_check_services", AsyncMock())

        with pytest.raises(StartupInterrupted, match="after MCP subprocess start"):
            await orch.run()

        assert ran == ["start"]
        cast("Any", orch._check_services).assert_not_called()
        mock_lifecycle.shutdown_all.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_event_set_during_health_check_stops_before_services(
        self,
    ) -> None:
        """A request made during McpServerStarter.verify_health() aborts before
        _check_services starts (REQ-002, AC-2)."""
        orch, mock_lifecycle, shutdown_event = _make_interrupt_startup()
        ran: list[str] = []

        async def _setting_verify() -> None:
            ran.append("verify")
            shutdown_event.set()

        setattr(orch._mcp_starter, "start_servers", AsyncMock())
        setattr(orch._mcp_starter, "verify_health", _setting_verify)
        setattr(orch, "_check_services", AsyncMock())

        with pytest.raises(StartupInterrupted, match="after MCP health validation"):
            await orch.run()

        assert ran == ["verify"]
        cast("Any", orch._check_services).assert_not_called()
        mock_lifecycle.shutdown_all.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_event_set_by_last_stage_prevents_run_return(self) -> None:
        """An event set by the last stage ends run with StartupInterrupted instead of
        returning (cmds, orchestrator) (REQ-002, AC-2)."""
        orch, mock_lifecycle, shutdown_event = _make_interrupt_startup()

        async def _setting_prompt() -> None:
            shutdown_event.set()

        setattr(orch._mcp_starter, "start_servers", AsyncMock())
        setattr(orch._mcp_starter, "verify_health", AsyncMock())
        setattr(orch, "_check_services", AsyncMock())
        setattr(orch._prompt_setup, "setup_prompt", _setting_prompt)

        with pytest.raises(StartupInterrupted, match="after prompt setup"):
            await orch.run()

        mock_lifecycle.shutdown_all.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_shutdown_set_before_first_stage_aborts_before_any_stage(
        self,
    ) -> None:
        """A request already set when run()'s try begins aborts at the "at startup"
        boundary before any stage call (REQ-002, AC-2)."""
        orch, mock_lifecycle, shutdown_event = _make_interrupt_startup()
        shutdown_event.set()
        setattr(orch._mcp_starter, "start_servers", AsyncMock())
        setattr(orch._mcp_starter, "verify_health", AsyncMock())
        setattr(orch, "_check_services", AsyncMock())
        setattr(orch._prompt_setup, "setup_prompt", AsyncMock())

        with pytest.raises(StartupInterrupted, match="at startup"):
            await orch.run()

        cast("Any", orch._mcp_starter.start_servers).assert_not_called()
        mock_lifecycle.shutdown_all.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_no_request_keeps_stage_order_and_generic_rollback(self) -> None:
        """With a wired event that is never set, the stage order is unchanged and a
        stage exception still triggers the generic rollback (REQ-004, AC-4)."""
        orch, mock_lifecycle, _ = _make_interrupt_startup()
        order: list[str] = []

        async def _start() -> None:
            order.append("start")

        async def _verify() -> None:
            order.append("verify")

        async def _services() -> None:
            order.append("services")
            raise RuntimeError("health check failed")

        async def _prompt() -> None:
            order.append("prompt")

        setattr(orch._mcp_starter, "start_servers", _start)
        setattr(orch._mcp_starter, "verify_health", _verify)
        setattr(orch, "_check_services", _services)
        setattr(orch._prompt_setup, "setup_prompt", _prompt)

        with pytest.raises(RuntimeError, match="health check failed"):
            await orch.run()

        assert order == ["start", "verify", "services"]
        mock_lifecycle.shutdown_all.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_completed_stages_return_results_unchanged(self) -> None:
        """With a wired event that is never set, a successful run() returns
        (cmds, orchestrator) exactly as before (REQ-004, AC-4)."""
        orch, mock_lifecycle, _ = _make_interrupt_startup()
        setattr(orch._mcp_starter, "start_servers", AsyncMock())
        setattr(orch._mcp_starter, "verify_health", AsyncMock())
        setattr(orch, "_check_services", AsyncMock())
        setattr(orch._prompt_setup, "setup_prompt", AsyncMock())

        cmds, orchestrator = await orch.run()

        assert cmds is not None
        assert orchestrator is not None
        mock_lifecycle.shutdown_all.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_outer_cancellation_cancels_running_stage_and_propagates(
        self,
    ) -> None:
        """Cancelling the task that runs run() while a stage is in progress cancels
        both the stage task and the event-wait task and re-raises CancelledError, so
        nothing is left running (no orphan tasks)."""
        orch, _, _ = _make_interrupt_startup()
        stage_cancelled = asyncio.Event()

        async def _blocked_services() -> None:
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                stage_cancelled.set()
                raise

        setattr(orch._mcp_starter, "start_servers", AsyncMock())
        setattr(orch._mcp_starter, "verify_health", AsyncMock())
        setattr(orch, "_check_services", _blocked_services)
        setattr(orch._prompt_setup, "setup_prompt", AsyncMock())

        run_task = asyncio.ensure_future(orch.run())
        await asyncio.sleep(0.05)  # let run() reach the blocked stage
        run_task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await run_task

        assert stage_cancelled.is_set()
