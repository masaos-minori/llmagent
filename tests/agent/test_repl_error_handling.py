import builtins
import sqlite3
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.cli_view import CLIView
from agent.commands.registry import CommandRegistry
from agent.context import AgentContext
from agent.diagnostic_store import DiagnosticStore
from agent.orchestrator import Orchestrator
from agent.repl_input_loop import ReplInputLoop
from agent.session_persister import SessionPersister
from agent.turn_persistence import CompensationStatus, ConversationPersistenceError


@pytest.mark.asyncio
async def test_repl_handles_diagnostic_save_error():
    """Verifies that the REPL remains responsive when DiagnosticStore.save raises RuntimeError."""
    # Set up context
    ctx = MagicMock(spec=AgentContext)
    ctx.session = MagicMock()
    ctx.session.session_id = 123
    ctx.turn = MagicMock()
    ctx.turn.current_turn_id = "test_turn"
    ctx.cfg = MagicMock()
    ctx.cfg.memory = MagicMock()

    stats = MagicMock()
    stats.stat_turns = 1
    stats.stat_tool_calls = 1
    stats.stat_tool_errors = 0
    stats.stat_partial_completions = 0
    stats.stat_input_tokens = 10
    stats.stat_output_tokens = 20
    stats.stat_heartbeat_timeouts = 0
    stats.stat_reconnects = 0
    ctx.stats = stats

    ctx.services = MagicMock()
    ctx.services.llm = MagicMock()
    ctx.services.llm.stat_parse_errors = 0
    ctx.services.llm.stat_heartbeat_timeouts = 0
    ctx.services.llm.stat_reconnects = 0

    ctx.services.hist_mgr = MagicMock()
    ctx.services.hist_mgr.stat_compress_count = 0
    ctx.services.hist_mgr.stat_fallback_truncate_count = 0

    ctx.services.memory = MagicMock()
    ctx.services.memory.on_session_stop = AsyncMock()

    ctx.services_required = MagicMock()
    ctx.services_required.runtime_tools = MagicMock()
    ctx.services_required.runtime_tools.all_tools.return_value = []

    ctx.conv = MagicMock()
    ctx.conv.shutdown_requested = False
    ctx.conv.is_processing = False
    ctx.conv.history = []

    view = MagicMock(spec=CLIView)
    diagnostic_store = MagicMock(spec=DiagnosticStore)
    # Simulate RuntimeError on save
    diagnostic_store.save.side_effect = RuntimeError("Sensitive information detected")

    # Create persister with the mocked diagnostic store
    persister = SessionPersister(ctx, diagnostic_store, view)

    # Run persist_session_diagnostics — error is caught internally, warning is written.
    # The workflow read gets a working store so the only reported failure is the save
    # one this test injects (an unlabeled read failure would add a second warning).
    workflow_store = MagicMock()
    workflow_store.get_task_count.return_value = 0
    workflow_store.get_workflow_count.return_value = 0
    workflow_store.get_execute_attempt_count.return_value = 0
    workflow_store.get_artifact_uris.return_value = []
    with patch("agent.workflow.state_store.StateStore", return_value=workflow_store):
        await persister.persist_session_diagnostics()

    # Verify that the warning was written to the view. The reported failure carries the
    # error type name plus the masked message, not the bare exception text.
    view.write_warning.assert_called_once_with(
        "Diagnostics could not be saved: RuntimeError: Sensitive information detected"
    )
    # Verify that the REPL didn't crash (it reached the end of the loop)
    assert True


@pytest.mark.asyncio
async def test_repl_contains_non_runtime_error_turn_exception(monkeypatch):
    """Verifies that a non-RuntimeError turn exception is contained by _repl_loop:
    surfaced through the view and the loop stays responsive instead of escaping."""
    ctx = MagicMock(spec=AgentContext)
    ctx.conv = MagicMock()
    ctx.conv.shutdown_requested = False
    ctx.conv.is_processing = False
    ctx.stats = MagicMock()
    ctx.stats.stat_partial_completions = 0
    # The turn-entry check reads the session's degraded state (AC-3).
    ctx.session = MagicMock()
    ctx.session.is_degraded = False

    view = MagicMock(spec=CLIView)
    loop = ReplInputLoop(ctx, view, shutdown_event=None)
    loop._cmds = MagicMock(spec=CommandRegistry)
    loop._orchestrator = MagicMock(spec=Orchestrator)
    loop._orchestrator.handle_turn = AsyncMock(side_effect=ValueError("boom"))

    calls = {"n": 0}

    def fake_input(prompt=""):
        calls["n"] += 1
        if calls["n"] == 1:
            return "hello"
        raise EOFError

    monkeypatch.setattr(builtins, "input", fake_input)

    await loop._repl_loop()

    # The ValueError must not escape the loop; it was surfaced through the view ...
    view.write_fatal.assert_called_once()
    args, _ = view.write_fatal.call_args
    assert "ValueError" in args[0]
    # ... and the loop consumed exactly one line then exited cleanly on EOF.
    assert calls["n"] == 2


@pytest.mark.asyncio
async def test_repl_surfaces_persistence_error_distinctly(monkeypatch):
    """A compensated ConversationPersistenceError is surfaced via write_turn_not_persisted
    (SEQ-10), not the generic write_fatal, and the loop stays responsive."""
    ctx = MagicMock(spec=AgentContext)
    ctx.conv = MagicMock()
    ctx.conv.shutdown_requested = False
    ctx.conv.is_processing = False
    ctx.stats = MagicMock()
    ctx.stats.stat_partial_completions = 0
    ctx.session = MagicMock()
    ctx.session.is_degraded = False

    view = MagicMock(spec=CLIView)
    loop = ReplInputLoop(ctx, view, shutdown_event=None)
    loop._cmds = MagicMock(spec=CommandRegistry)
    loop._orchestrator = MagicMock(spec=Orchestrator)
    loop._orchestrator.handle_turn = AsyncMock(
        side_effect=ConversationPersistenceError(
            "persist failed",
            cause=sqlite3.OperationalError("disk down"),
            compensation=CompensationStatus.FAILED,
        )
    )

    calls = {"n": 0}

    def fake_input(prompt=""):
        calls["n"] += 1
        if calls["n"] == 1:
            return "hello"
        raise EOFError

    monkeypatch.setattr(builtins, "input", fake_input)

    await loop._repl_loop()

    # SEQ-10: the compensated persistence failure is surfaced distinctly ...
    view.write_turn_not_persisted.assert_called_once()
    # ... and the surfaced message reports the compensation status (AC-3).
    view.write_warning.assert_called_once_with(
        f"compensation: {CompensationStatus.FAILED}"
    )
    # ... and does not fall through to the generic fatal handler.
    view.write_fatal.assert_not_called()
    # ... and the loop consumed exactly one line then exited cleanly on EOF.
    assert calls["n"] == 2


@pytest.mark.asyncio
async def test_degraded_session_refuses_next_turn(monkeypatch):
    """AC-3: a degraded session refuses the turn entry — the orchestrator is not
    called and the loop stays responsive."""
    ctx = MagicMock(spec=AgentContext)
    ctx.conv = MagicMock()
    ctx.conv.shutdown_requested = False
    ctx.conv.is_processing = False
    ctx.stats = MagicMock()
    ctx.stats.stat_partial_completions = 0
    # The degraded state is held on the session object, not a local flag.
    ctx.session = MagicMock()
    ctx.session.is_degraded = True

    view = MagicMock(spec=CLIView)
    loop = ReplInputLoop(ctx, view, shutdown_event=None)
    loop._cmds = MagicMock(spec=CommandRegistry)
    loop._orchestrator = MagicMock(spec=Orchestrator)
    loop._orchestrator.handle_turn = AsyncMock()

    calls = {"n": 0}

    def fake_input(prompt=""):
        calls["n"] += 1
        if calls["n"] == 1:
            return "hello"
        raise EOFError

    monkeypatch.setattr(builtins, "input", fake_input)

    await loop._repl_loop()

    # The refusal is a warning, not a fatal error, and no turn is dispatched.
    view.write_warning.assert_called_once()
    assert "degraded" in view.write_warning.call_args[0][0]
    view.write_fatal.assert_not_called()
    loop._orchestrator.handle_turn.assert_not_awaited()
    # The loop consumed the line and stayed responsive until EOF.
    assert calls["n"] == 2


@pytest.mark.asyncio
async def test_degraded_session_dispatches_only_the_two_transition_commands(
    monkeypatch,
):
    """REQ-003: `/session load <id>` and `/clear new` pass the degraded gate; every
    other line is refused with the degraded warning."""
    ctx = MagicMock(spec=AgentContext)
    ctx.conv = MagicMock()
    ctx.conv.shutdown_requested = False
    ctx.conv.is_processing = False
    ctx.stats = MagicMock()
    ctx.stats.stat_partial_completions = 0
    ctx.session = MagicMock()
    ctx.session.is_degraded = True

    view = MagicMock(spec=CLIView)
    loop = ReplInputLoop(ctx, view, shutdown_event=None)
    loop._cmds = MagicMock(spec=CommandRegistry)
    loop._orchestrator = MagicMock(spec=Orchestrator)
    loop._dispatch_line = AsyncMock()

    lines = iter(
        [
            "/undo",
            "/compact",
            "/session list",
            "/session load",
            "/clear",
            "hello",
            "/clear new",
            "/session load 7",
        ]
    )

    def fake_input(prompt=""):
        try:
            return next(lines)
        except StopIteration:
            raise EOFError from None

    monkeypatch.setattr(builtins, "input", fake_input)

    await loop._repl_loop()

    dispatched = [call.args[0] for call in loop._dispatch_line.await_args_list]
    assert dispatched == ["/clear new", "/session load 7"]
    assert view.write_warning.call_count == 6
    assert "degraded" in view.write_warning.call_args[0][0]
