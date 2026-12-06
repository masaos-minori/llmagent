#!/usr/bin/env python3
"""tools/compute_procedure_test_counts.py - Compute the per-file test counts a procedure names.

Reads the `tests/...` paths each procedure's `## Validation plan` names and reports the counts for
those files from a pytest JUnit XML the caller produced (`pytest --junitxml=<path>`), so an
Execution Status note carries the measured number for the file that procedure owns instead of a
batch-wide total. The tool never runs pytest: the run and the report stay separate steps so one run
can serve several procedures, and a procedure note is only as good as the run it was measured from.

A test belongs to the file its `testcase` classname names, so a parametrized case is counted once
for that file. Counts are per file, not per procedure; a procedure that names the same file twice
reports one entry. A named path the run did not collect, such as a directory or a file outside the
run's selection, is reported as `not run` rather than estimated from a similar name. Each testcase
is counted under the outcome the XML records for it: `failure` or `error` for a failure, `skipped`
for a skip, otherwise passed.

Usage:
    python tools/compute_procedure_test_counts.py --junit XML [--junit XML] [--json] PROCEDURE.md ...

Exit codes: 0 every procedure named at least one test file and every named file ran, 1 a procedure
named no test file or a named file was not in the run, 2 a usage or input error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import TypedDict

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._workitem_markdown import section_text

ROOT_DIR = Path(__file__).resolve().parent.parent

TEST_PATH_RE = re.compile(r"tests/[A-Za-z0-9_./]+\.py")


class Counts(TypedDict):
    """One test file's outcome counts from the run."""

    file: str
    passed: int
    failed: int
    skipped: int
    ran: bool


class ReportRow(TypedDict):
    """One procedure and the counts of the files its Validation plan names."""

    procedure: str
    files: list[Counts]


def file_counts(paths: list[Path]) -> dict[str, Counts]:
    """Outcome counts per test file, over one or more JUnit XML files."""
    counts: dict[str, Counts] = {}
    for path in paths:
        root = ET.parse(path).getroot()
        for case in root.iter("testcase"):
            module = _module_path(str(case.get("classname", "")))
            item = counts.setdefault(
                module,
                {"file": module, "passed": 0, "failed": 0, "skipped": 0, "ran": True},
            )
            children = {child.tag for child in case}
            if "failure" in children or "error" in children:
                item["failed"] += 1
            elif "skipped" in children:
                item["skipped"] += 1
            else:
                item["passed"] += 1
    return counts


def _module_path(classname: str) -> str:
    """The test file a `testcase` classname names.

    The leading dotted segments are the module path from the repository root; what follows is the
    class or the test name. The segments are cut back until the path exists, so a classname that
    carries no module part is not guessed.
    """
    segments = [segment for segment in classname.split(".") if segment]
    while segments:
        candidate = "/".join(segments)
        if (ROOT_DIR / f"{candidate}.py").is_file():
            return f"{candidate}.py"
        segments.pop()
    return classname


def named_files(procedure: Path) -> list[str]:
    """The test files the procedure's `## Validation plan` names, in the order named."""
    body = section_text(procedure.read_text(encoding="utf-8"), "## Validation plan")
    if body is None:
        return []
    found: list[str] = []
    for path in TEST_PATH_RE.findall(body):
        if path not in found:
            found.append(path)
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--junit", action="append", required=True, help="a JUnit XML from a pytest run"
    )
    ap.add_argument(
        "--json", action="store_true", help="write the report as one JSON array"
    )
    ap.add_argument("procedures", nargs="+")
    args = ap.parse_args()

    try:
        counts = file_counts([Path(path) for path in args.junit])
    except (OSError, ET.ParseError) as exc:
        print(f"junit: {exc}", file=sys.stderr)
        return 2

    failed = False
    report: list[ReportRow] = []
    for proc in args.procedures:
        path = Path(proc)
        try:
            files = named_files(path)
        except OSError as exc:
            print(f"{proc}: {exc}", file=sys.stderr)
            failed = True
            continue
        if not files:
            print(f"{proc}: no test file named in ## Validation plan", file=sys.stderr)
            failed = True
            continue
        entries: list[Counts] = []
        for file in files:
            item = counts.get(file)
            if item is None:
                item = {
                    "file": file,
                    "passed": 0,
                    "failed": 0,
                    "skipped": 0,
                    "ran": False,
                }
                failed = True
            entries.append(item)
        report.append({"procedure": str(path), "files": entries})

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for entry in report:
            for item in entry["files"]:
                state = "not run" if not item["ran"] else f"{item['passed']} passed"
                print(f"{entry['procedure']}: {item['file']} {state}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
