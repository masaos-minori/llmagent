"""tests/tools/test_stepmap_delete_measurement.py
Companion for tools/_stepmap_delete_measurement.py (toolcov002 REQ-005;
issues/20261225-194709_toolcov002_coverage-measure-tools.md).

The measurement runs `propose_step_mapping.propose` over every Delete-row Plan in
`plans/done/`. Here `propose` is monkeypatched with fake proposals so the module's
own logic — Delete-row filtering, verdict counting, the ProposalError line, and the
sorted one-line-per-plan plus total output — is pinned without mapping the real
archive.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

import tools._stepmap_delete_measurement as helper
from tools.propose_step_mapping import ProposalError

pytestmark = pytest.mark.contract

_TABLE = (
    "## Implementation Target Files\n\n"
    "| Seq | File path | Change Responsibility | Related Requirement | Related Tests |\n"
    "| --- | --- | --- | --- | --- |\n"
)


def _plan(plans_dir: Path, name: str, responsibility: str) -> Path:
    plan = plans_dir / name
    plan.write_text(
        f"# Plan {name}\n\n{_TABLE}| 1 | scripts/a.py | {responsibility} | REQ-001 | - |\n",
        encoding="utf-8",
    )
    return plan


def _proposal(*verdicts: str, gaps: int = 0) -> SimpleNamespace:
    steps = [SimpleNamespace(verdict=verdict) for verdict in verdicts]
    return SimpleNamespace(steps=steps, gaps=[None] * gaps)


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    plans = tmp_path / "plans" / "done"
    plans.mkdir(parents=True)
    return tmp_path


class TestSummary:
    def test_verdict_counts_and_gaps(
        self, root: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        plan = _plan(root / "plans" / "done", "p.md", "Delete the helper")
        monkeypatch.setattr(
            helper,
            "propose",
            lambda _p, _r: _proposal(
                "mapped", "unmapped", "unmapped", "uncertain", gaps=2
            ),
        )
        assert helper._summary(plan, root) == "mapped=1 unmapped=2 uncertain=1 gaps=2"

    def test_proposal_error_becomes_an_error_line(
        self, root: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        plan = _plan(root / "plans" / "done", "p.md", "Delete the helper")

        def _boom(_p: Path, _r: Path) -> SimpleNamespace:
            raise ProposalError("no target rows")

        monkeypatch.setattr(helper, "propose", _boom)
        assert helper._summary(plan, root) == "ERROR no target rows"


class TestMain:
    def test_only_delete_row_plans_are_measured(
        self,
        root: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        plans = root / "plans" / "done"
        _plan(plans, "a-keep.md", "Modify the helper")
        _plan(plans, "b-delete.md", "Delete the helper")
        _plan(plans, "c-rename.md", "Rename (Delete old path)")
        monkeypatch.setattr(helper, "propose", lambda _p, _r: _proposal("mapped"))
        assert helper.main(["--root", str(root)]) == 0
        lines = capsys.readouterr().out.splitlines()
        assert lines == [
            "plan b-delete.md | mapped=1 unmapped=0 uncertain=0 gaps=0",
            "total plans=1",
        ]

    def test_plans_are_reported_in_sorted_order(
        self,
        root: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        plans = root / "plans" / "done"
        _plan(plans, "zeta.md", "Delete z")
        _plan(plans, "alpha.md", "Delete a")
        monkeypatch.setattr(
            helper, "propose", lambda _p, _r: _proposal("uncertain", gaps=1)
        )
        helper.main(["--root", str(root)])
        lines = capsys.readouterr().out.splitlines()
        assert [line.split(" | ")[0] for line in lines] == [
            "plan alpha.md",
            "plan zeta.md",
            "total plans=2",
        ]

    def test_error_plan_still_counts_in_the_total(
        self,
        root: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        plans = root / "plans" / "done"
        _plan(plans, "p.md", "Delete the helper")

        def _boom(_p: Path, _r: Path) -> SimpleNamespace:
            raise ProposalError("bad plan")

        monkeypatch.setattr(helper, "propose", _boom)
        assert helper.main(["--root", str(root)]) == 0
        lines = capsys.readouterr().out.splitlines()
        assert lines == ["plan p.md | ERROR bad plan", "total plans=1"]

    def test_empty_archive_prints_only_the_total(
        self, root: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert helper.main(["--root", str(root)]) == 0
        assert capsys.readouterr().out == "total plans=0\n"
