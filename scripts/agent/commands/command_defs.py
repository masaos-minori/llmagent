#!/usr/bin/env python3
"""scripts/agent/commands/command_defs.py

Declarative slash-command definition classes for CommandRegistry.

Owns:
  ArgSpec        — one argument of a command or subcommand (token, required, default)
  SubcommandSpec — metadata for one subcommand (name, help, arguments)
  CommandDef     — metadata for one slash command (name, prefix, is_async, handler, help,
                   arguments, subcommands)

Does NOT own:
  _COMMANDS — the list of all built-in slash commands is defined in
              agent.commands.command_defs_list.  To add or remove a built-in
              command, edit that module, not this one.

Import from here:  from agent.commands.command_defs import ArgSpec, CommandDef, SubcommandSpec
"""

from __future__ import annotations

import shlex
from dataclasses import dataclass, field

from agent.commands.exceptions import CommandValidationError


@dataclass(frozen=True)
class ArgSpec:
    """One argument of a command or subcommand.

    token is the literal argument text without its brackets (e.g. "n",
    "markdown|md|json", "--branch <branch>"); required renders it as <token>,
    otherwise as [token]. default is the value used when an optional argument
    is omitted (None = no default). choices limits the accepted values (compared
    case-insensitively when ignore_case is set; empty = any value). variadic marks a
    free-text argument that takes the rest of the line. A token starting with "--"
    is an option that takes one value.
    """

    token: str
    required: bool = False
    default: str | None = None
    choices: tuple[str, ...] = ()
    ignore_case: bool = False
    variadic: bool = False

    def accepts(self, value: str) -> bool:
        """Return whether value is one of the choices (always True without choices)."""
        if not self.choices:
            return True
        if self.ignore_case:
            return value.lower() in {c.lower() for c in self.choices}
        return value in self.choices

    def render(self) -> str:
        """Return the argument as it appears in a usage line."""
        return f"<{self.token}>" if self.required else f"[{self.token}]"


def format_usage(command: str, subcommand: str, args: tuple[ArgSpec, ...]) -> str:
    """Return the usage line, e.g. "/session list [n]"."""
    parts = [command, subcommand, *(a.render() for a in args)]
    return " ".join(p for p in parts if p)


@dataclass
class SubcommandSpec:
    """Declarative metadata for one subcommand."""

    name: str
    help: str
    args: tuple[ArgSpec, ...] = ()


@dataclass
class CommandDef:
    """Declarative metadata for one slash command."""

    name: str  # e.g. "/help"
    prefix: bool  # True = takes arguments (passed to the handler); False = takes none
    is_async: bool
    handler: str  # method name on CommandRegistry
    help: str  # one-line description shown in /help output
    subcommands: list[SubcommandSpec] = field(default_factory=list)
    args: tuple[ArgSpec, ...] = ()  # arguments of the command itself (no subcommand)

    def usages(self) -> list[str]:
        """Return every usage line of this command (subcommand forms, else the bare form)."""
        if self.subcommands:
            return [format_usage(self.name, s.name, s.args) for s in self.subcommands]
        return [format_usage(self.name, "", self.args)]

    def usage(self, subcommand: str) -> str:
        """Return the usage line of one subcommand; an empty name gives the bare form.

        Raises KeyError for a name this command does not define.
        """
        if not subcommand:
            return format_usage(self.name, "", self.args)
        for spec in self.subcommands:
            if spec.name == subcommand:
                return format_usage(self.name, spec.name, spec.args)
        raise KeyError(subcommand)

    def validate_args(self, line_args: str) -> None:
        """Reject arguments this definition does not declare.

        An unknown subcommand passes: the handler reports it together with the valid
        names. Missing required arguments and value ranges stay with the handler.
        Argument values are never echoed, because they may carry a secret or a path.

        Raises CommandValidationError with the usage line.
        """
        tokens = line_args.split()
        if not tokens:
            return
        if not self.subcommands:
            _check_tokens(self.usage(""), self.args, line_args)
            return
        for spec in self.subcommands:
            if spec.name == tokens[0]:
                rest = line_args.strip()[len(spec.name) :]
                _check_tokens(self.usage(spec.name), spec.args, rest)
                return
        if tokens[0].startswith("--"):
            raise CommandValidationError(f"{self.name}: a subcommand is required first")


def _check_tokens(usage: str, specs: tuple[ArgSpec, ...], rest: str) -> None:
    """Check the argument text of one command or subcommand against its specs."""
    # Free text may hold quotes and dashes, so it is not tokenized.
    if any(spec.variadic for spec in specs):
        return
    try:
        tokens = shlex.split(rest)
    except ValueError:
        raise CommandValidationError(f"{usage}: unbalanced quotes") from None
    options = {s.token.split()[0]: s for s in specs if s.token.startswith("--")}
    positional = [s for s in specs if not s.token.startswith("--")]
    seen: set[str] = set()
    used = 0
    remaining = iter(tokens)
    for token in remaining:
        if token.startswith("--"):
            if token not in options:
                raise CommandValidationError(f"{usage}: unknown option")
            if token in seen:
                raise CommandValidationError(f"{usage}: {token} given more than once")
            seen.add(token)
            value = next(remaining, None)
            if value is None or value.startswith("--"):
                raise CommandValidationError(f"{usage}: {token} requires a value")
        elif used >= len(positional):
            raise CommandValidationError(f"{usage}: too many arguments")
        elif not positional[used].accepts(token):
            raise CommandValidationError(f"{usage}: invalid argument")
        else:
            used += 1


__all__ = ["ArgSpec", "CommandDef", "SubcommandSpec", "format_usage"]
