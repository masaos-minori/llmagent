"""scripts/entrypoints/llmctl.py — the `llmctl <module> [args]` command table.

Reproduces the launcher heredoc of `deploy/build_llmctl_binary.sh`: the same
commands, config restrictions, messages, and exit codes.
"""

from __future__ import annotations

import importlib
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True, slots=True)
class CommandEntry:
    """One command: the function to call and the config to restrict to."""

    func: str = "main"
    config: str | None = None


COMMANDS: Final[dict[str, CommandEntry]] = {
    "agent.workflow.validate": CommandEntry(),
    "audit_store.writer_main": CommandEntry(config="audit_writer.toml"),
    "db.archive_dir": CommandEntry(config="agent.toml"),
    "db.create_schema": CommandEntry(func="cli_main"),
    "db.recovery_drill": CommandEntry(func="cli_main"),
    "db.schema_gate": CommandEntry(config="agent.toml"),
    "eventbus.db_tools": CommandEntry(),
    "eventbus.health_predicate": CommandEntry(),
    "eventbus.token_preflight": CommandEntry(),
    "rag.ingestion.chunk_splitter": CommandEntry(config="chunk_splitter.toml"),
    "rag.ingestion.crawler": CommandEntry(config="crawler.toml"),
    "rag.ingestion.ingester": CommandEntry(config="ingester.toml"),
    "shared.mcp_dedup_init": CommandEntry(),
    "shared.toml_get": CommandEntry(),
}


def _usage() -> None:
    sys.stdout.write("usage: llmctl <module> [args...]\n")
    for name in sorted(COMMANDS):
        sys.stdout.write(f"  {name}\n")


def _check_imports() -> int:
    for name in COMMANDS:
        importlib.import_module(name)
    sys.stdout.write(f"llmctl: {len(COMMANDS)} modules import cleanly\n")
    return 0


def main(argv: Sequence[str]) -> int:
    """Run the command named by `argv[0]`; `argv` excludes the program name."""
    if not argv or argv[0] in ("-h", "--help", "--list"):
        _usage()
        return 0 if argv else 2
    name = argv[0]
    if name == "--check-imports":
        return _check_imports()
    entry = COMMANDS.get(name)
    if entry is None:
        sys.stderr.write(f"llmctl: unknown module {name!r} (see --list)\n")
        return 2
    sys.argv = list(argv)
    handler = getattr(importlib.import_module(name), entry.func)
    if entry.config is not None:
        from shared.config_loader import ConfigLoader

        ConfigLoader.restrict_to(entry.config)
    code: int | None = handler()
    return 0 if code is None else code


def import_targets() -> tuple[str, ...]:
    """Modules the table imports, in table order."""
    return tuple(COMMANDS)
