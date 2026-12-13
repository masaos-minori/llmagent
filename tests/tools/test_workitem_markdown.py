"""tests/tools/test_workitem_markdown.py
Tests for tools/_workitem_markdown.py: section bounds, cell splitting, table parsing in its
three mismatch modes, the data-row range, and Plan target-row extraction.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tools import _workitem_markdown as md

PLAN = """# Plan

## Scope
text

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason | Related Requirement / Acceptance Criterion | Evidence | Related Tests | Status |
|---|---|---|---|---|---|---|
| `tools/a.py` | Modify: a | r | `REQ-001` | e | `tests/tools/test_a.py` | Verified |
| tools/b.py | Create: b | r | `REQ-002` | e | N/A: none | Verified |
| `tools/c.py` (new) | Modify: c | r | `REQ-003` | e | | Verified |
| | | | | | | |

### Sub heading
inner

## Reference Files
- x
"""


def test_section_bounds_ends_at_same_or_higher_level_heading() -> None:
    lines = PLAN.splitlines()
    start, end = md.section_bounds(lines, "## Implementation Target Files") or (0, 0)
    assert lines[start] == "## Implementation Target Files"
    assert lines[end] == "## Reference Files"
    assert "### Sub heading" in lines[start:end]


def test_section_bounds_of_a_subsection_stops_at_its_sibling() -> None:
    lines = ["## A", "### One", "x", "### Two", "y", "## B"]
    assert md.section_bounds(lines, "### One") == (1, 3)
    assert md.section_bounds(lines, "## A") == (0, 5)


def test_section_bounds_missing_heading_is_none() -> None:
    assert md.section_bounds(["## A"], "## B") is None
    assert md.section_text("## A\nx", "## B") is None


def test_ignore_case_matches_the_other_spelling_of_a_heading() -> None:
    lines = ["## Implementation Steps", "1. x", "## Next"]
    assert md.section_bounds(lines, "## Implementation steps") is None
    assert md.section_bounds(lines, "## Implementation steps", ignore_case=True) == (
        0,
        2,
    )
    assert (
        md.section_text("\n".join(lines), "## implementation steps", ignore_case=True)
        == "1. x"
    )


def test_section_text_returns_the_body_without_the_heading() -> None:
    assert md.section_text("## A\nx\ny\n## B\nz", "## A") == "x\ny"


def test_split_cells_trims_and_keeps_escaped_pipes() -> None:
    assert md.split_cells("| a | b\\|c |  |") == ["a", "b\\|c", ""]


def test_split_cells_with_offsets_locates_each_cell_text() -> None:
    line = "| `a.py` | x\\|y |  |"
    cells = md.split_cells_with_offsets(line)
    assert [text for text, _ in cells] == [" `a.py` ", " x\\|y ", "  "]
    assert all(line[offset : offset + len(text)] == text for text, offset in cells)


def test_render_row_is_the_inverse_of_split_cells() -> None:
    cells = ["1", "step", "Completed", "", "n"]
    assert md.render_row(cells) == "| 1 | step | Completed |  | n |"
    assert md.split_cells(md.render_row(cells)) == cells


@pytest.mark.parametrize(
    ("cells", "expected"),
    [
        (["---", ":--:", "---:"], True),
        (["-", "--"], True),
        (["", ""], False),
        (["a", "---"], False),
    ],
)
def test_is_separator_cells(cells: list[str], expected: bool) -> None:
    assert bool(md.is_separator_cells(cells)) is expected


TABLE = [
    "| Step | Status |",
    "|---|---|",
    "| 1 | Done |",
    "| 2 |",
    "| 3 | Pending |",
    "after",
]


def test_parse_table_skips_a_mismatched_row_by_default() -> None:
    table = md.parse_table(TABLE)
    assert table is not None
    assert table.header == ("Step", "Status")
    assert [row.cells for row in table.rows] == [("1", "Done"), ("3", "Pending")]
    assert [row.index for row in table.rows] == [2, 4]


def test_parse_table_keep_mode_returns_every_row() -> None:
    table = md.parse_table(TABLE, mismatch="keep")
    assert table is not None
    assert [row.cells for row in table.rows] == [
        ("1", "Done"),
        ("2",),
        ("3", "Pending"),
    ]


def test_parse_table_raise_mode_names_the_line() -> None:
    with pytest.raises(md.TableError, match="line 4 has 1 cells, expected 2"):
        md.parse_table(TABLE, mismatch="raise")


def test_parse_table_requires_a_separator_row() -> None:
    assert md.parse_table(["| a | b |", "| 1 | 2 |"]) is None
    assert md.parse_table(["text only"]) is None


def test_table_column_matches_case_insensitive_prefix() -> None:
    table = md.parse_table(["| File Path | Related Requirement / AC |", "|---|---|"])
    assert table is not None
    assert table.column("file path") == 0
    assert table.column("related requirement") == 1
    assert table.column("related tests") is None


STATUS = [
    "### Execution Status",
    "| Step | Status |",
    "|------|--------|",
    "| 1 | Pending |",
    "| 2 | Done |",
    "",
    "### Blocker Log",
]


def test_table_data_range_covers_only_the_data_rows() -> None:
    assert md.table_data_range(STATUS, "### Execution Status") == (3, 5)


@pytest.mark.parametrize(
    ("lines", "message"),
    [
        (["x"], "no '### Execution Status' heading found"),
        (["### Execution Status", "text"], "is not followed by a table"),
        (
            ["### Execution Status", "| a |", "|---|", "end"],
            "the Execution Status table has no data rows",
        ),
    ],
)
def test_table_data_range_errors(lines: list[str], message: str) -> None:
    with pytest.raises(md.TableError, match=message):
        md.table_data_range(lines, "### Execution Status")


@pytest.mark.parametrize(
    ("cell", "path"),
    [
        ("`tools/a.py`", "tools/a.py"),
        ("tools/a.py", "tools/a.py"),
        ("`tools/a.py` (new)", "tools/a.py"),
        ("~~`tools/a.py`~~", "tools/a.py"),
        ("  tools/a.py  extra words", "tools/a.py"),
        ("", ""),
    ],
)
def test_cell_path(cell: str, path: str) -> None:
    assert md.cell_path(cell) == path


def test_target_rows_reads_paths_cells_and_sequence() -> None:
    rows = md.target_rows(PLAN)
    assert [row.path for row in rows] == ["tools/a.py", "tools/b.py", "tools/c.py"]
    assert [row.seq for row in rows] == [1, 2, 3]
    assert rows[0].responsibility == "Modify: a"
    assert rows[0].requirement == "`REQ-001`"
    assert rows[0].tests == "`tests/tools/test_a.py`"
    assert rows[2].tests == ""


def test_target_rows_exposes_the_reason_cell() -> None:
    assert [row.reason for row in md.target_rows(PLAN)] == ["r", "r", "r"]
    text = (
        "## Implementation Target Files\n"
        "| File Path | Change Responsibility | Reason for Modification | "
        "Related Requirement / Acceptance Criterion | Evidence | Related Tests | Status |\n"
        "|---|---|---|---|---|---|---|\n"
        "| `a.py` | Modify | because | `REQ-001` | e | `t.py` | Verified |\n"
        "| `b.py` | Modify |  | `REQ-002` | e | `t.py` | Verified |\n"
        "| `c.py` |\n"
    )
    rows = md.target_rows(text)
    assert rows[0].reason == "because"
    assert rows[1].reason == ""
    assert rows[2].reason == ""


def test_target_rows_accepts_lines_and_text_alike() -> None:
    assert md.target_rows(PLAN) == md.target_rows(PLAN.splitlines())


def test_target_rows_without_the_section_or_table_is_empty() -> None:
    assert md.target_rows("## Other\nx") == []
    assert md.target_rows("## Implementation Target Files\nno table") == []


def test_target_rows_keeps_a_row_with_fewer_cells_than_the_header() -> None:
    text = (
        "## Implementation Target Files\n"
        "| File Path | Change Responsibility |\n"
        "|---|---|\n"
        "| `a.py` |\n"
    )
    rows = md.target_rows(text)
    assert [row.path for row in rows] == ["a.py"]
    assert rows[0].responsibility == ""


def test_target_rows_falls_back_to_template_positions_without_header_names() -> None:
    text = (
        "## Implementation Target Files\n"
        "| File Path | Change | Why | Req | Ev | Tests | OK |\n"
        "|---|---|---|---|---|---|---|\n"
        "| `a.py` | Modify | w | `R-1` | e | `t.py` | V |\n"
    )
    row = md.target_rows(text)[0]
    assert (row.path, row.requirement, row.tests) == ("a.py", "`R-1`", "`t.py`")
    assert row.reason == "w"
    named = (
        "## Implementation Target Files\n"
        "| File Path | Change | Req | Ev | Tests | Reason for Modification | OK |\n"
        "|---|---|---|---|---|---|---|\n"
        "| `a.py` | Modify | `R-1` | e | `t.py` | why | V |\n"
    )
    assert md.target_rows(named)[0].reason == "why"


def test_target_rows_locates_the_path_column_by_header() -> None:
    text = (
        "## Implementation Target Files\n| # | File Path |\n|---|---|\n| 1 | `a.py` |\n"
    )
    assert [row.path for row in md.target_rows(text)] == ["a.py"]


def test_target_rows_accepts_a_file_column_and_ignores_a_table_without_one() -> None:
    with_file = (
        "## Implementation Target Files\n"
        "| Row | File | Responsibility |\n"
        "|---|---|---|\n"
        "| A | `a.py` | x |\n"
    )
    assert [row.path for row in md.target_rows(with_file)] == ["a.py"]
    without = "## Implementation Target Files\n| Row | Owner |\n|---|---|\n| A | me |\n"
    assert md.target_rows(without) == []


def test_target_rows_reads_across_blank_lines_and_skips_repeated_headers() -> None:
    text = (
        "## Implementation Target Files\n"
        "| File Path |\n|---|\n| `a.py` |\n\n"
        "| File Path |\n|---|\n| `b.py` |\n"
    )
    assert [row.path for row in md.target_rows(text)] == ["a.py", "b.py"]


def test_parse_table_contiguous_mode_stops_at_the_first_gap() -> None:
    lines = ["| a |", "|---|", "| 1 |", "", "| 2 |"]
    contiguous = md.parse_table(lines)
    spanning = md.parse_table(lines, contiguous=False)
    assert contiguous is not None and spanning is not None
    assert [row.cells for row in contiguous.rows] == [("1",)]
    assert [row.cells for row in spanning.rows] == [("1",), ("2",)]


# --- corpus invariants (the archived Plans and procedures) ------------------------------

REPO_ROOT = Path(__file__).resolve().parents[2]


def _plan_files() -> list[Path]:
    return sorted(
        [*(REPO_ROOT / "plans").glob("*.md"), *(REPO_ROOT / "plans/done").glob("*.md")]
    )


@pytest.mark.repo_scan
def test_target_rows_yield_clean_paths_for_every_plan_in_the_corpus() -> None:
    """No Plan yields an empty, struck-through, backticked, annotated, or header-like path.

    These are the artifacts that the former per-tool extractors leaked (strikethrough
    markers, trailing notes such as `(new)`, a header row read as data, a `-` placeholder).
    """
    bad: list[str] = []
    for plan in _plan_files():
        for row in md.target_rows(plan.read_text(encoding="utf-8", errors="replace")):
            path = row.path
            if (
                not path
                or path in md.PLACEHOLDER_CELLS
                or any(mark in path for mark in ("~", "`", "|"))
                or " " in path
            ):
                bad.append(f"{plan.name}: {path!r}")
    assert bad == [], bad[:5]


@pytest.mark.repo_scan
def test_every_plan_with_a_file_column_yields_at_least_one_target_row() -> None:
    missing: list[str] = []
    for plan in _plan_files():
        lines = plan.read_text(encoding="utf-8", errors="replace").splitlines()
        bounds = md.section_bounds(lines, md.TARGET_FILES_HEADING)
        table = bounds and md.parse_table(
            lines, bounds[0] + 1, bounds[1], mismatch="keep"
        )
        if table is None or table.column("file path", "file") is None:
            continue
        if all(
            md.cell_path(row.cells[0]) in md.PLACEHOLDER_CELLS for row in table.rows
        ):
            continue  # an empty template table, or a `no file changes` placeholder row
        if not md.target_rows(lines):
            missing.append(plan.name)
    assert missing == [], missing[:5]


# --- acceptance_ids_for ------------------------------------------------------------------

AC_BODY = [
    "- AC-1 (REQ-001): plain id",
    "- `AC-2` (REQ-001, REQ-002): backticked id",
    "* AC-3: names REQ-010 only",
    "- `AC-4` (`REQ-001`): requirement in backticks",
    "- not an id: REQ-001 in prose",
    "  - AC-5 (REQ-001): an indented bullet",
]


def test_acceptance_ids_accept_the_plain_and_the_backticked_form() -> None:
    assert md.acceptance_ids_for(AC_BODY, "REQ-001") == ["AC-1", "AC-2", "AC-4", "AC-5"]


def test_acceptance_ids_match_a_requirement_id_whole_not_as_a_prefix() -> None:
    assert md.acceptance_ids_for(AC_BODY, "REQ-01") == []
    assert md.acceptance_ids_for(AC_BODY, "REQ-010") == ["AC-3"]


def test_acceptance_ids_are_empty_without_a_matching_bullet() -> None:
    assert md.acceptance_ids_for(AC_BODY, "REQ-099") == []
    assert md.acceptance_ids_for([], "REQ-001") == []
