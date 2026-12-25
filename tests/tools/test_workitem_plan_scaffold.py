"""tests/tools/test_workitem_plan_scaffold.py
Companion for tools/_workitem_plan_scaffold.py (toolcov002 REQ-004;
issues/20261225-194709_toolcov002_coverage-measure-tools.md).

Pins the `generate_workitem.py --kind plan` scaffold guards: the duplicate-plan
finder matches any Plan under `plans/` or `plans/done/` whose Traceability names the
Issue (file names compared across `issues/` and `issues/done/`), and `prefill_plan`
copies the Issue path plus exactly the four judgment-free Issue sections, leaving
placeholders where the Issue has no body.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools._workitem_plan_scaffold as helper

pytestmark = pytest.mark.contract

_ISSUE_NAME = "20260101-000000_alpha.md"


def _plan_with_issue(directory: Path, name: str, issue_name: str) -> Path:
    plan = directory / name
    plan.write_text(
        f"# Plan\n\n## Traceability\n\n- **Source issue**: issues/{issue_name}\n",
        encoding="utf-8",
    )
    return plan


class TestExistingPlanForIssue:
    def test_no_plan_returns_none(self, tmp_path: Path) -> None:
        (tmp_path / "x.md").write_text("## Traceability\n\nnone\n", encoding="utf-8")
        assert helper.existing_plan_for_issue(tmp_path, tmp_path / _ISSUE_NAME) is None

    def test_active_plan_is_found(self, tmp_path: Path) -> None:
        plan = _plan_with_issue(tmp_path, "plan.md", _ISSUE_NAME)
        found = helper.existing_plan_for_issue(
            tmp_path, tmp_path / "issues" / _ISSUE_NAME
        )
        assert found == plan

    def test_done_plan_is_found_and_archived_issue_name_matches(
        self, tmp_path: Path
    ) -> None:
        done = tmp_path / "done"
        done.mkdir()
        plan = _plan_with_issue(done, "plan.md", _ISSUE_NAME)
        issue = tmp_path / "issues" / "done" / _ISSUE_NAME
        assert helper.existing_plan_for_issue(tmp_path, issue) == plan

    def test_different_issue_is_not_a_match(self, tmp_path: Path) -> None:
        _plan_with_issue(tmp_path, "plan.md", "20260102-000000_beta.md")
        assert helper.existing_plan_for_issue(tmp_path, tmp_path / _ISSUE_NAME) is None


class TestPrefillPlan:
    _SKELETON = "\n".join(
        [
            "# Plan",
            "",
            "## Traceability",
            "",
            "- **Source issue**: {path}",
            "",
            "## Priority",
            "",
            "- placeholder",
            "",
            "## Background",
            "",
            "placeholder",
            "",
            "## Problem",
            "",
            "keep-me",
            "",
            "## Reason for Change",
            "",
            "placeholder",
            "",
            "## Unknowns",
            "",
            "None.",
        ]
    )
    _ISSUE = "\n".join(
        [
            "# Issue",
            "",
            "## Priority",
            "",
            "- High",
            "",
            "## Background",
            "",
            "Issue background.",
            "",
            "## Problem",
            "",
            "## Reason for Change",
            "",
            "- Because.",
        ]
    )

    def test_prefilled_section_list(self) -> None:
        assert helper.PREFILLED_SECTIONS == (
            "## Priority",
            "## Background",
            "## Problem",
            "## Reason for Change",
        )

    def test_source_issue_placeholder_receives_the_issue_name(self) -> None:
        out = helper.prefill_plan(self._SKELETON, self._ISSUE, _ISSUE_NAME)
        assert f"- **Source issue**: {_ISSUE_NAME}" in out
        assert "{path}" not in out

    def test_issue_sections_are_copied_into_the_plan(self) -> None:
        out = helper.prefill_plan(self._SKELETON, self._ISSUE, _ISSUE_NAME)
        assert "- High" in out and "- placeholder" not in out
        assert "Issue background." in out
        assert "- Because." in out

    def test_issue_section_without_body_keeps_the_placeholder(self) -> None:
        out = helper.prefill_plan(self._SKELETON, self._ISSUE, _ISSUE_NAME)
        # The Issue's `## Problem` has no body, so the skeleton line survives.
        assert "keep-me" in out

    def test_plan_missing_a_prefilled_section_does_not_crash(self) -> None:
        skeleton = "# Plan\n\n## Priority\n\n- placeholder\n"
        out = helper.prefill_plan(skeleton, self._ISSUE, _ISSUE_NAME)
        # `## Priority` is copied; the Issue sections the Plan skeleton lacks are skipped.
        assert out == "# Plan\n\n## Priority\n- High\n"
