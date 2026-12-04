#!/usr/bin/env python3
"""tools/sync_plan_workitem_status.py - Reconcile Plan Work Items rows with archived procedures.

The batch workflow archives each procedure document to `implementations/done/` after
its own Execution Status is recorded. The owning Plan's `### Work Items Created`
table then still shows the procedure row as `Pending`. This tool reconciles the two from
the archived procedure's own Execution Status, not from where the file is: a `Pending` row
whose Item ID names a procedure under `implementations/done/` becomes `Completed` when
every row of that procedure is `Completed`, and `Superseded` when every unfinished row was
marked `Superseded`. `N/A` rows are ignored: they mark a step not applicable, neither
open nor done, so a `Completed`/`N/A` procedure reconciles to `Completed` and an all-`N/A`
procedure stays unreconciled. A procedure that still has a `Pending`, `In Progress`, or `Blocked`
row, or whose table cannot be read, is reported and left `Pending`. Rows for files still
under `implementations/` are untouched. No other column is written.

Usage:
    python tools/sync_plan_workitem_status.py PLAN.md [--dry-run]

Output: one line per changed row, then a summary. Exit 0 when the plan parses.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DONE_DIR = REPO / "implementations" / "done"

if __package__ in (None, ""):
    sys.path.insert(0, str(REPO))

from tools._atomic_write import atomic_write_text
from tools._workitem_items_table import WorkItemsError, set_status, status_map
from tools._workitem_status_table import (
    NOT_APPLICABLE_STATUS,
    parse_execution_status_rows,
)


def procedure_outcome(procedure: Path) -> str | None:
    """`Completed` or `Superseded` for a finished procedure; None while any row is open.

    `N/A` rows are ignored: a step marked not applicable is neither open nor done, and a
    procedure whose rows are all `N/A` executed nothing and stays unreconciled.
    """
    rows = parse_execution_status_rows(procedure.read_text(encoding="utf-8"))
    if not rows:
        return None
    statuses = {row.get("Status", "").strip() for row in rows} - {NOT_APPLICABLE_STATUS}
    if statuses == {"Completed"}:
        return "Completed"
    if statuses <= {"Completed", "Superseded"} and "Superseded" in statuses:
        return "Superseded"
    return None


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        print(
            "usage: sync_plan_workitem_status.py PLAN.md [--dry-run]", file=sys.stderr
        )
        return 2
    plan = Path(args[0])
    if not plan.is_file():
        print(f"plan not found: {plan}", file=sys.stderr)
        return 2

    text = plan.read_text(encoding="utf-8")
    try:
        statuses = status_map(text)
    except WorkItemsError as exc:
        print(f"{exc} in {plan}", file=sys.stderr)
        return 2

    outcomes: dict[str, list[str]] = {}
    for item, status in statuses.items():
        name = Path(item).name
        if status != "Pending" or not (DONE_DIR / name).is_file():
            continue
        outcome = procedure_outcome(DONE_DIR / name)
        if outcome is None:
            print(f"Skipped (unfinished row or unreadable table): {name}")
            continue
        outcomes.setdefault(outcome, []).append(item)
        print(f"{outcome}: {name}")

    changed = sum(len(items) for items in outcomes.values())
    for outcome, items in outcomes.items():
        text, _ = set_status(text, items, outcome, only_from="Pending")
    print(f"{'dry-run: would change' if dry else 'updated'}: {changed} row(s)")
    if not dry and changed:
        atomic_write_text(plan, text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
