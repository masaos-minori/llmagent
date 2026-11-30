#!/usr/bin/env python3
"""tools/amend_plan_batch.py
Run `amend_plan.py` once per record in a JSON array, in file order.

The same amendment shape applied to many rows of one Plan is the same operation
repeated, so this driver keeps the per-row arguments in one records file instead of
re-typing them. It adds no rule of its own: each record is passed to
`tools/amend_plan.py`'s `main()`, so every refusal, Freeze re-check, and post-edit
check `amend_plan.py` performs still applies to each row.

Records file: a JSON array of objects, each an amendment record:

- `file`: the target path (required)
- `responsibility`, `reason`, `requirement`, `evidence`, `tests`, `step` (required)
- `class`: `fallout` or `scope`
- `procedure`: the procedure document path recorded in `Work Items Created`

Shared values (`plan`, `step`, `class`, `requirement`) may be given on the command
line and are used when a record omits them. `--dry-run` is passed through to every
call, so a batch dry run writes nothing. A record whose `file` is already a row, or
whose output path exists in `implementations/` or `implementations/done/`, is refused
by `amend_plan.py`; the batch reports the refusal and continues with the next record,
because each amendment lands in its own write.

Usage:
    python tools/amend_plan_batch.py --plan plans/<plan>.md --records <file.json>
        [--step N] [--class fallout] [--requirement REQ-003] [--dry-run]

Exit codes: 0 every record succeeded (a dry run included); 1 any record was refused
or its checks failed; 2 usage or input error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tools.amend_plan as amend

REQUIRED_FIELDS = (
    "file",
    "responsibility",
    "reason",
    "requirement",
    "evidence",
    "tests",
    "step",
)


def build_argv(record: dict[str, str], defaults: dict[str, str]) -> list[str]:
    """Build the `amend_plan.py` argv for one record, with the record overriding defaults."""
    argv = [str(defaults["plan"])]
    for field in REQUIRED_FIELDS:
        value = record.get(field, defaults.get(field))
        if value is None:
            raise ValueError(f"record for {record.get('file')} is missing {field}")
        argv += [f"--{field}", str(value)]
    amend_class = record.get("class", defaults.get("class"))
    if amend_class:
        argv += ["--class", str(amend_class)]
    procedure = record.get("procedure")
    if procedure:
        argv += ["--procedure", str(procedure)]
    if defaults.get("dry_run"):
        argv.append("--dry-run")
    return argv


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run tools/amend_plan.py once per record in a JSON array."
    )
    parser.add_argument("--plan", required=True, help="Plan file to amend")
    parser.add_argument(
        "--records", required=True, help="JSON array of amendment records"
    )
    parser.add_argument("--step", help="Default step number when a record omits it")
    parser.add_argument("--class", dest="amend_class", help="Default amendment class")
    parser.add_argument("--requirement", help="Default requirement ID")
    parser.add_argument(
        "--dry-run", action="store_true", help="Pass --dry-run to every call"
    )
    args = parser.parse_args(argv)

    try:
        records = json.loads(Path(args.records).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"{args.records}: cannot read records ({exc})")
        return 2
    if not isinstance(records, list) or not records:
        print(f"{args.records}: records must be a non-empty JSON array")
        return 2

    defaults = {
        "plan": args.plan,
        "step": args.step,
        "class": args.amend_class,
        "requirement": args.requirement,
        "dry_run": args.dry_run,
    }
    failures = 0
    for record in records:
        if not isinstance(record, dict):
            print(f"{args.records}: record is not an object")
            return 2
        try:
            argv = build_argv(record, defaults)
        except ValueError as exc:
            print(f"{args.records}: {exc}")
            return 2
        code = amend.main(argv)
        if code != 0:
            failures += 1
            print(f"record for {record.get('file')}: exit {code}")
    print(f"batch: {len(records)} records, {failures} refused")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
