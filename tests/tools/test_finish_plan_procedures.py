"""tests/tools/test_finish_plan_procedures.py
Tests for tools/finish_plan_procedures.py: stage order, the stop rule, `--dry-run`,
argument validation, `--proposal`, and the real parser accepting the built commands.
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path

import pytest

import tools.finish_plan_procedures as tool
import tools.propose_step_mapping as proposal_tool
from tools._workitem_stage_parser import build_parser

PLAN_TEXT = (
    "# Plan\n\n### Execution Status\n"
    "| Step | Description | Status | Started | Completed | Notes |\n"
    "|------|-------------|--------|---------|-----------|-------|\n"
    "| 1 | one | Pending | — | — | |\n"
    "| 2 | two | Pending | — | — | |\n"
    "| 3 | three | Pending | — | — | |\n"
    "| 4 | four | Pending | — | — | |\n"
)
STAGE_NAMES = (
    "finalize_procedures.py",
    "append_plan_work_items.py",
    "set-step-status",
    "close-plan",
)


class Recorder:
    """A runner that records argv and returns a canned code for the first matching word."""

    def __init__(self, codes: dict[str, int] | None = None) -> None:
        self.calls: list[tuple[str, ...]] = []
        self.codes = codes or {}

    def __call__(self, argv: Sequence[str], cwd: Path) -> int:
        self.calls.append(tuple(argv))
        for word, code in self.codes.items():
            if word in " ".join(argv):
                return code
        return 0

    def tails(self) -> list[str]:
        return [" ".join(call[1:]) for call in self.calls]


@pytest.fixture
def plan(tmp_path: Path) -> Path:
    path = tmp_path / "plan.md"
    path.write_text(PLAN_TEXT, encoding="utf-8")
    return path


def _run(
    plan: Path, *extra: str, recorder: Recorder | None = None
) -> tuple[int, Recorder]:
    recorder = recorder or Recorder()
    code = tool.main([str(plan), *extra], runner=recorder)
    return code, recorder


def test_all_stages_run_in_order(plan: Path) -> None:
    code, rec = _run(
        plan,
        "--prefix",
        "A",
        "--prefix",
        "B",
        "--in-progress",
        "1,2",
        "--completed",
        "3",
    )
    assert code == 0
    assert rec.tails() == [
        f"tools/finalize_procedures.py {plan}",
        f"tools/append_plan_work_items.py A {plan}",
        f"tools/append_plan_work_items.py B {plan}",
        f"tools/manage_workitem_stage.py set-step-status plan {plan} --step 1,2 In Progress",
        f"tools/manage_workitem_stage.py set-step-status plan {plan} --step 3 Completed",
        f"tools/manage_workitem_stage.py close-plan {plan}",
    ]


@pytest.mark.parametrize("failing_index", [0, 1, 2, 3, 4])
def test_failure_stops_every_later_stage(
    plan: Path, failing_index: int, capsys: pytest.CaptureFixture[str]
) -> None:
    words = [
        "finalize_procedures.py",
        "append_plan_work_items.py A",
        "append_plan_work_items.py B",
        "set-step-status",
        "close-plan",
    ]
    code, rec = _run(
        plan,
        "--prefix",
        "A",
        "--prefix",
        "B",
        "--in-progress",
        "1",
        recorder=Recorder({words[failing_index]: 1}),
    )
    assert code == 1
    assert len(rec.calls) == failing_index + 1
    assert words[failing_index] in " ".join(rec.calls[-1])
    out = capsys.readouterr().out
    assert "exit 1" in out
    assert out.count("not run") == len(words) - 1 - failing_index


def test_dry_run_passes_flag_and_skips_writing_stages(
    plan: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, rec = _run(plan, "--prefix", "A", "--in-progress", "1", "--dry-run")
    assert code == 0
    assert rec.tails() == [
        f"tools/finalize_procedures.py {plan}",
        f"tools/append_plan_work_items.py A {plan} --dry-run",
    ]
    out = capsys.readouterr().out
    assert "stage 3 set-step-status: would run" in out
    assert "stage 4 close-plan: would run" in out


@pytest.mark.parametrize(
    "extra",
    [
        [],
        ["--prefix", "A", "--in-progress", "9"],
        ["--prefix", "A", "--in-progress", "1", "--completed", "1"],
        ["--prefix", "A", "--in-progress", "1,1"],
        ["--prefix", "A", "--proposal", "--in-progress", "1"],
        ["--prefix", "A", "--completed", "x"],
    ],
)
def test_invalid_arguments_exit_two_and_run_nothing(
    plan: Path, extra: list[str]
) -> None:
    code, rec = _run(plan, *extra)
    assert code == 2
    assert rec.calls == []


def test_missing_plan_exits_two(tmp_path: Path) -> None:
    rec = Recorder()
    assert tool.main([str(tmp_path / "none.md"), "--prefix", "A"], runner=rec) == 2
    assert rec.calls == []


def _fake_proposal(*steps: proposal_tool.StepProposal, gaps: tuple[str, ...] = ()):
    def fake(plan_path: object, root: object = ".") -> proposal_tool.Proposal:
        return proposal_tool.Proposal("plan", tuple(steps), gaps)

    return fake


def _step(number: int, verdict: str, status: str | None) -> proposal_tool.StepProposal:
    return proposal_tool.StepProposal(number, verdict, (), (), "why", status, None)


@pytest.mark.parametrize(
    ("steps", "gaps"),
    [
        ((_step(1, "uncertain", None),), ()),
        ((_step(1, "mapped", "In Progress"),), ("tools/x.py",)),
        ((_step(1, "mapped", None),), ()),
    ],
)
def test_proposal_refusal_exits_one_and_runs_nothing(
    plan: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    steps: tuple[proposal_tool.StepProposal, ...],
    gaps: tuple[str, ...],
) -> None:
    monkeypatch.setattr(proposal_tool, "propose", _fake_proposal(*steps, gaps=gaps))
    code, rec = _run(plan, "--prefix", "A", "--proposal")
    assert code == 1
    assert rec.calls == []
    assert capsys.readouterr().err.strip()


def test_clean_proposal_builds_the_same_commands(
    plan: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        proposal_tool,
        "propose",
        _fake_proposal(
            _step(1, "mapped", "In Progress"),
            _step(2, "mapped", "In Progress"),
            _step(3, "mapped", "Completed"),
            _step(4, "unmapped", None),
        ),
    )
    _, from_proposal = _run(plan, "--prefix", "A", "--proposal")
    _, explicit = _run(
        plan, "--prefix", "A", "--in-progress", "1,2", "--completed", "3"
    )
    assert from_proposal.calls == explicit.calls


def test_built_commands_parse_with_the_real_parser(plan: Path) -> None:
    _, rec = _run(plan, "--prefix", "A", "--in-progress", "1,2", "--completed", "3")
    parser = build_parser()
    for call in rec.calls:
        if "manage_workitem_stage.py" in call[1]:
            parser.parse_args(list(call[2:]))


def test_default_runner_returns_the_exit_code(tmp_path: Path) -> None:
    code = tool._default_runner(
        [sys.executable, "-c", "import sys; sys.exit(3)"], tmp_path
    )
    assert code == 3
