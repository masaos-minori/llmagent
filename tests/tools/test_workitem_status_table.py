"""tests/tools/test_workitem_status_table.py

Tests for tools/_workitem_status_table.py: the fail-closed guards of
`update_status_table` (raise before any write), row selection, the Notes modes,
`started_if_empty`, `dry_run`, status normalization, and `supersede_procedure`.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tools import _workitem_status_table as st

TABLE = """# Procedure

### Execution Status

| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement | Pending | \u2014 | \u2014 | \u2014 |
| 2 | Validate | In Progress | t0 | \u2014 | gate: owner |
"""


@pytest.fixture()
def doc(tmp_path: Path) -> Path:
    document = tmp_path / "proc.md"
    document.write_text(TABLE, encoding="utf-8")
    return document


def _row(doc: Path, step: str | int) -> list[str]:
    for line in doc.read_text(encoding="utf-8").splitlines():
        if line.startswith("| ") and line.split("|")[1].strip() == str(step):
            return [cell.strip() for cell in line.strip("|").split("|")]
    raise AssertionError(f"no row for step {step}")


def test_update_writes_only_the_selected_row(doc: Path) -> None:
    reports = st.update_status_table(doc, status="Completed", steps=[1])
    assert reports == ["step 1: Pending -> Completed"]
    assert _row(doc, 1)[2] == "Completed"
    assert _row(doc, 2)[2] == "In Progress"


def test_unknown_status_raises_before_write(doc: Path) -> None:
    before = doc.read_text(encoding="utf-8")
    with pytest.raises(st.StatusUpdateError, match="invalid status"):
        st.update_status_table(doc, status="Done", steps=[1])
    assert doc.read_text(encoding="utf-8") == before


def test_status_normalization_accepts_aliases(doc: Path) -> None:
    st.update_status_table(doc, status="in_progress", steps=[1])
    assert _row(doc, 1)[2] == "In Progress"


def test_malformed_row_raises_before_write(doc: Path) -> None:
    broken = TABLE.replace(
        "| 2 | Validate | In Progress | t0 | \u2014 | gate: owner |",
        "| 2 | Validate | In Progress | t0 |",
    )
    doc.write_text(broken, encoding="utf-8")
    with pytest.raises(st.StatusUpdateError, match="cells"):
        st.update_status_table(doc, status="Completed", steps=[1])
    assert doc.read_text(encoding="utf-8") == broken


def test_missing_table_or_status_column_raises(doc: Path) -> None:
    doc.write_text("# Procedure\n\nno table\n", encoding="utf-8")
    with pytest.raises(st.StatusUpdateError, match="missing or malformed"):
        st.update_status_table(doc, status="Completed")
    doc.write_text(
        "### Execution Status\n\n| Step | Description |\n|---|---|\n| 1 | a |\n",
        encoding="utf-8",
    )
    with pytest.raises(st.StatusUpdateError, match="no 'Status' column"):
        st.update_status_table(doc, status="Completed")


def test_missing_step_or_stray_notes_raises(doc: Path) -> None:
    before = doc.read_text(encoding="utf-8")
    with pytest.raises(st.StatusUpdateError, match="no row with Step=3"):
        st.update_status_table(doc, status="Completed", steps=[3])
    with pytest.raises(st.StatusUpdateError, match="unselected or missing"):
        st.update_status_table(doc, status="Completed", steps=[1], notes_set={3: "x"})
    with pytest.raises(st.StatusUpdateError, match=r"--notes TEXT"):
        st.update_status_table(
            doc, status="Completed", steps=[1], notes_set={"end-of-unit": "x"}
        )
    assert doc.read_text(encoding="utf-8") == before


def test_description_selects_case_insensitively(doc: Path) -> None:
    st.update_status_table(doc, status="Blocked", description="VALIDATE")
    assert _row(doc, 2)[2] == "Blocked"


def test_notes_append_is_idempotent(doc: Path) -> None:
    st.update_status_table(doc, status="In Progress", steps=[2], notes_append="done")
    assert _row(doc, 2)[5] == "gate: owner done"
    st.update_status_table(doc, status="In Progress", steps=[2], notes_append="done")
    assert _row(doc, 2)[5] == "gate: owner done"


def test_started_if_empty_fills_only_an_empty_cell(doc: Path) -> None:
    st.update_status_table(doc, status="Completed", steps=[2], started_if_empty="t1")
    assert _row(doc, 2)[3] == "t0"
    st.update_status_table(doc, status="Completed", steps=[1], started_if_empty="t1")
    assert _row(doc, 1)[3] == "t1"


def test_dry_run_prints_diff_and_writes_nothing(
    doc: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = doc.read_text(encoding="utf-8")
    st.update_status_table(doc, status="Completed", steps=[1], dry_run=True)
    assert "+++ " in capsys.readouterr().out
    assert doc.read_text(encoding="utf-8") == before


def test_supersede_marks_unfinished_rows_only(doc: Path) -> None:
    assert st.supersede_procedure(doc, "plan superseded")
    assert _row(doc, 1)[2] == "Superseded"
    assert _row(doc, 2)[2] == "Superseded"
    assert "plan superseded" in _row(doc, 1)[5]
    # repeat is accepted unchanged
    assert st.supersede_procedure(doc, "plan superseded")


def test_supersede_rejects_missing_reason_and_all_completed(
    doc: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert not st.supersede_procedure(doc, None)
    st.update_status_table(doc, status="Completed")
    assert not st.supersede_procedure(doc, "reason")
    assert "nothing to supersede" in capsys.readouterr().err
