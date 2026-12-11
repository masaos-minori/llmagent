"""tools/_workitem_items_table.py - The one writer of a Plan's `### Work Items Created` table.

Four tools change this table: `amend_plan.py` and `append_plan_work_items.py` add rows,
`close_procedures_batch.py` and `sync_plan_workitem_status.py` set a row's Status. They all
go through the two operations here, which work on text and leave the file I/O (dry run, atomic
write) to the caller.

- `add_rows(text, rows)`: each row is a list of cells with the table's column count. The
  placeholder row (`| — | — | ... |`) is replaced by the new rows; without a placeholder the rows
  are appended after the last row. A row whose Item ID is already in the table is skipped, so a
  repeat changes nothing. Returns (new text, Item IDs added).
- `set_status(text, wanted, status, only_from=None)`: sets the Status of the rows whose Item ID is
  a key of `wanted` (an Item ID may be backticked, or a list of backticked paths). Only the Status
  cell of a changed row is rewritten, in place; a row already at `status`, or not at `only_from`,
  is left alone. Returns (new text, matched keys).
- Fail closed: a row whose cell count differs from the header, a table without `Item ID` and
  `Status` columns, or a new row of the wrong width raises `WorkItemsError` before any change.
  A missing heading or table raises `WorkItemsTableMissing`.

Dependency direction: imports `tools._workitem_markdown` only.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

from tools._workitem_markdown import (
    PLACEHOLDER_CELLS,
    TableError,
    parse_table,
    render_row,
    split_cells_with_offsets,
    table_data_range,
)

HEADING = "### Work Items Created"
_BACKTICKED = re.compile(r"`([^`]+)`")


class WorkItemsError(ValueError):
    """The table is malformed, or a row to add does not fit it."""


class WorkItemsTableMissing(WorkItemsError):
    """The Plan has no `### Work Items Created` heading, or no table under it."""


def item_ids(cell: str) -> list[str]:
    """The Item IDs a cell names: its backticked tokens, else the trimmed cell."""
    return _BACKTICKED.findall(cell) or [cell.strip()]


def _table(
    lines: list[str],
) -> tuple[tuple[str, ...], list[tuple[int, tuple[str, ...]]]]:
    try:
        first, last = table_data_range(lines, HEADING)
    except TableError as exc:
        raise WorkItemsTableMissing(str(exc)) from exc
    try:
        table = parse_table(lines, first - 2, last, mismatch="raise")
    except TableError as exc:
        raise WorkItemsError(f"{HEADING}: {exc}") from exc
    if table is None or "Item ID" not in table.header or "Status" not in table.header:
        raise WorkItemsError(
            f"{HEADING}: the table needs 'Item ID' and 'Status' columns"
        )
    return table.header, [(row.index, row.cells) for row in table.rows]


def add_rows(text: str, rows: Sequence[Sequence[str]]) -> tuple[str, list[str]]:
    """Add rows (replacing the placeholder row); skip an Item ID already present."""
    lines = text.split("\n")
    header, data = _table(lines)
    present = {i for _, cells in data for i in item_ids(cells[0])}
    new: list[str] = []
    added: list[str] = []
    for cells in rows:
        if len(cells) != len(header):
            raise WorkItemsError(
                f"{HEADING}: a new row has {len(cells)} cells, expected {len(header)}"
            )
        item = item_ids(cells[0])[0]
        if item not in present:
            present.add(item)
            added.append(item)
            new.append(render_row(cells))
    if not new:
        return text, []
    placeholders = [
        i for i, cells in data if cells[0].strip("`").strip() in PLACEHOLDER_CELLS
    ]
    at = placeholders[0] if placeholders else (data[-1][0] + 1 if data else 0)
    kept = [line for i, line in enumerate(lines) if i not in placeholders]
    at -= sum(1 for i in placeholders if i < at)
    return "\n".join(kept[:at] + new + kept[at:]), added


def only_placeholder_rows(text: str) -> bool:
    """True when the Work Items Created table exists and holds only placeholder rows.

    A Plan without the section, or with a table that has no data row, is not gated:
    the function returns False.
    """
    try:
        _, data = _table(text.split("\n"))
    except WorkItemsTableMissing:
        return False
    return bool(data) and all(
        cells[0].strip("`").strip() in PLACEHOLDER_CELLS for _, cells in data
    )


def set_status(
    text: str, wanted: Sequence[str], status: str, only_from: str | None = None
) -> tuple[str, list[str]]:
    """Set the Status cell of the rows whose Item ID is in `wanted`, in place."""
    lines = text.split("\n")
    header, data = _table(lines)
    column = header.index("Status")
    matched: list[str] = []
    for index, cells in data:
        hit = next(
            (w for w in wanted if w in item_ids(cells[header.index("Item ID")])), None
        )
        if hit is None:
            continue
        matched.append(hit)
        current = cells[column]
        if current == status or (only_from is not None and current != only_from):
            continue
        piece, offset = split_cells_with_offsets(lines[index])[column]
        lines[index] = (
            lines[index][:offset] + f" {status} " + lines[index][offset + len(piece) :]
        )
    return "\n".join(lines), matched


def status_map(text: str) -> Mapping[str, str]:
    """Item ID -> Status of every row (read-only; raises like the writers)."""
    lines = text.split("\n")
    header, data = _table(lines)
    id_col, col = header.index("Item ID"), header.index("Status")
    return {i: cells[col] for _, cells in data for i in item_ids(cells[id_col])}
