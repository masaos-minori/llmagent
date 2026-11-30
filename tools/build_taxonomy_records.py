#!/usr/bin/env python3
"""tools/build_taxonomy_records.py - Build the records file `apply_test_taxonomy_markers.py` reads.

Reads the `Records record:` line each implementation procedure documents and writes the records
JSON array, in the order the procedures are given. The procedure is the source of the record, so
this tool adds no classification rule of its own: the marker kind, the test line numbers, and
`add_import` are the values the procedure recorded.

The checks it performs are that a record belongs to the procedure it came from and that the record
still describes the module it names: `path` must equal the path in the procedure's `### Target file`,
`add_import` must match whether `import pytest` is present now, the module must not already assign
`pytestmark` at module level, and every line the record names must still be a test function
definition. A record that no longer matches the module is reported rather than applied, because
`apply_test_taxonomy_markers.py` refuses it at the same point and a batch run writes nothing when
any record fails. Module paths are read relative to the current directory, as the records name them.

`--verify` reports the facts without building a records file, so a procedure can be corrected before
its record is applied. It adds the citation claim: for a `contract` procedure, whether the module text
already carries an accepted citation, which `check_test_taxonomy.py` reads the same way, compared with
the procedure's `Add the REQ-... citation clause` step.

Procedure line format (the form `render_template.py` renders):

    - Records record: `{"path": "...", "pytestmark": "contract", "add_import": false}`

The JSON object is read up to the closing backtick, so a sentence that follows it is not part of
the record. A record whose value is not JSON, such as a placeholder the procedure left unfilled,
is refused rather than guessed.

Records file format (the output, read by `apply_test_taxonomy_markers.py`):

    [{"path": "...", "pytestmark": "contract", "tests": [], "add_import": false}]

Usage:
    python tools/build_taxonomy_records.py <procedure.md> [<procedure.md> ...] [--output <file>]
    python tools/build_taxonomy_records.py --verify <procedure.md> [<procedure.md> ...]

Exit codes: 0 every procedure produced a record (or verified); 1 any procedure was refused; 2 usage
or input error.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TypedDict

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tools.check_test_taxonomy as taxonomy

RECORD_RE = re.compile(r"^- Records record: `(?P<record>[^`]*)`", re.MULTILINE)
TARGET_RE = re.compile(r"^### Target file\n`(?P<target>.*)`\n", re.MULTILINE)
CITATION_STEP_RE = re.compile(
    r"^(?:- )?\d+\.\s+Add the `REQ-\d+` citation clause", re.MULTILINE
)
REQUIRED_FIELDS = ("path", "pytestmark")


class Record(TypedDict):
    """One procedure's record, as `apply_test_taxonomy_markers.py` reads it."""

    path: str
    pytestmark: str
    tests: list[int]
    add_import: bool


@dataclass(frozen=True)
class ModuleState:
    """The module as the AST sees it, before any marker is written."""

    markers: frozenset[str]
    imports_pytest: bool
    test_lines: frozenset[int]


def parse_record(doc: Path) -> Record | None:
    """The record a procedure documents, or None when it has none, is not JSON, or is refused."""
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
        parsed = json.loads(line_match.group("record"))
    except json.JSONDecodeError as exc:
        print(f"{doc}: Records record is not JSON ({exc})", file=sys.stderr)
        return None
    if not isinstance(parsed, dict):
        print(f"{doc}: Records record is not an object", file=sys.stderr)
        return None
    missing = [field for field in REQUIRED_FIELDS if not parsed.get(field)]
    if missing:
        print(f"{doc}: Records record is missing {', '.join(missing)}", file=sys.stderr)
        return None

    target_match = TARGET_RE.search(text)
    if target_match is None:
        print(f"{doc}: no Target file section", file=sys.stderr)
        return None
    if parsed["path"] != target_match.group("target"):
        print(
            f"{doc}: record path {parsed['path']} is not the procedure target "
            f"{target_match.group('target')}",
            file=sys.stderr,
        )
        return None

    return Record(
        path=str(parsed["path"]),
        pytestmark=str(parsed["pytestmark"]),
        tests=[int(line) for line in parsed.get("tests", [])],
        add_import=bool(parsed.get("add_import", False)),
    )


def read_module(path: Path) -> ModuleState | None:
    """The module facts the record must match, or None when the module cannot be read or parsed."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"{path}: cannot read ({exc})", file=sys.stderr)
        return None
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        print(f"{path}: cannot parse ({exc})", file=sys.stderr)
        return None

    markers: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "pytestmark"
            for target in node.targets
        ):
            markers |= {
                child.attr
                for child in ast.walk(node.value)
                if isinstance(child, ast.Attribute)
                and child.attr in taxonomy.TAXONOMY_MARKERS
            }

    names = [
        alias.name.split(".")[0]
        for node in tree.body
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in getattr(node, "names", [])
    ]

    test_lines = {
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name.startswith("test")
    }
    return ModuleState(
        markers=frozenset(markers),
        imports_pytest="pytest" in names,
        test_lines=frozenset(test_lines),
    )


def record_problems(record: Record, state: ModuleState) -> list[str]:
    """The record claims the module contradicts; empty when the record describes the module."""
    path = Path(record["path"])
    problems: list[str] = []
    if state.markers:
        problems.append(f"{path}: already assigns {', '.join(sorted(state.markers))}")
    if record["add_import"] and state.imports_pytest:
        problems.append(f"{path}: add_import is true but pytest is already imported")
    if not record["add_import"] and not state.imports_pytest:
        problems.append(f"{path}: add_import is false but pytest is not imported")
    for line in record["tests"]:
        if line not in state.test_lines:
            problems.append(f"{path}: line {line} is not a test definition")
    return problems


def citation_problems(
    doc: Path, record: Record, registry_paths: frozenset[str]
) -> list[str]:
    """The citation claim the procedure makes against the module text, for `contract` procedures."""
    if record["pytestmark"] != "contract":
        return []
    text = Path(record["path"]).read_text(encoding="utf-8")
    wants = bool(CITATION_STEP_RE.search(doc.read_text(encoding="utf-8")))
    has = taxonomy.has_requirement_citation(text, registry_paths)
    if wants and has:
        return [f"{doc}: adds a citation the module already carries"]
    if not wants and not has:
        return [
            f"{doc}: contract module has no accepted citation and the procedure adds none"
        ]
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify",
        action="store_true",
        help="report facts for each procedure instead of writing records",
    )
    parser.add_argument(
        "procedures", nargs="+", help="implementation procedure documents"
    )
    parser.add_argument(
        "--output",
        help="write the records array to this file instead of standard output",
    )
    args = parser.parse_args(argv)

    registry_paths = (
        taxonomy.load_registry_paths(taxonomy.ROOT_DIR) if args.verify else frozenset()
    )
    records: list[Record] = []
    failures = 0
    for doc_arg in args.procedures:
        doc = Path(doc_arg)
        record = parse_record(doc)
        if record is None:
            failures += 1
            continue
        state = read_module(Path(record["path"]))
        if state is None:
            failures += 1
            continue
        problems = record_problems(record, state)
        if args.verify:
            problems += citation_problems(doc, record, registry_paths)
        if problems:
            print(f"{doc}: " + "; ".join(problems), file=sys.stderr)
            failures += 1
            continue
        records.append(record)

    if args.verify:
        return 1 if failures else 0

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
