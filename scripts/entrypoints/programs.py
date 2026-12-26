"""scripts/entrypoints/programs.py — program table for agent, eventbus, and the MCP servers.

The single source of program names: `tools/_module_set.py` derives its hard-linked
program names from this table (with `llmctl` added as the dispatcher name).
Targets are dotted names, so nothing is imported until its program runs, and the
config restriction of an MCP server precedes the import of its module.
"""

from __future__ import annotations

import importlib
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True, slots=True)
class ProgramEntry:
    """One program: the module, its function or server class, and its config."""

    module: str
    attr: str
    config: str | None = None
    server: bool = False


PROGRAMS: Final[dict[str, ProgramEntry]] = {
    "agent": ProgramEntry("agent.repl", "main"),
    "eventbus": ProgramEntry("eventbus.app", "_main"),
    "mcp_shell": ProgramEntry(
        "mcp_servers.shell.shell_server",
        "ShellMCPServer",
        "shell_mcp_server.toml",
        server=True,
    ),
    "mcp_git": ProgramEntry(
        "mcp_servers.git.git_server",
        "GitMCPServer",
        "git_mcp_server.toml",
        server=True,
    ),
    "mcp_web_search": ProgramEntry(
        "mcp_servers.web_search.web_search_server",
        "WebSearchMCPServer",
        "web_search_mcp_server.toml",
        server=True,
    ),
    "mcp_file_delete": ProgramEntry(
        "mcp_servers.file.delete_server",
        "FileDeleteMCPServer",
        "file_delete_mcp_server.toml",
        server=True,
    ),
    "mcp_file_write": ProgramEntry(
        "mcp_servers.file.write_server",
        "FileWriteMCPServer",
        "file_write_mcp_server.toml",
        server=True,
    ),
    "mcp_file_read": ProgramEntry(
        "mcp_servers.file.read_server",
        "FileReadMCPServer",
        "file_read_mcp_server.toml",
        server=True,
    ),
    "mcp_github": ProgramEntry(
        "mcp_servers.github.github_server",
        "GithubMCPServer",
        "github_mcp_server.toml",
        server=True,
    ),
    "mcp_cicd": ProgramEntry(
        "mcp_servers.cicd.cicd_server",
        "CiCdMCPServer",
        "cicd_mcp_server.toml",
        server=True,
    ),
    "mcp_rag_pipeline": ProgramEntry(
        "mcp_servers.rag_pipeline.rag_pipeline_server",
        "RagPipelineMCPServer",
        "rag_pipeline_mcp_server.toml",
        server=True,
    ),
    "mcp_mdq": ProgramEntry(
        "mcp_servers.mdq.mdq_server",
        "MdqMCPServer",
        "mdq_mcp_server.toml",
        server=True,
    ),
}


def run_program(program: str, args: Sequence[str]) -> int:
    """Run one program of the table; an exception of the target propagates."""
    entry = PROGRAMS[program]
    sys.argv = [program, *args]
    if entry.config is not None:
        from shared.config_loader import ConfigLoader

        ConfigLoader.restrict_to(entry.config)
    target = getattr(importlib.import_module(entry.module), entry.attr)
    if entry.server:
        target().run_http()
    else:
        target()
    return 0


def import_targets() -> tuple[str, ...]:
    """Modules the table imports, in table order."""
    return tuple(entry.module for entry in PROGRAMS.values())
