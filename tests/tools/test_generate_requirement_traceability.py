"""tests/tools/test_generate_requirement_traceability.py
Tests for tools/generate_requirement_traceability.py: the mechanical columns, the range
forms, the unmapped reports, the read-only default, table skeletons, and `--columns`.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import tools.generate_requirement_traceability as tool

PLAN = """## Requirements
- `REQ-001`: one
- `REQ-002`: two

## Implementation Target Files

| File Path | Change Responsibility | Reason | Related Requirement / Acceptance Criterion | Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/a.py` | Modify | r | `REQ-001`, `REQ-002`; AC-1 | e | `tests/tools/test_a.py` | Verified |
| `skills/b.md` | Modify | r | `REQ-002` | e | `N/A: skills file` | Verified |

## Acceptance Criteria
- AC-1 (`REQ-001`): first
- AC-2 (`REQ-002`): second

## Implementation steps
1. **Phase 1: Tool**
   - [ ] Edit `tools/a.py` (`REQ-001`).
2. **Phase 2: Skill**
   - [ ] Edit `skills/b.md` (`REQ-002`).
   - [ ] Edit `tools/a.py` again.

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | | | | | | |
"""


def _plan(tmp_path: Path, text: str = PLAN) -> Path:
    path = tmp_path / "plan.md"
    path.write_text(text, encoding="utf-8")
    return path


def test_rows_are_read_as_written(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert tool.main([str(_plan(tmp_path))]) == 0

    rows = capsys.readouterr().out.splitlines()
    assert rows == [
        "| REQ-001 |  | `tools/a.py` | 1, 2 | AC-1 | `tests/tools/test_a.py` |  |",
        "| REQ-002 |  | `tools/a.py` | 1, 2 | AC-1 | `tests/tools/test_a.py` |  |",
        "| REQ-002 |  | `skills/b.md` | 2 | AC-2 | N/A |  |",
    ]


@pytest.mark.parametrize(
    "cell",
    [
        "REQ-001..REQ-003",
        "REQ-001 to REQ-003",
        "REQ-001–REQ-003",
        "REQ-001, REQ-002, REQ-003",
    ],
)
def test_requirement_ranges_expand(cell: str) -> None:
    assert tool.expand_ids(cell, "REQ") == ["REQ-001", "REQ-002", "REQ-003"]


def test_acceptance_ranges_expand() -> None:
    assert tool.expand_ids("REQ-001; AC-1 to AC-3", "AC") == ["AC-1", "AC-2", "AC-3"]


def test_a_cell_with_no_requirement_and_an_uncited_file_are_unmapped(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = PLAN.replace("| `REQ-002` | e |", "| — | e |").replace(
        "- [ ] Edit `skills/b.md` (`REQ-002`).\n", ""
    )

    assert tool.main([str(_plan(tmp_path, text))]) == 0

    err = capsys.readouterr().err
    assert "unmapped: row 2 skills/b.md: no REQ id" in err


def test_a_file_no_phase_cites_is_unmapped(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = PLAN.replace("- [ ] Edit `skills/b.md` (`REQ-002`).\n", "")

    assert tool.main([str(_plan(tmp_path, text))]) == 0

    captured = capsys.readouterr()
    assert (
        "unmapped: skills/b.md: no Implementation step cites the file" in captured.err
    )
    assert "`skills/b.md` | — |" in captured.out


def test_the_default_run_writes_nothing(tmp_path: Path) -> None:
    plan = _plan(tmp_path)

    assert tool.main([str(plan)]) == 0

    assert plan.read_text(encoding="utf-8") == PLAN


def test_insert_fills_a_placeholder_only_table(tmp_path: Path) -> None:
    plan = _plan(tmp_path)

    assert tool.main([str(plan), "--insert"]) == 0

    text = plan.read_text(encoding="utf-8")
    assert "| REQ-002 |  | `skills/b.md` | 2 | AC-2 | N/A |  |" in text
    assert "| REQ-001 | | | | | | |" not in text


def test_insert_refuses_a_table_with_another_row(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = PLAN + "| REQ-002 | x | `skills/b.md` | 2 | AC-2 | N/A | Open |\n"
    plan = _plan(tmp_path, text)

    assert tool.main([str(plan), "--insert"]) == 1

    assert "already has a row" in capsys.readouterr().err
    assert plan.read_text(encoding="utf-8") == text


def test_dry_run_prints_a_diff_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _plan(tmp_path)

    assert tool.main([str(plan), "--insert", "--dry-run"]) == 0

    assert "--- a/" in capsys.readouterr().out
    assert plan.read_text(encoding="utf-8") == PLAN


def test_a_missing_traceability_section_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = PLAN.split("### Requirement Traceability")[0]

    assert tool.main([str(_plan(tmp_path, text)), "--insert"]) == 1

    assert "section not found" in capsys.readouterr().err


def test_a_usage_error_exits_2() -> None:
    with pytest.raises(SystemExit) as exc_info:
        tool.main([])

    assert exc_info.value.code == 2


def test_insert_generates_the_table_when_only_the_heading_exists(
    tmp_path: Path,
) -> None:
    text = PLAN.split("### Requirement Traceability")[0] + (
        "### Requirement Traceability\n\nOne row per Requirement ID and target file.\n"
    )
    plan = _plan(tmp_path, text)

    assert tool.main([str(plan), "--insert"]) == 0

    after = plan.read_text(encoding="utf-8")
    header = (
        "| Requirement ID | Source Issue section or evidence | Target file | "
        "Implementation step | Acceptance criterion | "
        "Test or validation item | Status |"
    )
    assert header in after
    assert "|---|---|---|---|---|---|---|" in after
    assert "| REQ-002 |  | `skills/b.md` | 2 | AC-2 | N/A |  |" in after


def test_columns_fill_only_empty_cells(tmp_path: Path) -> None:
    plan = _plan(tmp_path)
    columns = tmp_path / "columns.json"
    columns.write_text(
        json.dumps(
            {
                "REQ-001": {
                    "source": "## Why",
                    "status": "Explicit in issue",
                    "test": "`tests/other.py`",
                },
                "REQ-002": {"test": "`tests/tools/test_b.py`"},
            }
        ),
        encoding="utf-8",
    )

    assert tool.main([str(plan), "--insert", "--columns", str(columns)]) == 0

    text = plan.read_text(encoding="utf-8")
    assert (
        "| REQ-001 | ## Why | `tools/a.py` | 1, 2 | AC-1 | "
        "`tests/tools/test_a.py` | Explicit in issue |" in text
    )
    assert (
        "| REQ-002 |  | `skills/b.md` | 2 | AC-2 | `tests/tools/test_b.py` |  |" in text
    )


def test_columns_never_overwrite_a_filled_cell(tmp_path: Path) -> None:
    plan = _plan(tmp_path)
    columns = tmp_path / "columns.json"
    columns.write_text(
        json.dumps({"REQ-001": {"test": "N/A: replaced"}}), encoding="utf-8"
    )

    assert tool.main([str(plan), "--insert", "--columns", str(columns)]) == 0

    assert (
        "| REQ-001 |  | `tools/a.py` | 1, 2 | AC-1 | `tests/tools/test_a.py` |  |"
        in plan.read_text(encoding="utf-8")
    )


def test_id_missing_from_the_map_keeps_empty_cells(tmp_path: Path) -> None:
    plan = _plan(tmp_path)
    columns = tmp_path / "columns.json"
    columns.write_text(
        json.dumps({"REQ-003": {"source": "## Other"}}), encoding="utf-8"
    )

    assert tool.main([str(plan), "--insert", "--columns", str(columns)]) == 0

    text = plan.read_text(encoding="utf-8")
    assert "| REQ-002 |  | `skills/b.md` | 2 | AC-2 | N/A |  |" in text
    assert "## Other" not in text


def test_invalid_columns_file_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _plan(tmp_path)
    columns = tmp_path / "columns.json"
    columns.write_text(json.dumps(["REQ-001"]), encoding="utf-8")

    assert tool.main([str(plan), "--insert", "--columns", str(columns)]) == 1

    assert "refused:" in capsys.readouterr().err
    assert plan.read_text(encoding="utf-8") == PLAN
