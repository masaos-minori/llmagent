#!/usr/bin/env python
"""Report companion-test coverage and duplicate rows in a Plan's target table.

Reads a plan's `Implementation Target Files` table and reports, per row:
- its position (seq), file path, and Related Tests cell,
- whether the test row qualifies as a companion of exactly one code row
  (`plan-to-implementation-procedure` Core Execution Rules); a row's own `File Path` never
  makes it its own companion, so a cell naming only itself contributes no reference,
  whether it is written as `itself` or as the row's own path,
- rows that name the same file more than once.

Read-only analysis tool for plan-to-implementation-procedure Step 3.

Usage:
    uv run python tools/check_plan_target_rows.py plans/<plan>.md
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._workitem_markdown import target_rows


def parse_rows(text: str) -> list[dict[str, str]]:
    """One dict per target row: 1-based `seq`, `path`, `tests`, and `requirement` cells."""
    return [
        {
            "seq": str(row.seq),
            "path": row.path,
            "tests": row.tests,
            "requirement": row.requirement,
        }
        for row in target_rows(text)
    ]


def main() -> int:
    rows = parse_rows(Path(sys.argv[1]).read_text(encoding="utf-8"))
    named_by: dict[str, list[str]] = {}
    for row in rows:
        for test in [t.strip().strip("`") for t in re.split(r"[,;]", row["tests"])]:
            if (
                test
                and test != "itself"
                and test != row["path"]
                and test.startswith("tests/")
            ):
                named_by.setdefault(test, []).append(row["seq"])

    print(f"rows: {len(rows)}")
    for row in rows:
        print(f"row {row['seq']} {row['path']} | tests: {row['tests']}")
    duplicates: dict[str, list[str]] = {}
    for row in rows:
        duplicates.setdefault(row["path"], []).append(row["seq"])

    companion_count = 0
    for row in rows:
        if not row["path"].startswith("tests/"):
            continue
        refs = named_by.get(row["path"], [])
        if len(refs) == 1:
            companion_count += 1
            print(f"companion: seq {row['seq']} {row['path']} <- row {refs[0]}")
    print(f"companion test rows: {companion_count}")
    print(f"documents to generate: {len(rows) - companion_count}")
    for path, seqs in duplicates.items():
        if len(seqs) > 1:
            print(f"duplicate rows: {path} at {', '.join(seqs)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
