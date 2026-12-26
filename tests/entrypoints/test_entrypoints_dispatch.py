"""tests/entrypoints/test_entrypoints_dispatch.py — the entry function and import check (REQ-002)."""

from __future__ import annotations

import sys

import pytest
from entrypoints import dispatch


def test_run_forwards_a_program_name(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[str, list[str]]] = []

    def fake(program: str, args: list[str]) -> int:
        seen.append((program, list(args)))
        return 0

    monkeypatch.setattr(dispatch.programs, "run_program", fake)
    assert dispatch.run("agent", ["--a"]) == 0
    assert seen == [("agent", ["--a"])]


def test_run_forwards_llmctl(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []

    def fake(argv: list[str]) -> int:
        seen.append(list(argv))
        return 5

    monkeypatch.setattr(dispatch.llmctl, "main", fake)
    assert dispatch.run("llmctl", ["--list"]) == 5
    assert seen == [["--list"]]


def test_run_rejects_an_unknown_name(capsys: pytest.CaptureFixture[str]) -> None:
    assert dispatch.run("nope", []) == 2
    assert "unknown program 'nope'" in capsys.readouterr().err


def test_every_target_imports_in_the_development_tree() -> None:
    assert dispatch.check_imports() == []


def test_check_imports_reports_a_failure_and_goes_on(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[str] = []

    def fake(name: str) -> None:
        seen.append(name)
        if name == "agent.repl":
            raise ImportError("missing")

    monkeypatch.setattr(dispatch.importlib, "import_module", fake)
    assert dispatch.check_imports() == ["agent.repl: ImportError: missing"]
    assert len(seen) == len(set(seen)) > 1


def test_main_without_arguments(capsys: pytest.CaptureFixture[str]) -> None:
    assert dispatch.main([]) == 2
    assert "usage:" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("failures", "code", "summary"),
    [([], 0, "import cleanly"), (["a: ImportError: x"], 1, "1 of")],
)
def test_main_check_imports(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    failures: list[str],
    code: int,
    summary: str,
) -> None:
    monkeypatch.setattr(dispatch, "check_imports", lambda: failures)
    assert dispatch.main(["--check-imports"]) == code
    output = capsys.readouterr()
    assert summary in output.out
    assert output.err.splitlines() == failures


def test_main_runs_a_program(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(dispatch, "run", lambda program, args: len(args))
    assert dispatch.main(["agent", "a", "b"]) == 2


def test_launch_keeps_the_invocation_path(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[object] = []

    def fake_run(program: str, args: list[str]) -> int:
        calls.append((program, list(args)))
        return 4

    monkeypatch.setattr(sys, "argv", ["x"])
    monkeypatch.setattr(dispatch.importlib, "import_module", calls.append)
    monkeypatch.setattr(dispatch, "run", fake_run)
    assert dispatch.launch(["/x/bin/mcp_git", "--a"]) == 4
    assert calls == ["shared.runtime_paths", ("mcp_git", ["--a"])]
    assert sys.argv[0] == "/x/bin/mcp_git"
