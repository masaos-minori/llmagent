"""tests/entrypoints/test_entrypoints_llmctl.py — the llmctl command table (REQ-001)."""

from __future__ import annotations

import sys
import types

import pytest
from entrypoints import llmctl
from shared.config_loader import ConfigLoader


def test_commands_table_is_complete_on_its_own() -> None:
    assert len(llmctl.COMMANDS) == 14
    assert all(entry.func for entry in llmctl.COMMANDS.values())
    assert {n: e.config for n, e in llmctl.COMMANDS.items() if e.config} == {
        "audit_store.writer_main": "audit_writer.toml",
        "db.archive_dir": "agent.toml",
        "db.schema_gate": "agent.toml",
        "rag.ingestion.chunk_splitter": "chunk_splitter.toml",
        "rag.ingestion.crawler": "crawler.toml",
        "rag.ingestion.ingester": "ingester.toml",
    }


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
