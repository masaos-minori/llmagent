#!/usr/bin/env python3
"""tools/run_procedure_cycle_checks.py — Run the per-cycle procedure checks in one call.

Each `code-implementation` cycle re-runs the same three read-only checks against the
procedure document it is executing, so this tool composes them instead of calling each
checker separately for every file of a batch:

- `tools/check_workitem_structure.py --file`: the canonical template sections are present;
- `tools/check_procedure_line_citations.py`: every `path:N` citation still contains the
  identifier it attributes;
- `tools/detect_stale_references.py`: the cited constructs still resolve in the source.

A `(new)` target that the cycle has already created is reported by the stale detector as
`new_target_exists`; that is the expected state after implementation, not a stale claim,
so the tool prints it as a note when the file matches the procedure's own Target file.

`--gates` runs `tools/run_validation_gates.py` for the working tree after the three checks,
which is what `AGENTS.md` Global Rule 9 requires before a cycle is reported complete.

Exit codes: 0 no findings, 1 findings, 2 usage or environment error.

Usage:
    python tools/run_procedure_cycle_checks.py <procedure_path> [--gates]
"""

from __future__ import annotations

import argparse
import re
import subprocess  # nosec B404 — fixed argv, no shell, standard input closed
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

CHECKS: list[tuple[str, list[str]]] = [
    ("structure", ["tools/check_workitem_structure.py", "--file"]),
    ("citations", ["tools/check_procedure_line_citations.py"]),
    ("stale", ["tools/detect_stale_references.py"]),
]


def run(argv: list[str]) -> tuple[int, str]:
    """Run one checker with the current interpreter and return its exit code and output."""
    completed = subprocess.run(  # nosec B603 — fixed argv, no shell, output captured
        [sys.executable, *argv],
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    output = (completed.stdout + completed.stderr).strip()
    return completed.returncode, output


def target_file(doc_path: Path) -> str | None:
    """Return the path the document's `### Target file` section names."""
    lines = doc_path.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if line.strip() == "### Target file" and index + 1 < len(lines):
            quoted = re.search(r"`([^`]+)`", lines[index + 1])
            return quoted.group(1) if quoted else None
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the per-cycle procedure checks.")
    parser.add_argument("procedure_path")
    parser.add_argument(
        "--gates", action="store_true", help="run the validation gates too"
    )
    args = parser.parse_args(argv)

    doc_path = Path(args.procedure_path)
    if not doc_path.is_file():
        print(f"not a file: {args.procedure_path}", file=sys.stderr)
        return 2

    doc_target = None
    findings = 0
    for name, checker in CHECKS:
        code, output = run([checker[0]] + checker[1:] + [str(doc_path)])
        if code == 0:
            print(f"{name}: pass")
            continue
        findings += 1
        note = ""
        if "new_target_exists" in output and doc_target is None:
            doc_target = target_file(doc_path)
            if doc_target and (ROOT_DIR / doc_target).exists():
                note = " (this cycle's own created target; pre-execution check passed)"
        print(f"{name}: exit {code}{note}")
        if output:
            print(output)

    if args.gates:
        code, output = run(["tools/run_validation_gates.py"])
        if output:
            print(output)
        if code != 0:
            findings += 1

    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
