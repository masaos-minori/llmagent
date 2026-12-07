#!/usr/bin/env python3
"""tools/fill_plan_traceability_columns.py

Fill the two author columns of a Plan's `### Requirement Traceability` table:
`Source Issue section or evidence` and `Status`. `generate_requirement_traceability.py`
prints the mechanical columns and leaves these two empty, so the per-cycle author
judgment is described once in a JSON records file and applied here.

Usage:
    uv run python tools/fill_plan_traceability_columns.py RECORDS.json [--dry-run]

Record format (JSON array of objects):
    {"path": "plans/....md", "req": "REQ-001", "target": "scripts/rag/enums.py",
     "source": "Requirements (outcome model); ...", "status": "Explicit in issue"}

- `target` selects one row by its `Target file` path; without `target` every row with
  the `req` id is filled.
- A cell is replaced, so applying a record twice leaves the file unchanged. A row whose
  cell already holds different text is refused per record: the tool never overwrites an
  authored column.
- Every record must name `req`, `source`, and `status`; `path` must exist and contain the
  traceability table with its data rows.

Exit codes: 0 when every record applied, 1 when any record failed (each failure is
reported and the others are still attempted), 2 when the records file is missing,
unreadable, or not a JSON array.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import add_dry_run_argument, atomic_write_text, print_dry_run
from tools._workitem_markdown import (
    PLACEHOLDER_CELLS,
    TableError,
    cell_path,
    parse_table,
    render_row,
    section_bounds,
)

TRACE_HEADING = "### Requirement Traceability"


class RecordError(Exception):
    """A reason one record cannot be applied."""


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(
        description=(__doc__ or "").strip().splitlines()[0]
    )
    parser.add_argument("records", type=Path, help="JSON array of record objects")
    add_dry_run_argument(parser)
    return parser


def _plans_by_path(
    records: list[dict[str, object]],
) -> dict[Path, list[dict[str, object]]]:
    """Group records by plan path, keeping record order within a plan."""
    grouped: dict[Path, list[dict[str, object]]] = {}
    for record in records:
        path = Path(str(record.get("path", "")))
        grouped.setdefault(path, []).append(record)
    return grouped


def _apply_plan(
    path: Path, records: list[dict[str, object]], dry_run: bool
) -> list[str]:
    """Apply the records of one plan; return the failure reports (empty when all applied)."""
    failures: list[str] = []
    for record in records:
        missing = [
            key
            for key in ("req", "source", "status")
            if not str(record.get(key, "")).strip()
        ]
        if missing:
            failures.append(f"{path}: record has no {', '.join(missing)}")
            continue

        try:
            lines = path.read_text(encoding="utf-8").split("\n")
            bounds = section_bounds(lines, TRACE_HEADING)
            if bounds is None:
                failures.append(f"{path}: section not found: {TRACE_HEADING}")
                continue
            table = parse_table(lines, bounds[0], bounds[1], mismatch="raise")
            if table is None or not table.rows:
                failures.append(f"{path}: no {TRACE_HEADING} table with data rows")
                continue
            req_column = table.column("requirement id")
            source_column = table.column("source issue section or evidence")
            status_column = table.column("status")
            target_column = table.column("target file")
            if (
                req_column is None
                or source_column is None
                or status_column is None
                or target_column is None
            ):
                failures.append(
                    f"{path}: the traceability table lacks a required column"
                )
                continue

            req = str(record["req"])
            target = str(record.get("target", "")).strip()
            matched = 0
            for row in table.rows:
                if row.cells[req_column] != req:
                    continue
                if target and cell_path(row.cells[target_column]) != target:
                    continue
                for column, value in (
                    (source_column, str(record["source"])),
                    (status_column, str(record["status"])),
                ):
                    current = row.cells[column]
                    if current not in PLACEHOLDER_CELLS and current != value:
                        raise RecordError(
                            f"line {row.index + 1} cell is already authored: {current!r}"
                        )
                cells = list(row.cells)
                cells[source_column] = str(record["source"])
                cells[status_column] = str(record["status"])
                lines[row.index] = render_row(cells)
                matched += 1
            if matched == 0:
                failures.append(
                    f"{path}: no row matched req={req} target={target or '*'}"
                )
                continue
        except (RecordError, TableError) as exc:
            failures.append(f"{path}: {exc}")
            continue
        new_text = "\n".join(lines)
        if dry_run:
            print_dry_run(path, path.read_text(encoding="utf-8"), new_text)
        else:
            atomic_write_text(path, new_text)
    return failures


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        records = json.loads(args.records.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: records file {args.records}: {exc}", file=sys.stderr)
        return 2
    if not isinstance(records, list):
        print("ERROR: the records file must contain a JSON array", file=sys.stderr)
        return 2

    failed = 0
    for path, plan_records in _plans_by_path(records).items():
        if not path.is_file():
            print(f"ERROR: source file not found: {path}", file=sys.stderr)
            failed += len(plan_records)
            continue
        try:
            failures = _apply_plan(path, plan_records, args.dry_run)
        except (RecordError, TableError) as exc:
            print(f"ERROR: {path}: {exc}", file=sys.stderr)
            failed += 1
            continue
        for failure in failures:
            print(f"ERROR: {failure}", file=sys.stderr)
        failed += len(failures)

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
