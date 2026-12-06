#!/usr/bin/env python3
"""tools/fix_rebase_conflicts.py - Fixes the conflict hunks of a rebase from a decision map.

Each entry of the decision map names one conflicted file and the side taken for each hunk, in
hunk order: `head` keeps the upstream side, `ours` keeps the side the rebased commit brought, and
`both` keeps both sides. An optional `drop` regular expression removes the chosen side's lines that
match it, so a hunk whose ours side mixes two independent changes keeps only the one the map decides.
A file whose hunk count differs from its decision count is reported and left untouched.

Usage:
    python tools/fix_rebase_conflicts.py --decisions DECISIONS.json [--dry-run]

Exit codes: 0 when every hunk was resolved, 1 when any file has a hunk-count mismatch or no
conflict marker, 2 on a usage or input error. Writes through `_atomic_write.py`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import atomic_write_text, print_dry_run

START = re.compile(r"^<<<<<<< ")
SEP = re.compile(r"^=======$")
END = re.compile(r"^>>>>>>> ")
SIDES = ("head", "ours", "both")


def _resolve_text(text: str, decisions: list[str], drop: str | None) -> str:
    """The file content with every conflict hunk replaced by the side the map chooses."""
    pattern = re.compile(drop) if drop else None
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    position = 0
    while position < len(lines):
        if not START.match(lines[position]):
            out.append(lines[position])
            position += 1
            continue
        head_start = position + 1
        separator = next(
            (
                index
                for index in range(head_start, len(lines))
                if SEP.match(lines[index])
            ),
            None,
        )
        end = next(
            (
                index
                for index in range(head_start, len(lines))
                if END.match(lines[index])
            ),
            None,
        )
        if separator is None or end is None:
            raise ValueError("malformed conflict hunk")
        head = lines[head_start:separator]
        ours = lines[separator + 1 : end]
        side = decisions.pop(0)
        if side == "head":
            chosen = head
        elif side == "ours":
            chosen = ours
        else:
            chosen = head + ours
        if pattern:
            chosen = [line for line in chosen if not pattern.search(line)]
        out.extend(chosen)
        position = end + 1
    return "".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--decisions", required=True, help="JSON array of {path, decisions, drop?}"
    )
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    try:
        entries = json.loads(Path(args.decisions).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"decisions: {exc}", file=sys.stderr)
        return 2
    if not isinstance(entries, list):
        print("decisions: expected a JSON array", file=sys.stderr)
        return 2

    failed = False
    for entry in entries:
        path = Path(entry["path"])
        decisions = list(entry["decisions"])
        if any(side not in SIDES for side in decisions):
            print(f"{path}: decision must be one of {SIDES}", file=sys.stderr)
            failed = True
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            print(f"{path}: {exc}", file=sys.stderr)
            failed = True
            continue
        hunks = sum(1 for line in text.splitlines() if START.match(line))
        if hunks == 0:
            print(f"{path}: no conflict marker", file=sys.stderr)
            failed = True
            continue
        if hunks != len(decisions):
            print(f"{path}: {hunks} hunks, {len(decisions)} decisions", file=sys.stderr)
            failed = True
            continue
        new = _resolve_text(text, decisions, entry.get("drop"))
        if args.dry_run:
            print_dry_run(path, text, new)
            continue
        atomic_write_text(path, new)
        print(f"OK: resolved {hunks} hunk(s) in {path}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
