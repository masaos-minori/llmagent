#!/usr/bin/env python3
"""tools/set_step_status_batch.py - Applies a batch of Execution Status row updates.

Recording one implementation cycle's rows is the same `manage_workitem_stage.py
set-step-status` operation for every row, so the rows are described once in a JSON file and
applied here through the same engine. Nothing is verified beyond what the engine verifies (the
file exists, the table parses, every row is well formed), so `close_procedures_batch.py` stays
the tool that gates an archive on the rows.

Usage:
    python tools/set_step_status_batch.py RECORDS.json

Record format (JSON array of objects):
    {"path": "implementations/....md", "kind": "implementation-procedure",
     "step": 3, "status": "In Progress", "notes": "..."}

`notes` is the row's final Notes text and replaces the cell, so applying a record twice leaves
the cell unchanged.

- `kind` defaults to `implementation-procedure`; `step` selects one row, or `description`
  selects the first row whose Description contains the text.
- Timestamps are stamped by status: `In Progress` sets
  Started, `Completed` sets Completed and Started when Started is unset. A record may name an
  explicit `started` or `completed` value instead, which overrides the stamp.
- Rows are never completed implicitly: a record must name the status it wants.

`--dry-run` prints each intended change as a unified diff and writes nothing, returning the
exit code the real run would return. When `SOURCE_DATE_EPOCH` is set it is used as the stamp
time instead of the current time, so a run is reproducible; a non-integer value is an error.

Exit codes: 0 when every record applied, 1 when any record failed (each failure is reported
and the others are still attempted), 2 when the records file is missing, unreadable, or not a
JSON array, or `SOURCE_DATE_EPOCH` is not an integer.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import add_dry_run_argument
from tools._workitem_status_table import StatusUpdateError, update_status_table


def _ts() -> str:
    """The stamp time: `SOURCE_DATE_EPOCH` when set, otherwise the current time."""
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if epoch:
        return datetime.datetime.fromtimestamp(int(epoch)).strftime("%Y%m%d-%H%M%S")
    return datetime.datetime.now().strftime("%Y%m%d-%H%M%S")


def _text(record: dict[str, object], key: str) -> str | None:
    """A record field as text, or None when it is absent."""
    value = record.get(key)
    return None if value is None else str(value)


def _apply(record: dict[str, object], dry_run: bool = False) -> bool:
    source = Path(str(record.get("path", "")))
    if not source.is_file():
        print(f"ERROR: source file not found: {source}", file=sys.stderr)
        return False

    step_number = record.get("step")
    if step_number is not None and not isinstance(step_number, int):
        print(
            f"ERROR: record step must be an integer: {step_number!r}", file=sys.stderr
        )
        return False

    status = str(record.get("status", ""))
    now = _ts()
    started = _text(record, "started")
    completed = _text(record, "completed")
    if status == "In Progress":
        started = started or now
    elif status == "Completed":
        completed = completed or now
        started = started or now

    description = _text(record, "description")
    label = f"step={step_number}" if step_number is not None else f"'{description}'"
    try:
        update_status_table(
            source,
            status=status,
            steps=None if step_number is None else [step_number],
            description=description if step_number is None else None,
            started=started,
            completed=completed,
            notes_replace=_text(record, "notes"),
            dry_run=dry_run,
        )
    except StatusUpdateError as exc:
        print(f"ERROR: no row updated: {source} {label}: {exc}", file=sys.stderr)
        return False
    print(f"OK: updated {label} to '{status}' in {source}")
    return True


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(
        description="Apply a batch of Execution Status row updates from a JSON records file."
    )
    parser.add_argument("records", type=Path, help="JSON array of record objects")
    add_dry_run_argument(parser)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        # Validate SOURCE_DATE_EPOCH once before applying anything.
        _ts()
    except ValueError as exc:
        print(f"ERROR: SOURCE_DATE_EPOCH is not an integer: {exc}", file=sys.stderr)
        return 2

    records_path = args.records
    try:
        records = json.loads(records_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: records file {records_path}: {exc}", file=sys.stderr)
        return 2
    if not isinstance(records, list):
        print("ERROR: the records file must contain a JSON array", file=sys.stderr)
        return 2

    failed = 0
    for record in records:
        if not isinstance(record, dict):
            print(f"ERROR: record is not an object: {record!r}", file=sys.stderr)
            failed += 1
            continue
        if not _apply(record, args.dry_run):
            failed += 1

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
