#!/usr/bin/env python
"""Report companion-test coverage and duplicate rows in a Plan's target table.

Reads a plan's `Implementation Target Files` table and reports, per row:
- its position (seq), file path, and Related Tests cell,
- whether the test row qualifies as a companion of exactly one code row
  (`plan-to-implementation-procedure` Core Execution Rules); a row's own `File Path` never
  makes it its own companion, so a cell naming only itself contributes no reference,
  whether it is written as `itself` or as the row's own path,
- rows that name the same file more than once,
- a warning for each row whose cell count differs from the header (an unescaped `|` in a
  cell splits it, and a Plan written with an older column set has fewer cells).

A Related Tests or path cell over 100 characters is printed cut to 97 characters plus
`...`; `--full` prints it whole. The companion computation always uses the full text.

Read-only analysis tool for plan-to-implementation-procedure Step 3.

Usage:
    uv run python tools/check_plan_target_rows.py plans/<plan>.md [--full]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._workitem_markdown import (
    TARGET_FILES_HEADING,
    parse_table,
    section_bounds,
    target_rows,
)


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


_MAX_CELL_CHARS = 100


def _clip(text: str, full: bool) -> str:
    """The cell text; past 100 characters it is cut to 97 plus ``...`` unless *full*."""
    if full or len(text) <= _MAX_CELL_CHARS:
        return text
    return text[: _MAX_CELL_CHARS - 3] + "..."


def cell_count_mismatches(text: str) -> list[tuple[int, int, int]]:
    """(seq, cells, header cells) of each target row whose cell count differs from the header."""
    lines = text.splitlines()
    bounds = section_bounds(lines, TARGET_FILES_HEADING)
    if bounds is None:
        return []
    table = parse_table(
        lines, bounds[0] + 1, bounds[1], mismatch="keep", contiguous=False
    )
    if table is None:
        return []
    seq_by_line = {row.line_index: row.seq for row in target_rows(lines)}
    return [
        (seq_by_line[row.index], len(row.cells), len(table.header))
        for row in table.rows
        if len(row.cells) != len(table.header) and row.index in seq_by_line
    ]


def _named_by(rows: list[dict[str, str]]) -> dict[str, list[str]]:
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
    return named_by


def _print_rows(rows: list[dict[str, str]], full: bool) -> None:
    print(f"rows: {len(rows)}")
    for row in rows:
        path = _clip(row["path"], full)
        print(f"row {row['seq']} {path} | tests: {_clip(row['tests'], full)}")


def _print_warnings(text: str) -> None:
    for seq, cells, header in cell_count_mismatches(text):
        print(
            f"warning: row {seq} has {cells} cells, the header has {header}; "
            'an unescaped "|" in a cell splits it, and a Plan written with an older '
            "column set has fewer cells"
        )


def _print_companions(
    rows: list[dict[str, str]], named_by: dict[str, list[str]]
) -> None:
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


def _print_duplicates(rows: list[dict[str, str]]) -> None:
    duplicates: dict[str, list[str]] = {}
    for row in rows:
        duplicates.setdefault(row["path"], []).append(row["seq"])
    for path, seqs in duplicates.items():
        if len(seqs) > 1:
            print(f"duplicate rows: {path} at {', '.join(seqs)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("plan", help="plans/<plan>.md")
    parser.add_argument(
        "--full",
        action="store_true",
        help="print the Related Tests and path cells without the 100-character cut",
    )
    args = parser.parse_args(argv)
    text = Path(args.plan).read_text(encoding="utf-8")
    rows = parse_rows(text)
    _print_rows(rows, args.full)
    _print_warnings(text)
    _print_companions(rows, _named_by(rows))
    _print_duplicates(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
