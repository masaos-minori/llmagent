#!/usr/bin/env python3
"""Rewrite the pending batch-run sentence of a procedure's gates row with the recorded numbers.

Batch mode defers the full-suite and coverage run to the end of the release unit or batch, so each
procedure's `### Execution Status` gates row carries a placeholder sentence until that run happens.
This tool replaces the placeholder with the recorded result, and appends the result to the gates row
when a procedure recorded no placeholder, so the recorded numbers reach every procedure of the batch.

Usage:
    python tools/replace_procedure_batch_notes.py --record TEXT [--phrase TEXT] PROC.md ... [--dry-run]

A procedure with neither the placeholder nor a gates row (a Description naming the validation
sequence) is reported and left untouched, so the tool never writes a note it cannot attribute. A Notes
cell is a single table row, so TEXT must not contain a pipe.

Exit codes: 0 when every procedure was rewritten, 1 when any procedure was reported, 2 on a usage error.
Writes through `_atomic_write.py`.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import add_dry_run_argument, atomic_write_text, print_dry_run
from tools._workitem_markdown import render_row, section_bounds, split_cells

ROW_RE = r"^\|.*\|$"
DEFAULT_PHRASE = (
    "The batch full-suite and diff-cover run is pending at batch close (rows 12-23)."
)
GATES_WORD = "validation sequence"
NOTES_COLUMN = 5


def find_row(lines: list[str], phrase: str) -> tuple[int, list[str]] | None:
    """Return the row line index and its cells to change, or None when neither matches.

    The row containing `phrase` wins; otherwise the gates row is the first row whose Description
    names the validation sequence. A row with a different cell count is skipped.
    """
    rows = [
        (index, split_cells(line))
        for index, line in enumerate(lines)
        if re.match(ROW_RE, line)
    ]
    for index, cells in rows:
        if len(cells) == NOTES_COLUMN + 1 and phrase in cells[NOTES_COLUMN]:
            return index, cells
    for index, cells in rows:
        if len(cells) == NOTES_COLUMN + 1 and GATES_WORD in cells[1].lower():
            return index, cells
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", help="procedure documents to update")
    parser.add_argument("--record", required=True, help="recorded batch-run sentence")
    parser.add_argument("--phrase", default=DEFAULT_PHRASE, help="placeholder sentence")
    add_dry_run_argument(parser)
    args = parser.parse_args(argv)
    if "|" in args.record:
        print(
            "--record must not contain a pipe (a Notes cell is one table row)",
            file=sys.stderr,
        )
        return 2

    reported = 0
    for arg in args.paths:
        path = Path(arg)
        if not path.is_file():
            print(f"not a file: {path}")
            reported += 1
            continue
        before = path.read_text(encoding="utf-8")
        lines = before.splitlines()
        bounds = section_bounds(lines, "### Execution Status")
        if bounds is None:
            print(f"{path}: no Execution Status table")
            reported += 1
            continue
        window = lines[bounds[0] + 1 : bounds[1]]
        target = find_row(window, args.phrase)
        if target is None:
            print(f"{path}: no placeholder sentence and no gates row")
            reported += 1
            continue
        offset, cells = target
        notes = cells[NOTES_COLUMN]
        if args.phrase in notes:
            action = "replaced"
        elif notes.endswith(args.record):
            print(f"{path}: already recorded")
            continue
        else:
            action = "appended"
        cells[NOTES_COLUMN] = (
            notes.replace(args.phrase, args.record)
            if action == "replaced"
            else f"{notes} {args.record}"
        )
        index = bounds[0] + 1 + offset
        new_lines = [*lines[:index], render_row(cells), *lines[index + 1 :]]
        if args.dry_run:
            print_dry_run(path, before, "\n".join(new_lines) + "\n")
            continue
        atomic_write_text(path, "\n".join(new_lines) + "\n")
        print(f"{path}: gates row {cells[0]} {action}")
    return 1 if reported else 0


if __name__ == "__main__":
    sys.exit(main())
