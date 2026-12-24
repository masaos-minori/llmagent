#!/usr/bin/env python3
"""tools/check_evidence_freshness.py

Read-only freshness check for the evidence of a Plan (wfeff004).

A Plan records the revision at which its evidence was verified as one line in its
`## Traceability`: `- **Evidence revision**: <40 hex>`. The files that revision covers are
derived from the document: every backticked repository path (a trailing `:LINE` or
`:LINE-LINE` removed; a token without `/` counts only when it names a file at the
repository root, tracked, untracked but not ignored, or present at the revision), plus any path given with `--also`. A later phase may cite a claim as
verified at that revision, without re-reading, only for the files this tool reports
unchanged (`rules/ai-execution.md` Adversarial Verification (Base)).

  check DOC   report the cited files that changed since the revision (a later commit),
              are uncommitted (working tree, index, or untracked), or are unrecorded (an
              `--also` path the document does not cite). DOC is a Plan, or a procedure,
              which uses the revision of its `Source plan`. A changed file cited only with
              line numbers ends with `[cited lines touched]` or `[cited lines untouched]`
              (a diff hunk since the revision overlaps a cited range, or not; informational).
  record DOC  print the `Evidence revision` line for the current HEAD; refuse while a cited
              file is uncommitted, so the revision never covers unverified text.
  record --write DOC
              patch that value into DOC in place instead of printing it; refuse when the
              line is absent. `--dry-run` prints the intended diff and writes nothing.

Nothing is written unless `record --write` is given. Usage:
    python tools/check_evidence_freshness.py check DOC [--also PATH ...] [--root DIR]
    python tools/check_evidence_freshness.py record DOC [--root DIR]
    python tools/check_evidence_freshness.py record --write DOC [--dry-run] [--root DIR]

Exit codes: 0 every cited file unchanged (check) or the line printed or written
(record); 1 at least one file reported, or a write refused; 2 no revision, an unknown SHA,
an unreadable document, no git, or `--write` with `check`.
"""

from __future__ import annotations

import argparse
import re
import subprocess  # nosec B404 — fixed argv list built from "git" and document-derived paths after "--", no shell
import sys
from dataclasses import dataclass, field
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import add_dry_run_argument, atomic_write_text, print_dry_run
from tools._workitem_fields import source_plan

ROOT_DIR = Path(__file__).resolve().parent.parent

_BACKTICKED_RE = re.compile(r"`([^`]+)`")
_LINE_SUFFIX_RE = re.compile(r":\d+(?:-\d+)?$")
_PATH_RE = re.compile(r"^[\w.][\w.-]*(?:/[\w.-]+)+$")
_HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+")
_REVISION_RE = re.compile(r"(?m)^- \*\*Evidence revision\*\*:\s*`?([0-9a-f]{40})`?\s*$")
_REVISION_LINE_RE = re.compile(r"(?m)^- \*\*Evidence revision\*\*:.*$")


class InputError(Exception):
    """No revision, an unknown SHA, an unreadable document, or git is unavailable."""


@dataclass(frozen=True)
class Freshness:
    changed: frozenset[str]
    uncommitted: frozenset[str]
    unrecorded: frozenset[str]
    total: int
    verdicts: dict[str, str] = field(default_factory=dict)


def _is_path(token: str, root_files: frozenset[str]) -> bool:
    return bool(_PATH_RE.match(token)) or token in root_files


def cited_paths(
    text: str, own_path: str | None = None, root_files: frozenset[str] = frozenset()
) -> list[str]:
    """Repository paths cited in backticks, `:LINE` removed, unique, in first-seen order."""
    paths: list[str] = []
    for token in _BACKTICKED_RE.findall(text):
        path = _LINE_SUFFIX_RE.sub("", token.strip())
        if _is_path(path, root_files) and path != own_path and path not in paths:
            paths.append(path)
    return paths


def cited_ranges(
    text: str, own_path: str | None = None, root_files: frozenset[str] = frozenset()
) -> dict[str, list[tuple[int, int]] | None]:
    """Cited line ranges per path; `None` marks a path cited at least once without a line."""
    ranges: dict[str, list[tuple[int, int]] | None] = {}
    for token in _BACKTICKED_RE.findall(text):
        token = token.strip()
        path = _LINE_SUFFIX_RE.sub("", token)
        if not _is_path(path, root_files) or path == own_path:
            continue
        suffix = token[len(path) + 1 :]
        known = ranges.get(path, [])
        if not suffix:
            ranges[path] = None
        elif known is not None:
            low, _, high = suffix.partition("-")
            ranges[path] = [*known, (int(low), int(high or low))]
    return ranges


def read_revision(doc: Path, root: Path) -> str:
    """The `Evidence revision` of `doc`, or of its `Source plan` when `doc` has none."""
    text = _read(doc)
    match = _REVISION_RE.search(text)
    if match:
        return match.group(1)
    name = source_plan(text)
    if name:
        for candidate in (root / name, root / "plans" / "done" / Path(name).name):
            if candidate.is_file():
                match = _REVISION_RE.search(_read(candidate))
                if match:
                    return match.group(1)
    raise InputError(f"{doc}: no Evidence revision (verify in full)")


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError(f"{path}: cannot read ({exc})") from exc


def _write_revision(doc: Path, sha: str, dry_run: bool) -> int:
    """Replace the Evidence revision value in `doc`; refuse when the line is absent."""
    text = _read(doc)
    if not _REVISION_LINE_RE.search(text):
        print(f"refused: no Evidence revision line in {doc}", file=sys.stderr)
        return 1
    new = _REVISION_LINE_RE.sub(f"- **Evidence revision**: {sha}", text, count=1)
    if dry_run:
        print_dry_run(doc, text, new)
        return 0
    atomic_write_text(doc, new)
    return 0


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(  # nosec B603 B607 — fixed argv: git (resolved through PATH), a subcommand, paths after "--"; no shell
            ["git", "-C", str(root), *args], capture_output=True, text=True, check=False
        )
    except OSError as exc:
        raise InputError(f"git is not available ({exc})") from exc


def _root_files(root: Path, sha: str) -> frozenset[str]:
    """Names of the files at the repository root, now or at `sha` (a deleted one counts)."""
    now = _git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    names = {name for name in now.stdout.split("\0") if name and "/" not in name}
    for entry in _git(root, "ls-tree", "-z", sha).stdout.split("\0"):
        meta, _, name = entry.partition("\t")
        if name and meta.split()[1] == "blob":
            names.add(name)
    return frozenset(names)


def _status_paths(root: Path, paths: list[str]) -> set[str]:
    result = _git(
        root, "status", "--porcelain=v1", "--untracked-files=all", "--", *paths
    )
    found: set[str] = set()
    for line in result.stdout.splitlines():
        entry = line[3:]
        if " -> " in entry:
            entry = entry.split(" -> ", 1)[1]
        found.add(entry.strip('"'))
    return found


def _hunk_ranges(root: Path, sha: str, path: str) -> list[tuple[int, int, bool]] | None:
    """Old-side `(first, last, is_insertion)` of each hunk since `sha`; `None` if absent then."""
    if _git(root, "cat-file", "-e", f"{sha}:{path}").returncode != 0:
        return None
    diff = _git(root, "diff", "-U0", sha, "HEAD", "--", path)
    hunks: list[tuple[int, int, bool]] = []
    for line in diff.stdout.splitlines():
        match = _HUNK_RE.match(line)
        if match:
            start, count = int(match.group(1)), int(match.group(2) or 1)
            hunks.append((start, start + count - 1, count == 0))
    return hunks


def _lines_touched(
    hunks: list[tuple[int, int, bool]] | None, cited: list[tuple[int, int]]
) -> bool:
    """True when a hunk overlaps a cited range; an insertion after line `a` touches `N <= a < M`."""
    if hunks is None:
        return True
    for low, high in cited:
        for first, last, insertion in hunks:
            if (insertion and low <= first < high) or (
                not insertion and first <= high and last >= low
            ):
                return True
    return False


def classify(
    root: Path,
    sha: str,
    paths: list[str],
    also: list[str],
    ranges: dict[str, list[tuple[int, int]] | None] | None = None,
) -> Freshness:
    """Classify each cited and `--also` path against revision `sha`."""
    if _git(root, "cat-file", "-e", f"{sha}^{{commit}}").returncode != 0:
        raise InputError(
            f"revision {sha} is not a commit of this repository (verify in full)"
        )
    unrecorded = frozenset(path for path in also if path not in paths)
    everything = list(dict.fromkeys([*paths, *also]))
    changed: set[str] = set()
    uncommitted: set[str] = set()
    if everything:
        diff = _git(root, "diff", "--name-only", sha, "HEAD", "--", *everything)
        changed = set(diff.stdout.splitlines())
        uncommitted = _status_paths(root, everything)
    verdicts = {
        path: "touched"
        if _lines_touched(_hunk_ranges(root, sha, path), cited)
        else "untouched"
        for path in sorted(changed)
        if (cited := (ranges or {}).get(path))
    }
    return Freshness(
        frozenset(changed),
        frozenset(uncommitted),
        unrecorded,
        len(everything),
        verdicts,
    )


def render(result: Freshness, sha: str) -> str:
    lines = [
        f"{status}: {path}"
        + (
            f" [cited lines {result.verdicts[path]}]"
            if status == "changed" and path in result.verdicts
            else ""
        )
        for status, group in (
            ("changed", result.changed),
            ("uncommitted", result.uncommitted),
            ("unrecorded", result.unrecorded),
        )
        for path in sorted(group)
    ]
    reported = result.changed | result.uncommitted | result.unrecorded
    lines.append(
        f"unchanged: {result.total - len(reported)}; changed: {len(result.changed)}; "
        f"uncommitted: {len(result.uncommitted)}; unrecorded: {len(result.unrecorded)} (revision {sha[:12]})"
    )
    return "\n".join(lines) + "\n"


def _own_path(doc: Path, root: Path) -> str | None:
    try:
        return doc.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Report which cited files changed since a Plan's evidence revision."
    )
    parser.add_argument("command", choices=("check", "record"))
    parser.add_argument("doc", type=Path, help="a Plan or a procedure document")
    parser.add_argument(
        "--also",
        action="append",
        default=[],
        metavar="PATH",
        help="extra path the claims rely on",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT_DIR,
        help="repository root (default: this repository)",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="with record: patch the revision line into DOC instead of printing it",
    )
    add_dry_run_argument(parser)
    args = parser.parse_args(argv)
    if args.write and args.command == "check":
        parser.error("--write is valid only with record")
    try:
        text = _read(args.doc)
        own = _own_path(args.doc, args.root)
        if args.command == "record":
            paths = cited_paths(text, own, _root_files(args.root, "HEAD"))
            dirty = sorted(_status_paths(args.root, paths)) if paths else []
            if dirty:
                print("".join(f"uncommitted: {path}\n" for path in dirty), end="")
                return 1
            head = _git(args.root, "rev-parse", "HEAD")
            if head.returncode != 0:
                raise InputError("cannot read HEAD")
            if args.write:
                return _write_revision(args.doc, head.stdout.strip(), args.dry_run)
            print(f"- **Evidence revision**: {head.stdout.strip()}")
            return 0
        sha = read_revision(args.doc, args.root)
        roots = _root_files(args.root, sha)
        paths = cited_paths(text, own, roots)
        ranges = cited_ranges(text, own, roots)
        result = classify(args.root, sha, paths, args.also, ranges)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(render(result, sha), end="")
    return 1 if (result.changed or result.uncommitted or result.unrecorded) else 0


if __name__ == "__main__":
    raise SystemExit(main())
