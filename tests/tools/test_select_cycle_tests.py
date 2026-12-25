"""Tests for tools/select_cycle_tests.py: the change-set reader, the pure scope decision, the freshness rule, the 0-collected guard, and the exit mapping.

Unit nodes use a fake `git` and a fake runner, standing in for the testmon call and for the
database age (Plan T-001, T-002, T-003), so no unit node spawns a process or writes the
repository's `.testmondata`. The one `integration` node builds its own testmon database in an
isolated run directory through `TESTMON_DATAFILE` (Plan T-005, D6), which is the isolation UNK-03
asked for, so the main checkout's database is not touched.
"""

from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pytest

import tools.select_cycle_tests as sct

_NOW = 1_700_000_000.0
_FILTER = sct.MARKER_FILTER
_EMPTY = sct.NO_TESTS_COLLECTED_LINE


@dataclass
class FakeGit:
    """Records the `git` argv and returns the change set it was seeded with."""

    tracked: list[str] = field(default_factory=list)
    untracked: list[str] = field(default_factory=list)
    calls: list[tuple[str, ...]] = field(default_factory=list)

    def __call__(
        self, *args: str, cwd: Path | None = None, **kwargs: object
    ) -> subprocess.CompletedProcess[str]:
        self.calls.append(args)
        stdout = (
            "\n".join(self.tracked) if args[0] == "diff" else "\n".join(self.untracked)
        )
        return subprocess.CompletedProcess(list(args), 0, stdout, "")


@dataclass
class FakeRunner:
    """Records the delegated argv and returns the code and summary line seeded for each call."""

    collect_stdout: str = "1 test collected in 0.03s"
    run_code: int = 0
    run_stdout: str = "1 passed in 0.19s"
    calls: list[list[str]] = field(default_factory=list)

    def __call__(self, argv: list[str], cwd: Path) -> tuple[int, str]:
        self.calls.append(argv)
        if "--collect-only" in argv:
            return 0, self.collect_stdout
        return self.run_code, self.run_stdout


def _wire(
    monkeypatch: pytest.MonkeyPatch,
    git: FakeGit,
    runner: FakeRunner,
    age_hours: float | None,
) -> None:
    monkeypatch.setattr(sct, "run_git", git)
    monkeypatch.setattr(sct, "runner", runner)
    monkeypatch.setattr(sct, "database_age_hours", lambda path, now: age_hours)


def test_change_set_merges_staged_unstaged_and_untracked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The reader takes `git diff --name-only` plus `git ls-files --others`, deduplicated."""
    git = FakeGit(
        tracked=["tools/a.py", "tools/b.py"], untracked=["tools/c.py", "tools/a.py"]
    )
    _wire(monkeypatch, git, FakeRunner(), None)
    assert sct.change_set("HEAD") == ["tools/a.py", "tools/b.py", "tools/c.py"]
    assert git.calls == [
        ("diff", "--name-only", "HEAD"),
        ("ls-files", "--others", "--exclude-standard"),
    ]


def test_blind_directory_path_escalates() -> None:
    """T-001: a `config/` change is invisible to testmon, so the filtered full suite is chosen."""
    decision = sct.decide(["config/git_mcp_server.toml"], 1.0, 24.0)
    assert decision.scope == sct.SCOPE_FULL
    assert sct.RULE_BLIND_INPUT in decision.reason
    assert "--testmon" not in decision.argv


def test_blind_extension_outside_the_named_directories_escalates() -> None:
    """T-001: the extension rule applies wherever the file is, not only under the named set."""
    decision = sct.decide(["scripts/agent/notes.md"], 1.0, 24.0)
    assert decision.scope == sct.SCOPE_FULL
    assert sct.RULE_BLIND_INPUT in decision.reason


def test_spawned_interpreter_path_escalates() -> None:
    """T-001: a `scripts/mcp_servers/` change is not tracked through a spawned interpreter."""
    decision = sct.decide(["scripts/mcp_servers/git/git_server.py"], 1.0, 24.0)
    assert decision.scope == sct.SCOPE_FULL
    assert sct.RULE_SPAWNED_INTERPRETER in decision.reason


def test_unrecognized_python_path_defaults_to_the_full_suite() -> None:
    """T-001: a Python path outside `scripts/`, `tests/`, `tools/` is unrecognized."""
    decision = sct.decide(["registry/plugins/hook.py"], 1.0, 24.0)
    assert decision.scope == sct.SCOPE_FULL
    assert sct.RULE_UNRECOGNIZED_PATH in decision.reason


def test_tracked_python_path_selects() -> None:
    """T-001: a leaf change under a mirrored set takes the serial selection run."""
    decision = sct.decide(["tests/tools/test_select_cycle_tests.py"], 1.0, 24.0)
    assert decision.scope == sct.SCOPE_SELECTED
    assert sct.RULE_TRACKED_PYTHON in decision.reason
    assert "--testmon-forceselect" in decision.argv
    assert "-n" not in decision.argv


def test_selection_run_never_uses_plain_testmon_with_the_filter() -> None:
    """The `-m` marker deactivates plain `--testmon`, so a selecting run must force selection."""
    argv = sct.build_selected_argv("python")
    assert "--testmon-forceselect" in argv
    assert "--testmon" not in argv


def test_only_a_rebuild_run_carries_testmon() -> None:
    """T-002, D4: the freshness run adds `--testmon`; an escalation run does not rebuild."""
    assert "--testmon" in sct.build_full_argv("python", rebuild=True)
    assert "--testmon" not in sct.build_full_argv("python", rebuild=False)
    assert "-n" in sct.build_full_argv("python", rebuild=False)


def test_filter_is_the_documented_filtered_full_suite() -> None:
    """D4: build, selection, detection, and fallback runs share the same `-m` filter."""
    for argv in (
        sct.build_selected_argv("python"),
        sct.build_full_argv("python", rebuild=True),
        sct.build_detect_argv("python"),
    ):
        # The first `-m` is the module invocation, the second is the marker expression.
        marker_positions = [index for index, item in enumerate(argv) if item == "-m"]
        assert len(marker_positions) == 2
        assert argv[marker_positions[1] + 1] == _FILTER


def test_missing_database_runs_the_full_suite_and_rebuilds() -> None:
    """T-002: a missing database is the freshness case, so the run carries `--testmon`."""
    decision = sct.decide(["tools/amend_plan.py"], None, 24.0)
    assert decision.scope == sct.SCOPE_FULL
    assert "--testmon" in decision.argv
    assert "missing" in decision.reason


def test_database_older_than_the_bound_runs_the_full_suite_and_rebuilds() -> None:
    """T-002: age above the bound reports the age and the bound in the reason."""
    decision = sct.decide(["tools/amend_plan.py"], 25.0, 24.0)
    assert decision.scope == sct.SCOPE_FULL
    assert "--testmon" in decision.argv
    assert "25.0 h old" in decision.reason


def test_database_within_the_bound_selects() -> None:
    """T-002: age within the bound leaves the choice to the path rules."""
    decision = sct.decide(["tools/amend_plan.py"], 23.0, 24.0)
    assert decision.scope == sct.SCOPE_SELECTED
    assert "--testmon" not in decision.argv


def test_database_age_hours_reads_the_file_or_reports_missing(tmp_path: Path) -> None:
    """T-002: the rule is pure over the age, and a missing file is None."""
    db = tmp_path / ".testmondata"
    assert sct.database_age_hours(db, _NOW) is None
    db.touch()
    os.utime(db, (_NOW - 3600, _NOW - 3600))
    assert sct.database_age_hours(db, _NOW) == pytest.approx(1.0)


def test_reason_is_printed_for_every_choice(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-1: the cycle record names the scope the tool chose and why, for each choice."""
    git = FakeGit(tracked=["scripts/mcp_servers/git/git_server.py"])
    _wire(monkeypatch, git, FakeRunner(), 1.0)
    assert sct.main(["--dry-run"]) == sct.EXIT_OK
    out = capsys.readouterr().out
    assert "scope: full" in out
    assert sct.RULE_SPAWNED_INTERPRETER in out


def test_non_empty_selection_delegates_the_selection_run(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The guard only runs when detection finds an empty selection, so a normal cycle stays narrow."""
    git = FakeGit(tracked=["tools/amend_plan.py"])
    runner = FakeRunner(run_code=0)
    _wire(monkeypatch, git, runner, 1.0)
    assert sct.main([]) == sct.EXIT_OK
    assert len(runner.calls) == 2
    assert "--testmon-forceselect" in runner.calls[0]
    assert "--collect-only" in runner.calls[0]
    assert runner.calls[1] == sct.build_selected_argv(sys.executable)


def test_zero_collected_selected_run_runs_the_full_suite_once(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """T-003, D5: detection finds the empty selection and the guard runs the filtered full suite once."""
    git = FakeGit(tracked=["tools/amend_plan.py"])
    runner = FakeRunner(collect_stdout=_EMPTY, run_code=0)
    _wire(monkeypatch, git, runner, 1.0)
    assert sct.main([]) == sct.EXIT_OK
    guard = runner.calls[-1]
    assert "-n" in guard and "--testmon" in guard
    out = capsys.readouterr().out
    assert sct.RULE_EMPTY_SELECTION in out
    assert "collected no tests" in out
    assert len([call for call in runner.calls if "--testmon" in call]) == 1


def test_zero_collected_guard_reports_the_guard_run_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """T-003: the guard run's result is the reported result, not the empty selection's."""
    git = FakeGit(tracked=["tools/amend_plan.py"])
    runner = FakeRunner(collect_stdout=_EMPTY, run_code=1)
    _wire(monkeypatch, git, runner, 1.0)
    assert sct.main([]) == sct.EXIT_FINDINGS


def test_empty_selection_is_detected_from_the_summary_line_not_the_exit_code() -> None:
    """Deviation from Plan D5: the plugin remaps exit 5 to 0 after deselecting, so exit 0 is not a pass."""
    assert sct.detect_empty_selection("\nno tests ran in 0.03s\n")
    assert sct.detect_empty_selection("\nno tests collected in 0.04s\n")
    assert not sct.detect_empty_selection("\n1 passed in 0.19s\n")


def test_delegated_exit_codes_map_to_the_tool_convention() -> None:
    """The tool keeps the CLI convention: 0 pass, 1 findings, 2 anything else."""
    assert sct.map_exit(0) == sct.EXIT_OK
    assert sct.map_exit(1) == sct.EXIT_FINDINGS
    assert sct.map_exit(2) == sct.EXIT_ERROR
    assert sct.map_exit(5) == sct.EXIT_ERROR


def test_negative_age_bound_is_a_usage_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """The CLI boundary is where the decision core's inputs are validated (Plan D2)."""
    _wire(monkeypatch, FakeGit(), FakeRunner(), None)
    assert sct.main(["--max-age-hours", "0"]) == sct.EXIT_ERROR


@pytest.mark.integration
def test_selection_is_narrow_and_a_blind_change_collects_nothing(
    tmp_path: Path,
) -> None:
    """T-005: the measurement regression in an isolated run directory, outside the checkout."""
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    leaf = tests_dir / "test_leaf.py"
    leaf.write_text(
        "def test_leaf():\n    assert True\n    value = 1\n    assert value == 1\n"
    )
    other = tests_dir / "test_other.py"
    other.write_text("def test_other():\n    assert True\n")
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    (config_dir / "x.toml").write_text("key = 1\n")

    env = dict(os.environ, TESTMON_DATAFILE=str(tmp_path / ".testmondata"))

    def run(extra: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "-p",
                "no:randomly",
                *extra,
                "tests/",
            ],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            check=False,
            text=True,
        )

    def marker(extra: list[str]) -> list[str]:
        return [*extra, "-m", _FILTER]

    # Build the isolated database with the cycle filter, the same filter the tool always passes.
    build = run(marker(["--testmon"]))
    assert build.returncode == 0, build.stdout
    assert "2 passed" in build.stdout

    # A leaf code change: the detection pass selects only the changed file's node, not the sibling.
    leaf.write_text(
        "def test_leaf():\n    assert True\n    value = 2\n    assert value == 2\n"
    )
    detected = run(marker(["--testmon-forceselect", "--collect-only"]))
    assert detected.returncode == 0, detected.stdout
    assert "test_leaf" in detected.stdout
    assert "test_other" not in detected.stdout
    assert not sct.detect_empty_selection(detected.stdout)

    # Consuming the code change records its hash, so the next selection is decided by the config
    # change alone. A non-Python file a test could read is invisible to testmon, so the selection
    # comes back empty, which is why the tool escalates the path instead of accepting an empty run.
    assert run(marker(["--testmon-forceselect"])).returncode == 0
    (config_dir / "x.toml").write_text("key = 2\nother = 3\n")
    blind = run(marker(["--testmon-forceselect", "--collect-only"]))
    assert blind.returncode == 0, blind.stdout
    assert sct.detect_empty_selection(blind.stdout)
    decision = sct.decide(["config/x.toml"], 0.0, 24.0)
    assert decision.scope == sct.SCOPE_FULL
    assert sct.RULE_BLIND_INPUT in decision.reason


@pytest.mark.parametrize(
    "path",
    ["issues/a.md", "plans/done/b.md", "implementations/done/c.md"],
)
def test_a_workitem_path_does_not_change_the_scope(path: str) -> None:
    decision = sct.decide([path, "scripts/agent/x.py"], 1.0, 24.0)
    assert decision.scope == sct.SCOPE_SELECTED


def test_workitem_paths_only_run_nothing_even_with_a_stale_database(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(sct, "change_set", lambda base: ["implementations/a.md"])
    monkeypatch.setattr(sct, "database_age_hours", lambda path, now: None)

    def _fake_runner(argv: list[str], cwd: Path) -> tuple[int, str]:
        calls.append(argv)
        return 0, ""

    monkeypatch.setattr(sct, "runner", _fake_runner)

    assert sct.main([]) == 0
    assert calls == []
    assert "no test required" in capsys.readouterr().out


def test_a_docs_page_beside_a_workitem_path_still_escalates() -> None:
    decision = sct.decide(["plans/a.md", "docs/x.md"], 1.0, 24.0)
    assert decision.scope == sct.SCOPE_FULL
