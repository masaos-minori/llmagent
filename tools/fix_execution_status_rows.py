#!/usr/bin/env python3
"""fix_execution_status_rows.py — Fix damaged Execution Status rows.

Fixes Execution Status table rows in implementation procedure documents where
the Description cell was overwritten with a Status vocabulary value (the bug in
the first run of `tools/normalize_execution_status_sections.py`, fixed there).

For each matching row:
1. The Description cell is restored to the canonical step description from
   `templates/implementation-procedure.md` for that step number.
2. The Status cell is normalized to the vocabulary (`tools/_workitem_status_table.py`
   STATUS_VOCABULARY); `Done` maps to `Completed`.

Read-only unless a document actually needs a change; prints one line per changed file.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT_DIR))

from tools._workitem_status_table import (
    COMPLETED_STATUS,
    STATUS_VOCABULARY,
)

CANONICAL_DESCRIPTIONS = {
    "1": "Implement the change described in Implementation > Procedure/Method/Details",
    "2": "Add or update tests per Validation plan",
    "3": "Run the validation sequence (`rules/toolchain.md`)",
    "4": "Update documentation, if in scope per Compatibility/Out of scope",
}


def repair(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    changes: list[str] = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not line.startswith("| ") or " Step " in line:
            continue
        parts = line.split("|")
        if len(parts) < 5:
            continue
        step, description, status = parts[1].strip(), parts[2].strip(), parts[3].strip()
        if description in STATUS_VOCABULARY and step in CANONICAL_DESCRIPTIONS:
            parts[2] = f" {CANONICAL_DESCRIPTIONS[step]} "
            changes.append(f"step {step}: description restored")
        if status not in STATUS_VOCABULARY:
            mapped = COMPLETED_STATUS if status == "Done" else None
            if mapped is None:
                continue
            parts[3] = f" {mapped} "
            changes.append(f"step {step}: status '{status}' -> '{mapped}'")
        if len(changes) and (changes[-1].startswith(f"step {step}:")):
            lines[i] = "|".join(parts)
    if changes:
        path.write_text("\n".join(lines) + "\n")
    return changes


def main() -> int:
    changed = 0
    for arg in sys.argv[1:]:
        path = Path(arg)
        found = repair(path)
        if found:
            changed += 1
            print(f"{path}: {'; '.join(found)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
