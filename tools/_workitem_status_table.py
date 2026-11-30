"""tools/_workitem_status_table.py

Execution Status table logic of tools/manage_workitem_stage.py: parsing the
`### Execution Status` table of a work item, rendering its rows, and rewriting the
status of a row. Not a CLI; tools/manage_workitem_stage.py re-exports the public names.
`COMPLETED_STATUS` is the completed-status name every status writer imports.
`STATUS_VOCABULARY` is the one Execution Status vocabulary the template, the writers,
and the consumers read; `TERMINAL_STATUSES` are the finished-or-not-applicable values.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path

from tools._atomic_write import atomic_write_text, print_dry_run
from tools._workitem_markdown import (
    TableError,
    render_row,
    split_cells,
    table_data_range,
)


def _normalize_status(raw: str) -> str:
    """Normalize a status string to its canonical form.

    Accepts camelCase / snake_case variants (e.g. ``InProgress``, ``in_progress``)
    and returns the canonical value defined in ``_VALID_STATUSES``.
    Raises ``ValueError`` when the raw value cannot be mapped.
    """
    lower = raw.lower()
    if lower in _STATUS_ALIASES:
        return _STATUS_ALIASES[lower]
    if raw in _VALID_STATUSES:
        return raw
    raise ValueError(
        f"invalid status '{raw}'; must be one of: {', '.join(sorted(_VALID_STATUSES))}"
    )


def parse_execution_status_rows(content: str) -> list[dict[str, str]] | None:
    """Parse the `### Execution Status` Markdown table's data rows.

    Returns `None` when the heading itself cannot be found, or when the table's
    header row does not include a `Status` column (both a structural problem,
    distinct from an empty table) — a renamed or missing `Status` column would
    otherwise silently disable `close-implementation`'s Pending-row block instead
    of surfacing an error. Each returned row maps the header's column names
    (`Step`, `Description`, `Status`, `Started`, `Completed`, `Notes`) to that
    row's cell values.
    """
    lines = content.splitlines()
    heading_idx = next(
        (i for i, line in enumerate(lines) if line.strip() == EXECUTION_STATUS_HEADING),
        None,
    )
    if heading_idx is None:
        return None

    header: list[str] | None = None
    separator_seen = False
    rows: list[dict[str, str]] = []
    for line in lines[heading_idx + 1 :]:
        stripped = line.strip()
        if not stripped.startswith("|"):
            if header is not None:
                break
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if header is None:
            header = cells
            if "Status" not in header:
                return None
            continue
        if not separator_seen:
            separator_seen = True
            if all(re.fullmatch(r"-+", cell) for cell in cells):
                continue
        if len(cells) != len(header):
            continue
        rows.append(dict(zip(header, cells, strict=True)))
    return rows


class StatusUpdateError(Exception):
    """Raised when an Execution Status update cannot be applied; nothing is written."""


@dataclass
class _Row:
    index: int
    cells: list[str]
    step: str


def _append_note(existing: str, text: str) -> str:
    """Append `text` to a Notes cell unless the cell already ends with it (idempotent)."""
    current = existing.strip()
    if current in ("", "\u2014"):
        return text
    return existing if current.endswith(text) else f"{existing} {text}"


def update_status_table(
    source: Path,
    *,
    status: str,
    steps: Collection[int | str] | None = None,
    description: str | None = None,
    started: str | None = None,
    started_if_empty: str | None = None,
    completed: str | None = None,
    notes_append: str | None = None,
    notes_set: Mapping[int | str, str] | None = None,
    notes_replace: str | None = None,
    dry_run: bool = False,
) -> list[str]:
    """The one writer of a work item's `### Execution Status` rows; returns report lines.

    Rows are selected by `steps` (every named step must exist), by `description` (every row
    containing the text, case-insensitive), or, with neither, all rows. The selected rows get
    `status`; `started` and `completed` overwrite their cells, `started_if_empty` fills only
    an empty or `\u2014` Started cell. Notes: `notes_append` adds text unless the cell already
    ends with it (so applying it twice changes nothing), `notes_set` replaces the Notes of
    named steps, `notes_replace` replaces the Notes of every selected row.

    Only the selected rows are rewritten, in place; no other line changes. The update is
    fail-closed: a table row whose cell count differs from the header, a missing table or
    column, an unknown status, or a step that is not in the table raises `StatusUpdateError`
    before anything is written. With `dry_run` the diff is printed and nothing is written.
    """
    try:
        new_status = _normalize_status(status)
    except ValueError as exc:
        raise StatusUpdateError(str(exc)) from exc
    original = source.read_text(encoding="utf-8")
    lines = original.splitlines()
    missing = f"'{EXECUTION_STATUS_HEADING}' table missing or malformed"
    try:
        first, last = table_data_range(lines, EXECUTION_STATUS_HEADING)
    except TableError as exc:
        raise StatusUpdateError(f"{missing} ({exc}) in {source}") from exc
    header = split_cells(lines[first - 2])
    if "Status" not in header:
        raise StatusUpdateError(f"{missing} (no 'Status' column) in {source}")

    def col(name: str) -> int:
        if name not in header:
            raise StatusUpdateError(f"no '{name}' column in {source}")
        return header.index(name)

    rows: list[_Row] = []
    for index in range(first, last):
        cells = split_cells(lines[index])
        if len(cells) != len(header):
            raise StatusUpdateError(
                f"{source}: line {index + 1} has {len(cells)} cells, expected "
                f"{len(header)}; fix the row before updating"
            )
        label = cells[col("Step")] if steps is not None or notes_set else ""
        rows.append(_Row(index, cells, label))

    if steps is not None:
        wanted = {str(step) for step in steps}
        selected = [row for row in rows if row.step in wanted]
        absent = wanted - {row.step for row in selected}
        if absent:
            names = ",".join(sorted(absent))
            raise StatusUpdateError(f"no row with Step={names} found in {source}")
    elif description is not None:
        desc_col = col("Description")
        selected = [r for r in rows if description.lower() in r.cells[desc_col].lower()]
        if not selected:
            raise StatusUpdateError(
                f"no row with Description containing '{description}' found in {source}"
            )
    else:
        selected = rows
    named = {str(step): text for step, text in (notes_set or {}).items()}
    stray = set(named) - {row.step for row in selected}
    if stray:
        names = ",".join(sorted(stray))
        raise StatusUpdateError(f"notes name unselected or missing step(s): {names}")

    status_col = header.index("Status")
    reports: list[str] = []
    for row in selected:
        before = row.cells[status_col]
        row.cells[status_col] = new_status
        if started is not None:
            row.cells[col("Started")] = started
        if started_if_empty is not None and row.cells[col("Started")] in ("", "\u2014"):
            row.cells[col("Started")] = started_if_empty
        if completed is not None:
            row.cells[col("Completed")] = completed
        if row.step in named:
            row.cells[col("Notes")] = named[row.step]
        elif notes_replace is not None:
            row.cells[col("Notes")] = notes_replace
        if notes_append is not None:
            notes_col = col("Notes")
            row.cells[notes_col] = _append_note(row.cells[notes_col], notes_append)
        lines[row.index] = render_row(row.cells)
        label = (
            row.cells[header.index("Step")] if "Step" in header else str(row.index + 1)
        )
        reports.append(f"step {label}: {before} -> {new_status}")

    new_text = "\n".join(lines) + ("\n" if original.endswith("\n") else "")
    if dry_run:
        print_dry_run(source, original, new_text)
    else:
        atomic_write_text(source, new_text)
    return reports


def parse_execution_status_table(
    content: str,
) -> tuple[str | None, list[str] | None, list[list[str]] | None]:
    """Parse the `### Execution Status` table into components.

    Returns (heading_line, header_cells, data_rows) where each data row is a list of
    cell strings matching the header length. Returns None for any component if parsing
    fails.
    """
    lines = content.splitlines()
    heading_idx = next(
        (i for i, line in enumerate(lines) if line.strip() == EXECUTION_STATUS_HEADING),
        None,
    )
    if heading_idx is None:
        return None, None, None

    header: list[str] | None = None
    separator_seen = False
    data_rows: list[list[str]] = []
    for line in lines[heading_idx + 1 :]:
        stripped = line.strip()
        if not stripped.startswith("|"):
            if header is not None:
                break
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if header is None:
            header = cells
            if "Status" not in header:
                return None, None, None
            continue
        if not separator_seen:
            separator_seen = True
            if all(re.fullmatch(r"-+", cell) for cell in cells):
                continue
        if len(cells) != len(header):
            continue
        data_rows.append(cells)
    return EXECUTION_STATUS_HEADING, header, data_rows


def build_table_header_line(header: list[str]) -> str:
    """Rebuild a Markdown table header line from header cells."""
    return "| " + " | ".join(header) + " |"


def build_table_separator_line(header_len: int) -> str:
    """Rebuild a Markdown table separator line."""
    return "|" + "|".join(["------"] * header_len) + "|"


def build_data_row_line(header: list[str], cells: list[str]) -> str:
    """Rebuild a Markdown table data row line."""
    return "| " + " | ".join(cells) + " |"


EXECUTION_STATUS_HEADING = "### Execution Status"

# The completed status every status writer imports; the vocabulary below contains it
# by construction, so a writer cannot emit a status the parsers reject.
COMPLETED_STATUS = "Completed"
PENDING_STATUS = "Pending"
IN_PROGRESS_STATUS = "In Progress"
BLOCKED_STATUS = "Blocked"
SUPERSEDED_STATUS = "Superseded"
NOT_APPLICABLE_STATUS = "N/A"

# The one Execution Status vocabulary: the template, the writers, and the consumers
# read these six values and no other status string is valid in a Status cell.
STATUS_VOCABULARY = frozenset(
    {
        PENDING_STATUS,
        IN_PROGRESS_STATUS,
        BLOCKED_STATUS,
        COMPLETED_STATUS,
        SUPERSEDED_STATUS,
        NOT_APPLICABLE_STATUS,
    }
)
# Terminal statuses: a row has reached its final state, but only COMPLETED marks the
# work as done; N/A means the step was not applicable.
TERMINAL_STATUSES = frozenset({COMPLETED_STATUS, NOT_APPLICABLE_STATUS})

_VALID_STATUSES = STATUS_VOCABULARY
# Alias mapping: camelCase / snake_case variants → canonical status string
_STATUS_ALIASES = {
    "inprogress": "In Progress",
    "in_progress": "In Progress",
}


# Statuses of a row that was started or planned but not finished; `Superseded` replaces them
# when the procedure will not be implemented.
_UNFINISHED_STATUSES = ("Pending", "In Progress", "Blocked")


def pending_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Rows whose Status is exactly `Pending`."""
    return [row for row in rows if row.get("Status", "").strip() == "Pending"]


def describe_rows(rows: list[dict[str, str]]) -> str:
    """One-line `Step N: description` rendering of rows for an error message."""
    return "; ".join(
        f"Step {row.get('Step', '?')}: {row.get('Description', '?')}" for row in rows
    )


def supersede_procedure(source: Path, reason: str | None) -> bool:
    """Mark every unfinished row of a procedure `Superseded` and record why.

    `Pending`, `In Progress`, and `Blocked` rows become `Superseded` with the Notes text
    `Superseded: {reason}`; `Completed` rows are kept. A procedure whose unfinished rows were
    already marked is accepted unchanged, so an interrupted close can be repeated. Returns
    ``False`` (after printing why) when the reason is missing, the table is unreadable, or
    every row is `Completed` (nothing was superseded; archive it with plain close).
    """
    if not reason or not reason.strip():
        print("ERROR: --superseded requires --reason", file=sys.stderr)
        return False
    rows = parse_execution_status_rows(source.read_text(encoding="utf-8"))
    if rows is None:
        print(
            f"ERROR: '{EXECUTION_STATUS_HEADING}' table missing or malformed "
            f"(no 'Status' column) in {source}",
            file=sys.stderr,
        )
        return False
    steps = [
        row["Step"].strip()
        for row in rows
        if row.get("Status", "").strip() in _UNFINISHED_STATUSES
        and row.get("Step", "").strip()
    ]
    if not steps:
        if any(row.get("Status", "").strip() == "Superseded" for row in rows):
            return True
        print(
            f"ERROR: every row of {source} is Completed; nothing to supersede",
            file=sys.stderr,
        )
        return False
    try:
        update_status_table(
            source,
            status=SUPERSEDED_STATUS,
            steps=steps,
            notes_append=f"Superseded: {reason.strip()}",
        )
    except StatusUpdateError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return False
    print(f"OK: marked {len(steps)} row(s) Superseded in {source}")
    return True
