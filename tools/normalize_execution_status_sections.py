#!/usr/bin/env python3
"""tools/normalize_execution_status_sections.py — Normalize procedure Execution Status sections.

For each procedure document passed as an argument:
1. Ensure the `## Execution Status` heading is followed by the template's
   `### Execution Status` subheading before the status table, so
   `check_workitem_structure.py --archived-status` can read the rows.
2. Add the template's `### Blocker Log` and `### Work Items Created` placeholder
   subsections when they are missing from the section.
3. Normalize out-of-vocabulary Status cells to the vocabulary
   (`tools/_workitem_status_table.py` STATUS_VOCABULARY); `Done` maps to `Completed`.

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

PLACEHOLDER_BLOCKER = (
    "### Blocker Log\n"
    "| Step | Blocker Description | Resolved | Resolution Date |\n"
    "|------|---------------------|----------|-----------------|\n"
    "| — | — | — | — |\n"
)
PLACEHOLDER_WORK_ITEMS = (
    "### Work Items Created\n"
    "| Item ID | Related Step | Type | Status | Owner | Due Date |\n"
    "|---------|--------------|------|--------|-------|----------|\n"
    "| — | — | — | — | — | — |\n"
)


def normalize(path: Path) -> list[str]:
    text = path.read_text()
    changes: list[str] = []

    section_start = text.find("\n## Execution Status\n")
    if section_start == -1:
        return changes
    body_start = section_start + len("\n## Execution Status\n")
    section_end = text.find("\n## ", body_start)
    if section_end == -1:
        section_end = len(text)
    section = text[body_start:section_end]

    # 1. subheading before the table
    if "\n### Execution Status\n" not in section:
        section = "\n### Execution Status\n" + section
        changes.append("added ### Execution Status")

    # 3. vocabulary normalization (Status cell is the third column of table rows)
    def fix_cell(line: str) -> str:
        if not line.startswith("| ") or " Step " in line or line.startswith("|—"):
            return line
        parts = line.split("|")
        if len(parts) < 5:
            return line
        value = parts[3].strip()
        if value in STATUS_VOCABULARY:
            return line
        mapped = COMPLETED_STATUS if value == "Done" else None
        if mapped is None:
            return line
        parts[3] = f" {mapped} "
        changes.append(f"status '{value}' -> '{mapped}'")
        return "|".join(parts)

    section = "\n".join(fix_cell(line) for line in section.splitlines())

    # 2. missing subsections appended at the end of the section
    for heading, block in (
        ("### Blocker Log", PLACEHOLDER_BLOCKER),
        ("### Work Items Created", PLACEHOLDER_WORK_ITEMS),
    ):
        if heading not in section:
            section = section.rstrip("\n") + "\n\n" + block
            changes.append(f"added {heading}")

    if changes:
        new_text = text[:body_start] + section.rstrip("\n") + "\n" + text[section_end:]
        path.write_text(new_text)
    return changes


def main() -> int:
    changed = 0
    for arg in sys.argv[1:]:
        path = Path(arg)
        found = normalize(path)
        if found:
            changed += 1
            print(f"{path}: {'; '.join(found)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
