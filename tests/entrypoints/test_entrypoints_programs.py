"""tests/entrypoints/test_entrypoints_programs.py — the program table and runner (REQ-001)."""

from __future__ import annotations

import re
import sys
import types
from pathlib import Path

import pytest
from entrypoints import programs
from shared.config_loader import ConfigLoader

from tests.mcp_servers._server_inventory import config_key, discovered_servers

REPO_ROOT = Path(__file__).resolve().parents[2]
BUILD = (REPO_ROOT / "deploy" / "build_binaries.sh").read_text(encoding="utf-8")
ROWS = re.findall(
    r'^\s*"([a-z_.]+):(mcp_[a-z_]+):(\w+):(\w+\.toml)"', BUILD, re.MULTILINE
)


def _servers() -> dict[str, programs.ProgramEntry]:
    return {k: v for k, v in programs.PROGRAMS.items() if v.server}


def test_table_matches_the_build_script_rows() -> None:
    assert len(ROWS) == 10
    assert {n: (e.module, e.attr, e.config) for n, e in _servers().items()} == {
        name: (module, cls, config) for module, name, cls, config in ROWS
    }
    assert set(programs.PROGRAMS) == {"agent", "eventbus", *(r[1] for r in ROWS)}


def test_non_server_rows_match_their_launchers() -> None:
    assert programs.PROGRAMS["agent"] == programs.ProgramEntry("agent.repl", "main")
    assert programs.PROGRAMS["eventbus"] == programs.ProgramEntry(
        "eventbus.app", "_main"
    )
    eventbus = (REPO_ROOT / "deploy" / "build_eventbus_binary.sh").read_text(
        encoding="utf-8"
    )
    assert "eventbus.app" in eventbus
    assert "import _main" in eventbus


def test_table_matches_the_server_inventory_and_the_configured_commands() -> None:
    inventory = {
        f"mcp_{config_key(meta)}": (meta.module, meta.class_name)
        for meta in discovered_servers()
    }
    assert {n: (e.module, e.attr) for n, e in _servers().items()} == inventory
    config = (REPO_ROOT / "config" / "agent.toml").read_text(encoding="utf-8")
    assert set(re.findall(r"/opt/llm/bin/(mcp_\w+)", config)) == set(_servers())


def test_server_is_restricted_before_it_is_imported_and_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    class FakeServer:
        def run_http(self) -> None:
            calls.append("run_http")

    def fake_import(name: str) -> types.SimpleNamespace:
        calls.append(f"import {name}")
        return types.SimpleNamespace(ShellMCPServer=FakeServer)

    monkeypatch.setattr(programs.importlib, "import_module", fake_import)
    monkeypatch.setattr(
        ConfigLoader, "restrict_to", lambda name: calls.append(f"restrict {name}")
    )
    monkeypatch.setattr(sys, "argv", ["x"])

    assert programs.run_program("mcp_shell", ["--x"]) == 0
    assert calls == [
        "restrict shell_mcp_server.toml",
        "import mcp_servers.shell.shell_server",
        "run_http",
    ]
    assert sys.argv == ["mcp_shell", "--x"]


@pytest.mark.parametrize(
    ("program", "attr"), [("agent", "main"), ("eventbus", "_main")]
)
def test_program_without_config_is_not_restricted(
    monkeypatch: pytest.MonkeyPatch, program: str, attr: str
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(
        programs.importlib,
        "import_module",
        lambda name: types.SimpleNamespace(**{attr: lambda: calls.append(name)}),
    )
    monkeypatch.setattr(ConfigLoader, "restrict_to", lambda name: calls.append(name))
    monkeypatch.setattr(sys, "argv", ["x"])

    assert programs.run_program(program, []) == 0
    assert calls == [programs.PROGRAMS[program].module]


def test_an_exception_of_the_target_propagates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom() -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(
        programs.importlib,
        "import_module",
        lambda name: types.SimpleNamespace(main=boom),
    )
    monkeypatch.setattr(sys, "argv", ["x"])

    with pytest.raises(RuntimeError, match="boom"):
        programs.run_program("agent", [])


def test_import_targets_lists_every_module() -> None:
    assert programs.import_targets() == tuple(
        e.module for e in programs.PROGRAMS.values()
    )
