#!/usr/bin/env python3
"""tools/fix_procedure_status_cells.py

Fix Execution Status rows in implementation procedure documents where the Status cell
holds `N/A: {reason}` instead of the vocabulary value `N/A` (a `status-value` finding of
`tools/check_workitem_structure.py`: `N/A: prose` is rejected).

For each matching row, the Status cell becomes `N/A` and the reason clause moves to the
Notes cell, following `templates/execution-status.md` (Status column: vocabulary value;
reason belongs in Notes).

Usage:
    python tools/fix_procedure_status_cells.py <procedure_path> [<procedure_path> ...]

Writes only the given files. Rows whose Status is already a vocabulary value are untouched.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

VOCABULARY = {"Pending", "In Progress", "Blocked", "Completed", "Superseded", "N/A"}
ROW_RE = re.compile(r"^\|\s*\d+\s*\|")


def fix_file(path: Path) -> int:
    lines = path.read_text(encoding="utf-8").splitlines()
    changed = 0
    for i, line in enumerate(lines):
        if not ROW_RE.match(line):
            continue
        cells = [cell.strip() for cell in line.split("|")][1:-1]
        if len(cells) != 6:
            continue
        status, notes = cells[2], cells[5]
        if status in VOCABULARY or not status.startswith("N/A:"):
            continue
        reason = status[len("N/A:") :].strip()
        new_notes = reason if not notes else f"{notes} {reason}"
        cells[2] = "N/A"
        cells[5] = new_notes
        lines[i] = "| " + " | ".join(cells) + " |"
        changed += 1
    if changed:
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return changed


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 1
    total = 0
    for arg in argv:
        path = Path(arg)
        if not path.is_file():
            print(f"error: {path}: not a file", file=sys.stderr)
            return 2
        n = fix_file(path)
        total += n
        print(f"{path}: {n} row(s) fixed")
    return 0 if total else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
