"""tests/tools/test_workitem_status_update.py
Tests for the one Execution Status writer, `update_status_table` in
tools/_workitem_status_table.py, and for the commands that drive it: `set-status` and
`set-step-status` of tools/manage_workitem_stage.py and tools/set_step_status_batch.py.

The writer selects rows (all, a step list, a description), rewrites only those rows in
place, appends Notes at most once, and is fail-closed: a bad table, a bad row, or an
unknown step raises before anything is written.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, cast

import pytest

from tools import _workitem_status_table as st
from tools import build_batch_close_records as bbcr
from tools import set_step_status_batch as ssb
from tools.manage_workitem_stage import main as manage

DASH = "—"

DOC = f"""## Implementation

1. Remove the import.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the import | Pending | {DASH} | {DASH} | land with row `20` |
| 2 | Update the docstrings | Pending | {DASH} | {DASH} | |
| 2a | Run the validation sequence | Pending | 2026-10-16 | {DASH} | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| {DASH} | {DASH} | {DASH} | {DASH} |
"""


def _doc(tmp_path: Path, text: str = DOC) -> Path:
    path = tmp_path / "procedure.md"
    path.write_text(text, encoding="utf-8")
    return path


def _rows(path: Path) -> list[list[str]]:
    rows = st.parse_execution_status_rows(path.read_text(encoding="utf-8")) or []
    return [list(row.values()) for row in rows]


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _update(path: Path, **kwargs: Any) -> list[str]:
    kwargs.setdefault("status", "Completed")
    return st.update_status_table(path, **kwargs)


class TestSelection:
    def test_no_selector_updates_every_row(self, tmp_path: Path) -> None:
        doc = _doc(tmp_path)
        reports = _update(doc)
        assert [row[2] for row in _rows(doc)] == ["Completed"] * 3
        assert reports == [
            "step 1: Pending -> Completed",
            "step 2: Pending -> Completed",
            "step 2a: Pending -> Completed",
        ]

    def test_steps_select_rows_and_accept_non_numeric_labels(
        self, tmp_path: Path
    ) -> None:
        doc = _doc(tmp_path)
        _update(doc, steps=[1, "2a"])
        assert [row[2] for row in _rows(doc)] == ["Completed", "Pending", "Completed"]

    def test_description_selects_every_row_containing_the_text(
        self, tmp_path: Path
    ) -> None:
        doc = _doc(tmp_path)
        _update(doc, description="THE")
        assert [row[2] for row in _rows(doc)] == ["Completed", "Completed", "Completed"]
        doc = _doc(tmp_path)
        _update(doc, description="docstrings")
        assert [row[2] for row in _rows(doc)] == ["Pending", "Completed", "Pending"]

    def test_only_the_selected_lines_change(self, tmp_path: Path) -> None:
        doc = _doc(tmp_path)
        before = doc.read_text(encoding="utf-8").splitlines()
        _update(doc, steps=[2])
        after = doc.read_text(encoding="utf-8").splitlines()
        changed = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
        assert len(before) == len(after)
        assert len(changed) == 1 and "| 2 |" in after[changed[0]]

    def test_the_blocker_log_table_is_left_untouched(self, tmp_path: Path) -> None:
        doc = _doc(tmp_path)
        _update(doc)
        assert f"| {DASH} | {DASH} | {DASH} | {DASH} |" in doc.read_text(
            encoding="utf-8"
        )


class TestFields:
    def test_started_if_empty_fills_only_an_empty_or_dash_cell(
        self, tmp_path: Path
    ) -> None:
        doc = _doc(tmp_path)
        _update(doc, started_if_empty="2026-10-17", completed="2026-10-17")
        rows = _rows(doc)
        assert [row[3] for row in rows] == ["2026-10-17", "2026-10-17", "2026-10-16"]
        assert [row[4] for row in rows] == ["2026-10-17"] * 3

    def test_started_and_completed_overwrite(self, tmp_path: Path) -> None:
        doc = _doc(tmp_path)
        _update(doc, steps=[2], started="S", completed="C")
        assert _rows(doc)[1][3:5] == ["S", "C"]

    def test_notes_append_is_idempotent(self, tmp_path: Path) -> None:
        doc = _doc(tmp_path)
        _update(doc, steps=[1], notes_append="done")
        once = _digest(doc)
        _update(doc, steps=[1], notes_append="done")
        assert _digest(doc) == once
        assert _rows(doc)[0][5] == "land with row `20` done"

    def test_notes_append_into_an_empty_or_dash_cell_adds_no_separator(
        self, tmp_path: Path
    ) -> None:
        doc = _doc(tmp_path)
        _update(doc, steps=[2], notes_append="x")
        assert _rows(doc)[1][5] == "x"
        assert st._append_note(DASH, "y") == "y"

    def test_notes_set_replaces_only_the_named_steps(self, tmp_path: Path) -> None:
        doc = _doc(tmp_path)
        _update(doc, notes_set={2: "no audit names remain"})
        notes = [row[5] for row in _rows(doc)]
        assert notes == ["land with row `20`", "no audit names remain", ""]

    def test_notes_replace_replaces_every_selected_row(self, tmp_path: Path) -> None:
        doc = _doc(tmp_path)
        _update(doc, steps=[1, 2], notes_replace="final")
        assert [row[5] for row in _rows(doc)] == ["final", "final", ""]
        once = _digest(doc)
        _update(doc, steps=[1, 2], notes_replace="final")
        assert _digest(doc) == once

    def test_the_status_alias_is_normalized(self, tmp_path: Path) -> None:
        doc = _doc(tmp_path)
        _update(doc, steps=[1], status="in_progress")
        assert _rows(doc)[0][2] == "In Progress"

    def test_a_trailing_newline_is_kept_and_utf8_is_written(
        self, tmp_path: Path
    ) -> None:
        doc = _doc(tmp_path)
        _update(doc, steps=[1], notes_replace="ünï 日本")
        raw = doc.read_bytes()
        assert "ünï 日本".encode() in raw and raw.endswith(b"\n")
        bare = _doc(tmp_path, DOC.rstrip("\n"))
        _update(bare, steps=[1])
        assert not bare.read_bytes().endswith(b"\n")


class TestRefusals:
    """Every refusal raises before anything is written."""

    def _refuses(self, doc: Path, match: str, **kwargs: Any) -> None:
        before = _digest(doc)
        with pytest.raises(st.StatusUpdateError, match=match):
            _update(doc, **kwargs)
        assert _digest(doc) == before

    def test_a_malformed_row_refuses_the_whole_update(self, tmp_path: Path) -> None:
        broken = DOC.replace(
            f"| 2a | Run the validation sequence | Pending | 2026-10-16 | {DASH} | |",
            "| 2a | Run the validation sequence | Pending |",
        )
        self._refuses(
            _doc(tmp_path, broken), "line .* has 3 cells, expected 6", steps=[1]
        )

    def test_an_unknown_step_is_refused(self, tmp_path: Path) -> None:
        self._refuses(_doc(tmp_path), "no row with Step=9 found", steps=[9])

    def test_a_description_without_a_match_is_refused(self, tmp_path: Path) -> None:
        self._refuses(
            _doc(tmp_path), "no row with Description containing", description="zz"
        )

    def test_a_note_for_an_unselected_step_is_refused(self, tmp_path: Path) -> None:
        self._refuses(
            _doc(tmp_path), "unselected or missing", steps=[1], notes_set={3: "x"}
        )

    def test_a_missing_table_is_refused(self, tmp_path: Path) -> None:
        self._refuses(_doc(tmp_path, "## Plan\n"), "missing or malformed")

    def test_a_table_without_a_status_column_is_refused(self, tmp_path: Path) -> None:
        text = "### Execution Status\n| Step | Description |\n|---|---|\n| 1 | a |\n"
        self._refuses(_doc(tmp_path, text), "no 'Status' column")

    def test_an_unknown_status_is_refused(self, tmp_path: Path) -> None:
        self._refuses(_doc(tmp_path), "invalid status", status="Done")


class TestDryRun:
    def test_dry_run_prints_the_diff_and_writes_nothing(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        doc = _doc(tmp_path)
        before = _digest(doc)
        reports = _update(doc, steps=[1], dry_run=True)
        assert _digest(doc) == before
        assert "+| 1 |" in capsys.readouterr().out
        assert reports == ["step 1: Pending -> Completed"]


def _manage(*args: str) -> int:
    return cast(int, manage(list(args)))


class TestSetStepStatusCommand:
    def test_a_step_list_with_a_date_completes_those_rows(self, tmp_path: Path) -> None:
        doc = _doc(tmp_path)
        code = _manage(
            "set-step-status", "implementation-procedure", str(doc), "Completed",
            "--step", "1,2a", "--date", "2026-10-17",
        )  # fmt: skip
        assert code == 0
        rows = _rows(doc)
        assert [row[2] for row in rows] == ["Completed", "Pending", "Completed"]
        assert rows[0][3:5] == ["2026-10-17", "2026-10-17"]
        assert rows[2][3:5] == ["2026-10-16", "2026-10-17"]

    def test_note_replaces_and_notes_appends_once(self, tmp_path: Path) -> None:
        doc = _doc(tmp_path)
        args = [
            "set-step-status", "implementation-procedure", str(doc), "In Progress",
            "--step", "1,2", "--note", "2:replaced", "--notes", "tail",
        ]  # fmt: skip
        assert _manage(*args) == 0
        first = _digest(doc)
        assert _manage(*args) == 0
        assert _digest(doc) == first
        assert [row[5] for row in _rows(doc)][:2] == [
            "land with row `20` tail",
            "replaced tail",
        ]

    def test_a_refusal_exits_one_and_leaves_the_file_unchanged(
        self, tmp_path: Path
    ) -> None:
        doc = _doc(tmp_path)
        before = _digest(doc)
        code = _manage(
            "set-step-status", "implementation-procedure", str(doc), "Completed",
            "--step", "1", "--note", "3:wrong row",
        )  # fmt: skip
        assert code == 1 and _digest(doc) == before

    def test_dry_run_exits_like_the_real_run_and_writes_nothing(
        self, tmp_path: Path
    ) -> None:
        doc = _doc(tmp_path)
        before = _digest(doc)
        base = ["set-step-status", "implementation-procedure", str(doc), "Completed"]
        dry = _manage(*base, "--step", "99", "--dry-run")
        real = _manage(*base, "--step", "99")
        assert dry == real == 1 and _digest(doc) == before
        assert _manage(*base, "--step", "1", "--dry-run") == 0
        assert _digest(doc) == before

    def test_a_missing_document_exits_one(self, tmp_path: Path) -> None:
        code = _manage(
            "set-step-status",
            "plan",
            str(tmp_path / "absent.md"),
            "Completed",
            "--step",
            "1",
        )
        assert code == 1


class TestSetStatusCommand:
    def test_all_rows_with_a_date(self, tmp_path: Path) -> None:
        doc = _doc(tmp_path)
        code = _manage(
            "set-status", "implementation-procedure", str(doc), "Completed",
            "--date", "2026-10-17", "--note", "2:no audit names remain",
        )  # fmt: skip
        assert code == 0
        rows = _rows(doc)
        assert [row[2] for row in rows] == ["Completed"] * 3
        assert [row[4] for row in rows] == ["2026-10-17"] * 3
        assert [row[1] for row in rows] == [
            "Remove the import",
            "Update the docstrings",
            "Run the validation sequence",
        ]
        assert rows[1][5] == "no audit names remain"


class TestBatchRecords:
    def test_notes_replace_the_cell_so_a_record_applied_twice_changes_nothing(
        self, tmp_path: Path
    ) -> None:
        doc = _doc(tmp_path)
        records = tmp_path / "records.json"
        records.write_text(
            json.dumps(
                [{"path": str(doc), "step": 1, "status": "Completed", "notes": "final"}]
            ),
            encoding="utf-8",
        )
        assert ssb.main([str(records)]) == 0
        once = _digest(doc)
        assert ssb.main([str(records)]) == 0
        assert _digest(doc) == once
        assert _rows(doc)[0][5] == "final"

    def test_built_records_never_duplicate_the_existing_notes(
        self, tmp_path: Path
    ) -> None:
        doc = _doc(tmp_path)
        records = bbcr.build(doc, "suite green")
        out = tmp_path / "records.json"
        out.write_text(json.dumps(records), encoding="utf-8")
        for _ in range(2):
            assert ssb.main([str(out)]) == 0
        assert _rows(doc)[0][5] == "land with row `20`"

    def test_a_refused_record_makes_the_batch_exit_one(self, tmp_path: Path) -> None:
        doc = _doc(tmp_path)
        records = tmp_path / "records.json"
        records.write_text(
            json.dumps([{"path": str(doc), "step": 9, "status": "Completed"}]),
            encoding="utf-8",
        )
        assert ssb.main([str(records)]) == 1


class TestSupersede:
    def test_superseding_twice_is_accepted_and_the_note_is_not_repeated(
        self, tmp_path: Path
    ) -> None:
        doc = _doc(tmp_path)
        assert st.supersede_procedure(doc, "obsolete") is True
        once = _digest(doc)
        assert st.supersede_procedure(doc, "obsolete") is True
        assert _digest(doc) == once
        assert [row[2] for row in _rows(doc)] == ["Superseded"] * 3
        assert _rows(doc)[1][5] == "Superseded: obsolete"


class TestReaders:
    """The lenient readers (archived history) share the Markdown table parser."""

    def test_status_summary_joins_the_distinct_sorted_values(
        self, tmp_path: Path
    ) -> None:
        doc = _doc(tmp_path)
        assert st.status_summary(doc.read_text(encoding="utf-8")) == "Pending"
        _update(doc, steps=[1])
        assert (
            st.status_summary(doc.read_text(encoding="utf-8")) == "Completed; Pending"
        )

    def test_status_summary_is_none_without_a_table_or_a_status(self) -> None:
        assert st.status_summary("## Plan\n") is None
        assert (
            st.status_summary(
                "### Execution Status\n| Step | Status |\n|---|---|\n| 1 | |\n"
            )
            is None
        )

    def test_a_heading_without_a_table_reads_as_no_rows(self) -> None:
        text = "### Execution Status\nno table here\n"
        assert st.parse_execution_status_rows(text) == []
        assert st.parse_execution_status_table(text) == (
            st.EXECUTION_STATUS_HEADING,
            None,
            [],
        )

    def test_a_table_without_a_status_column_is_unreadable(self) -> None:
        text = "### Execution Status\n| Step | Description |\n|---|---|\n| 1 | a |\n"
        assert st.parse_execution_status_rows(text) is None
        assert st.parse_execution_status_table(text) == (None, None, None)

    def test_a_row_with_an_escaped_pipe_is_one_row_and_a_short_row_is_skipped(
        self,
    ) -> None:
        text = (
            "### Execution Status\n| Step | Status | Notes |\n|---|---|---|\n"
            "| 1 | Pending | a \\| b |\n| 2 | Pending |\n"
        )
        rows = st.parse_execution_status_rows(text)
        assert rows == [{"Step": "1", "Status": "Pending", "Notes": "a \\| b"}]
