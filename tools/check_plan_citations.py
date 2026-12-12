#!/usr/bin/env python
"""Adversarial verification helper: print cited source lines from a Plan or Issue.

Extracts `path:LINE` and `path:LINE-LINE` citations from a Plan or Issue document and
prints the corresponding lines from the current repository state so each claim
can be compared against the source. Read-only tool; run at
plan-to-implementation-procedure Step 3a.

Cited paths resolve against the repository root (`--root`), the state the Plan
describes.

Usage:
    uv run python tools/check_plan_citations.py <plan-or-issue>.md [--root DIR]

Exit codes: 0 pass, 1 findings (missing file, start line past EOF, or range end
past EOF), 2 usage or environment error.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._tool_common import EXIT_FINDINGS, REPO_ROOT

CITE = re.compile(
    r"`([A-Za-z0-9_./-]+\.(?:py|json|toml|md|yaml|sql|sh|yml|txt)):(\d+)(?:-(\d+))?`"
)


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(
        description="Print the source lines a Plan cites, for claim comparison."
    )
    parser.add_argument("plan", type=Path, help="plan document")
    parser.add_argument(
        "--root",
        type=Path,
        default=REPO_ROOT,
        help="repository root cited paths resolve against",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        text = args.plan.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: plan file {args.plan}: {exc}", file=sys.stderr)
        return 2

    seen: set[tuple[str, str]] = set()
    findings = 0
    for match in CITE.finditer(text):
        path, start, end = match.group(1), int(match.group(2)), match.group(3)
        key = (path, match.group(0))
        if key in seen:
            continue
        seen.add(key)
        src = args.root / path
        if not src.is_file():
            print(f"MISSING FILE: {path}")
            findings += 1
            continue
        try:
            lines = src.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            print(f"ERROR: {path}: {exc}", file=sys.stderr)
            return 2
        if start > len(lines):
            print(f"OUT OF RANGE: {path}:{start} (file has {len(lines)} lines)")
            findings += 1
            continue
        requested_end = int(end) if end else start
        if requested_end > len(lines):
            print(
                f"PAST END: {path}:{start}-{requested_end} "
                f"(file has {len(lines)} lines)"
            )
            findings += 1
            continue
        stop = requested_end
        print(f"--- {path}:{start}-{stop} ({len(lines)} lines total)")
        for n in range(start, stop + 1):
            print(f"  {n}: {lines[n - 1]}")
    return EXIT_FINDINGS if findings else 0


if __name__ == "__main__":
    sys.exit(main())
