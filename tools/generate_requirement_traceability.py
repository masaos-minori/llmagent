#!/usr/bin/env python3
"""tools/generate_requirement_traceability.py

Print the mechanical columns of a Plan's `### Requirement Traceability` table.

For each row of `## Implementation Target Files` the tool reads the requirement cell
(`REQ-n` ids and the ranges `REQ-a..REQ-b`, `REQ-a to REQ-b`, `REQ-a–REQ-b`), the
`Related Tests` cell, the phases of `## Implementation steps` that cite the file in
backticks, and the `## Acceptance Criteria` bullets, and prints one row per requirement and
target file in the seven-column template format. The `Source Issue section or evidence`
and `Status` columns stay empty: they are the author's judgment.

The whole table is printed: a Requirement that no target row cites still gets a row at the
end of the table, in ascending Requirement order, with `N/A: verification only, no file row`
in the `Target file` cell, the phases that cite the Requirement id, and the acceptance bullets
that name it, and an empty test cell for `--columns` to fill. The literal `itself` in a
`Related Tests` cell resolves to the row's own path when that path is a test module under
`tests/`; the other paths the cell names keep their order.

A cell with no `REQ` id, a file no phase cites, a requirement no acceptance criterion
names, a `## Requirements` section with no parseable id, a Requirement no phase cites, and
an `itself` on a row whose own path is not a test module are reported as `unmapped:` lines on
standard error, never guessed. The default run
writes nothing; `--insert` replaces the placeholder-only table of the Plan or, when the
section holds no table, writes the template header and separator followed by the rows, and
refuses a table that already holds another row. `--columns FILE` reads a JSON map of
Requirement ID to `source`, `status`, or `test` and fills only a generated empty cell or
a test cell equal to `N/A`; a filled cell is never overwritten. `--dry-run` prints the
diff instead of writing.

Usage:
    uv run python tools/generate_requirement_traceability.py plans/x.md
    uv run python tools/generate_requirement_traceability.py plans/x.md --insert [--dry-run]
    uv run python tools/generate_requirement_traceability.py plans/x.md \
        --insert --columns map.json

Exit codes:
    0  Rows printed (unmapped lines included), or inserted
    1  Refused: a missing section, a table with rows, or a bad --columns file
    2  Usage error
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import add_dry_run_argument, atomic_write_text, print_dry_run
from tools._workitem_markdown import acceptance_ids_for, target_rows
from tools._workitem_markdown import section_bounds as _md_section_bounds

TRACE_HEADING = "### Requirement Traceability"
TRACE_HEADER = (
    "| Requirement ID | Source Issue section or evidence | Target file | "
    "Implementation step | Acceptance criterion | Test or validation item | Status |"
)
TRACE_SEPARATOR = "|---|---|---|---|---|---|---|"
_AUTHOR_CELLS = ((1, "source"), (5, "test"), (6, "status"))
_COLUMN_KEYS = frozenset({"source", "status", "test"})
_RANGE_RE = re.compile(
    r"(?P<p>REQ|AC)-(?P<a>\d+)\s*(?:\.\.|–|—|\s+to\s+)\s*(?:(?P=p)-)?(?P<b>\d+)"
)
# A path with a directory, a root-level file with an extension (`routing.md`, `AGENTS.md`),
# or a dot-leading root file (`.importlinter`).
_PATH_RE = re.compile(r"`([^`\s]+/[^`\s]*|[^`\s/]+\.[A-Za-z0-9]+|\.[A-Za-z0-9_-]+)`")
_TEST_RE = re.compile(r"(tests/[^\s`;,|]+)")
_BACKTICKED_REQ_RE = re.compile(r"`(REQ-\d+)`")
_SELF_RE = re.compile(r"\bitself\b")
# A Requirement bullet starts with its id, written plain (`- REQ-001 ...`) or in backticks
# (`` - `REQ-001` ... ``), the same dual grammar `_ACCEPTANCE_BULLET` accepts.
_REQUIREMENT_BULLET = re.compile(r"^\s*[-*]\s*`?(REQ-\d+)`?(?![\w-])")
_VERIFICATION_ONLY_TARGET = "N/A: verification only, no file row"


class Refusal(Exception):
    """A reason the insert was refused."""


def section_bounds(lines: list[str], heading: str) -> tuple[int, int]:
    """Return `[start, end)` from the heading to the next heading of the same or higher level."""
    bounds = _md_section_bounds(lines, heading)
    if bounds is None:
        raise Refusal(f"section not found: {heading}")
    return bounds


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
    return [(row.path, row.requirement, row.tests) for row in target_rows(lines)]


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
    return acceptance_ids_for(lines[start:end], requirement)


def requirement_ids(body: list[str]) -> list[str]:
    """Return the ordered, de-duplicated `REQ-n` ids of a `## Requirements` section body."""
    found: list[str] = []
    for line in body:
        match = _REQUIREMENT_BULLET.match(line)
        if match and match.group(1) not in found:
            found.append(match.group(1))
    return sorted(found, key=lambda req: int(req.split("-")[1]))


def requirement_phases(lines: list[str]) -> dict[str, list[int]]:
    """Map each backticked Requirement id to the phase numbers that cite it."""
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
        for requirement in _BACKTICKED_REQ_RE.findall(line):
            if current not in cited.setdefault(requirement, []):
                cited[requirement].append(current)
    return cited


def test_paths(cell: str, own_path: str) -> tuple[list[str], bool]:
    """Return the test paths the cell names in cell order, and whether `itself` is unresolved."""
    found = [(match.start(), match.group(1)) for match in _TEST_RE.finditer(cell)]
    unresolved = False
    for match in _SELF_RE.finditer(cell):
        if own_path.startswith("tests/") and own_path.endswith(".py"):
            found.append((match.start(), own_path))
        else:
            unresolved = True
    return [path for _, path in sorted(found, key=lambda pair: pair[0])], unresolved


def build_rows(lines: list[str]) -> tuple[list[str], list[str]]:
    """Return the table rows and the `unmapped:` reasons."""
    steps = phase_citations(lines)
    req_steps = requirement_phases(lines)
    rows: list[str] = []
    unmapped: list[str] = []
    cited: set[str] = set()
    for number, (path, cell, tests_cell) in enumerate(parse_target_rows(lines), 1):
        requirements = expand_ids(cell, "REQ")
        if not requirements:
            unmapped.append(f"row {number} {path}: no REQ id in the requirement cell")
            continue
        paths, unresolved = test_paths(tests_cell, path)
        if unresolved:
            unmapped.append(
                f"{path}: itself in the Related Tests cell is not a test module"
            )
        tests = ", ".join(f"`{t}`" for t in paths) or "N/A"
        phases = ", ".join(str(n) for n in sorted(steps.get(path, []))) or "—"
        if phases == "—":
            unmapped.append(f"{path}: no Implementation step cites the file")
        for requirement in requirements:
            cited.add(requirement)
            criteria = expand_ids(cell, "AC") or acceptance_for(lines, requirement)
            if not criteria:
                unmapped.append(
                    f"{requirement} {path}: no acceptance criterion names the requirement"
                )
            ac = ", ".join(criteria) or "—"
            rows.append(
                f"| {requirement} |  | `{path}` | {phases} | {ac} | {tests} |  |"
            )
    try:
        start, end = section_bounds(lines, "## Requirements")
        section_ids = requirement_ids(lines[start:end])
        if not section_ids:
            unmapped.append(
                "no parseable Requirement id in the ## Requirements section"
            )
        for requirement in section_ids:
            if requirement in cited:
                continue
            phases = ", ".join(str(n) for n in sorted(req_steps.get(requirement, [])))
            if not phases:
                unmapped.append(
                    f"{requirement}: no Implementation step cites the requirement"
                )
            criteria = acceptance_for(lines, requirement)
            if not criteria:
                unmapped.append(
                    f"{requirement}: no acceptance criterion names the requirement"
                )
            rows.append(
                f"| {requirement} |  | {_VERIFICATION_ONLY_TARGET} | "
                f"{phases or '—'} | {', '.join(criteria) or '—'} |  |  |"
            )
    except Refusal:
        pass
    return rows, unmapped


def load_columns(path: Path) -> dict[str, dict[str, str]]:
    """Read the `--columns` map: Requirement ID to the author cells to fill."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Refusal(f"cannot read --columns {path} ({exc})") from exc
    if not isinstance(data, dict):
        raise Refusal(f"--columns {path} is not a JSON object keyed by Requirement ID")
    columns: dict[str, dict[str, str]] = {}
    for req, cells in data.items():
        values_are_strings = isinstance(cells, dict) and all(
            isinstance(value, str) for value in cells.values()
        )
        if not values_are_strings:
            raise Refusal(f"--columns {path}: {req} is not an object of strings")
        unknown = sorted(key for key in cells if key not in _COLUMN_KEYS)
        if unknown:
            raise Refusal(
                f"--columns {path}: {req} has unknown keys: {', '.join(unknown)}"
            )
        columns[str(req)] = dict(cells)
    return columns


def apply_columns(rows: list[str], columns: dict[str, dict[str, str]]) -> list[str]:
    """Fill an empty generated author cell, or a test cell equal to `N/A`, from the map."""
    filled: list[str] = []
    for row in rows:
        cells = row.strip().strip("|").split("|")
        patch = columns.get(cells[0].strip())
        if not patch:
            filled.append(row)
            continue
        changed = False
        for index, key in _AUTHOR_CELLS:
            value = patch.get(key, "")
            current = cells[index].strip()
            if value and (not current or current == "N/A"):
                cells[index] = f" {value} "
                changed = True
        filled.append("|" + "|".join(cells) + "|" if changed else row)
    return filled


def insert_rows(text: str, rows: list[str]) -> str:
    """Replace the placeholder table, or write the skeleton when there is no table."""
    lines = text.split("\n")
    start, end = section_bounds(lines, TRACE_HEADING)
    placeholder: int | None = None
    has_table = False
    after = start
    for index in range(start + 1, end):
        line = lines[index]
        if not line.strip():
            continue
        if not line.startswith("|"):
            after = index
            continue
        has_table = True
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
    if placeholder is not None:
        return "\n".join(lines[:placeholder] + rows + lines[placeholder + 1 :])
    if has_table:
        raise Refusal("no placeholder row to replace")
    skeleton = [TRACE_HEADER, TRACE_SEPARATOR, *rows]
    return "\n".join(lines[: after + 1] + [""] + skeleton + lines[after + 1 :])


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(__doc__ or "").strip().splitlines()[0]
    )
    parser.add_argument("plan", type=Path)
    parser.add_argument("--insert", action="store_true")
    parser.add_argument(
        "--columns",
        type=Path,
        metavar="FILE",
        help="JSON map of Requirement ID to source, status, or test",
    )
    add_dry_run_argument(parser)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        text = args.plan.read_text(encoding="utf-8")
        rows, unmapped = build_rows(text.split("\n"))
        if args.columns is not None:
            rows = apply_columns(rows, load_columns(args.columns))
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
