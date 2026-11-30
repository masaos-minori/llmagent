#!/usr/bin/env python3
"""tools/apply_phase4_cycle.py - Run one Phase 4 procedure cycle against its test module.

Phase 4 writes one module-level taxonomy marker per MDQ test module, from the record each procedure
documents. Running 48 of those cycles by hand repeats the same calls, so this tool runs one cycle per
procedure, in the order the procedures are given:

1. Preflight: the findings `fix_procedure_records.py` reports for the procedure, without writing them.
2. Verify: the record is read from the procedure with `build_taxonomy_records.py`'s functions, and it is
   validated with `apply_test_taxonomy_markers.py`'s validation, so the verdict is the one a batch run
   would report.
3. Apply: the record is written through `apply_test_taxonomy_markers.py` with a records file holding that
   one record, so a single-module cycle behaves exactly as a batch run does.
4. Test: the module is run on its own, which is the targeted validation the procedure's Validation plan
   names, and the result is reported with the module.

A record the writer refuses is reported and the cycle stops before the write, which is the state a
procedure records as executed by a marker already present at current HEAD, or as the list form it has to
be written by hand because the writer refuses a module that already assigns `pytestmark`. A refused or
failing cycle does not stop the other cycles; every procedure is reported, in order. Nothing is written
in dry-run mode, and no pytest run happens in dry-run mode.

Exit codes: 0 every cycle completed, 1 any cycle refused or failed, 2 usage or input error.

Usage:
    python tools/apply_phase4_cycle.py [--dry-run] <procedure.md> [<procedure.md> ...]
"""

from __future__ import annotations

import argparse
import ast
import json
import subprocess
import sys
from pathlib import Path
from typing import TypedDict

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tools.build_taxonomy_records as builder
import tools.check_test_taxonomy as taxonomy
import tools.fix_procedure_records as finder

WRITER = str(Path(__file__).resolve().parent / "apply_test_taxonomy_markers.py")


class Cycle(TypedDict):
    """What one cycle did, in the order the cycle reports it."""

    procedure: str
    module: str
    preflight: list[str]
    record: str
    applied: str
    pytest: str


def run_command(argv: list[str]) -> tuple[int, str]:
    """The exit code and captured output of one tool call made by a cycle."""
    run = subprocess.run([sys.executable, *argv], capture_output=True, text=True)
    return run.returncode, (run.stdout + run.stderr).strip()


def _existing_kind(module: Path) -> str:
    """The marker kinds the module already assigns at module level, as the writer sees them."""
    text = module.read_text(encoding="utf-8")
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "pytestmark"
            for target in node.targets
        ):
            kinds = sorted(
                child.attr
                for child in ast.walk(node.value)
                if isinstance(child, ast.Attribute)
                and isinstance(child.value, ast.Attribute)
                and child.value.attr == "mark"
            )
            return ", ".join(kinds)
    return ""


def _pytest_result(module: Path) -> str:
    """The one-line pytest summary for the module run on its own."""
    code, output = run_command(["-m", "pytest", str(module), "-q", "--no-cov"])
    lines = [
        line for line in output.splitlines() if "passed" in line or "failed" in line
    ]
    summary = lines[-1] if lines else "no summary"
    return summary if code == 0 else f"failed ({summary})"


def run_cycle(doc: Path, dry_run: bool, records_dir: Path) -> Cycle:
    """One cycle for one procedure, reported whether or not it completed."""
    cycle: Cycle = {
        "procedure": str(doc),
        "module": "",
        "preflight": [],
        "record": "",
        "applied": "",
        "pytest": "",
    }
    record = builder.parse_record(doc)
    if record is None:
        cycle["applied"] = "refused: no record line, or the record is not JSON"
        return cycle

    cycle["record"] = json.dumps(record, sort_keys=True)
    module = Path(record["path"])
    cycle["module"] = record["path"]

    state = finder.module_facts(module)
    if state is None:
        cycle["applied"] = "refused: the module named by the record cannot be read"
        return cycle

    cycle["preflight"] = finder.findings(
        doc, cycle["record"], state, taxonomy.load_registry_paths(Path.cwd())
    )

    existing = _existing_kind(module)
    if existing:
        if existing == record["pytestmark"]:
            cycle["applied"] = (
                f"skipped: the module already carries the `{existing}` marker at line "
                f"{state['mark_line']}"
            )
        else:
            cycle["applied"] = (
                f"refused: the module already assigns `pytestmark = pytest.mark.{existing}` at "
                f"line {state['mark_line']}, so the `{record['pytestmark']}` marker has to be "
                "written as the list form, which the writer cannot do"
            )
            return cycle
        if not dry_run:
            cycle["pytest"] = _pytest_result(module)
        return cycle

    if dry_run:
        cycle["applied"] = "would write"
        return cycle

    records = records_dir / ".phase4_cycle_records.json"
    records.write_text(json.dumps([record]), encoding="utf-8")
    code, output = run_command([WRITER, str(records)])
    cycle["applied"] = "written" if code == 0 else f"refused: {output}"
    if code == 0:
        cycle["pytest"] = _pytest_result(module)
    return cycle


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("procedures", nargs="+", type=Path, help="procedure documents")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="report the cycle without writing or testing",
    )
    args = parser.parse_args(argv)

    failed = 0
    for doc in args.procedures:
        cycle = run_cycle(doc, args.dry_run, Path.cwd())
        print(f"[cycle] {cycle['procedure']}")
        for bullet in cycle["preflight"]:
            print(f"  preflight: {bullet}")
        print(f"  record: {cycle['record']}")
        print(f"  apply: {cycle['applied']}")
        if cycle["pytest"]:
            print(f"  pytest: {cycle['pytest']}")
        if cycle["applied"].startswith("refused") or cycle["pytest"].startswith(
            "failed"
        ):
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
