"""tests/tools/test_compare_worktree_with_remote.py
Tests for tools/compare_worktree_with_remote.py over a scratch git repository
(toolcov001 REQ-003; issues/20261225-072351_toolcov001_four-untested-tools-lack.md).

The module's `REPO_ROOT` is monkeypatched to a repository under `tmp_path` and the
working directory moves there, so this repository's worktree is never read.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

import tools.compare_worktree_with_remote as tool

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")


def _git(root: Path, *args: str) -> None:
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.invalid",
            "-c",
            "commit.gpgsign=false",
            *args,
        ],
        cwd=root,
        check=True,
        capture_output=True,
    )


@pytest.fixture()
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    (root / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    _git(root, "add", "a.txt")
    _git(root, "commit", "-q", "-m", "base")
    _git(root, "branch", "-M", "base")
    monkeypatch.setattr(tool, "REPO_ROOT", root)
    monkeypatch.chdir(root)
    return root


def test_not_a_git_repository_exits_two(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    plain = tmp_path / "plain"
    plain.mkdir()
    monkeypatch.setattr(tool, "REPO_ROOT", plain)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    assert tool.main(["--ref", "base"]) == 2
    assert "not a git repository" in capsys.readouterr().err


def test_unresolvable_ref_exits_two(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert tool.main(["--ref", "no-such-ref"]) == 2
    assert "ref not found: no-such-ref" in capsys.readouterr().err


def test_nothing_uncommitted_exits_zero(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert tool.main(["--ref", "base"]) == 0
    assert "no uncommitted paths" in capsys.readouterr().out


def test_worktree_lines_missing_from_the_ref_exit_one(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (repo / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    assert tool.main(["--ref", "base"]) == 1
    out = capsys.readouterr().out
    assert "worktree_only=1" in out


def test_worktree_subset_of_the_ref_exits_zero(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (repo / "a.txt").write_text("one\n", encoding="utf-8")
    assert tool.main(["--ref", "base"]) == 0
    assert "worktree_only=0" in capsys.readouterr().out


def test_procedure_is_compared_with_its_archived_counterpart(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    done = repo / "implementations" / "done"
    done.mkdir(parents=True)
    (done / "p.md").write_text("alpha\nbeta\n", encoding="utf-8")
    _git(repo, "add", "implementations")
    _git(repo, "commit", "-q", "-m", "archive")
    _git(repo, "branch", "landed", "HEAD")
    (repo / "implementations" / "p.md").write_text("alpha\nbeta\n", encoding="utf-8")
    assert tool.main(["--ref", "landed", "implementations/p.md"]) == 0
    out = capsys.readouterr().out
    assert "archived" in out
    assert "worktree_only=0" in out
