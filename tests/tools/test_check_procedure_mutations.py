"""Tests for tools/check_procedure_mutations.py.

Pins the caught, survived, unmatchable-edit, missing-target, and input-error
paths, the four restore states the docstring guarantees at
`tools/check_procedure_mutations.py:6`, and the two measured weaknesses
(characterization,
`issues/20261225-124541_procmut001_check-procedure-mutations-exit.md`).
Every def patches the module global `ROOT_DIR` (`tools/check_procedure_mutations.py:26`)
onto a `tmp_path` root and replaces `subprocess.run` with a stub, so no case
starts a nested test run and no case touches the repository working tree.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tools import check_procedure_mutations as mod

TARGET_REL = "scripts/thing.py"
TESTS = ["tests/tools/test_thing.py"]
ORIGINAL = "x = 1\n"


@pytest.fixture
def sandbox(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A fixture root holding the target file, with `ROOT_DIR` patched onto it."""
    target = tmp_path / TARGET_REL
    target.parent.mkdir(parents=True)
    target.write_text(ORIGINAL, encoding="utf-8")
    monkeypatch.setattr(mod, "ROOT_DIR", tmp_path)
    return tmp_path


def _spec(root: Path, checks: object, text: str | None = None) -> Path:
    spec = root / "spec.json"
    spec.write_text(text if text is not None else json.dumps(checks), encoding="utf-8")
    return spec


def _check(**overrides: object) -> dict[str, object]:
    check: dict[str, object] = {
        "name": "m",
        "file": TARGET_REL,
        "edits": [{"old": "x = 1", "new": "x = 2"}],
        "tests": TESTS,
        "expect": "fail",
    }
    dropped = overrides.pop("drop", [])
    assert isinstance(dropped, list)
    for key in dropped:
        check.pop(key)
    check.update(overrides)
    return check


class StubRunner:
    """Stands in for `subprocess.run`; returns the scripted code or raises."""

    def __init__(self, code: int = 0, raises: BaseException | None = None) -> None:
        self.code = code
        self.raises = raises
        self.calls: list[tuple[tuple[str, ...], Path]] = []

    def __call__(
        self, argv: list[str], *, cwd: Path, **kwargs: object
    ) -> subprocess.CompletedProcess[str]:
        self.calls.append((tuple(argv), cwd))
        if self.raises is not None:
            raise self.raises
        return subprocess.CompletedProcess(argv, self.code, stdout="", stderr="")


@pytest.fixture
def stub(sandbox: Path, monkeypatch: pytest.MonkeyPatch) -> StubRunner:
    runner = StubRunner()
    monkeypatch.setattr(mod.subprocess, "run", runner)
    return runner


def test_caught_mutation_exits_zero_with_the_caught_line(
    sandbox: Path, stub: StubRunner, capsys: pytest.CaptureFixture[str]
) -> None:
    stub.code = 1
    assert mod.main([str(_spec(sandbox, [_check()]))]) == 0
    out = capsys.readouterr().out
    assert "m: caught (exit 1)" in out
    assert "Every mutation check was caught." in out
    assert stub.calls == [
        (("uv", "run", "pytest", "-q", "-p", "no:randomly", *TESTS), sandbox)
    ]


def test_survived_mutation_exits_one_with_the_finding(
    sandbox: Path, stub: StubRunner, capsys: pytest.CaptureFixture[str]
) -> None:
    assert mod.main([str(_spec(sandbox, [_check()]))]) == 1
    out = capsys.readouterr().out
    assert "m: survived (exit 0)" in out
    assert "mutation_survived: m" in out


def test_unmatchable_edit_is_reported_and_the_file_stays_untouched(
    sandbox: Path, stub: StubRunner, capsys: pytest.CaptureFixture[str]
) -> None:
    # Two occurrences of the old text: the edit does not match uniquely.
    target = sandbox / TARGET_REL
    target.write_text("x = 1\nx = 1\n", encoding="utf-8")
    assert mod.main([str(_spec(sandbox, [_check()]))]) == 1
    out = capsys.readouterr().out
    assert "edit_not_applied: m (old text does not match uniquely)" in out
    assert target.read_text(encoding="utf-8") == "x = 1\nx = 1\n"
    assert stub.calls == []


def test_missing_target_file_is_reported(
    sandbox: Path, stub: StubRunner, capsys: pytest.CaptureFixture[str]
) -> None:
    spec = _spec(sandbox, [_check(file="scripts/nope.py")])
    assert mod.main([str(spec)]) == 1
    assert "missing_file: m -> scripts/nope.py" in capsys.readouterr().out
    assert stub.calls == []


def test_spec_that_is_not_a_file_exits_two(
    sandbox: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert mod.main([str(sandbox / "missing.json")]) == 2
    err = capsys.readouterr().err
    assert err.startswith("environment_error: ")
    assert "is not a file" in err


def test_unreadable_json_exits_two(
    sandbox: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert mod.main([str(_spec(sandbox, None, text="{not json"))]) == 2
    assert "is not readable JSON" in capsys.readouterr().err


@pytest.mark.parametrize("checks", [{"m": 1}, []])
def test_spec_that_is_not_a_non_empty_array_exits_two(
    sandbox: Path, checks: object, capsys: pytest.CaptureFixture[str]
) -> None:
    assert mod.main([str(_spec(sandbox, checks))]) == 2
    assert "must be a non-empty JSON array" in capsys.readouterr().err


def test_usage_error_exits_two() -> None:
    with pytest.raises(SystemExit) as excinfo:
        mod.main([])
    assert excinfo.value.code == 2


def test_target_restored_after_a_caught_check(sandbox: Path, stub: StubRunner) -> None:
    stub.code = 1
    assert mod.main([str(_spec(sandbox, [_check()]))]) == 0
    assert (sandbox / TARGET_REL).read_text(encoding="utf-8") == ORIGINAL


def test_target_restored_after_a_survived_check(
    sandbox: Path, stub: StubRunner
) -> None:
    assert mod.main([str(_spec(sandbox, [_check()]))]) == 1
    assert (sandbox / TARGET_REL).read_text(encoding="utf-8") == ORIGINAL


def test_dry_run_prints_the_mutation_and_restores(
    sandbox: Path, stub: StubRunner, capsys: pytest.CaptureFixture[str]
) -> None:
    assert mod.main([str(_spec(sandbox, [_check()])), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert f"m: {TARGET_REL} mutated, tests={TESTS}" in out
    assert (sandbox / TARGET_REL).read_text(encoding="utf-8") == ORIGINAL
    assert stub.calls == []


def test_target_restored_when_the_runner_raises(
    sandbox: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stub = StubRunner(raises=OSError("boom"))
    monkeypatch.setattr(mod.subprocess, "run", stub)
    with pytest.raises(OSError):
        mod.main([str(_spec(sandbox, [_check()]))])
    assert (sandbox / TARGET_REL).read_text(encoding="utf-8") == ORIGINAL


@pytest.mark.characterization
@pytest.mark.parametrize("missing", ["file", "edits", "tests"])
def test_spec_entry_missing_a_key_raises_key_error(
    sandbox: Path, stub: StubRunner, missing: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """A spec entry missing `file`, `edits`, or `tests` raises an uncaught
    `KeyError` — a traceback with no exit code — where
    `tools/check_procedure_mutations.py:14-15` documents exit `2` for input
    errors. Follow-up:
    `issues/20261225-124541_procmut001_check-procedure-mutations-exit.md`.
    """
    with pytest.raises(KeyError):
        mod.main([str(_spec(sandbox, [_check(drop=[missing])]))])
    assert (sandbox / TARGET_REL).read_text(encoding="utf-8") == ORIGINAL


@pytest.mark.characterization
@pytest.mark.parametrize("code", [4, 5])
def test_pytest_usage_failure_counts_as_caught(
    sandbox: Path, stub: StubRunner, code: int, capsys: pytest.CaptureFixture[str]
) -> None:
    """The `caught` decision at `tools/check_procedure_mutations.py:93` reads
    any non-zero pytest exit as a caught mutation: code `4` (a nonexistent test
    path) and code `5` (a selection that collects nothing) are reported as
    `caught` with checker exit `0`, so a spec naming a test file that no longer
    exists reports success. Follow-up:
    `issues/20261225-124541_procmut001_check-procedure-mutations-exit.md`.
    """
    stub.code = code
    assert mod.main([str(_spec(sandbox, [_check()]))]) == 0
    out = capsys.readouterr().out
    assert f"m: caught (exit {code})" in out
    assert "Every mutation check was caught." in out
