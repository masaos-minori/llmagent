"""tools/apply_procedure_corrections.py

Apply a correction table to the implementation procedure documents.

The table is a JSON object mapping a procedure document's seq key (for example "21") to a
list of `{"line": <1-based document line>, "new": <replacement text>}` entries. Each entry
replaces the whole document line with the corrected text, which is how the Step 3a
freshness pass records a claim that was verified against the current source: the prose is
rewritten and the citation is re-anchored, so the corrected line stays machine-checkable by
`tools/check_procedure_line_citations.py`.

A replacement may contain `\\n` to split one line into several lines, which keeps one
line-level identifier attribution per line as `skills/code-implementation/workflow-edge.md`
"Line-level citation rule" requires.

The tool never creates or deletes lines; it only rewrites the lines it is given, and it
reports each line before and after so the change is reviewable.

`--plan` selects the procedure set by its filename prefix, because `implementations/` holds
several plans and a bare seq key matches more than one document. Each seq must resolve to
exactly one document in that set.

Exit codes: 0 no corrections applied, 1 corrections applied, 2 usage or environment error
(a seq that does not resolve to one document, or a line number outside the document).

Usage:
    python tools/apply_procedure_corrections.py <table.json> --plan <plan_id> [--apply]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT_DIR / "implementations"


def apply_table(table_path: Path, plan: str, apply: bool) -> tuple[int, list[str]]:
    table = json.loads(table_path.read_text(encoding="utf-8"))
    applied = 0
    problems: list[str] = []

    for seq, entries in sorted(table.items()):
        matches = sorted(DOCS_DIR.glob(f"{plan}_{seq}_*.md"))
        if len(matches) != 1:
            problems.append(f"{seq}: {len(matches)} procedure documents match")
            continue
        doc_path = matches[0]
        lines = doc_path.read_text(encoding="utf-8").splitlines()
        rewritten = list(lines)
        changed = 0

        for entry in sorted(entries, key=lambda item: item["line"]):
            line_no = entry["line"]
            if line_no > len(lines):
                problems.append(
                    f"{seq} line {line_no}: document has {len(lines)} lines"
                )
                continue
            old = lines[line_no - 1]
            new = entry["new"]
            if old == new:
                continue
            applied += 1
            changed += 1
            if apply:
                rewritten[line_no - 1] = new
            print(f"{doc_path.name} line {line_no}")
            print(f"  before: {old[:200]}")
            print(f"  after:  {new[:200]}")

        if apply and changed:
            doc_path.write_text("\n".join(rewritten) + "\n", encoding="utf-8")

    return applied, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Apply a correction table to procedure documents."
    )
    parser.add_argument("table", help="JSON correction table")
    parser.add_argument(
        "--plan",
        required=True,
        help="Procedure-set filename prefix, for example 20261207-161213",
    )
    parser.add_argument(
        "--apply", action="store_true", help="Write the corrections to the documents"
    )
    args = parser.parse_args(argv)

    table_path = Path(args.table)
    if not table_path.is_file():
        print(f"environment_error: {table_path} is not a file", file=sys.stderr)
        return 2

    applied, problems = apply_table(table_path, args.plan, args.apply)
    for problem in problems:
        print(problem)
    if problems:
        return 2
    if not applied:
        print("No corrections applied.")
        return 0
    print(f"{applied} line(s) {'corrected' if args.apply else 'to correct'}.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
