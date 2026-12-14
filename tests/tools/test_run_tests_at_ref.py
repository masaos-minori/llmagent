"""Tests for tools/run_tests_at_ref.py: worktree lifecycle, argv contract, cleanup, exit mapping.

Contract tests with an injected fake runner and a fake `git` (no real subprocess, no network),
following the injected-fake-runner convention of tests/tools/test_check_ci_results.py. The one
`integration` test runs a single real node at `HEAD` and skips while this module is absent from
`HEAD`, because the tool runs the committed tree, not the working tree.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import pytest

import tools.run_tests_at_ref as rtar

_SHA = "abc123def456abc123def456abc123def456abc123"
_NODE_A = "tests/tools/test_a.py::test_a"
_NODE_B = "tests/tools/test_b.py::test_b"
_HEAD_NODE = "tests/tools/test_check_tool_descriptions_sync.py::test_reports_only_references_to_missing_tools"


@dataclass
class FakeGit:
    """Records `run_git` calls; simulates `worktree add` by creating the directory."""

    calls: list[tuple[str, ...]] = field(default_factory=list)
    remove_code: int = 0
    add_code: int = 0

    def __call__(
        self, *args: str, cwd: Path | None = None, **kwargs: object
    ) -> subprocess.CompletedProcess[str]:
        self.calls.append(args)
        stdout = ""
        code = 0
        if args[0] == "rev-parse":
            exists = args[-1] != "missing-ref"
            code, stdout = (0, _SHA) if exists else (1, "")
        elif args[:2] == ("worktree", "add"):
            code = self.add_code
            Path(args[3]).mkdir(parents=True, exist_ok=True)
        elif args[:2] == ("worktree", "remove"):
            code = self.remove_code
        return subprocess.CompletedProcess(["git", *args], code, stdout, "")

    def find(self, *prefix: str) -> list[tuple[str, ...]]:
        return [call for call in self.calls if call[: len(prefix)] == prefix]


@dataclass
class FakeRunner:
    """Records pytest invocations; returns `code` or raises `exc`."""

    code: int = 0
    exc: Exception | None = None
    runs: list[tuple[list[str], Path]] = field(default_factory=list)

    def __call__(self, argv: list[str], cwd: Path) -> int:
        self.runs.append((argv, cwd))
        if self.exc is not None:
            raise self.exc
        return self.code


def _wire(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, git: FakeGit, runner: FakeRunner
) -> Path:
    """Patch the module hooks and return a ready fake venv path."""
    monkeypatch.setattr(rtar, "run_git", git)
    monkeypatch.setattr(rtar, "runner", runner)
    venv = tmp_path / "venv"
    (venv / "bin").mkdir(parents=True)
    (venv / "bin" / "python").touch()
    return venv


def test_missing_ref_exits_2_before_any_worktree(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(), FakeRunner()
    venv = _wire(monkeypatch, tmp_path, git, runner)
    assert rtar.main(["missing-ref", _NODE_A, "--venv", str(venv)]) == rtar.EXIT_ERROR
    assert git.find("worktree") == []
    assert runner.runs == []


def test_missing_venv_exits_2_without_worktree(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(), FakeRunner()
    _wire(monkeypatch, tmp_path, git, runner)
    missing = tmp_path / "no-such-venv"
    assert rtar.main(["HEAD", _NODE_A, "--venv", str(missing)]) == rtar.EXIT_ERROR
    assert git.find("worktree") == []
    assert runner.runs == []


def test_worktree_is_created_detached_at_the_resolved_ref(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(), FakeRunner()
    venv = _wire(monkeypatch, tmp_path, git, runner)
    assert rtar.main(["HEAD", _NODE_A, _NODE_B, "--venv", str(venv)]) == rtar.EXIT_OK
    adds = git.find("worktree", "add")
    assert len(adds) == 1
    assert "--detach" in adds[0]
    assert adds[0][-1] == _SHA
    assert runner.runs[0][1] == Path(adds[0][3])


def test_pytest_argv_is_fixed_and_scoped_to_the_worktree(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(), FakeRunner()
    venv = _wire(monkeypatch, tmp_path, git, runner)
    assert rtar.main(["HEAD", _NODE_A, _NODE_B, "--venv", str(venv)]) == rtar.EXIT_OK
    argv, cwd = runner.runs[0]
    assert argv == [
        str(rtar.venv_python_path(cwd)),
        "-m",
        "pytest",
        "-p",
        "no:randomly",
        _NODE_A,
        _NODE_B,
    ]
    for token in argv:
        assert token not in {"uv", "install", "sync", "--frozen"}
    assert not any(call[0] == "uv" for call in git.calls)


def test_junitxml_option_appends_to_the_recorded_pytest_argv(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(), FakeRunner()
    venv = _wire(monkeypatch, tmp_path, git, runner)
    xml = tmp_path / "run.xml"
    assert (
        rtar.main(
            ["HEAD", _NODE_A, _NODE_B, "--venv", str(venv), "--junitxml", str(xml)]
        )
        == rtar.EXIT_OK
    )
    argv, cwd = runner.runs[0]
    assert argv == [
        str(rtar.venv_python_path(cwd)),
        "-m",
        "pytest",
        "-p",
        "no:randomly",
        _NODE_A,
        _NODE_B,
        "--junitxml",
        str(xml),
    ]


def test_recorded_argv_is_unchanged_without_the_option(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(), FakeRunner()
    venv = _wire(monkeypatch, tmp_path, git, runner)
    assert rtar.main(["HEAD", _NODE_A, "--venv", str(venv)]) == rtar.EXIT_OK
    argv, cwd = runner.runs[0]
    assert argv == [
        str(rtar.venv_python_path(cwd)),
        "-m",
        "pytest",
        "-p",
        "no:randomly",
        _NODE_A,
    ]
    assert "--junitxml" not in argv


def test_cleanup_still_runs_with_the_option_on_the_failure_paths(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(), FakeRunner(code=1)
    venv = _wire(monkeypatch, tmp_path, git, runner)
    xml = tmp_path / "run.xml"
    assert (
        rtar.main(["HEAD", _NODE_A, "--venv", str(venv), "--junitxml", str(xml)])
        == rtar.EXIT_FINDINGS
    )
    worktree = Path(git.find("worktree", "add")[0][3])
    assert git.find("worktree", "remove")
    assert not worktree.exists()

    git2, runner2 = FakeGit(), FakeRunner(exc=RuntimeError("boom"))
    monkeypatch.setattr(rtar, "run_git", git2)
    monkeypatch.setattr(rtar, "runner", runner2)
    with pytest.raises(RuntimeError):
        rtar.main(["HEAD", _NODE_A, "--venv", str(venv), "--junitxml", str(xml)])
    worktree2 = Path(git2.find("worktree", "add")[0][3])
    assert git2.find("worktree", "remove")
    assert not worktree2.exists()


def test_venv_is_linked_as_a_symlink_not_a_copy(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git = FakeGit()
    seen: dict[str, object] = {}

    def runner(argv: list[str], cwd: Path) -> int:
        link = cwd / ".venv"
        seen["is_symlink"] = link.is_symlink()
        seen["target"] = link.resolve()
        return 0

    venv = _wire(monkeypatch, tmp_path, git, FakeRunner())
    monkeypatch.setattr(rtar, "runner", runner)
    assert rtar.main(["HEAD", _NODE_A, "--venv", str(venv)]) == rtar.EXIT_OK
    assert seen["is_symlink"] is True
    assert seen["target"] == venv.resolve()


def test_cleanup_removes_the_worktree_on_the_success_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(), FakeRunner()
    venv = _wire(monkeypatch, tmp_path, git, runner)
    assert rtar.main(["HEAD", _NODE_A, "--venv", str(venv)]) == rtar.EXIT_OK
    worktree = Path(git.find("worktree", "add")[0][3])
    removes = git.find("worktree", "remove")
    assert removes == [("worktree", "remove", "--force", str(worktree))]
    assert git.find("worktree", "prune") == []
    assert not worktree.exists()


def test_cleanup_runs_after_a_failing_run(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(), FakeRunner(code=1)
    venv = _wire(monkeypatch, tmp_path, git, runner)
    assert rtar.main(["HEAD", _NODE_A, "--venv", str(venv)]) == rtar.EXIT_FINDINGS
    worktree = Path(git.find("worktree", "add")[0][3])
    assert git.find("worktree", "remove")
    assert not worktree.exists()


def test_cleanup_runs_after_a_runner_exception(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git = FakeGit()
    venv = _wire(monkeypatch, tmp_path, git, FakeRunner(exc=RuntimeError("boom")))
    with pytest.raises(RuntimeError):
        rtar.main(["HEAD", _NODE_A, "--venv", str(venv)])
    worktree = Path(git.find("worktree", "add")[0][3])
    assert git.find("worktree", "remove")
    assert not worktree.exists()


def test_prune_runs_only_when_removal_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(remove_code=1), FakeRunner()
    venv = _wire(monkeypatch, tmp_path, git, runner)
    assert rtar.main(["HEAD", _NODE_A, "--venv", str(venv)]) == rtar.EXIT_OK
    assert git.find("worktree", "prune") == [("worktree", "prune")]


@pytest.mark.parametrize(("pytest_code", "tool_exit"), [(0, 0), (1, 1), (5, 2)])
def test_exit_mapping_prints_the_raw_code(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    pytest_code: int,
    tool_exit: int,
) -> None:
    git, runner = FakeGit(), FakeRunner(code=pytest_code)
    venv = _wire(monkeypatch, tmp_path, git, runner)
    assert rtar.main(["HEAD", _NODE_A, "--venv", str(venv)]) == tool_exit
    assert f"pytest exit code: {pytest_code}" in capsys.readouterr().out


def test_worktree_dir_inside_the_repository_is_refused(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(), FakeRunner()
    venv = _wire(monkeypatch, tmp_path, git, runner)
    inside = tmp_path / "repo"
    monkeypatch.setattr(rtar, "REPO_ROOT", inside)
    assert (
        rtar.main(
            ["HEAD", _NODE_A, "--venv", str(venv), "--worktree-dir", str(inside / "wt")]
        )
        == rtar.EXIT_ERROR
    )
    assert git.find("worktree") == []


def test_worktree_dir_must_be_empty_or_absent(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(), FakeRunner()
    venv = _wire(monkeypatch, tmp_path, git, runner)
    occupied = tmp_path / "occupied"
    occupied.mkdir()
    (occupied / "file.txt").write_text("keep", encoding="utf-8")
    assert (
        rtar.main(
            ["HEAD", _NODE_A, "--venv", str(venv), "--worktree-dir", str(occupied)]
        )
        == rtar.EXIT_ERROR
    )
    assert (occupied / "file.txt").read_text(encoding="utf-8") == "keep"
    assert git.find("worktree") == []


def test_worktree_dir_must_be_a_directory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(), FakeRunner()
    venv = _wire(monkeypatch, tmp_path, git, runner)
    occupied = tmp_path / "file.txt"
    occupied.write_text("keep", encoding="utf-8")
    assert (
        rtar.main(
            ["HEAD", _NODE_A, "--venv", str(venv), "--worktree-dir", str(occupied)]
        )
        == rtar.EXIT_ERROR
    )
    assert occupied.read_text(encoding="utf-8") == "keep"
    assert git.find("worktree") == []


def test_worktree_dir_under_a_file_component_is_refused(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(), FakeRunner()
    venv = _wire(monkeypatch, tmp_path, git, runner)
    occupied = tmp_path / "file.txt"
    occupied.write_text("keep", encoding="utf-8")
    assert (
        rtar.main(
            [
                "HEAD",
                _NODE_A,
                "--venv",
                str(venv),
                "--worktree-dir",
                str(occupied / "wt"),
            ]
        )
        == rtar.EXIT_ERROR
    )
    assert git.find("worktree") == []


def test_worktree_add_failure_exits_2_after_cleanup(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(add_code=1), FakeRunner()
    venv = _wire(monkeypatch, tmp_path, git, runner)
    assert rtar.main(["HEAD", _NODE_A, "--venv", str(venv)]) == rtar.EXIT_ERROR
    assert runner.runs == []
    worktree = Path(git.find("worktree", "add")[0][3])
    assert git.find("worktree", "remove")
    assert not worktree.exists()


def test_worktree_dir_outside_the_repository_is_used(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    git, runner = FakeGit(), FakeRunner()
    venv = _wire(monkeypatch, tmp_path, git, runner)
    scratch = tmp_path / "scratch"
    assert (
        rtar.main(
            ["HEAD", _NODE_A, "--venv", str(venv), "--worktree-dir", str(scratch)]
        )
        == rtar.EXIT_OK
    )
    assert Path(git.find("worktree", "add")[0][3]) == scratch
    assert not scratch.exists()  # cleanup removes the scratch root it was told to own


@pytest.mark.integration
def test_single_real_node_runs_at_head(tmp_path: Path) -> None:
    probe = subprocess.run(
        ["git", "cat-file", "-e", "HEAD:tests/tools/test_run_tests_at_ref.py"],
        capture_output=True,
        check=False,
    )
    if probe.returncode != 0:
        pytest.skip(
            "this module is not in HEAD yet; the tool runs the committed tree, not the working tree"
        )
    assert rtar.main(["HEAD", _HEAD_NODE]) == 0
