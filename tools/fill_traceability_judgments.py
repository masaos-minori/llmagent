#!/usr/bin/env python3
"""tools/fill_traceability_judgments.py

Fill the judgment columns of a Plan's `Requirement Traceability` table that
tools/generate_requirement_traceability.py leaves empty: `Source Issue section or evidence`
and `Status`. The mechanical columns are not recomputed here; only those two cells of each
existing row are rewritten, and no other section or column of the Plan changes.

The judgment values come from a JSON mapping of Requirement ID to the issue section or
evidence the Requirement traces back to and the Step 2 evidence classification:

    {"requirements": {"REQ-001": {"source": "Required Changes A", "status": "Needs confirmation"}}}

`Status` must be one of `templates/requirement-traceability.md`'s four classifications. A row
whose Requirement has no mapping entry is a refusal, so a partially filled table is never
written. The optional top-level `test_fallback` string is applied only to a row whose
`Test or validation item` is `N/A` and whose target file is under `tests/`.

`--dry-run` prints the diff and writes nothing; `--apply` writes the Plan.

Usage:
    python tools/fill_traceability_judgments.py plans/<plan>.md --map <json> (--dry-run | --apply)

Exit codes: 0 rows written, no change, or diff printed; 1 refusal (missing section or table,
no rows, an unmapped Requirement, a Status outside the vocabulary); 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import add_dry_run_argument, atomic_write_text, print_dry_run
from tools._workitem_markdown import parse_table, render_row, section_bounds
from tools.amend_plan import Refusal

ROOT_DIR = Path(__file__).resolve().parent.parent

HEADINGS = ("### Requirement Traceability", "## Requirement Traceability")
STATUS_VOCABULARY = frozenset(
    {
        "Explicit in issue",
        "Confirmed by repository evidence",
        "Derived from confirmed evidence",
        "Needs confirmation",
    }
)


def section_lines(lines: list[str]) -> tuple[int, int]:
    """The Requirement Traceability section, accepting either heading level."""
    for heading in HEADINGS:
        bounds = section_bounds(lines, heading)
        if bounds is not None:
            return bounds
    raise Refusal(f"required section missing: {HEADINGS[0]}")


def load_map(path: Path) -> tuple[dict[str, dict[str, str]], str]:
    """Read the Requirement ID mapping and check each Status against the vocabulary."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Refusal(f"cannot read mapping: {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise Refusal("mapping must be an object")
    requirements = data.get("requirements")
    if not isinstance(requirements, dict) or not requirements:
        raise Refusal("mapping needs a non-empty `requirements` object")
    for requirement, values in requirements.items():
        if not isinstance(values, dict):
            raise Refusal(f"mapping entry for {requirement} is not an object")
        status = values.get("status")
        if status not in STATUS_VOCABULARY:
            raise Refusal(
                f"Status for {requirement} is outside the vocabulary: {status}"
            )
    return {str(k): v for k, v in requirements.items()}, str(
        data.get("test_fallback", "")
    )


def rewrite(
    plan: Path,
    mapping: dict[str, dict[str, str]],
    fallback: str,
    dry_run: bool,
) -> int:
    """Rewrite the two judgment columns of the table rows."""
    text = plan.read_text(encoding="utf-8")
    lines = text.split("\n")
    start, end = section_lines(lines)
    table = parse_table(lines, start, end, mismatch="raise")
    if table is None:
        raise Refusal("no table found in the Requirement Traceability section")
    columns = {
        "requirement": table.column("requirement id"),
        "source": table.column("source issue section or evidence", "source"),
        "test": table.column("test or validation item", "test"),
        "status": table.column("status"),
    }
    missing = [name for name, position in columns.items() if position is None]
    if missing:
        raise Refusal(f"table header lacks a column: {', '.join(missing)}")
    if not table.rows:
        raise Refusal("the table has no rows")
    positions: dict[str, int] = {
        name: int(position)
        for name, position in columns.items()
        if position is not None
    }
    for row in table.rows:
        requirement = row.cells[positions["requirement"]].strip().strip("`")
        values = mapping.get(requirement)
        if values is None:
            raise Refusal(f"no mapping entry for {requirement} (line {row.index + 1})")
        cells = list(row.cells)
        cells[positions["source"]] = values.get("source", "").strip()
        cells[positions["status"]] = values.get("status", "").strip()
        if fallback and cells[positions["test"]].strip() in ("N/A", "—", ""):
            cells[positions["test"]] = fallback
        lines[row.index] = render_row(cells)
    new = "\n".join(lines)
    if new == text:
        print(f"{plan}: no change")
        return 0
    if dry_run:
        print_dry_run(plan, text, new)
        return 0
    atomic_write_text(plan, new)
    print(f"{plan}: {len(table.rows)} rows filled")
    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(__doc__ or "").strip().splitlines()[0]
    )
    parser.add_argument("plan", type=Path)
    parser.add_argument(
        "--map", type=Path, required=True, help="JSON mapping of Requirement ID"
    )
    add_dry_run_argument(parser)
    parser.add_argument("--apply", action="store_true", help="Write the Plan")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    if not args.plan.is_file():
        print(f"error: not a file: {args.plan}", file=sys.stderr)
        return 2
    if not args.apply and not args.dry_run:
        print("refused: pass --apply or --dry-run", file=sys.stderr)
        return 1
    try:
        mapping, fallback = load_map(args.map)
        return rewrite(args.plan, mapping, fallback, args.dry_run)
    except Refusal as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
