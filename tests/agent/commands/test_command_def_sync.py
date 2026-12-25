"""tests/test_command_def_sync.py
Bidirectional sync tests for CommandDef ↔ CommandRegistry handler mapping.

Verifies:
- Every CommandDef.handler exists on the registry
- Every _cmd_* method has a CommandDef (with intentional exclusions listed)
- /help output mentions all command names
- Dispatch correctness
- The Built-in Command Index table and the tab-completion set list the same command set as
  _COMMANDS (REQ-007)
"""

from __future__ import annotations

import dataclasses
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.commands.command_defs_list import _COMMANDS
from agent.commands.registry import CommandRegistry
from agent.repl import completion_command_names, reserved_repl_command_names

# Internal sub-dispatch helpers intentionally absent from _COMMANDS
INTENTIONAL_HANDLER_EXCLUSIONS: frozenset[str] = frozenset(
    {
        "_cmd_mcp_status",
        "_cmd_mcp_tools",
    }
)


def _make_registry() -> CommandRegistry:
    ctx = MagicMock()
    ctx.cfg.tool.tool_definitions = []
    ctx.cfg.llm.llm_url = ""
    ctx.session.session_id = ""
    out = MagicMock()
    return CommandRegistry(ctx, out)


# --- Bidirectional sync ---


def test_every_commanddef_has_handler() -> None:
    registry = _make_registry()
    missing = [cmd.handler for cmd in _COMMANDS if not hasattr(registry, cmd.handler)]
    assert not missing, f"CommandDef handlers not found on registry: {missing}"


def test_every_handler_has_commanddef() -> None:
    registry = _make_registry()
    all_handlers = {
        name
        for name in dir(registry)
        if name.startswith("_cmd_") and callable(getattr(registry, name))
    }
    defined_handlers = {cmd.handler for cmd in _COMMANDS}
    undefined = all_handlers - defined_handlers - INTENTIONAL_HANDLER_EXCLUSIONS
    assert not undefined, (
        "Handler methods without a CommandDef entry:\n"
        + "\n".join(f"  {h}" for h in sorted(undefined))
        + "\n\nIf intentional, add to INTENTIONAL_HANDLER_EXCLUSIONS."
    )


def test_commanddef_names_are_unique() -> None:
    names = [cmd.name for cmd in _COMMANDS]
    duplicates = [n for n in set(names) if names.count(n) > 1]
    assert len(names) == len(set(names)), f"Duplicate command names: {duplicates}"


def test_commanddef_handlers_are_unique() -> None:
    handlers = [cmd.handler for cmd in _COMMANDS]
    duplicates = [h for h in set(handlers) if handlers.count(h) > 1]
    assert len(handlers) == len(set(handlers)), f"Duplicate handlers: {duplicates}"


# --- /help output consistency ---


def test_help_output_mentions_all_command_names() -> None:
    registry = _make_registry()
    output_lines: list[str] = []
    registry._out = MagicMock()
    registry._out.write.side_effect = lambda s: output_lines.append(str(s))
    registry._cmd_help()
    full_output = "\n".join(output_lines)
    missing = [cmd.name for cmd in _COMMANDS if cmd.name not in full_output]
    assert not missing, f"Commands missing from /help output: {missing}"


def _help_footer(captured: list[str]) -> str:
    """Return the 'Tools: ...' footer line from captured _out writes."""
    return next(line for line in captured if line.startswith("Tools:"))


def test_help_tools_count_reads_runtime_registry() -> None:
    """The /help tool count is the LLM-visible total from
    RuntimeToolRegistry.diagnostics(), not the static config list."""
    registry = _make_registry()
    mock_registry = MagicMock()
    mock_registry.diagnostics.return_value = [
        {"name": "a", "enabled_for_llm": True},
        {"name": "b", "enabled_for_llm": True},
        {"name": "c", "disabled_reason": "offline", "enabled_for_llm": False},
    ]
    registry._ctx.services_required.runtime_tools = mock_registry
    captured: list[str] = []
    registry._out.write.side_effect = lambda s: captured.append(str(s))
    registry._cmd_help()
    assert "Tools: 2" in _help_footer(captured)


def test_help_tools_count_placeholder_when_registry_absent() -> None:
    """The /help tool count shows a neutral placeholder when the registry is absent."""
    registry = _make_registry()
    registry._ctx.services_required.runtime_tools = None
    captured: list[str] = []
    registry._out.write.side_effect = lambda s: captured.append(str(s))
    registry._cmd_help()
    assert "Tools: N/A" in _help_footer(captured)


# --- Handler lookup correctness ---


@pytest.mark.asyncio
async def test_dispatch_routes_an_exact_match_to_its_handler() -> None:
    registry = _make_registry()
    registry._cmd_reload = MagicMock()  # type: ignore[method-assign] — intentional test-only replacement of a bound method

    assert await registry.dispatch("/reload") is True

    registry._cmd_reload.assert_called_once_with()


@pytest.mark.asyncio
async def test_dispatch_routes_a_prefix_command_with_its_arguments() -> None:
    """`/mcp` is the retained prefix command the routing is asserted on."""
    registry = _make_registry()
    registry._cmd_mcp = AsyncMock()  # type: ignore[method-assign] — intentional test-only replacement of a bound method

    assert await registry.dispatch("/mcp status") is True

    registry._cmd_mcp.assert_awaited_once_with("status")


@pytest.mark.asyncio
async def test_an_unmatched_line_calls_no_handler() -> None:
    registry = _make_registry()
    registry._cmd_reload = MagicMock()  # type: ignore[method-assign] — intentional test-only replacement of a bound method

    assert await registry.dispatch("/nosuchcommand") is False

    registry._cmd_reload.assert_not_called()


def test_construction_rejects_an_unknown_handler_name() -> None:
    bad = dataclasses.replace(_COMMANDS[0], handler="_cmd_does_not_exist")
    with (
        patch("agent.commands.registry._COMMANDS", [bad]),
        pytest.raises(AttributeError, match="unknown handler"),
    ):
        _make_registry()


def test_construction_rejects_an_async_mismatch() -> None:
    sync_cmd = next(c for c in _COMMANDS if not c.is_async)
    bad = dataclasses.replace(sync_cmd, is_async=True)
    with (
        patch("agent.commands.registry._COMMANDS", [bad]),
        pytest.raises(TypeError, match="is_async"),
    ):
        _make_registry()


# --- Async dispatch ---


async def test_dispatch_help_returns_true() -> None:
    registry = _make_registry()
    result = await registry.dispatch("/help")
    assert result is True


async def test_dispatch_unknown_returns_false() -> None:
    registry = _make_registry()
    result = await registry.dispatch("/nonexistent_xyz_abc_command")
    assert result is False


async def test_dispatch_empty_returns_false() -> None:
    registry = _make_registry()
    result = await registry.dispatch("")
    assert result is False


async def test_dispatch_exact_match_async_command_is_awaited() -> None:
    """dispatch() awaits the handler for an exact-match, is_async CommandDef (e.g. /compact)."""
    from unittest.mock import AsyncMock

    registry = _make_registry()
    compact_cmd = next((c for c in _COMMANDS if c.name == "/compact"), None)
    assert compact_cmd is not None, "/compact not found in _COMMANDS"
    assert compact_cmd.prefix is False
    assert compact_cmd.is_async is True
    registry._cmd_compact = AsyncMock()  # type: ignore[method-assign] — intentional test-only monkeypatch of a bound method

    result = await registry.dispatch("/compact")

    assert result is True
    registry._cmd_compact.assert_awaited_once_with()


# --- CommandDef metadata integrity ---


def test_all_commands_have_nonempty_help() -> None:
    for cmd in _COMMANDS:
        assert cmd.help, f"CommandDef {cmd.name!r} has empty help text"


def test_all_command_names_start_with_slash() -> None:
    for cmd in _COMMANDS:
        assert cmd.name.startswith("/"), f"CommandDef {cmd.name!r} must start with '/'"


# --- Subcommand / argument contract sync (GV-023) ---


def _handler_source(handler: str) -> str:
    import inspect

    source = inspect.getsource(getattr(CommandRegistry, handler))
    if handler == "_cmd_session":
        # The maintenance subcommands are named in the route table method.
        source += inspect.getsource(CommandRegistry._maintenance_routes)
    return source


def test_every_registered_subcommand_is_handled_by_its_handler() -> None:
    """Each SubcommandSpec name appears as a string literal in its handler source."""
    missing: list[str] = []
    for cmd in _COMMANDS:
        if not cmd.subcommands:
            continue
        source = _handler_source(cmd.handler)
        for sub in cmd.subcommands:
            if f'"{sub.name}"' not in source:
                missing.append(f"{cmd.name} {sub.name}")
    assert not missing, f"Registered subcommands not handled: {missing}"


def test_mcp_registered_subcommands_equal_the_handler_valid_set() -> None:
    import asyncio

    import pytest
    from agent.commands.exceptions import UnknownSubcommandError

    registry = _make_registry()
    with pytest.raises(UnknownSubcommandError) as exc_info:
        asyncio.run(registry._cmd_mcp("no-such-subcommand"))
    mcp = next(c for c in _COMMANDS if c.name == "/mcp")
    assert set(exc_info.value.valid) == {s.name for s in mcp.subcommands}


def test_job_registered_subcommands_equal_the_handler_valid_set() -> None:
    """The /jobs handler is a sync handler, so the unknown-subcommand path is called directly."""
    import pytest
    from agent.commands.exceptions import UnknownSubcommandError

    registry = _make_registry()
    with pytest.raises(UnknownSubcommandError) as exc_info:
        registry._cmd_jobs("no-such-subcommand")
    jobs = next(c for c in _COMMANDS if c.name == "/jobs")
    assert jobs.is_async is False
    assert set(exc_info.value.valid) == {s.name for s in jobs.subcommands}


def test_help_output_lists_every_usage_line() -> None:
    """/help is generated from the definitions, so every usage line appears in it."""
    registry = _make_registry()
    captured: list[str] = []
    registry._out = MagicMock()
    registry._out.write.side_effect = lambda s: captured.append(str(s))
    registry._cmd_help()
    full_output = "\n".join(captured)
    missing = [u for cmd in _COMMANDS for u in cmd.usages() if u not in full_output]
    assert not missing, f"Usage lines missing from /help output: {missing}"


@pytest.mark.parametrize(
    "line",
    [
        "/config extra",
        "/clear nwe",
        "/clear new extra",
        "/mcp status extra",
        "/jobs status 1 2",
        "/session stats extra",
        "/session --max-sessions 1",
        "/session checkpoint BOGUS",
        "/session purge --bogus 1",
        "/session purge --max-sessions",
    ],
)
async def test_dispatch_rejects_undeclared_arguments(line: str) -> None:
    registry = _make_registry()
    registry._out = MagicMock()
    with patch.object(registry, "_invoke_handler", AsyncMock()) as invoke:
        assert await registry.dispatch(line) is True
    invoke.assert_not_awaited()
    registry._out.write_validation_error.assert_called_once()


@pytest.mark.parametrize(
    "line",
    [
        "/clear",
        "/clear new",
        "/session rename Bob's --draft title",
        "/session checkpoint full",
        "/session purge --max-sessions 3 --max-age-days 1",
        '/session export json --output "a b.json"',
        "/session recover /tmp/a b.sqlite",
        "/jobs cancel 1",
        "/session no-such-subcommand x",
    ],
)
async def test_dispatch_passes_declared_arguments(line: str) -> None:
    registry = _make_registry()
    with patch.object(registry, "_invoke_handler", AsyncMock()) as invoke:
        assert await registry.dispatch(line) is True
    invoke.assert_awaited_once()


def test_usage_lines_render_required_and_optional_arguments() -> None:
    from agent.commands.command_defs import ArgSpec, format_usage

    assert format_usage("/x", "go", (ArgSpec("id", required=True), ArgSpec("n"))) == (
        "/x go <id> [n]"
    )
    assert format_usage("/x", "", ()) == "/x"


# --- Documentation and completion set equality (REQ-007) ---

_COMMAND_INDEX_DOC = (
    Path(__file__).resolve().parents[3]
    / "docs"
    / "23_agent"
    / "agent_07_03_cli-and-commands-command-registry.md"
)


def _documented_command_names() -> set[str]:
    """Command names from the Built-in Command Index table rows."""
    return {
        line.split("|")[1].strip().strip("`")
        for line in _COMMAND_INDEX_DOC.read_text(encoding="utf-8").splitlines()
        if line.startswith("| `/")
    }


def test_documented_command_set_equals_the_registry() -> None:
    """REQ-007: the canonical documentation table lists the same command set as _COMMANDS."""
    documented = _documented_command_names()
    registered = {cmd.name for cmd in _COMMANDS}
    assert documented == registered, (
        f"missing from the table: {sorted(registered - documented)}; "
        f"extra in the table: {sorted(documented - registered)}"
    )


def test_completion_set_equals_registry_plus_reserved() -> None:
    """REQ-007: tab completion covers the registered commands plus the REPL-reserved names."""
    completion = set(completion_command_names())
    expected = {cmd.name for cmd in _COMMANDS} | set(reserved_repl_command_names())
    assert completion == expected, (
        f"missing from completion: {sorted(expected - completion)}; "
        f"extra in completion: {sorted(completion - expected)}"
    )
