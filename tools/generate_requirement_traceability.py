#!/usr/bin/env python3
"""tools/generate_requirement_traceability.py

Print the mechanical columns of a Plan's `### Requirement Traceability` table.

For each row of `## Implementation Target Files` the tool reads the requirement cell
(`REQ-n` ids and the ranges `REQ-a..REQ-b`, `REQ-a to REQ-b`, `REQ-a–REQ-b`), the
`Related Tests` cell, the phases of `## Implementation steps` that cite the file in
backticks, and the `## Acceptance Criteria` bullets, and prints one row per requirement and
target file in the seven-column template format. The `Source Issue section or evidence`
and `Status` columns stay empty: they are the author's judgment.

A cell with no `REQ` id, a file no phase cites, and a requirement no acceptance criterion
names are reported as `unmapped:` lines on standard error, never guessed. The default run
writes nothing; `--insert` replaces the placeholder-only table of the Plan, and refuses a
table that already holds another row. `--dry-run` prints the diff instead of writing.

Usage:
    uv run python tools/generate_requirement_traceability.py plans/x.md
    uv run python tools/generate_requirement_traceability.py plans/x.md --insert [--dry-run]

Exit codes:
    0  Rows printed (unmapped lines included), or inserted
    1  Refused: a missing section, or a table that already has rows
    2  Usage error
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import add_dry_run_argument, atomic_write_text, print_dry_run

TRACE_HEADING = "### Requirement Traceability"
_RANGE_RE = re.compile(
    r"(?P<p>REQ|AC)-(?P<a>\d+)\s*(?:\.\.|–|—|\s+to\s+)\s*(?:(?P=p)-)?(?P<b>\d+)"
)
_PATH_RE = re.compile(r"`([^`\s]+/[^`\s]*)`")
_TEST_RE = re.compile(r"(tests/[^\s`;,|]+)")


class Refusal(Exception):
    """A reason the insert was refused."""


def section_bounds(lines: list[str], heading: str) -> tuple[int, int]:
    """Return `[start, end)` from the heading to the next heading of the same or higher level."""
    for start, line in enumerate(lines):
        if line.rstrip() == heading:
            level = len(heading) - len(heading.lstrip("#"))
            for end in range(start + 1, len(lines)):
                match = re.match(r"^(#+) ", lines[end])
                if match and len(match.group(1)) <= level:
                    return start, end
            return start, len(lines)
    raise Refusal(f"section not found: {heading}")


def expand_ids(cell: str, prefix: str) -> list[str]:
    """Return the ordered, de-duplicated `PREFIX-n` ids of a cell, ranges expanded."""
    found: list[tuple[int, str]] = []
    rest = cell
    for match in _RANGE_RE.finditer(cell):
        if match.group("p") != prefix:
            continue
        first, last = match.group("a"), int(match.group("b"))
        width = len(first)
        for number in range(int(first), last + 1):
            found.append((match.start(), f"{prefix}-{number:0{width}d}"))
        rest = (
            rest[: match.start()]
            + " " * (match.end() - match.start())
            + rest[match.end() :]
        )
    for match in re.finditer(rf"{prefix}-\d+", rest):
        found.append((match.start(), match.group(0)))
    ids: list[str] = []
    for _pos, item in sorted(found, key=lambda pair: pair[0]):
        if item not in ids:
            ids.append(item)
    return ids


def parse_target_rows(lines: list[str]) -> list[tuple[str, str, str]]:
    """Return `(path, requirement cell, Related Tests cell)` for each target row."""
    start, end = section_bounds(lines, "## Implementation Target Files")
    rows: list[tuple[str, str, str]] = []
    for line in lines[start + 1 : end]:
        if not line.startswith("| ") or line.startswith("|---"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 7 or cells[0] == "File Path":
            continue
        rows.append((cells[0].strip("`"), cells[3], cells[5]))
    return rows


def phase_citations(lines: list[str]) -> dict[str, list[int]]:
    """Map each backticked path to the phase numbers that cite it."""
    start, end = section_bounds(lines, "## Implementation steps")
    cited: dict[str, list[int]] = {}
    current = 0
    for line in lines[start + 1 : end]:
        if line.startswith("#"):
            break
        match = re.match(r"^ ?(\d+)\. \*\*Phase", line)
        if match:
            current = int(match.group(1))
            continue
        if not current:
            continue
        for path in _PATH_RE.findall(line):
            if current not in cited.setdefault(path, []):
                cited[path].append(current)
    return cited


def acceptance_for(lines: list[str], requirement: str) -> list[str]:
    """Return the AC ids of the criteria bullets that name the requirement."""
    try:
        start, end = section_bounds(lines, "## Acceptance Criteria")
    except Refusal:
        return []
    pattern = re.compile(rf"(?<![\w-]){re.escape(requirement)}(?![\w-])")
    found: list[str] = []
    for line in lines[start:end]:
        match = re.match(r"^\s*[-*]\s*(AC-\d+)\b", line)
        if match and pattern.search(line):
            found.append(match.group(1))
    return found


def build_rows(lines: list[str]) -> tuple[list[str], list[str]]:
    """Return the table rows and the `unmapped:` reasons."""
    steps = phase_citations(lines)
    rows: list[str] = []
    unmapped: list[str] = []
    for number, (path, cell, tests_cell) in enumerate(parse_target_rows(lines), 1):
        requirements = expand_ids(cell, "REQ")
        if not requirements:
            unmapped.append(f"row {number} {path}: no REQ id in the requirement cell")
            continue
        tests = ", ".join(f"`{t}`" for t in _TEST_RE.findall(tests_cell)) or "N/A"
        phases = ", ".join(str(n) for n in sorted(steps.get(path, []))) or "—"
        if phases == "—":
            unmapped.append(f"{path}: no Implementation step cites the file")
        for requirement in requirements:
            criteria = expand_ids(cell, "AC") or acceptance_for(lines, requirement)
            if not criteria:
                unmapped.append(
                    f"{requirement} {path}: no acceptance criterion names the requirement"
                )
            ac = ", ".join(criteria) or "—"
            rows.append(
                f"| {requirement} |  | `{path}` | {phases} | {ac} | {tests} |  |"
            )
    return rows, unmapped


def insert_rows(text: str, rows: list[str]) -> str:
    """Replace the placeholder-only table of `### Requirement Traceability` with the rows."""
    lines = text.split("\n")
    start, end = section_bounds(lines, TRACE_HEADING)
    placeholder: int | None = None
    for index in range(start + 1, end):
        line = lines[index]
        if not line.startswith("| ") or line.startswith("|---"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] == "Requirement ID":
            continue
        if cells[0].strip("`") == "REQ-001" and not any(cells[1:]):
            placeholder = index
            continue
        raise Refusal(
            "the table already has a row; --insert replaces only the placeholder"
        )
    if placeholder is None:
        raise Refusal("no placeholder row to replace")
    return "\n".join(lines[:placeholder] + rows + lines[placeholder + 1 :])


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(__doc__ or "").strip().splitlines()[0]
    )
    parser.add_argument("plan", type=Path)
    parser.add_argument("--insert", action="store_true")
    add_dry_run_argument(parser)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        text = args.plan.read_text(encoding="utf-8")
        rows, unmapped = build_rows(text.split("\n"))
        new_text = insert_rows(text, rows) if args.insert else None
    except (Refusal, OSError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    print("\n".join(rows))
    for reason in unmapped:
        print(f"unmapped: {reason}", file=sys.stderr)
    if new_text is not None:
        if args.dry_run:
            print_dry_run(args.plan, text, new_text)
        else:
            atomic_write_text(args.plan, new_text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
