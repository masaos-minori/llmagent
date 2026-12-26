#!/usr/bin/env python3
"""tools/list_pending_deploy.py - List the commits that are not deployed yet.

Reads the revision `deploy/deploy.sh` recorded (`/opt/llm/DEPLOYED_REV`, written by
`tools/manage_binaries.py record-revision`) and lists the commits from it to `HEAD` that change
`scripts/`, `config/`, or `deploy/`. A commit with a `Security-Fix:` trailer is listed first and
marked `SECURITY`. A missing or unreadable revision file, or a revision this repository does not
hold, is reported as `unknown`: nothing can be said about what is deployed.

Usage:
    python tools/list_pending_deploy.py [--revision-file PATH] [--repo DIR]

Exit codes: 0 listed or unknown; 2 a git command failed.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_REVISION_FILE = Path("/opt/llm/DEPLOYED_REV")
DEPLOYED_PATHS = ("scripts", "config", "deploy")
_FORMAT = "%h%x00%(trailers:key=Security-Fix,valueonly,separator=%x2C)%x00%s"


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=False
    )


def read_revision(path: Path) -> tuple[str, bool] | None:
    """The recorded (commit, dirty), or None when the file does not give a commit."""
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except OSError, ValueError:
        return None
    if not isinstance(record, dict):
        return None
    commit = record.get("commit")
    if not isinstance(commit, str) or not commit.strip() or commit.startswith("-"):
        return None
    return commit.strip(), bool(record.get("dirty"))


def pending_commits(repo: Path, commit: str) -> list[tuple[str, bool, str]]:
    """(short id, is a security fix, subject) of the undeployed commits, fixes first."""
    result = _git(
        repo,
        "log",
        f"--format={_FORMAT}",
        f"{commit}..HEAD",
        "--",
        *DEPLOYED_PATHS,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "git log failed")
    rows = [line.split("\0", 2) for line in result.stdout.split("\n") if line]
    commits = [(short, bool(fix.strip()), subject) for short, fix, subject in rows]
    return sorted(commits, key=lambda row: not row[1])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="List commits not yet deployed")
    parser.add_argument("--revision-file", type=Path, default=DEFAULT_REVISION_FILE)
    parser.add_argument("--repo", type=Path, default=ROOT_DIR)
    args = parser.parse_args(argv)

    revision = read_revision(args.revision_file)
    if revision is None:
        print(f"unknown: no deployed revision in {args.revision_file}")
        return 0
    commit, dirty = revision
    if _git(args.repo, "cat-file", "-e", f"{commit}^{{commit}}").returncode != 0:
        print(f"unknown: deployed revision {commit} is not in this repository")
        return 0
    try:
        commits = pending_commits(args.repo, commit)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"Deployed: {commit}")
    if dirty:
        print("Warning: the deployed tree had uncommitted changes")
    for short, is_fix, subject in commits:
        print(f"{'SECURITY ' if is_fix else ''}{short} {subject}")
    print(f"{len(commits)} commit(s) pending, {sum(c[1] for c in commits)} security")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
