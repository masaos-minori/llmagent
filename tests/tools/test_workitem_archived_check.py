"""tests/tools/test_workitem_archived_check.py
Companion for tools/_workitem_archived_check.py (toolcov002 REQ-004;
issues/20261225-194709_toolcov002_coverage-measure-tools.md).

Pins the archived-status rules of `check_workitem_structure.py --archived-status`:
baseline loading (comments, blanks, stripping), the unfinished-row scan of
`implementations/done/`, the out-of-vocabulary Status scan of `implementations/done/`
and `plans/done/`, and the grandfathering plus `only` limiting both scans. Documents
are scratch Markdown under `tmp_path`; the real archives are policed by the checker.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools._workitem_archived_check as helper

pytestmark = pytest.mark.contract

_DONE = "implementations/done"
_PLANS = "plans/done"


def _doc(*rows: tuple[str, str]) -> str:
    table = "| Step | Description | Status | Started | Completed | Notes |\n"
    table += "| --- | --- | --- | --- | --- | --- |\n"
    for step, status in rows:
        table += f"| {step} | d | {status} |  |  |  |\n"
    return f"## Implementation steps\n\n### Execution Status\n\n{table}"


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    (tmp_path / _DONE).mkdir(parents=True)
    (tmp_path / _PLANS).mkdir(parents=True)
    return tmp_path


def _write(root: Path, rel: str, content: str) -> Path:
    path = root / rel
    path.write_text(content, encoding="utf-8")
    return path


class TestLoadArchivedStatusBaseline:
    def test_missing_file_is_an_empty_baseline(self, tmp_path: Path) -> None:
        assert helper.load_archived_status_baseline(tmp_path / "absent.txt") == set()

    def test_comments_and_blank_lines_drop_and_values_strip(
        self, tmp_path: Path
    ) -> None:
        path = tmp_path / "baseline.txt"
        path.write_text(
            "# grandfathered\n\n  a/doc.md \n\nb/doc.md\n",
            encoding="utf-8",
        )
        assert helper.load_archived_status_baseline(path) == {"a/doc.md", "b/doc.md"}


class TestArchivedUnfinishedRows:
    def test_pending_row_is_reported_with_its_step(self, root: Path) -> None:
        _write(root, f"{_DONE}/proc.md", _doc(("1", "Completed"), ("2", "Pending")))
        findings = helper.find_archived_status_findings(
            root, root / "none.txt", root / "none.txt"
        )
        assert [(f["category"], f["file"]) for f in findings] == [
            ("archived-status", f"{_DONE}/proc.md")
        ]
        assert "Step 2" in findings[0]["detail"]
        assert "--superseded" in findings[0]["detail"]

    def test_finished_statuses_are_clean(self, root: Path) -> None:
        _write(
            root,
            f"{_DONE}/proc.md",
            _doc(("1", "Completed"), ("2", "Superseded"), ("3", "N/A")),
        )
        findings = helper.find_archived_status_findings(
            root, root / "none.txt", root / "none.txt"
        )
        assert findings == []

    def test_in_progress_and_blocked_rows_are_unfinished(self, root: Path) -> None:
        _write(
            root,
            f"{_DONE}/proc.md",
            _doc(("1", "In Progress"), ("2", "Blocked")),
        )
        findings = helper.find_archived_status_findings(
            root, root / "none.txt", root / "none.txt"
        )
        assert "Step 1, 2" in findings[0]["detail"]

    def test_baseline_path_grandfathers_the_document(self, root: Path) -> None:
        _write(root, f"{_DONE}/old.md", _doc(("1", "Pending")))
        baseline = root / "baseline.txt"
        baseline.write_text(f"{_DONE}/old.md\n", encoding="utf-8")
        findings = helper.find_archived_status_findings(
            root, baseline, root / "none.txt"
        )
        assert findings == []

    def test_only_limits_the_scan_to_named_paths(self, root: Path) -> None:
        _write(root, f"{_DONE}/a.md", _doc(("1", "Pending")))
        _write(root, f"{_DONE}/b.md", _doc(("1", "Pending")))
        findings = helper.find_archived_status_findings(
            root,
            root / "none.txt",
            root / "none.txt",
            only={f"{_DONE}/a.md"},
        )
        assert [f["file"] for f in findings] == [f"{_DONE}/a.md"]

    def test_done_dir_relocates_the_scan(self, root: Path) -> None:
        other = root / "archive"
        other.mkdir()
        _write(other, "proc.md", _doc(("1", "Blocked")))
        findings = helper.find_archived_status_findings(
            root,
            root / "none.txt",
            root / "none.txt",
            done_dir=other,
        )
        assert [f["file"] for f in findings] == ["archive/proc.md"]


class TestArchivedStatusValues:
    def test_out_of_vocabulary_status_is_reported(self, root: Path) -> None:
        _write(root, f"{_DONE}/proc.md", _doc(("1", "Done")))
        _write(root, f"{_PLANS}/plan.md", _doc(("1", "closed")))
        findings = helper.find_archived_status_findings(
            root, root / "none.txt", root / "none.txt"
        )
        assert [f["category"] for f in findings] == ["status-value", "status-value"]
        assert {f["file"] for f in findings} == {
            f"{_DONE}/proc.md",
            f"{_PLANS}/plan.md",
        }

    def test_value_baseline_grandfathers_the_document(self, root: Path) -> None:
        _write(root, f"{_PLANS}/legacy.md", _doc(("1", "done")))
        value_baseline = root / "values.txt"
        value_baseline.write_text(f"{_PLANS}/legacy.md\n", encoding="utf-8")
        findings = helper.find_archived_status_findings(
            root, root / "none.txt", value_baseline
        )
        assert findings == []

    def test_value_dirs_replaces_both_scanned_directories(self, root: Path) -> None:
        _write(root, f"{_DONE}/proc.md", _doc(("1", "Done")))
        findings = helper.find_archived_status_findings(
            root,
            root / "none.txt",
            root / "none.txt",
            value_dirs=(root / _PLANS,),
        )
        assert findings == []

    def test_missing_directories_are_skipped(self, tmp_path: Path) -> None:
        findings = helper.find_archived_status_findings(
            tmp_path, tmp_path / "none.txt", tmp_path / "none.txt"
        )
        assert findings == []
