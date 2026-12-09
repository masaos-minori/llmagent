#!/usr/bin/env python3
"""tools/compare_worktree_with_remote.py

Compare every uncommitted path against a comparison ref, so content that is already landed
can be told apart from content that is still only local.

Procedure documents are matched against their archived counterpart, because a completed cycle
moves `implementations/<name>.md` to `implementations/done/<name>.md`; without that mapping an
already executed document reads as a new file. For each path the report gives the line counts
against `HEAD` and against the ref, and the lines the working tree has that the ref does not,
which is the amount of content that is not duplicate.

Usage:
    python tools/compare_worktree_with_remote.py [--ref REF] [--show-lines N] [PATH ...]

Read-only, writes nothing. Exit 0 no difference against the ref, 1 differences found,
2 usage or environment error.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    """Run one git command in the repository and return the completed process."""
    return subprocess.run(
        ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=False
    )


def _exists(ref: str, path: str) -> bool:
    """Report whether the path exists in the given ref."""
    return _git("cat-file", "-e", f"{ref}:{path}").returncode == 0


def _ref_path(path: str, ref: str) -> str:
    """Return the path the ref holds for a working-tree path.

    A procedure document is looked for at its archived location as well as at the path it is
    tracked at, so a document the ref already executed is compared with the same document.
    """
    if path.startswith("implementations/"):
        archived = "implementations/done/" + path.split("/", 1)[1]
        if _exists(ref, archived):
            return archived
    return path


def _numstat(ref: str, path: str) -> tuple[int, int]:
    """Return the added and deleted line counts of the working tree against the ref."""
    out = _git("diff", "--numstat", ref, "--", path).stdout.split()
    return (int(out[0]), int(out[1])) if out else (0, 0)


def _ref_text(ref: str, path: str) -> str | None:
    """Return the ref's text for the path, or None when the ref does not hold it."""
    result = _git("show", f"{ref}:{path}")
    return result.stdout if result.returncode == 0 else None


def _changed_paths() -> list[str]:
    """Return the uncommitted paths, including files added to the index and untracked files."""
    out = _git("status", "--porcelain", "--untracked-files=all").stdout
    return [line[3:] for line in out.splitlines() if line[3:]]


def _report(path: str, ref: str, show_lines: int) -> bool:
    """Print one path's comparison and report whether it differs from the ref."""
    target = _ref_path(path, ref)
    ref_text = _ref_text(ref, target)
    worktree = Path(path)
    if ref_text is None:
        print(
            f"{path}\tnot in {ref}\tunique\tworktree_lines={len(worktree.read_text(errors='replace').splitlines())}"
        )
        return True
    work_text = worktree.read_text(errors="replace")
    ref_lines = set(ref_text.splitlines())
    only_worktree = [line for line in work_text.splitlines() if line not in ref_lines]
    head_added, head_removed = _numstat("HEAD", path)
    ref_added, ref_removed = _numstat(ref, path)
    archived = " archived" if target != path else ""
    print(
        f"{path}\t{ref}{archived}\tworktree_only={len(only_worktree)}\t"
        f"vsHEAD=+{head_added}/-{head_removed}\tvs{ref}=+{ref_added}/-{ref_removed}"
    )
    for line in only_worktree[:show_lines]:
        print(f"   + {line[:120]}")
    return len(only_worktree) > 0


def main(argv: list[str] | None = None) -> int:
    """Compare the uncommitted paths with the comparison ref."""
    parser = argparse.ArgumentParser(
        description="Compare uncommitted files against a comparison ref."
    )
    parser.add_argument("--ref", default="origin/master", help="ref to compare against")
    parser.add_argument(
        "--show-lines",
        type=int,
        default=0,
        help="print up to N worktree-only lines per path",
    )
    parser.add_argument(
        "paths", nargs="*", help="paths to compare; default every uncommitted path"
    )
    args = parser.parse_args(argv)

    if _git("rev-parse", "--git-dir").returncode != 0:
        print("not a git repository", file=sys.stderr)
        return 2
    if _git("rev-parse", "--verify", args.ref).returncode != 0:
        print(f"ref not found: {args.ref}", file=sys.stderr)
        return 2

    paths = args.paths or _changed_paths()
    if args.paths:
        changed = _changed_paths()
        expanded: list[str] = []
        for path in paths:
            if path.endswith("/"):
                expanded.extend(p for p in changed if p.startswith(path))
            else:
                expanded.append(path)
        paths = expanded
    if not paths:
        print("no uncommitted paths")
        return 0

    differs = False
    for path in sorted(paths):
        differs |= _report(path, args.ref, args.show_lines)
    return 1 if differs else 0


if __name__ == "__main__":
    sys.exit(main())
