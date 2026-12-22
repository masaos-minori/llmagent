"""tests/mcp_servers/test_server_inventory_drift.py
The server inventory, the launcher discovery, and the `ENTRIES` table must agree.

`deploy/build_binaries.sh` lists every server in `ENTRIES`; `_server_inventory` lists them
from the sources. A server added to one and not the other fails here. Negative cases run on
a synthetic copy of `scripts/mcp_servers` under `tmp_path`, never on the real tree.

Source plan: plans/done/20261222-221207_mcpconv002_server-inventory-source.md.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import mcp_launcher
import pytest

from tests.mcp_servers._server_inventory import (
    assert_discovery_complete,
    count_server_subclasses,
    discovered_servers,
)

_ROOT = Path(__file__).resolve().parents[2]
_EXTRA_SERVER = """
from mcp_servers.server import MCPServer


class ExtraMCPServer(MCPServer):
    server_name = "extra-mcp"
    own_config_file = "extra_mcp_server.toml"
    http_port = 9999
"""
_UNREADABLE_SERVER = """
from mcp_servers.server import MCPServer

_PORT = 9998


class OpaqueMCPServer(MCPServer):
    server_name = "opaque-mcp"
    own_config_file = "opaque_mcp_server.toml"
    http_port = _PORT
"""


def entries_set() -> set[tuple[str, str, str]]:
    """Return `(module, class, config file)` of every `ENTRIES` row of build_binaries.sh."""
    text = (_ROOT / "deploy" / "build_binaries.sh").read_text(encoding="utf-8")
    block = text[text.index("ENTRIES=(") : text.index("\n)\n", text.index("ENTRIES=("))]
    parsed = set()
    for row in re.findall(r'"([^"]+)"', block):
        module, _name, cls, cfg = row.split(":")
        if cls:
            parsed.add((module, cls, cfg))
    return parsed


def entries_problems(
    entries: set[tuple[str, str, str]], inventory: set[tuple[str, str, str]]
) -> list[str]:
    """Return what `ENTRIES` lacks or holds beyond the inventory."""
    problems = []
    if missing := sorted(inventory - entries):
        problems.append(f"ENTRIES lacks: {missing}")
    if extra := sorted(entries - inventory):
        problems.append(f"ENTRIES holds unknown rows: {extra}")
    return problems


def _inventory_set(
    scripts_dir: Path | None = None,
) -> set[tuple[str, str, str]]:
    return {
        (meta.module, meta.class_name, meta.own_config_file)
        for meta in discovered_servers(scripts_dir)
    }


@pytest.fixture
def synthetic_scripts(tmp_path: Path) -> Path:
    """A copy of the real `scripts/mcp_servers` python sources under `tmp_path`."""
    dest = tmp_path / "scripts"
    shutil.copytree(
        Path(mcp_launcher._SCRIPTS_DIR) / "mcp_servers",
        dest / "mcp_servers",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    return dest


def test_the_inventory_holds_ten_servers() -> None:
    assert len(discovered_servers()) == 10


def test_entries_equal_the_inventory() -> None:
    assert entries_problems(entries_set(), _inventory_set()) == []


def test_discovery_equals_the_subclass_count() -> None:
    assert_discovery_complete(len(discovered_servers()))
    assert count_server_subclasses() == len(discovered_servers())


def test_entries_missing_a_server_is_reported() -> None:
    inventory = _inventory_set()
    entries = set(inventory)
    dropped = sorted(entries)[0]
    entries.discard(dropped)
    problems = entries_problems(entries, inventory)
    assert problems
    assert dropped[0] in problems[0]


def test_extra_server_file_shows_in_the_inventory_and_fails_entries(
    synthetic_scripts: Path,
) -> None:
    extra = synthetic_scripts / "mcp_servers" / "extra" / "extra_server.py"
    extra.parent.mkdir()
    extra.write_text(_EXTRA_SERVER, encoding="utf-8")
    servers = discovered_servers(synthetic_scripts)
    assert len(servers) == 11
    assert entries_problems(entries_set(), _inventory_set(synthetic_scripts))


def test_unreadable_subclass_fails_the_omission_guard(
    synthetic_scripts: Path,
) -> None:
    opaque = synthetic_scripts / "mcp_servers" / "opaque" / "opaque_server.py"
    opaque.parent.mkdir()
    opaque.write_text(_UNREADABLE_SERVER, encoding="utf-8")
    with pytest.raises(AssertionError, match="discovery returned 10 servers"):
        discovered_servers(synthetic_scripts)
