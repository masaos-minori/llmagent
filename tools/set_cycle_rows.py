#!/usr/bin/env python3
"""tools/set_cycle_rows.py - Records the steps of one implementation cycle for one procedure.

A cycle is the smallest unit this plan runs: one procedure, its planned change, its companion test,
and the validation sequence. Its steps are recorded here in the order the workflow applies them, so
the same operations are not repeated by hand once per member.

Usage:
    python tools/set_cycle_rows.py PROCEDURE [--memo MEMO] [--note STEP:TEXT]...
        [--append-note STEP:TEXT]... [--row4 STATUS] [--dry-run]

Behavior:
- Rows 1 and 2 are set `Completed`; `--note STEP:TEXT` replaces that row's Notes cell,
  `--append-note STEP:TEXT` adds to it (idempotent, so a repeated unit-end run changes nothing).
- Row 3 is set `Completed` for the member's own targeted run and gates; the release unit's full suite
  and diff-cover run once at the end of the unit and their result is appended to that row's Notes
  then. A member whose targeted run is a recorded red state attributable to a later member keeps the
  failure in its Notes.
- Row 4 is set `N/A` unless `--row4` names another status.
- A row already in `Completed` or `N/A` is left as it is; a `Blocked` or `Superseded` row is never
  overwritten.
- Archive: the procedure moves to `implementations/done/` as a staged Git rename, gated on every row
  being terminal (`check_archived_status` requirement); a procedure already in `done/` is reported and
  the rest of the cycle still runs. Nothing is committed.
- Plan: the `Work Items Created` row whose Item ID is the procedure path is set `Completed`; a Plan
  without that row is reported, not failed.
- Memo: the line naming the procedure is removed after the archive.

This tool records what the caller has done; it verifies nothing about the work itself.

Exit codes: 0 when every step applied, 1 when a step was refused or failed, 2 on a usage error.
`SOURCE_DATE_EPOCH` fixes the stamp time for a reproducible run.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import add_dry_run_argument, atomic_write_text
from tools._workitem_fields import source_plan
from tools._workitem_items_table import (
    WorkItemsError,
    WorkItemsTableMissing,
    set_status,
)
from tools._workitem_status_table import (
    BLOCKED_STATUS,
    COMPLETED_STATUS,
    NOT_APPLICABLE_STATUS,
    SUPERSEDED_STATUS,
    TERMINAL_STATUSES,
    parse_execution_status_rows,
    update_status_table,
)
from tools.manage_workitem_stage import move_to_done

PLAN_DIRS = (Path("plans"), Path("plans/done"))
DONE_DIR = Path("implementations/done")
NEVER_OVERWRITE = frozenset({BLOCKED_STATUS, SUPERSEDED_STATUS})
CYCLE_ROWS = {
    1: COMPLETED_STATUS,
    2: COMPLETED_STATUS,
    3: COMPLETED_STATUS,
    4: NOT_APPLICABLE_STATUS,
}


def _stamp() -> str:
    """The stamp time: `SOURCE_DATE_EPOCH` when set, otherwise the current time."""
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if epoch:
        return datetime.datetime.fromtimestamp(int(epoch)).strftime("%Y%m%d-%H%M%S")
    return datetime.datetime.now().strftime("%Y%m%d-%H%M%S")


def _plan_path(reference: str) -> Path | None:
    """Find the Plan file by name in `plans/` then `plans/done/`."""
    name = Path(reference).name
    for directory in PLAN_DIRS:
        candidate = directory / name
        if candidate.is_file():
            return candidate
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("procedure")
    parser.add_argument("--memo", default="memo3.md")
    parser.add_argument(
        "--note",
        action="append",
        default=[],
        metavar="STEP:TEXT",
        help="Notes text for one row; repeatable",
    )
    parser.add_argument(
        "--append-note",
        action="append",
        default=[],
        metavar="STEP:TEXT",
        help="Text added to one row's Notes cell; repeatable",
    )
    parser.add_argument("--row4", default=NOT_APPLICABLE_STATUS)
    add_dry_run_argument(parser)
    args = parser.parse_args(argv)

    procedure = Path(args.procedure)
    archived = DONE_DIR / procedure.name
    if not procedure.is_file() and not archived.is_file():
        print(f"procedure not found: {procedure}", file=sys.stderr)
        return 2
    source = procedure if procedure.is_file() else archived

    notes: dict[int, str] = {}
    for value in args.note:
        step, separator, text = value.partition(":")
        if not separator or not step.isdigit():
            print(f"--note needs STEP:TEXT, got {value}", file=sys.stderr)
            return 2
        notes[int(step)] = text

    appends: dict[int, str] = {}
    for value in args.append_note:
        step, separator, text = value.partition(":")
        if not separator or not step.isdigit():
            print(f"--append-note needs STEP:TEXT, got {value}", file=sys.stderr)
            return 2
        appends[int(step)] = text

    content = source.read_text(encoding="utf-8")
    rows = parse_execution_status_rows(content)
    if rows is None:
        print(f"no Execution Status table: {source}", file=sys.stderr)
        return 1

    guard = [row for row in rows if row["Status"] in NEVER_OVERWRITE]
    if guard:
        for row in guard:
            print(f"refused: row {row['Step']} is {row['Status']}", file=sys.stderr)
        return 1

    stamp = _stamp()
    wanted = dict(CYCLE_ROWS)
    wanted[4] = args.row4
    for row in rows:
        step = int(row["Step"])
        note = notes.get(step)
        append = appends.get(step)
        if row["Status"] in TERMINAL_STATUSES:
            if note is None and append is None:
                continue
            if note is not None:
                for line in update_status_table(
                    source,
                    status=row["Status"],
                    steps=[step],
                    notes_set={step: note},
                    dry_run=args.dry_run,
                ):
                    print(line)
            if append is not None:
                for line in update_status_table(
                    source,
                    status=row["Status"],
                    steps=[step],
                    notes_append=append,
                    dry_run=args.dry_run,
                ):
                    print(line)
            continue
        for line in update_status_table(
            source,
            status=wanted[step],
            steps=[step],
            completed=stamp,
            started_if_empty=stamp,
            notes_set={step: note if note is not None else row["Notes"]},
            dry_run=args.dry_run,
        ):
            print(line)
        if append is not None:
            for line in update_status_table(
                source,
                status=wanted[step],
                steps=[step],
                notes_append=append,
                dry_run=args.dry_run,
            ):
                print(line)

    rows = parse_execution_status_rows(source.read_text(encoding="utf-8")) or []
    unfinished = [row for row in rows if row["Status"] not in TERMINAL_STATUSES]
    if unfinished:
        for row in unfinished:
            print(f"refused: row {row['Step']} is {row['Status']}", file=sys.stderr)
        return 1

    if procedure.is_file():
        if args.dry_run:
            print(f"archive: {archived} (staged rename)")
        else:
            result = move_to_done(
                procedure, kind="implementation procedure", stage_only=True
            )
            if not result.success or result.destination is None:
                print(f"archive failed: {result.error}", file=sys.stderr)
                return 1
            print(f"archived: {result.destination}")
    else:
        print(f"archive: already archived at {archived}")

    plan = _plan_path(source_plan(content) or "")
    if plan is None:
        print(f"plan not found for {source_plan(content)}", file=sys.stderr)
        return 1
    try:
        new_text, matched = set_status(
            plan.read_text(encoding="utf-8"), [str(procedure)], COMPLETED_STATUS
        )
    except WorkItemsTableMissing:
        print(f"{plan}: no Work Items Created table (reported, not failed)")
    except WorkItemsError as exc:
        print(f"{plan}: {exc}", file=sys.stderr)
        return 1
    else:
        if matched:
            if not args.dry_run:
                atomic_write_text(plan, new_text)
            print(f"plan row: {plan} {procedure.name} -> Completed")
        else:
            print(f"{plan}: no Work Items Created row for {procedure.name}")

    memo = Path(args.memo)
    if not memo.is_file():
        print(f"memo not found: {memo}", file=sys.stderr)
        return 1
    lines = memo.read_text(encoding="utf-8").splitlines()
    kept = [line for line in lines if procedure.name not in line]
    if len(kept) == len(lines):
        print(f"memo: no line names {procedure.name}")
        return 0
    if args.dry_run:
        print(f"memo: {len(lines) - len(kept)} line(s) would be removed")
        return 0
    atomic_write_text(memo, "\n".join(kept) + "\n")
    print(f"memo: removed {len(lines) - len(kept)} line(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
