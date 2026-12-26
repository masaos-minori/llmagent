"""tests/entrypoints/test_entrypoints_llmctl.py — the llmctl command table (REQ-001)."""

from __future__ import annotations

import re
import sys
import types
from pathlib import Path

import pytest
from entrypoints import llmctl
from shared.config_loader import ConfigLoader

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (REPO_ROOT / "deploy" / "build_llmctl_binary.sh").read_text(encoding="utf-8")


def test_table_matches_the_build_script_launcher() -> None:
    functions = {
        name: (module, func, config or None)
        for name, module, func, config in re.findall(
            r"def (_\w+)\(\):\n    from ([\w.]+) import (\w+)\n\n"
            r'(?:    _restrict\("([\w.]+)"\)\n)?',
            SCRIPT,
        )
    }
    commands = dict(re.findall(r'^    "([\w.]+)": (_\w+),$', SCRIPT, re.MULTILINE))
    assert len(commands) == 14
    expected = {name: functions[handler][1:] for name, handler in commands.items()}
    assert {n: (e.func, e.config) for n, e in llmctl.COMMANDS.items()} == expected
    assert all(functions[handler][0] == name for name, handler in commands.items())


@pytest.mark.parametrize(("argv", "code"), [([], 2), (["--list"], 0), (["-h"], 0)])
def test_usage(capsys: pytest.CaptureFixture[str], argv: list[str], code: int) -> None:
    assert llmctl.main(argv) == code
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "usage: llmctl <module> [args...]"
    assert lines[1:] == [f"  {name}" for name in sorted(llmctl.COMMANDS)]


def test_help_is_usage(capsys: pytest.CaptureFixture[str]) -> None:
    assert llmctl.main(["--help"]) == 0
    assert "usage: llmctl" in capsys.readouterr().out


def test_check_imports_imports_every_command(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    seen: list[str] = []
    monkeypatch.setattr(llmctl.importlib, "import_module", seen.append)
    assert llmctl.main(["--check-imports"]) == 0
    assert seen == list(llmctl.COMMANDS)
    assert capsys.readouterr().out == "llmctl: 14 modules import cleanly\n"


def test_unknown_module(capsys: pytest.CaptureFixture[str]) -> None:
    assert llmctl.main(["nope"]) == 2
    assert capsys.readouterr().err == "llmctl: unknown module 'nope' (see --list)\n"


@pytest.mark.parametrize(("result", "code"), [(None, 0), (3, 3)])
def test_handler_result_and_arguments(
    monkeypatch: pytest.MonkeyPatch, result: int | None, code: int
) -> None:
    seen: list[list[str]] = []

    def handler() -> int | None:
        seen.append(list(sys.argv))
        return result

    monkeypatch.setattr(
        llmctl.importlib,
        "import_module",
        lambda name: types.SimpleNamespace(main=handler),
    )
    monkeypatch.setattr(sys, "argv", ["x"])
    assert llmctl.main(["shared.toml_get", "a", "--b"]) == code
    assert seen == [["shared.toml_get", "a", "--b"]]


def test_restricted_command_imports_then_restricts_then_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    def fake_import(name: str) -> types.SimpleNamespace:
        calls.append(f"import {name}")
        return types.SimpleNamespace(main=lambda: calls.append("call"))

    monkeypatch.setattr(llmctl.importlib, "import_module", fake_import)
    monkeypatch.setattr(
        ConfigLoader, "restrict_to", lambda name: calls.append(f"restrict {name}")
    )
    monkeypatch.setattr(sys, "argv", ["x"])
    assert llmctl.main(["db.schema_gate"]) == 0
    assert calls == ["import db.schema_gate", "restrict agent.toml", "call"]


def test_import_targets_lists_every_command() -> None:
    assert llmctl.import_targets() == tuple(llmctl.COMMANDS)
