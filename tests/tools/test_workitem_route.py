"""tests/tools/test_workitem_route.py
Companion for tools/_workitem_route.py (toolcov002 REQ-004;
issues/20261225-194709_toolcov002_coverage-measure-tools.md).

Pins the `direct` route rules the structure checker and the close-plan gate read:
the field readers, the direct default (a small Path A Plan states its route, and a
stated `procedure` route carries a reason), the entry conditions (Task path A,
Frozen, at most MAX_DIRECT_ROWS target rows, no blocking Unknown), and the
`### Direct route details` entry requirements per target file.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools._workitem_route as helper

pytestmark = pytest.mark.contract


def _plan(
    *,
    task_path: str | None = "A",
    route: str | None = "direct",
    route_reason: str | None = None,
    freeze: str = "Frozen",
    rows: tuple[str, ...] = ("scripts/a.py",),
    unknowns: str | None = None,
    details: bool = True,
) -> str:
    parts = ["# Plan", ""]
    if freeze:
        parts += [f"**Freeze status**: {freeze}"]
    if task_path:
        parts += [f"**Task path**: {task_path}"]
    if route:
        suffix = f" - {route_reason}" if route_reason else ""
        parts += [f"**Implementation route**: {route}{suffix}"]
    parts += ["", "## Implementation Target Files", ""]
    parts += [
        "| Seq | File path | Change Responsibility | Related Requirement | Related Tests |"
    ]
    parts += ["| --- | --- | --- | --- | --- |"]
    for i, path in enumerate(rows, 1):
        parts += [f"| {i} | {path} | Modify | REQ-001 | tests/test_a.py |"]
    if unknowns is not None:
        parts += ["", "## Unknowns", "", unknowns]
    if details:
        parts += ["", "### Direct route details", ""]
        for path in rows:
            parts += [
                f"- `{path}` — location: module top; method: edit; "
                "validation: uv run pytest tests/test_a.py"
            ]
    return "\n".join(parts) + "\n"


class TestReaders:
    def test_field_readers(self) -> None:
        text = _plan()
        assert helper.task_path(text) == "A"
        assert helper.implementation_route(text) == "direct"
        assert helper.is_direct(text) is True

    def test_absent_fields_read_none_and_are_not_direct(self) -> None:
        text = _plan(task_path=None, route=None)
        assert helper.task_path(text) is None
        assert helper.implementation_route(text) is None
        assert helper.is_direct(text) is False

    def test_constants(self) -> None:
        assert helper.MAX_DIRECT_ROWS == 3
        assert helper.DIRECT_ROUTE == "direct"
        assert helper.PROCEDURE_ROUTE == "procedure"


class TestRouteProblems:
    def test_procedure_route_needs_a_reason(self) -> None:
        assert (
            helper.route_problems(_plan(route="procedure", route_reason="fixture"))
            == []
        )
        assert helper.route_problems(_plan(route="procedure")) == [
            "`procedure` on this Plan needs a reason: `procedure - {reason}`"
        ]

    def test_small_path_a_plans_must_state_the_route(self) -> None:
        assert helper.route_problems(_plan(route=None)) == [
            "a Path A Plan with at most 3 target rows states "
            "`**Implementation route**` (`direct` is the default)"
        ]

    def test_plan_without_task_path_stays_valid_without_a_reason(self) -> None:
        assert helper.route_problems(_plan(task_path=None, route=None)) == []
        assert helper.route_problems(_plan(task_path=None, route="procedure")) == []

    def test_unknown_route_is_the_only_problem(self) -> None:
        problems = helper.route_problems(_plan(route="side"))
        assert problems == [
            "unknown implementation route `side`; use `direct` or `procedure`"
        ]

    def test_valid_direct_plan_has_no_problems(self) -> None:
        assert helper.route_problems(_plan()) == []

    def test_wrong_task_path_is_reported(self) -> None:
        problems = helper.route_problems(_plan(task_path="B"))
        assert "a direct route needs `**Task path**: A`" in problems

    def test_unfrozen_plan_is_reported(self) -> None:
        problems = helper.route_problems(_plan(freeze="Draft"))
        assert "a direct route needs `**Freeze status**: Frozen`" in problems

    def test_row_cap(self) -> None:
        problems = helper.route_problems(_plan(rows=("a.py", "b.py", "c.py")))
        assert problems == []
        problems = helper.route_problems(_plan(rows=("a.py", "b.py", "c.py", "d.py")))
        assert "a direct route allows at most 3 target rows, found 4" in problems

    def test_blocking_unknown_is_reported(self) -> None:
        blocking = "| ID | Description | Blocking? |\n| --- | --- | --- |\n| UNK-01 | x | True |"
        problems = helper.route_problems(_plan(unknowns=blocking))
        assert "a direct route cannot hold a `Blocking? = True` Unknown" in problems

    def test_non_blocking_unknowns_are_clean(self) -> None:
        clean = "| ID | Description | Blocking? |\n| --- | --- | --- |\n| UNK-01 | x | False |"
        assert helper.route_problems(_plan(unknowns=clean)) == []

    def test_missing_details_section_stops_entry_checks(self) -> None:
        problems = helper.route_problems(_plan(rows=("a.py", "b.py"), details=False))
        assert problems == ["missing `### Direct route details` section"]

    def test_missing_entry_for_a_target_file_is_reported(self) -> None:
        text = _plan(rows=("a.py", "b.py")).replace("- `b.py` —", "- `c.py` —")
        problems = helper.route_problems(text)
        assert "`### Direct route details` has no entry for `b.py`" in problems

    def test_entry_missing_a_detail_field_is_reported(self) -> None:
        text = _plan().replace("validation: uv run pytest tests/test_a.py", "notes")
        problems = helper.route_problems(text)
        assert "entry for `scripts/a.py` lacks: validation" in problems

    def test_continuation_lines_count_toward_one_entry(self) -> None:
        text = _plan(details=False)
        text += (
            "### Direct route details\n\n"
            "- `scripts/a.py` — location: module top;\n"
            "  method: edit; validation: uv run pytest tests/test_a.py\n"
        )
        assert helper.route_problems(text) == []

    def test_several_problems_accumulate(self) -> None:
        problems = helper.route_problems(_plan(task_path="B", freeze="Draft"))
        assert len(problems) == 2


class TestFindRouteFindings:
    def test_findings_are_shaped_for_the_checker(self, tmp_path: Path) -> None:
        doc = tmp_path / "plan.md"
        doc.write_text(_plan(task_path="B"), encoding="utf-8")
        findings = helper.find_route_findings(doc, tmp_path)
        assert [f["category"] for f in findings] == ["direct-route"]
        assert findings[0]["file"] == "plan.md"
        assert findings[0]["detail"] == (
            "implementation route: a direct route needs `**Task path**: A`"
        )

    def test_clean_plan_reports_nothing(self, tmp_path: Path) -> None:
        doc = tmp_path / "plan.md"
        doc.write_text(_plan(), encoding="utf-8")
        assert helper.find_route_findings(doc, tmp_path) == []
