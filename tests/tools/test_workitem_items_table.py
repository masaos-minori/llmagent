"""tests/tools/test_workitem_items_table.py
Tests for tools/_workitem_items_table.py: add rows, set a status, fail-closed refusals, repeats.
"""

from __future__ import annotations

import pytest

from tools._workitem_items_table import (
    WorkItemsError,
    WorkItemsTableMissing,
    add_rows,
    set_status,
    status_map,
)

HEAD = (
    "### Work Items Created\n"
    "| Item ID | Related Step | Type | Status | Owner | Due Date |\n"
    "|---|---|---|---|---|---|\n"
)
PLACEHOLDER = "| — | — | — | — | — | — |\n"
A = ["implementations/a.md", "1", "Procedure", "Pending", "—", "—"]
B = ["implementations/b.md", "2", "Procedure", "Pending", "—", "—"]


def _plan(rows: str) -> str:
    return f"## Goal\nx\n\n{HEAD}{rows}\n## Traceability\n- y\n"


def test_add_rows_replaces_the_placeholder_row() -> None:
    new, added = add_rows(_plan(PLACEHOLDER), [A, B])
    assert added == ["implementations/a.md", "implementations/b.md"]
    assert PLACEHOLDER not in new
    assert new.index("a.md") < new.index("b.md") < new.index("## Traceability")


def test_add_rows_appends_after_the_last_row_and_skips_a_present_item() -> None:
    text = _plan("| `implementations/a.md` | 1 | Procedure | Pending | — | — |\n")
    new, added = add_rows(text, [A, B])
    assert added == ["implementations/b.md"]
    lines = new.split("\n")
    assert lines.index("| implementations/b.md | 2 | Procedure | Pending | — | — |") > 0


def test_add_rows_is_idempotent() -> None:
    once, _ = add_rows(_plan(PLACEHOLDER), [A])
    twice, added = add_rows(once, [A])
    assert twice == once and added == []


def test_add_rows_refuses_a_row_of_the_wrong_width() -> None:
    with pytest.raises(WorkItemsError):
        add_rows(_plan(PLACEHOLDER), [["only", "two"]])


def test_a_malformed_existing_row_is_refused_before_any_change() -> None:
    text = _plan("| a | 1 |\n")
    with pytest.raises(WorkItemsError):
        add_rows(text, [A])
    with pytest.raises(WorkItemsError):
        set_status(text, ["a"], "Completed")


def test_a_missing_heading_or_table_is_reported_as_missing() -> None:
    with pytest.raises(WorkItemsTableMissing):
        set_status("## Goal\n- none\n", ["a"], "Completed")
    with pytest.raises(WorkItemsTableMissing):
        add_rows("### Work Items Created\nno table\n", [A])


def test_a_table_without_a_status_column_is_refused() -> None:
    text = "### Work Items Created\n| Item ID | Type |\n|---|---|\n| a | P |\n"
    with pytest.raises(WorkItemsError):
        set_status(text, ["a"], "Completed")


def test_set_status_rewrites_only_the_status_cell_in_place() -> None:
    row = "|  `implementations/a.md`  | 1 |Procedure|Pending|  —  | — |\n"
    new, matched = set_status(_plan(row), ["implementations/a.md"], "Completed")
    assert matched == ["implementations/a.md"]
    assert "|  `implementations/a.md`  | 1 |Procedure| Completed |  —  | — |" in new


def test_set_status_matches_whole_ids_only_and_reports_the_matched() -> None:
    text = _plan("| `implementations/a.md.md` | 1 | Procedure | Pending | — | — |\n")
    new, matched = set_status(text, ["implementations/a.md"], "Completed")
    assert new == text and matched == []


def test_set_status_only_from_leaves_other_statuses_alone_and_repeats_cleanly() -> None:
    text = _plan(
        "| a | 1 | Procedure | Superseded | — | — |\n"
        "| b | 1 | Procedure | Pending | — | — |\n"
    )
    new, matched = set_status(text, ["a", "b"], "Completed", only_from="Pending")
    assert matched == ["a", "b"]
    assert status_map(new) == {"a": "Superseded", "b": "Completed"}
    assert set_status(new, ["a", "b"], "Completed", only_from="Pending")[0] == new


def test_status_map_reads_every_row() -> None:
    text = _plan("| `x.md` | 1 | Procedure | Pending | — | — |\n")
    assert status_map(text) == {"x.md": "Pending"}
