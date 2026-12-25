"""tests/tools/test_workitem_status_check.py
Companion for tools/_workitem_status_check.py (toolcov002 REQ-004;
issues/20261225-194709_toolcov002_coverage-measure-tools.md).

Pins `find_status_value_findings`: documents without an Execution Status table
report nothing, every vocabulary status is accepted, out-of-vocabulary values
(including empty cells and lowercase near-misses, since matching is exact) land in
one `status-value` finding per file listing each offending step.
"""

from __future__ import annotations

import pytest

import tools._workitem_status_check as helper
from tools._workitem_status_table import STATUS_VOCABULARY

pytestmark = pytest.mark.contract


def _doc(*rows: tuple[str, str]) -> str:
    table = "| Step | Description | Status | Started | Completed | Notes |\n"
    table += "| --- | --- | --- | --- | --- | --- |\n"
    for step, status in rows:
        table += f"| {step} | d | {status} |  |  |  |\n"
    return f"### Execution Status\n\n{table}"


class TestNoTable:
    def test_document_without_the_heading_reports_nothing(self) -> None:
        assert helper.find_status_value_findings("## Goals\n\nnone", "d.md") == []


class TestVocabulary:
    def test_every_vocabulary_status_is_accepted(self) -> None:
        rows = [
            (str(i), status) for i, status in enumerate(sorted(STATUS_VOCABULARY), 1)
        ]
        assert helper.find_status_value_findings(_doc(*rows), "d.md") == []

    def test_all_five_canonical_words_are_clean(self) -> None:
        doc = _doc(
            ("1", "Pending"),
            ("2", "In Progress"),
            ("3", "Blocked"),
            ("4", "Completed"),
            ("5", "Superseded"),
            ("6", "N/A"),
        )
        assert helper.find_status_value_findings(doc, "d.md") == []


class TestOffenders:
    def test_out_of_vocabulary_value_is_one_finding_naming_the_step(self) -> None:
        findings = helper.find_status_value_findings(_doc(("1", "Done")), "a/b.md")
        assert [(f["category"], f["file"]) for f in findings] == [
            ("status-value", "a/b.md")
        ]
        assert findings[0]["detail"] == (
            "Execution Status row outside the vocabulary: step 1 has status 'Done'"
        )

    def test_matching_is_exact_so_lowercase_and_empty_cells_are_offenders(self) -> None:
        findings = helper.find_status_value_findings(
            _doc(("1", "pending"), ("2", ""), ("3", "N/A: reason")), "d.md"
        )
        assert len(findings) == 1
        for step in ("pending", "", "N/A: reason"):
            assert f"'{step}'" in findings[0]["detail"]

    def test_several_offenders_land_in_one_finding(self) -> None:
        findings = helper.find_status_value_findings(
            _doc(("1", "Done"), ("2", "Completed"), ("3", "closed")), "d.md"
        )
        assert len(findings) == 1
        detail = findings[0]["detail"]
        assert "step 1 has status 'Done', step 3 has status 'closed'" in detail
        assert "step 2" not in detail

    def test_whitespace_in_the_cell_is_trimmed_before_matching(self) -> None:
        findings = helper.find_status_value_findings(
            _doc(("1", "  Completed  ")), "d.md"
        )
        assert findings == []
