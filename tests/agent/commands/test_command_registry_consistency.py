"""tests/test_command_registry_consistency.py
Validate CommandDef/handler consistency for all built-in slash commands.
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from unittest.mock import MagicMock

import pytest
from agent.commands.command_defs_list import (
    _COMMANDS,
    REPL_RESERVED_COMMAND_HELP,
    REPL_RESERVED_COMMANDS,
)
from agent.commands.registry import CommandRegistry


@pytest.fixture()
def registry() -> CommandRegistry:
    ctx = MagicMock()
    out = SimpleNamespace(
        write=lambda msg: None,
        write_error=lambda msg: None,
        write_validation_error=lambda msg: None,
    )
    return CommandRegistry(ctx=ctx, out=out)


class TestReservedCommandOwner:
    """`command_defs_list` owns the REPL-reserved set; its consumers read it."""

    def test_the_set_is_derived_from_the_help_mapping(self) -> None:
        assert REPL_RESERVED_COMMANDS == frozenset(REPL_RESERVED_COMMAND_HELP)
        assert "/exit" in REPL_RESERVED_COMMANDS
        assert not REPL_RESERVED_COMMANDS & {cmd.name for cmd in _COMMANDS}

    def test_repl_returns_the_shared_constant(self) -> None:
        from agent.repl import reserved_repl_command_names

        assert reserved_repl_command_names() == REPL_RESERVED_COMMANDS

    def test_help_renders_the_reserved_lines_byte_for_byte(self) -> None:
        lines: list[str] = []
        ctx = MagicMock()
        ctx.session.session_id = ""
        ctx.services_required.runtime_tools = None
        out = SimpleNamespace(write=lines.append)
        CommandRegistry(ctx=ctx, out=out)._cmd_help()

        start = lines.index("REPL control commands:")
        assert lines[start + 1] == "  /exit" + " " * 23 + "Exit the REPL"


class TestCommandRegistryConsistency:
    def test_all_handlers_exist_on_registry(self, registry: CommandRegistry) -> None:
        missing = [
            cmd.handler for cmd in _COMMANDS if not hasattr(registry, cmd.handler)
        ]
        assert missing == [], f"Handlers missing from CommandRegistry: {missing}"

    def test_async_handlers_are_coroutines(self, registry: CommandRegistry) -> None:
        errors = []
        for cmd in _COMMANDS:
            if cmd.is_async and hasattr(registry, cmd.handler):
                fn = getattr(registry, cmd.handler)
                if not inspect.iscoroutinefunction(fn):
                    errors.append(cmd.handler)
        assert errors == [], f"Expected coroutines but got sync: {errors}"

    def test_sync_handlers_are_not_coroutines(self, registry: CommandRegistry) -> None:
        errors = []
        for cmd in _COMMANDS:
            if not cmd.is_async and hasattr(registry, cmd.handler):
                fn = getattr(registry, cmd.handler)
                if inspect.iscoroutinefunction(fn):
                    errors.append(cmd.handler)
        assert errors == [], f"Expected sync but got coroutines: {errors}"

    def test_is_async_handler_mismatch_raises_at_construction(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """AC-1: a CommandDef whose is_async disagrees with its handler kind
        fails CommandRegistry construction with a TypeError naming all three
        pieces (command, handler, kind)."""
        import agent.commands.registry as registry

        target = registry._COMMANDS[0]
        flipped = [
            dataclasses.replace(cmd, is_async=not cmd.is_async)
            if cmd is target
            else cmd
            for cmd in registry._COMMANDS
        ]
        monkeypatch.setattr(registry, "_COMMANDS", flipped)

        ctx = MagicMock()
        out = SimpleNamespace(
            write=lambda msg: None,
            write_error=lambda msg: None,
            write_validation_error=lambda msg: None,
        )
        with pytest.raises(TypeError) as excinfo:
            registry.CommandRegistry(ctx=ctx, out=out)

        message = str(excinfo.value)
        assert target.name in message
        assert target.handler in message
        assert "async" in message.lower()

    def test_exact_handlers_have_no_required_params(
        self, registry: CommandRegistry
    ) -> None:
        errors = []
        for cmd in _COMMANDS:
            if not cmd.prefix and hasattr(registry, cmd.handler):
                fn = getattr(registry, cmd.handler)
                sig = inspect.signature(fn)
                required = [
                    p
                    for p in sig.parameters.values()
                    if p.kind
                    in (
                        inspect.Parameter.POSITIONAL_OR_KEYWORD,
                        inspect.Parameter.POSITIONAL_ONLY,
                    )
                    and p.default is inspect.Parameter.empty
                ]
                if required:
                    errors.append(
                        f"{cmd.handler}: required params {[p.name for p in required]}"
                    )
        assert errors == [], f"Exact-match handlers with required params: {errors}"

    def test_prefix_handlers_accept_args_param(self, registry: CommandRegistry) -> None:
        errors = []
        for cmd in _COMMANDS:
            if cmd.prefix and hasattr(registry, cmd.handler):
                fn = getattr(registry, cmd.handler)
                sig = inspect.signature(fn)
                positional = [
                    p
                    for p in sig.parameters.values()
                    if p.kind
                    in (
                        inspect.Parameter.POSITIONAL_OR_KEYWORD,
                        inspect.Parameter.POSITIONAL_ONLY,
                        inspect.Parameter.VAR_POSITIONAL,
                    )
                ]
                if not positional:
                    errors.append(cmd.handler)
        assert errors == [], f"Prefix handlers missing positional param: {errors}"

    def test_job_handler_is_defined_in_an_existing_mixin(
        self, registry: CommandRegistry
    ) -> None:
        """Row 41, step 2: the job handler lives inside an existing mixin.

        A new `*Mixin` class would move the counts asserted by
        TestCommandRegistryMixinCount, so the handler is expected on one of the bases
        the registry already composes (REQ-010).
        """
        from agent.commands.cmd_session import _SessionMixin

        jobs = next((cmd for cmd in _COMMANDS if cmd.name == "/jobs"), None)
        assert jobs is not None, "/jobs must be registered in _COMMANDS"
        handler = jobs.handler
        owner = next(
            (cls for cls in inspect.getmro(type(registry)) if handler in cls.__dict__),
            None,
        )
        assert owner is _SessionMixin, f"{handler} is not defined in an existing mixin"


class TestCompletionDriftGuard:
    """Regression coverage for requires/20260716_16_require.md: SLASH_COMMANDS
    (tab completion) and _COMMANDS (the command registry) must not drift
    apart silently -- see docs/23_agent/agent_01_system-overview.md
    §Current behavior."""

    def test_slash_commands_equals_registered_commands_plus_reserved(self) -> None:
        from agent.repl import completion_command_names, reserved_repl_command_names

        registered_names = frozenset(cmd.name for cmd in _COMMANDS)
        expected = registered_names | reserved_repl_command_names()

        assert completion_command_names() == expected

    def test_job_command_is_a_completion_candidate(self) -> None:
        """Row 41, step 1: `/jobs` is completable through the registered set (REQ-001, AC-7)."""
        from agent.repl import completion_command_names

        assert "/jobs" in completion_command_names()


class TestCommandRegistryMixinCount:
    """Regression coverage for requires/20260716_16_require.md: the
    documented CommandRegistry mixin count (6 direct + 2 nested via
    _ConfigMixin = 8 total) must stay in sync with the actual MRO. The `/memory`
    mixin is removed by amem008 row 73, so the pin follows the reduced MRO.

    Limitation: this counts classes whose name ends in "Mixin" via
    inspect.getmro() -- if a future mixin is renamed without the "Mixin"
    suffix, this count would silently miss it. Keep the naming convention
    consistent with the existing agent/commands/cmd_*.py mixins.
    """

    def test_removed_mixin_is_not_wired(self) -> None:
        """REQ-003: the removed export mixin is no longer a base of the registry, and
        `/compact` has one owner."""
        mixin_names = [cls.__name__ for cls in inspect.getmro(CommandRegistry)]
        assert "_RagExportMixin" not in mixin_names
        owner = next(
            (
                cls
                for cls in inspect.getmro(CommandRegistry)
                if "_cmd_compact" in cls.__dict__
            ),
            None,
        )
        assert owner is not None and owner.__name__ == "_ContextMixin", (
            f"/compact is not owned by _ContextMixin: {owner}"
        )

    def test_total_mixin_count_matches_documented_total(self) -> None:
        mixin_classes = [
            cls
            for cls in inspect.getmro(CommandRegistry)
            if cls.__name__.endswith("Mixin")
        ]
        assert len(mixin_classes) == 8, (
            f"Expected 8 *Mixin classes in CommandRegistry's MRO, found "
            f"{len(mixin_classes)}: {[c.__name__ for c in mixin_classes]}"
        )

    def test_direct_base_mixin_count_is_6(self) -> None:
        direct_mixins = [
            base
            for base in CommandRegistry.__bases__
            if base.__name__.endswith("Mixin")
        ]
        assert len(direct_mixins) == 6, (
            f"Expected 6 direct *Mixin base classes, found {len(direct_mixins)}: {[c.__name__ for c in direct_mixins]}"
        )


class TestCommandErrorContract:
    """REQ-004: a dispatch-level usage error renders as [usage] at the command
    boundary, not as a generic error."""

    def test_unknown_subcommand_renders_as_usage_error(self) -> None:
        from agent.commands.exceptions import UnknownSubcommandError

        rendered: dict[str, str] = {}
        out = SimpleNamespace(
            write=lambda msg: None,
            write_error=lambda msg: rendered.setdefault("error", msg),
            write_validation_error=lambda msg: rendered.setdefault("usage", msg),
        )
        registry = CommandRegistry(ctx=MagicMock(), out=out)
        cmd = next(c for c in _COMMANDS if c.name == "/debug")
        registry._emit_command_error(cmd, UnknownSubcommandError("stats", ("memory",)))

        assert "usage" in rendered, f"rendered as {rendered}"
        assert "error" not in rendered

    def test_usage_tuple_names_only_classes_with_a_raise_site(self) -> None:
        """REQ-005: the [usage] tuple names only error kinds with a raise site."""
        source_path = inspect.getsourcefile(CommandRegistry) or ""
        source = Path(source_path).read_text(encoding="utf-8")
        tree = ast.parse(source)
        func = next(
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef) and node.name == "_emit_command_error"
        )
        tuple_literal = next(
            node.args[1]
            for node in ast.walk(func)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "isinstance"
            and isinstance(node.args[1], ast.Tuple)
        )
        assert [cast("ast.Name", elt).id for elt in tuple_literal.elts] == [
            "CommandValidationError",
            "CommandDispatchError",
        ], tuple_literal
