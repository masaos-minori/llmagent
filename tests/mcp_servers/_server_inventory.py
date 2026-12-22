"""tests/mcp_servers/_server_inventory.py
The one test-side inventory of the production MCP servers.

Tests that need "every server" take the list from here instead of keeping a ten-row
literal. The inventory is `mcp_launcher.discover_server_metadata()`: it reads the
`*_server.py` sources with `ast` and imports no server module. That discovery silently
skips a class whose literals it cannot read and overwrites a duplicate key, so
`discovered_servers` also counts the `MCPServer` subclasses itself and fails when the
two numbers differ; a server cannot drop out of the tests unnoticed.

Per-server characterization data (labels, log file names, approved GET sets, token
variables) stays in each test, keyed by module; `assert_table_covers_inventory` checks
such a table against the inventory.

Source plan: plans/done/20261222-221207_mcpconv002_server-inventory-source.md.
"""

from __future__ import annotations

import ast
from collections.abc import Iterable
from pathlib import Path
from unittest.mock import patch

import mcp_launcher
from mcp_launcher import ServerMeta

_CONFIG_SUFFIX = "_mcp_server.toml"


def _discover(scripts_dir: Path | None) -> list[ServerMeta]:
    """Run the launcher discovery, on a synthetic tree when `scripts_dir` is given."""
    if scripts_dir is None:
        return list(mcp_launcher.discover_server_metadata().values())
    with (
        patch.object(mcp_launcher, "_SCRIPTS_DIR", scripts_dir),
        patch.object(mcp_launcher, "_SERVERS_DIR", scripts_dir / "mcp_servers"),
    ):
        return list(mcp_launcher.discover_server_metadata().values())


def count_server_subclasses(scripts_dir: Path | None = None) -> int:
    """Count the top-level `class X(MCPServer)` nodes in every `*_server.py` file.

    An unparsable file raises here; the launcher discovery would skip it with a warning.
    """
    root = (
        scripts_dir if scripts_dir is not None else Path(mcp_launcher._SCRIPTS_DIR)
    ) / "mcp_servers"
    count = 0
    for path in sorted(root.rglob("*_server.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and any(
                isinstance(base, ast.Name) and base.id == "MCPServer"
                for base in node.bases
            ):
                count += 1
    return count


def omission_problems(found: int, subclasses: int) -> list[str]:
    """Return the problem when discovery returned fewer or more servers than the tree holds."""
    if found == subclasses:
        return []
    return [
        f"discovery returned {found} servers but the tree holds {subclasses} "
        "MCPServer subclasses (a class whose server_name, own_config_file, or "
        "http_port is not a literal, or a duplicate server_key)"
    ]


def assert_discovery_complete(found: int, scripts_dir: Path | None = None) -> None:
    """Fail when `found` differs from the number of `MCPServer` subclasses in the tree."""
    problems = omission_problems(found, count_server_subclasses(scripts_dir))
    assert not problems, "; ".join(problems)


def discovered_servers(scripts_dir: Path | None = None) -> list[ServerMeta]:
    """Return the discovered servers sorted by module path, after the omission guard."""
    servers = sorted(_discover(scripts_dir), key=lambda meta: meta.module)
    assert_discovery_complete(len(servers), scripts_dir)
    return servers


def server_modules() -> list[str]:
    """Return the module path of every server, sorted."""
    return [meta.module for meta in discovered_servers()]


def server_classes() -> list[tuple[str, str]]:
    """Return `(module, class_name)` for every server, in module order."""
    return [(meta.module, meta.class_name) for meta in discovered_servers()]


def config_key(meta: ServerMeta) -> str:
    """Return the config file stem, which is also the `config/agent.toml` section key."""
    return meta.own_config_file.removesuffix(_CONFIG_SUFFIX)


def coverage_problems(table_modules: Iterable[str], table_name: str) -> list[str]:
    """Return the modules a per-server table lacks or holds beyond the inventory."""
    table = set(table_modules)
    inventory = set(server_modules())
    problems = []
    if missing := sorted(inventory - table):
        problems.append(f"{table_name} lacks: {', '.join(missing)}")
    if extra := sorted(table - inventory):
        problems.append(f"{table_name} holds unknown modules: {', '.join(extra)}")
    return problems


def assert_table_covers_inventory(
    table_modules: Iterable[str], table_name: str
) -> None:
    """Fail when the keys of a per-server table differ from the inventory."""
    problems = coverage_problems(table_modules, table_name)
    assert not problems, "; ".join(problems)
