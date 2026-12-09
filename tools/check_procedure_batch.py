"""tools/check_procedure_batch.py

Run the three read-only procedure checks over several procedure documents in one pass:

- `tools/check_workitem_structure.py --file` (required sections and table shape),
- `tools/check_procedure_line_citations.py --quiet` (cited ranges still contain the identifiers),
- `tools/detect_stale_references.py` (cited constructs still exist).

Each checker is called as a subprocess with the repository's interpreter, so the rules
stay in the checkers themselves; this tool only aggregates their exit codes. A document
is reported once per checker with the checker's own output, and a document with no findings
from any checker is reported as clean.

Exit codes: 0 all documents clean, 1 any finding, 2 usage or environment error.

Usage:
    python tools/check_procedure_batch.py PROC.md [PROC.md ...] [--only STRUCTURE|CITATIONS|STALE]
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

CHECKERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("structure", ("check_workitem_structure.py", "--file")),
    ("citations", ("check_procedure_line_citations.py", "--quiet")),
    ("stale", ("detect_stale_references.py",)),
)
CHECK_NAMES = tuple(name for name, _ in CHECKERS)


def run_checker(tool: str, args: tuple[str, ...], proc_path: str) -> tuple[int, str]:
    """Run one checker for one document and return its exit code and output."""
    result = subprocess.run(
        [sys.executable, str(ROOT_DIR / "tools" / tool), *args, proc_path],
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    output = (result.stdout + result.stderr).strip()
    return result.returncode, output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the procedure checks over several documents."
    )
    parser.add_argument(
        "procedures", nargs="+", help="Implementation procedure document paths"
    )
    parser.add_argument(
        "--only",
        choices=CHECK_NAMES,
        help="Run one checker instead of all three",
    )
    ns = parser.parse_args(argv)

    names = (ns.only,) if ns.only else CHECK_NAMES
    findings = 0
    for proc in ns.procedures:
        path = Path(proc)
        if not path.is_file():
            print(f"MISSING: {proc}")
            return 2
        doc_findings = 0
        for name in names:
            prefix = next(entry[1] for entry in CHECKERS if entry[0] == name)
            code, output = run_checker(prefix[0], prefix[1:], str(proc))
            if code == 0 and not output:
                continue
            doc_findings += 1
            findings += 1
            print(f"[{name}] {proc}: exit {code}")
            if output:
                print(output)
        if doc_findings == 0:
            print(f"clean: {proc}")
    if findings:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
