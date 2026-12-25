"""tests/tools/test_workitem_pass_timestamp.py
Companion for tools/_workitem_pass_timestamp.py (toolcov002 REQ-004;
issues/20261225-194709_toolcov002_coverage-measure-tools.md).

Pins `next_free_timestamp`: a candidate no other Plan holds is returned unchanged;
a candidate taken by another Plan's pass marker (active or in `plans/done/`) or by a
document prefix owned by another Plan (or with no Source plan) advances one second
per collision, across a day boundary; the Plan's own marker and own documents are
not collisions.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools._workitem_pass_timestamp as helper

pytestmark = pytest.mark.contract

_MARK = (
    "<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: {} -->"
)
_STAMP = "20260101-120000"


@pytest.fixture()
def dirs(tmp_path: Path) -> tuple[Path, Path]:
    plans = tmp_path / "plans"
    impl = tmp_path / "implementations"
    plans.mkdir()
    impl.mkdir()
    return plans, impl


def _plan(directory: Path, name: str, *stamps: str) -> Path:
    plan = directory / name
    plan.write_text(
        f"# Plan {name}\n\n" + "\n".join(_MARK.format(s) for s in stamps),
        encoding="utf-8",
    )
    return plan


def _doc(impl_dir: Path, stamp: str, source: str | None) -> None:
    body = (
        f"# Doc\n\n## Traceability\n\n- **Source plan**: {source}\n"
        if source
        else "# Doc\n"
    )
    (impl_dir / f"{stamp}_01_x.md").write_text(body, encoding="utf-8")


class TestFreeCandidate:
    def test_untaken_candidate_is_returned(self, dirs: tuple[Path, Path]) -> None:
        plans, impl = dirs
        plan = _plan(plans, "target.md", _STAMP)
        assert helper.next_free_timestamp(_STAMP, plan, plans, impl) == _STAMP

    def test_the_plan_own_marker_is_not_a_collision(
        self, dirs: tuple[Path, Path]
    ) -> None:
        plans, impl = dirs
        plan = _plan(plans, "target.md", _STAMP)
        assert helper.next_free_timestamp(_STAMP, plan, plans, impl) == _STAMP

    def test_documents_of_the_same_plan_are_not_collisions(
        self, dirs: tuple[Path, Path]
    ) -> None:
        plans, impl = dirs
        plan = _plan(plans, "target.md")
        _doc(impl, _STAMP, "plans/target.md")
        assert helper.next_free_timestamp(_STAMP, plan, plans, impl) == _STAMP


class TestMarkerCollisions:
    def test_another_plan_marker_advances_one_second(
        self, dirs: tuple[Path, Path]
    ) -> None:
        plans, impl = dirs
        target = _plan(plans, "target.md")
        _plan(plans, "other.md", _STAMP)
        assert (
            helper.next_free_timestamp(_STAMP, target, plans, impl) == "20260101-120001"
        )

    def test_cascading_markers_advance_past_every_taken_second(
        self, dirs: tuple[Path, Path]
    ) -> None:
        plans, impl = dirs
        target = _plan(plans, "target.md")
        _plan(plans, "other.md", _STAMP, "20260101-120001")
        assert (
            helper.next_free_timestamp(_STAMP, target, plans, impl) == "20260101-120002"
        )

    def test_done_plans_count(self, dirs: tuple[Path, Path]) -> None:
        plans, impl = dirs
        target = _plan(plans, "target.md")
        done = plans / "done"
        done.mkdir()
        _plan(done, "old.md", _STAMP)
        assert (
            helper.next_free_timestamp(_STAMP, target, plans, impl) == "20260101-120001"
        )

    def test_advance_crosses_the_day_boundary(self, dirs: tuple[Path, Path]) -> None:
        plans, impl = dirs
        target = _plan(plans, "target.md")
        _plan(plans, "other.md", "20260101-235959")
        assert helper.next_free_timestamp("20260101-235959", target, plans, impl) == (
            "20260102-000000"
        )


class TestDocumentCollisions:
    def test_document_owned_by_another_plan_advances(
        self, dirs: tuple[Path, Path]
    ) -> None:
        plans, impl = dirs
        target = _plan(plans, "target.md")
        _doc(impl, _STAMP, "plans/other.md")
        assert (
            helper.next_free_timestamp(_STAMP, target, plans, impl) == "20260101-120001"
        )

    def test_document_without_a_source_plan_advances(
        self, dirs: tuple[Path, Path]
    ) -> None:
        plans, impl = dirs
        target = _plan(plans, "target.md")
        _doc(impl, _STAMP, None)
        assert (
            helper.next_free_timestamp(_STAMP, target, plans, impl) == "20260101-120001"
        )

    def test_done_documents_count(self, dirs: tuple[Path, Path]) -> None:
        plans, impl = dirs
        target = _plan(plans, "target.md")
        done = impl / "done"
        done.mkdir()
        _doc(done, _STAMP, "plans/other.md")
        assert (
            helper.next_free_timestamp(_STAMP, target, plans, impl) == "20260101-120001"
        )
