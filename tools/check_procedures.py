#!/usr/bin/env python3
"""tools/check_procedures.py - Run the per-cycle checks over procedure documents.

The one public command for the three read-only checks a `code-implementation` cycle
repeats against an implementation procedure document:

- `structure`: `tools/check_workitem_structure.py --file` (required sections, table shape);
- `citations`: `tools/check_procedure_line_citations.py` (cited ranges still hold the
  identifiers they are cited for);
- `stale`: `tools/detect_stale_references.py` (cited constructs still resolve).

Documents are given as paths, or selected from a Plan by its pass timestamp marker
(`--plan`, optionally narrowed with `--pattern`). A `(new)` target that the cycle has
already created is reported by the stale check as `new_target_exists`; when the file is the
document's own target it is printed as a note next to the finding. The check table and the
loop live in `tools/_procedure_checks.py`.

`--gates` runs `tools/run_validation_gates.py` once after the checks, which is what
`AGENTS.md` Global Rule 9 requires before a cycle is reported complete.

Usage:
    python tools/check_procedures.py PROC.md [PROC.md ...] [--only structure|citations|stale]
        [--quiet] [--gates]
    python tools/check_procedures.py --plan plans/<plan>.md [--pattern GLOB] [--only NAME]
        [--quiet] [--gates]

Exit codes: 0 no findings, 1 any finding, 2 usage or environment error.
"""

from __future__ import annotations

import argparse
import subprocess  # nosec B404 — fixed argv, no shell, standard input closed
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._procedure_checks import (
    CHECK_NAMES,
    REPO_ROOT,
    SelectionError,
    check_document,
    format_results,
    select_documents,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the structure, citation, and stale-reference checks."
    )
    parser.add_argument("procedures", nargs="*", help="Procedure document paths")
    parser.add_argument("--plan", help="Select the Plan's open procedure documents")
    parser.add_argument("--pattern", help="With --plan: glob under implementations/")
    parser.add_argument("--only", choices=CHECK_NAMES, help="Run one check only")
    parser.add_argument(
        "--quiet", action="store_true", help="Print findings only; one line if clean"
    )
    parser.add_argument(
        "--gates", action="store_true", help="Also run the validation gates once"
    )
    return parser


def _run_gates() -> tuple[int, str]:
    completed = subprocess.run(  # nosec B603 — fixed argv, no shell, output captured
        [sys.executable, "tools/run_validation_gates.py"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return completed.returncode, (completed.stdout + completed.stderr).strip()


def _resolve(args: argparse.Namespace) -> list[Path] | str:
    """Return the documents to check, or an error message."""
    if args.plan:
        try:
            return select_documents(Path(args.plan), args.pattern, REPO_ROOT)
        except (OSError, SelectionError) as exc:
            return str(exc)
    docs = [Path(p) for p in args.procedures]
    for doc in docs:
        if not (REPO_ROOT / doc).is_file():
            return f"not a file: {doc}"
    return docs


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if bool(args.plan) == bool(args.procedures):
        parser.error("give procedure paths or --plan, not both and not neither")
    if args.pattern and not args.plan:
        parser.error("--pattern needs --plan")

    docs = _resolve(args)
    if isinstance(docs, str):
        print(docs, file=sys.stderr)
        return 2
    if args.plan and not docs:
        print(f"no open procedure documents for {args.plan}")

    findings = 0
    for doc in docs:
        results = check_document(doc, args.only, REPO_ROOT)
        findings += sum(1 for r in results if r.code != 0)
        print("\n".join(format_results(doc, results, args.quiet)))

    if args.gates:
        code, output = _run_gates()
        if output:
            print(output)
        if code != 0:
            findings += 1
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
