#!/usr/bin/env python3
"""scripts/agent/commands/registry.py

Slash-command registry for AgentREPL.

CommandRegistry inherits command groups from mixin classes.
All _cmd_* methods operate solely on AgentContext injected in __init__,
with no dependency on AgentREPL itself.

Mixins (keep in sync with CommandRegistry base class list):
  cmd_session.py    — _SessionMixin:    /session, /jobs
  cmd_mcp.py        — _McpMixin:        /mcp commands
  cmd_config.py     — _ConfigMixin:     /config, /stats, /reload
  cmd_context.py    — _ContextMixin:    /context, /clear, /undo, /history, /compact
  registry.py       — _ToolingMixin:    /plan
  cmd_debug.py      — _DebugMixin:      /debug
  this module       — CommandRegistry:  /help

_COMMANDS ownership:
  _COMMANDS is IMPORTED from agent.commands.command_defs_list.
  It is NOT defined in this module.
  This module owns: dispatch behavior (dispatch(), which resolves the handler of the
                    matched command at call time) and the fail-fast handler
                    validation in __init__.
"""

import inspect
import logging
import sqlite3
from collections.abc import Awaitable, Callable

from agent.commands.cmd_config import _ConfigMixin
from agent.commands.cmd_context import _ContextMixin
from agent.commands.cmd_debug import _DebugMixin
from agent.commands.cmd_mcp import _McpMixin, llm_visible_tool_count
from agent.commands.cmd_session import _SessionMixin
from agent.commands.command_defs import CommandDef
from agent.commands.command_defs_list import _COMMANDS, REPL_RESERVED_COMMAND_HELP
from agent.commands.exceptions import (
    CommandDispatchError,
    CommandValidationError,
)
from agent.commands.mixin_base import MixinBase
from agent.context import AgentContext
from agent.output_port import CliOutputPort, OutputPort

__all__ = ["CommandRegistry"]

logger = logging.getLogger(__name__)


class _ToolingMixin(MixinBase):
    """Plan-mode slash-command handler."""

    def _cmd_plan(self) -> None:
        """Toggle plan mode. In plan mode, only READ_ONLY-tier tools may run.

        Every tool whose safety tier is not READ_ONLY, and every tool in
        plan_blocked_tools, is blocked automatically. This prevents writes from
        being executed while the agent is drafting a plan, guarding against
        accidental changes before the user has reviewed the proposal.
        """
        ctx = self._ctx
        ctx.conv.plan_mode = not ctx.conv.plan_mode
        state = "ON" if ctx.conv.plan_mode else "OFF"
        logger.info("Plan mode toggled: %s", state)
        self._out.write(f"Plan mode: {state}")
        if ctx.conv.plan_mode:
            self._out.write("  Blocked: every tool outside the READ_ONLY safety tier")
            if ctx.cfg.tool.plan_blocked_tools:
                self._out.write("  Additionally blocked tools:")
                for t in ctx.cfg.tool.plan_blocked_tools:
                    self._out.write(f"    - {t}")


class CommandRegistry(
    _SessionMixin,
    _McpMixin,
    _ConfigMixin,
    _ContextMixin,
    _ToolingMixin,
    _DebugMixin,
):
    """Slash-command dispatcher for AgentREPL.

    All _cmd_* methods operate solely on AgentContext injected in __init__,
    with no dependency on AgentREPL itself.
    """

    def __init__(self, ctx: AgentContext, out: OutputPort | None = None) -> None:
        """Initialize the command registry with context, output port, and handler validation."""
        self._ctx = ctx
        self._out: OutputPort = out if out is not None else CliOutputPort()
        super().__init__()
        # Fail-fast: validate all handler strings refer to existing methods.
        for _cmd in _COMMANDS:
            if not hasattr(self, _cmd.handler):
                raise AttributeError(
                    f"CommandDef references unknown handler: {_cmd.handler!r}"
                )
            handler = getattr(self, _cmd.handler)
            is_coro = inspect.iscoroutinefunction(handler)
            if is_coro != _cmd.is_async:
                kind = "coroutine function" if is_coro else "sync callable"
                raise TypeError(
                    f"Command '{_cmd.name}' handler {_cmd.handler!r} is a "
                    f"{kind}, but CommandDef.is_async={_cmd.is_async}"
                )

    def _cmd_help(self) -> None:
        """Print help and available tool count."""

        ctx = self._ctx
        tool_registry = ctx.services_required.runtime_tools
        if tool_registry is not None:
            n_tools = str(llm_visible_tool_count(tool_registry.diagnostics()))
        else:
            n_tools = "N/A"
        sid = (
            f"session {ctx.session.session_id}"
            if ctx.session.session_id
            else "no session"
        )
        self._out.write("Agent REPL — type a question and press Enter.")
        self._out.write("Conversation history is preserved within the session.")
        self._out.write("")
        self._out.write("Slash commands:")
        for cmd in _COMMANDS:
            label = cmd.name if cmd.subcommands else cmd.usage("")
            self._out.write(f"  {label:<22} {cmd.help}")
            for sub in cmd.subcommands:
                self._out.write(f"    {cmd.usage(sub.name):<34} {sub.help}")
        self._out.write("")
        self._out.write("REPL control commands:")
        for name, text in REPL_RESERVED_COMMAND_HELP.items():
            self._out.write(f"  {name:<28}{text}")
        self._out.write("")
        self._out.write(f"Tools: {n_tools}  |  LLM: {ctx.cfg.llm.llm_url}  |  {sid}")

    async def _invoke_handler(self, cmd: CommandDef, *args: str) -> None:
        """Resolve the handler for cmd at call time, then call or await it.

        The lookup happens here, for the matched command only, so a handler replaced on
        the instance after construction is the one that runs. `__init__` already proved
        the attribute exists and agrees with `cmd.is_async`.
        """
        if cmd.is_async:
            async_handler: Callable[..., Awaitable[None]] = getattr(self, cmd.handler)
            await async_handler(*args)
        else:
            sync_handler: Callable[..., None] = getattr(self, cmd.handler)
            sync_handler(*args)

    async def _run_matched_command(self, cmd: CommandDef, *args: str) -> bool:
        """Invoke a matched handler, surfacing its errors at the command boundary.

        Wraps the invocation in a single ``except Exception`` branch so a failing
        slash command renders as a command-scoped ``[error]``/``[usage]`` tag and
        returns ``True`` (matched) instead of propagating to the REPL loop's
        turn-level ``[fatal]`` path. ``BaseException`` (e.g.
        ``asyncio.CancelledError``, ``KeyboardInterrupt``) keeps propagating.
        """
        try:
            line_args = args[0] if args else ""
            cmd.validate_args(line_args)
            # A command without arguments has a parameterless handler.
            await self._invoke_handler(cmd, *((line_args,) if cmd.prefix else ()))
        except Exception as exc:  # noqa: BLE001 — command-boundary error surface; never swallow BaseException
            self._emit_command_error(cmd, exc)
        return True

    def _emit_command_error(self, cmd: CommandDef, exc: Exception) -> None:
        """Render and log a handler exception as a command-scoped error.

        ``CommandValidationError``/``CommandDispatchError`` (and
        subclasses) render as ``[usage]``; ``sqlite3.Error`` and any other exception render
        as ``[error]`` with an explicit partial-effect note for the database case.
        """
        if isinstance(
            exc,
            (CommandValidationError, CommandDispatchError),
        ):
            self._out.write_validation_error(str(exc))
        elif isinstance(exc, sqlite3.Error):
            self._out.write_error(f"{cmd.name}: {exc} — the effect may be partial")
        else:
            self._out.write_error(str(exc))
        logger.error("command %s failed: %s: %s", cmd.name, exc.__class__.__name__, exc)

    async def dispatch(self, line: str) -> bool:
        """Dispatch a slash command; return True if matched, False otherwise.

        Commands are looked up in _COMMANDS with exact boundary matching
        (line == name or line.startswith(name + " ")) to prevent substring
        false-positives. A command that takes no arguments still matches when
        arguments follow, so they are reported as a usage error.
        """
        if not isinstance(line, str):
            raise TypeError(f"dispatch() requires str, got {type(line).__name__}")
        if not line:
            return False
        for cmd in _COMMANDS:
            if line == cmd.name or line.startswith(cmd.name + " "):
                args = line[len(cmd.name) :].strip()
                return await self._run_matched_command(cmd, args)

        return False
        for cmd in _COMMANDS:
            if cmd.prefix:
                if line == cmd.name or line.startswith(cmd.name + " "):
                    args = line[len(cmd.name) :].strip()
                    return await self._run_matched_command(cmd, args)
            else:
                if line == cmd.name:
                    return await self._run_matched_command(cmd)

        return False
