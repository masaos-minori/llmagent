"""tools/_workitem_markdown.py - Shared section and table parsing for work item tools.

Issues, Plans, and implementation procedures are Markdown documents whose structure the
work item tools read and rewrite: a `## ` section, a pipe table inside it, and a Plan's
`Implementation Target Files` rows. This module owns that parsing so a template change
is made once.

- Sections: `find_heading`, `section_bounds` (line range, heading to the next heading of
  the same or a higher level), `section_text` (the body as text).
- Tables: `split_cells`, `split_cells_with_offsets`, `render_row`, `is_separator_cells`, `parse_table` (header-keyed rows with
  their line indexes) and `table_data_range` (the data-row line range, for in-place
  edits). A row whose cell count differs from the header is skipped by default (lenient
  read, for archived history), kept as is with `mismatch="keep"`, or raises `TableError`
  with `mismatch="raise"`, the mode for code that rewrites or closes a work item.
- Plan target rows: `target_rows` reads the `Implementation Target Files` table. The
  `File Path` column is located by header; the path is the first backticked token of its
  cell, else the first token. Rows are read across blank lines (a table an author broke
  in two is one table). A table whose header names neither `File Path` nor `File`
  is not a target table and yields no rows; the other columns are located by header with
  the template's positions as the fallback. No seven-column guard is applied.

Dependency direction: a leaf module; it imports nothing from `tools`.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

TARGET_FILES_HEADING = "## Implementation Target Files"
PLACEHOLDER_CELLS = frozenset({"", "—", "-", "–"})

_CELL_SPLIT = re.compile(r"(?<!\\)\|")
_SEPARATOR_CELL = re.compile(r"^:?-+:?$")
_BACKTICKED = re.compile(r"`([^`]+)`")

# Template positions of the Plan target-table columns, used when the header lacks a name.
_DEFAULT_COLUMNS = {"responsibility": 1, "reason": 2, "requirement": 3, "tests": 5}


class TableError(ValueError):
    """Raised when a table is missing, malformed, or (strict mode) holds a bad row."""


@dataclass(frozen=True)
class TableRow:
    """One data row: its 0-based line index in the source lines and its trimmed cells."""

    index: int
    cells: tuple[str, ...]


@dataclass(frozen=True)
class Table:
    """A parsed pipe table: header cells, the header's line index, and the data rows."""

    header: tuple[str, ...]
    header_index: int
    rows: tuple[TableRow, ...]

    def column(self, *names: str) -> int | None:
        """Index of the first header cell equal to a name (case-insensitive prefix)."""
        lowered = [cell.lower() for cell in self.header]
        for name in names:
            wanted = name.lower()
            for position, cell in enumerate(lowered):
                if cell == wanted or cell.startswith(wanted):
                    return position
        return None


@dataclass(frozen=True)
class TargetRow:
    """One `Implementation Target Files` row; `seq` is the 1-based position kept."""

    seq: int
    line_index: int
    path: str
    responsibility: str
    requirement: str
    tests: str
    reason: str = ""


def _as_lines(source: str | Sequence[str]) -> list[str]:
    return source.splitlines() if isinstance(source, str) else list(source)


def find_heading(
    lines: Sequence[str], heading: str, *, ignore_case: bool = False
) -> int | None:
    """Index of the first line equal to `heading` (surrounding whitespace ignored).

    `ignore_case` also matches `## Implementation Steps` for `## Implementation steps`,
    a spelling that both occur in archived Plans.
    """
    wanted = heading.lower() if ignore_case else heading
    for index, line in enumerate(lines):
        text = line.strip()
        if (text.lower() if ignore_case else text) == wanted:
            return index
    return None


def _level(line: str) -> int:
    return len(line) - len(line.lstrip("#"))


def section_bounds(
    lines: Sequence[str], heading: str, *, ignore_case: bool = False
) -> tuple[int, int] | None:
    """`[start, end)` of a section: the heading line to the next heading of the same or a
    higher level; `None` when the heading is absent."""
    start = find_heading(lines, heading, ignore_case=ignore_case)
    if start is None:
        return None
    level = _level(heading)
    for index in range(start + 1, len(lines)):
        line = lines[index]
        marks = _level(line)
        if line.startswith("#") and marks <= level and line[marks : marks + 1] == " ":
            return start, index
    return start, len(lines)


def section_text(
    source: str | Sequence[str], heading: str, *, ignore_case: bool = False
) -> str | None:
    """The body of a section (without its heading line), or `None` when it is absent."""
    lines = _as_lines(source)
    bounds = section_bounds(lines, heading, ignore_case=ignore_case)
    if bounds is None:
        return None
    return "\n".join(lines[bounds[0] + 1 : bounds[1]])


def split_cells(line: str) -> list[str]:
    """Trimmed cells of a table row; an escaped pipe (`\\|`) does not split a cell."""
    return [cell.strip() for cell in _CELL_SPLIT.split(line.strip().strip("|"))]


def split_cells_with_offsets(line: str) -> list[tuple[str, int]]:
    """Untrimmed cells of a row, each with the offset of its text in the line.

    For code that rewrites a cell in place. An escaped pipe (`\\|`) does not split a cell.
    """
    pieces = _CELL_SPLIT.split(line)
    cells: list[tuple[str, int]] = []
    offset = len(pieces[0]) + 1
    for piece in pieces[1:-1]:
        cells.append((piece, offset))
        offset += len(piece) + 1
    return cells


def render_row(cells: Sequence[str]) -> str:
    """One Markdown table row from its cells (the inverse of `split_cells`)."""
    return "| " + " | ".join(cells) + " |"


def is_table_line(line: str) -> bool:
    """True for a line that belongs to a pipe table."""
    return line.lstrip().startswith("|")


def is_separator_cells(cells: Sequence[str]) -> bool:
    """True for the `|---|---|` row that follows a table header."""
    return any(cells) and all(_SEPARATOR_CELL.match(cell) for cell in cells if cell)


def parse_table(
    lines: Sequence[str],
    start: int = 0,
    end: int | None = None,
    *,
    mismatch: Literal["skip", "keep", "raise"] = "skip",
    contiguous: bool = True,
) -> Table | None:
    """The first pipe table in `lines[start:end]`, or `None` when there is none.

    The table is a header row, a separator row, and the contiguous rows after it. A data
    row whose cell count differs from the header is handled per `mismatch`: skipped,
    kept, or raised as `TableError`. A header with no separator row is not a table.

    With `contiguous=False` the rows are every table line up to `end`, so a table that an
    author broke with blank lines still reads as one; separator rows and repeated header
    rows are skipped.
    """
    stop = len(lines) if end is None else end
    first = next((i for i in range(start, stop) if is_table_line(lines[i])), None)
    if first is None or first + 1 >= stop:
        return None
    header = split_cells(lines[first])
    if not is_separator_cells(split_cells(lines[first + 1])):
        return None
    rows: list[TableRow] = []
    index = first + 2
    while index < stop and (not contiguous or is_table_line(lines[index])):
        if not is_table_line(lines[index]):
            index += 1
            continue
        cells = split_cells(lines[index])
        if not contiguous and (is_separator_cells(cells) or cells == header):
            index += 1
            continue
        if len(cells) == len(header) or mismatch == "keep":
            rows.append(TableRow(index, tuple(cells)))
        elif mismatch == "raise":
            raise TableError(
                f"line {index + 1} has {len(cells)} cells, expected {len(header)}"
            )
        index += 1
    return Table(tuple(header), first, tuple(rows))


def table_data_range(lines: Sequence[str], heading: str) -> tuple[int, int]:
    """Half-open line range of the data rows of the table under `heading`.

    Raises `TableError` when the heading, the table, or its data rows are missing; the
    caller needs the range to rewrite rows in place.
    """
    start = find_heading(lines, heading)
    if start is None:
        raise TableError(f"no {heading!r} heading found")
    name = heading.lstrip("#").strip()
    header_at = next(
        (i for i in range(start + 1, len(lines)) if is_table_line(lines[i])), None
    )
    if (
        header_at is None
        or header_at + 1 >= len(lines)
        or not is_separator_cells(split_cells(lines[header_at + 1]))
    ):
        raise TableError(f"{heading} heading is not followed by a table")
    first = header_at + 2
    last = first
    while last < len(lines) and is_table_line(lines[last]):
        last += 1
    if last == first:
        raise TableError(f"the {name} table has no data rows")
    return first, last


def cell_path(cell: str) -> str:
    """The path a cell names: its first backticked token, else its first token."""
    text = cell.strip()
    backticked = _BACKTICKED.search(text)
    if backticked is not None:
        return backticked.group(1).strip()
    tokens = text.split()
    return tokens[0] if tokens else ""


def target_rows(
    source: str | Sequence[str], heading: str = TARGET_FILES_HEADING
) -> list[TargetRow]:
    """The rows of a Plan's `Implementation Target Files` table, placeholders skipped."""
    lines = _as_lines(source)
    bounds = section_bounds(lines, heading)
    if bounds is None:
        return []
    table = parse_table(
        lines, bounds[0] + 1, bounds[1], mismatch="keep", contiguous=False
    )
    if table is None:
        return []
    path_column = table.column("file path", "file")
    if path_column is None:
        return []
    columns = {
        "responsibility": table.column("change responsibility"),
        "requirement": table.column("related requirement", "requirement"),
        "tests": table.column("related tests"),
        "reason": table.column("reason for modification"),
    }
    positions = {
        name: _DEFAULT_COLUMNS[name] if column is None else column
        for name, column in columns.items()
    }
    positions["path"] = path_column

    def cell(row: TableRow, name: str) -> str:
        position = positions[name]
        return row.cells[position] if position < len(row.cells) else ""

    found: list[TargetRow] = []
    for row in table.rows:
        path = cell_path(cell(row, "path"))
        if path in PLACEHOLDER_CELLS:
            continue
        found.append(
            TargetRow(
                len(found) + 1,
                row.index,
                path,
                cell(row, "responsibility"),
                cell(row, "requirement"),
                cell(row, "tests"),
                cell(row, "reason"),
            )
        )
    return found


# An acceptance-criterion bullet starts with its id, written plain (`- AC-1 ...`) or in
# backticks (`` - `AC-1` ... ``); both forms occur in the Plans of this repository.
_ACCEPTANCE_BULLET = re.compile(r"^\s*[-*]\s*`?(AC-\d+)`?(?![\w-])")


def acceptance_ids_for(body: Sequence[str], requirement: str) -> list[str]:
    """The AC ids of the bullets in an `## Acceptance Criteria` body that name `requirement`."""
    pattern = re.compile(rf"(?<![\w-]){re.escape(requirement)}(?![\w-])")
    found: list[str] = []
    for line in body:
        match = _ACCEPTANCE_BULLET.match(line)
        if match and pattern.search(line):
            found.append(match.group(1))
    return found
