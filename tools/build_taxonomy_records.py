#!/usr/bin/env python3
"""tools/build_taxonomy_records.py - Build the records file `apply_test_taxonomy_markers.py` reads.

Reads the `Records record:` line each implementation procedure documents and writes the records
JSON array, in the order the procedures are given. The procedure is the source of the record, so
this tool adds no classification rule of its own: the marker kind, the test line numbers, and
`add_import` are the values the procedure recorded.

The only check it performs is that a record belongs to the procedure it came from: the record's
`path` must equal the path in the procedure's `### Target file`. A procedure that records a record
for another module is reported, because a batch run applies records to whatever path they name.

Procedure line format (the form `render_template.py` renders):

    - Records record: `{"path": "...", "pytestmark": "contract", "add_import": false}`

Records file format (the output, read by `apply_test_taxonomy_markers.py`):

    [{"path": "...", "pytestmark": "contract", "tests": [], "add_import": false}]

Usage:
    python tools/build_taxonomy_records.py <procedure.md> [<procedure.md> ...] [--output <file>]

Exit codes: 0 every procedure produced a record; 1 any procedure was refused; 2 usage or input
error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RECORD_RE = re.compile(r"^- Records record: `(?P<record>.*)`$", re.MULTILINE)
TARGET_RE = re.compile(r"^### Target file\n`(?P<target>.*)`\n", re.MULTILINE)
REQUIRED_FIELDS = ("path", "pytestmark")


def extract_record(doc: Path) -> dict[str, object] | None:
    """The record a procedure documents, or None when it has none or is refused.

    A refusal is printed rather than raised, so one bad procedure does not stop the others.
    """
    try:
        text = doc.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"{doc}: cannot read ({exc})", file=sys.stderr)
        return None

    line_match = RECORD_RE.search(text)
    if line_match is None:
        print(f"{doc}: no Records record line", file=sys.stderr)
        return None
    try:
        record = json.loads(line_match.group("record"))
    except json.JSONDecodeError as exc:
        print(f"{doc}: Records record is not JSON ({exc})", file=sys.stderr)
        return None
    if not isinstance(record, dict):
        print(f"{doc}: Records record is not an object", file=sys.stderr)
        return None
    missing = [field for field in REQUIRED_FIELDS if not record.get(field)]
    if missing:
        print(f"{doc}: Records record is missing {', '.join(missing)}", file=sys.stderr)
        return None

    target_match = TARGET_RE.search(text)
    if target_match is None:
        print(f"{doc}: no Target file section", file=sys.stderr)
        return None
    if record["path"] != target_match.group("target"):
        print(
            f"{doc}: record path {record['path']} is not the procedure target "
            f"{target_match.group('target')}",
            file=sys.stderr,
        )
        return None

    record.setdefault("tests", [])
    record.setdefault("add_import", False)
    return record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "procedures", nargs="+", help="implementation procedure documents"
    )
    parser.add_argument(
        "--output",
        help="write the records array to this file instead of standard output",
    )
    args = parser.parse_args(argv)

    records = []
    failures = 0
    for doc in args.procedures:
        record = extract_record(Path(doc))
        if record is None:
            failures += 1
            continue
        records.append(record)

    payload = json.dumps(records, indent=2, ensure_ascii=False)
    if args.output:
        try:
            Path(args.output).write_text(payload + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"{args.output}: cannot write ({exc})", file=sys.stderr)
            return 2
        print(f"{args.output}: {len(records)} record(s)")
    else:
        print(payload)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
