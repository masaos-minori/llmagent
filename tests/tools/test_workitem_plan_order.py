"""tests/tools/test_workitem_plan_order.py
Tests for tools/_workitem_plan_order.py: the phase map of a Plan, the phase a procedure
falls in, Plan path normalization and lookup, the gated check, the `Source plan` value,
and the `(phase, seq)` order of one Plan's procedures.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tools import _workitem_plan_order as plan_order

PLAN_KEY = "plans/20260101-000000_order_plan.md"

PLAN_TEXT = (
    "## Implementation steps\n"
    "1. **Phase 1: first**\n"
    "   - [ ] change one (`REQ-001`; `tools/one.py`)\n"
    "2. **Phase 2: second**\n"
    "   - [ ] change two (`REQ-002`; `tools/two.py`, `tools/three.py`)\n\n"
    "## Validation plan\n"
    "- cites `tools/unmatched.py` outside the steps\n"
)


def _procedure(plan: str, target: str, notes: str = "") -> str:
    return (
        "## Execution Status\n\n"
        "### Execution Status\n"
        "| Step | Description | Status | Started | Completed | Notes |\n"
        "|------|-------------|--------|---------|-----------|-------|\n"
        f"| 1 | do it | Pending | — | — | {notes} |\n\n"
        "## Traceability\n"
        f"- **Source plan**: {plan}\n"
        f"- **Related target files**: {target}\n"
    )


def test_plan_phase_map_keeps_each_item_with_its_sub_bullets() -> None:
    phases = plan_order.plan_phase_map(PLAN_TEXT)

    assert [number for number, _ in phases] == [1, 2]
    assert "`tools/one.py`" in phases[0][1]
    assert "`tools/three.py`" in phases[1][1]
    assert "unmatched" not in phases[1][1]


def test_plan_phase_map_is_empty_without_an_implementation_steps_section() -> None:
    assert plan_order.plan_phase_map("## Goal\n- nothing\n") == []


def test_phase_of_targets_returns_the_first_phase_that_cites_a_target() -> None:
    phases = [(1, "cites `tools/a.py`"), (2, "cites `tools/a.py` and `tools/b.py`")]

    assert plan_order.phase_of_targets(["tools/b.py"], phases) == 2
    assert plan_order.phase_of_targets(["tools/a.py"], phases) == 1


def test_phase_of_targets_is_no_phase_when_no_item_cites_the_target() -> None:
    phases = [(1, "cites `tools/a.py`")]

    assert (
        plan_order.phase_of_targets(["tools/other.py"], phases) == plan_order.NO_PHASE
    )


def test_phase_of_targets_ignores_a_target_inside_a_longer_path() -> None:
    phases = [(1, "cites `tools/sub/a.py`")]

    assert plan_order.phase_of_targets(["tools/a.py"], phases) == plan_order.NO_PHASE


@pytest.mark.parametrize(
    "path", ["plans/done/x.md", "plans/x.md"], ids=["archived", "open"]
)
def test_normalize_plan_path_maps_both_locations_to_one_key(path: str) -> None:
    assert plan_order.normalize_plan_path(path) == "plans/x.md"


def test_resolve_plan_file_finds_a_plan_in_either_location(tmp_path: Path) -> None:
    (tmp_path / "plans" / "done").mkdir(parents=True)
    (tmp_path / "plans" / "open.md").write_text("x", encoding="utf-8")
    (tmp_path / "plans" / "done" / "old.md").write_text("x", encoding="utf-8")

    assert plan_order.resolve_plan_file("plans/open.md", tmp_path) == (
        tmp_path / "plans" / "open.md"
    )
    assert plan_order.resolve_plan_file("plans/old.md", tmp_path) == (
        tmp_path / "plans" / "done" / "old.md"
    )
    assert plan_order.resolve_plan_file("plans/done/open.md", tmp_path) == (
        tmp_path / "plans" / "open.md"
    )


def test_resolve_plan_file_is_none_for_a_missing_plan(tmp_path: Path) -> None:
    (tmp_path / "plans").mkdir()

    assert plan_order.resolve_plan_file("plans/missing.md", tmp_path) is None


def test_resolve_plan_file_without_a_root_uses_the_current_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "plans").mkdir()
    (tmp_path / "plans" / "here.md").write_text("x", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert plan_order.resolve_plan_file("plans/here.md") == Path("plans/here.md")


def test_procedure_is_gated_reads_the_gated_prefix_of_a_notes_cell() -> None:
    gated = _procedure(PLAN_KEY, "tools/one.py", "Gated: plans/x.md phase all - why")

    assert plan_order.procedure_is_gated(gated)
    assert not plan_order.procedure_is_gated(_procedure(PLAN_KEY, "tools/one.py"))


def test_source_plan_path_normalizes_an_archived_plan() -> None:
    content = _procedure("plans/done/x.md", "tools/one.py")

    assert plan_order.source_plan_path(content) == "plans/x.md"


def test_source_plan_path_is_none_when_absent_or_not_applicable() -> None:
    assert plan_order.source_plan_path("## Goal\n") is None
    assert plan_order.source_plan_path(_procedure("N/A", "tools/one.py")) is None


def test_order_procedures_sorts_by_phase_then_seq_and_leaves_out_other_plans() -> None:
    items = [
        (
            Path("20260102-000000_03_tools_three.py.md"),
            _procedure(PLAN_KEY, "tools/three.py"),
        ),
        (
            Path("20260102-000000_02_tools_two.py.md"),
            _procedure(PLAN_KEY, "tools/two.py"),
        ),
        (
            Path("20260102-000000_01_tools_one.py.md"),
            _procedure(PLAN_KEY, "tools/one.py"),
        ),
        (
            Path("20260102-000000_04_tools_other.py.md"),
            _procedure(PLAN_KEY, "tools/other.py"),
        ),
        (
            Path("20260102-000000_05_foreign.md"),
            _procedure("plans/other_plan.md", "tools/one.py"),
        ),
    ]

    ordered = plan_order.order_procedures(PLAN_KEY, PLAN_TEXT, items)

    assert [entry.path.name for entry in ordered] == [
        "20260102-000000_01_tools_one.py.md",
        "20260102-000000_02_tools_two.py.md",
        "20260102-000000_03_tools_three.py.md",
        "20260102-000000_04_tools_other.py.md",
    ]
    assert [entry.phase for entry in ordered] == [1, 2, 2, plan_order.NO_PHASE]


def test_order_procedures_gives_seq_zero_to_a_name_without_the_pattern() -> None:
    items = [(Path("plain.md"), _procedure(PLAN_KEY, "tools/one.py"))]

    (entry,) = plan_order.order_procedures(PLAN_KEY, PLAN_TEXT, items)

    assert entry.seq == 0
    assert entry.phase == 1
