"""
tests/test_git_helper.py
Unit tests for shared/git_helper.py: get_repo_info function.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
from shared.git_helper import (
    FailureReason,
    RepoInfoResult,
    get_repo_info,
    resolve_repository_identity,
)


class TestGetRepoInfo:
    def test_returns_none_when_not_in_git_repo(self, tmp_path) -> None:
        """Returns failure result when called outside a git repository."""
        result = get_repo_info(str(tmp_path))
        assert isinstance(result, RepoInfoResult)
        assert result.success is False
        assert result.failure_reason == FailureReason.NOT_A_GIT_REPO
        assert result.data is None

    def test_returns_repo_info_in_valid_git_repo(self, tmp_path, monkeypatch) -> None:
        """Returns branch and commit info in a valid git repo."""
        monkeypatch.chdir(tmp_path)
        os.system("git init > /dev/null 2>&1")
        os.system("git config user.email 'test@test.com'")
        os.system("git config user.name 'Test User'")

        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")
        os.system("git add test.txt > /dev/null 2>&1")
        os.system('git commit -m "Initial commit" > /dev/null 2>&1')

        result = get_repo_info(str(tmp_path))

        assert result.success is True
        assert result.data is not None
        assert "branch" in result.data
        assert "commit" in result.data
        assert "message" in result.data
        assert "author" in result.data
        assert result.data["branch"] in ("main", "master")
        assert len(result.data["commit"]) == 8
        assert result.data["message"] == "Initial commit"

    def test_returns_detached_head_info(self, tmp_path, monkeypatch) -> None:
        """Returns 'HEAD (detached)' when in detached HEAD state."""
        monkeypatch.chdir(tmp_path)
        os.system("git init > /dev/null 2>&1")
        os.system("git config user.email 'test@test.com'")
        os.system("git config user.name 'Test User'")

        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")
        os.system("git add test.txt > /dev/null 2>&1")
        os.system('git commit -m "Initial commit" > /dev/null 2>&1')

        os.system("git checkout --detach > /dev/null 2>&1")

        result = get_repo_info(str(tmp_path))

        assert result.success is True
        assert result.data is not None
        assert result.data["branch"] == "HEAD (detached)"

    def test_returns_info_from_parent_directory(self, tmp_path, monkeypatch) -> None:
        """Finds git repo in parent directory."""
        monkeypatch.chdir(tmp_path)
        os.system("git init > /dev/null 2>&1")
        os.system("git config user.email 'test@test.com'")
        os.system("git config user.name 'Test User'")

        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")
        os.system("git add test.txt > /dev/null 2>&1")
        os.system('git commit -m "Initial commit" > /dev/null 2>&1')

        subdir = tmp_path / "subdir"
        subdir.mkdir()

        result = get_repo_info(str(subdir))

        assert result.success is True
        assert result.data is not None
        assert "branch" in result.data

    def test_multiline_commit_message_returns_first_line(
        self, tmp_path, monkeypatch
    ) -> None:
        """Returns only the first line of a multiline commit message."""
        monkeypatch.chdir(tmp_path)
        os.system("git init > /dev/null 2>&1")
        os.system("git config user.email 'test@test.com'")
        os.system("git config user.name 'Test User'")

        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")
        os.system("git add test.txt > /dev/null 2>&1")
        os.system(
            'git commit -m "First line\nSecond line\nThird line" > /dev/null 2>&1'
        )

        result = get_repo_info(str(tmp_path))

        assert result.success is True
        assert result.data is not None
        assert result.data["message"] == "First line"

    def test_author_format(self, tmp_path, monkeypatch) -> None:
        """Author format includes name and email."""
        monkeypatch.chdir(tmp_path)
        os.system("git init > /dev/null 2>&1")
        os.system("git config user.email 'test@example.com'")
        os.system("git config user.name 'Test Author'")

        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")
        os.system("git add test.txt > /dev/null 2>&1")
        os.system('git commit -m "Initial commit" > /dev/null 2>&1')

        result = get_repo_info(str(tmp_path))

        assert result.success is True
        assert result.data is not None
        assert "Test Author" in result.data["author"]

    def test_handles_gitpython_exception_gracefully(self) -> None:
        """Handles GitPython exceptions and returns failure result."""
        result = get_repo_info("/nonexistent/path/that/does/not/exist")
        assert result.success is False
        assert result.failure_reason is not None
        assert result.data is None

    def test_commit_hash_is_8_chars(self, tmp_path, monkeypatch) -> None:
        """Commit hash is always truncated to 8 characters."""
        monkeypatch.chdir(tmp_path)
        os.system("git init > /dev/null 2>&1")
        os.system("git config user.email 'test@test.com'")
        os.system("git config user.name 'Test User'")

        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")
        os.system("git add test.txt > /dev/null 2>&1")
        os.system('git commit -m "Initial commit" > /dev/null 2>&1')

        result = get_repo_info(str(tmp_path))

        assert result.success is True
        assert result.data is not None
        assert len(result.data["commit"]) == 8


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
    )


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/org/repo.git",
        "https://user:secret-token@example.com:443/org/repo",
        "ssh://git@example.com:22/org/repo.git",
        "git@example.com:org/repo.git",
    ],
)
def test_one_remote_has_one_identity_without_credentials(
    tmp_path: Path, url: str
) -> None:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "remote", "add", "origin", url)

    primary, alias = resolve_repository_identity(str(tmp_path))

    assert primary == "remote:example.com/org/repo"
    assert alias == f"path:{tmp_path.resolve()}"


def test_worktree_shares_the_main_checkout_identity(tmp_path: Path) -> None:
    main = tmp_path / "main"
    main.mkdir()
    _git(main, "init", "-q")
    assert resolve_repository_identity(str(main)) == (f"path:{main.resolve()}",)
    _git(main, "commit", "-q", "--allow-empty", "-m", "c")
    _git(main, "worktree", "add", "-q", str(tmp_path / "linked"))

    linked = resolve_repository_identity(str(tmp_path / "linked"))

    assert linked == (f"path:{main.resolve()}",)


def test_outside_git_the_working_directory_is_the_identity(tmp_path: Path) -> None:
    assert resolve_repository_identity(str(tmp_path)) == (f"path:{tmp_path.resolve()}",)
