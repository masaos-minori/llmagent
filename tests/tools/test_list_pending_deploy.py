"""Tests for tools/list_pending_deploy.py."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tools import list_pending_deploy as lpd


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com"]
        + list(args),
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _commit(repo: Path, path: str, message: str) -> str:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(message, encoding="utf-8")
    _git(repo, "add", path)
    _git(repo, "-c", "commit.gpgsign=false", "commit", "-q", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def _record(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "DEPLOYED_REV"
    path.write_text(content, encoding="utf-8")
    return path


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    _git(path, "init", "-q")
    return path


def test_security_fixes_are_listed_first_and_marked(
    repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = _commit(repo, "scripts/a.py", "base")
    _commit(repo, "scripts/b.py", "fix: guard\n\nSecurity-Fix: path escape")
    _commit(repo, "config/c.toml", "later change")
    _commit(repo, "docs/d.md", "docs only")
    record = _record(tmp_path, json.dumps({"commit": base, "dirty": False}))

    assert lpd.main(["--revision-file", str(record), "--repo", str(repo)]) == 0

    lines = capsys.readouterr().out.splitlines()
    assert lines[1].startswith("SECURITY ") and lines[1].endswith("fix: guard")
    assert lines[2].endswith("later change")
    assert lines[3] == "2 commit(s) pending, 1 security"


@pytest.mark.parametrize(
    "content",
    [None, "not json", "[]", "{}", json.dumps({"commit": "0" * 40})],
    ids=["no-file", "bad-json", "not-an-object", "no-commit", "unknown-commit"],
)
def test_an_unusable_revision_is_reported_as_unknown(
    repo: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    content: str | None,
) -> None:
    _commit(repo, "scripts/a.py", "base")
    record = tmp_path / "absent" if content is None else _record(tmp_path, content)

    assert lpd.main(["--revision-file", str(record), "--repo", str(repo)]) == 0

    assert capsys.readouterr().out.startswith("unknown:")
