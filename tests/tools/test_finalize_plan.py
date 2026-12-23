"""tests/tools/test_finalize_plan.py
Unit tests for tools/finalize_plan.py with a stubbed checker runner.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools.finalize_plan as fpl
from tools._plan_content_checks import content_findings
from tools.finalize_procedures import CheckResult

PLAN = "plans/20261201-000000_demo_plan.md"
DIFF = "--- a/plan\n+++ b/plan\n@@ -1 +1 @@\n-x\n+`x`\n"


def _stub(
    monkeypatch: pytest.MonkeyPatch, outputs: dict[str, tuple[int, str]]
) -> list[tuple[str, ...]]:
    calls: list[tuple[str, ...]] = []

    def fake(root: Path, tool: str, *args: str) -> CheckResult:
        calls.append((tool, *args))
        code, out = outputs.get(tool, (0, ""))
        return CheckResult(tool, args[-1] if args else "", code, out)

    monkeypatch.setattr(fpl, "run_check", fake)
    return calls


def test_has_pending_wrap_reads_the_diff_header_only() -> None:
    assert fpl.has_pending_wrap(DIFF)
    assert not fpl.has_pending_wrap("no plain citations in plans/x.md")


def test_pre_freeze_passes_when_all_checks_pass(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = _stub(monkeypatch, {fpl.BACKTICK_TOOL: (0, "no plain citations in x")})
    code = fpl.run(Path(PLAN), Path("."), fpl.PRE_FREEZE, False, False)
    assert code == 0
    assert [c[0] for c in calls] == [
        fpl.BACKTICK_TOOL,
        "check_workitem_structure.py",
        "audit_plan_target_paths.py",
        "_plan_content_checks.py",
    ]
    assert capsys.readouterr().out.count("OK:") == 1


def test_pending_wrap_is_a_finding_without_apply(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = _stub(monkeypatch, {fpl.BACKTICK_TOOL: (0, DIFF)})
    assert fpl.run(Path(PLAN), Path("."), fpl.PRE_FREEZE, False, False) == 1
    assert calls[0][1] == "--dry-run"
    assert "re-run with --apply" in capsys.readouterr().out


def test_apply_writes_the_wrap_and_is_not_a_finding(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _stub(monkeypatch, {fpl.BACKTICK_TOOL: (0, "backticked 2 citation(s)")})
    assert fpl.run(Path(PLAN), Path("."), fpl.PRE_FREEZE, True, False) == 0
    assert calls[0] == (fpl.BACKTICK_TOOL, PLAN)


def test_apply_with_dry_run_previews_without_failing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _stub(monkeypatch, {fpl.BACKTICK_TOOL: (0, DIFF)})
    assert fpl.run(Path(PLAN), Path("."), fpl.PRE_FREEZE, True, True) == 0
    assert calls[0][1] == "--dry-run"


def test_every_check_runs_after_a_failure_and_only_failures_print(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = _stub(
        monkeypatch,
        {
            "check_workitem_structure.py": (1, "missing-section: ## Risks"),
            "audit_plan_target_paths.py": (1, "1 finding(s)\n  tools/x.py missing"),
        },
    )
    assert fpl.run(Path(PLAN), Path("."), fpl.PRE_FREEZE, False, False) == 1
    out = capsys.readouterr().out
    assert len(calls) == 4
    assert "check_workitem_structure.py | exit 1" in out
    assert "audit_plan_target_paths.py | exit 1" in out
    assert fpl.BACKTICK_TOOL not in out
    assert "OK:" not in out


def test_post_freeze_reports_overlaps_without_failing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = _stub(
        monkeypatch,
        {"check_plan_target_overlaps.py": (0, "tools/x.py: plan-a, plan-b")},
    )
    assert fpl.run(Path(PLAN), Path("."), fpl.POST_FREEZE, False, False) == 0
    assert calls == [("check_plan_target_overlaps.py", "--plan", PLAN)]
    assert "judge each (Step 8b)" in capsys.readouterr().out


def test_post_freeze_forwards_show_rows_when_set(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = _stub(
        monkeypatch,
        {"check_plan_target_overlaps.py": (0, "tools/x.py: plan-a, plan-b")},
    )
    assert (
        fpl.run(Path(PLAN), Path("."), fpl.POST_FREEZE, False, False, show_rows=True)
        == 0
    )
    assert calls == [("check_plan_target_overlaps.py", "--plan", PLAN, "--show-rows")]


def test_post_freeze_omits_show_rows_when_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _stub(
        monkeypatch,
        {"check_plan_target_overlaps.py": (0, "tools/x.py: plan-a, plan-b")},
    )
    assert fpl.run(Path(PLAN), Path("."), fpl.POST_FREEZE, False, False) == 0
    assert calls == [("check_plan_target_overlaps.py", "--plan", PLAN)]


def test_main_forwards_show_rows_to_the_overlap_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = tmp_path / "plans" / "20261201-000000_demo_plan.md"
    plan.parent.mkdir(parents=True)
    plan.write_text("# Plan\n", encoding="utf-8")
    calls = _stub(
        monkeypatch, {"check_plan_target_overlaps.py": (0, fpl.NO_OVERLAP_OUTPUT)}
    )
    assert fpl.main([str(plan), "--stage", fpl.POST_FREEZE, "--show-rows"]) == 0
    assert calls == [
        ("check_plan_target_overlaps.py", "--plan", plan.as_posix(), "--show-rows")
    ]


def test_post_freeze_without_overlap_prints_ok(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _stub(monkeypatch, {"check_plan_target_overlaps.py": (0, fpl.NO_OVERLAP_OUTPUT)})
    assert fpl.run(Path(PLAN), Path("."), fpl.POST_FREEZE, False, False) == 0
    assert "OK:" in capsys.readouterr().out


def test_missing_plan_is_a_usage_error(tmp_path: Path) -> None:
    assert fpl.main([str(tmp_path / "missing.md")]) == 2


def _plan(**overrides: str) -> str:
    parts = {
        "requirements": "- `REQ-001`: x",
        "targets": "| File Path | Change Responsibility |\n|---|---|\n| `a.py` | x |\n| `b.md` | y |",
        "steps": "1. **Phase 1** (REQ-001; `a.py`, `b.md`)",
        "criteria": "- `AC-1` (`REQ-001`): x",
        "tests": "- `REQ-001`: x",
        "areas": "| File | Change |\n|---|---|\n| `a.py` | Modify |",
        "risks": "- **Risk**: r. **Mitigation**: m.",
        "trace": "| Requirement ID | Test |\n|---|---|\n| REQ-001 | t |",
    }
    parts.update(overrides)
    return (
        f"## Requirements\n{parts['requirements']}\n\n"
        f"## Implementation Target Files\n{parts['targets']}\n\n"
        f"## Implementation steps\n{parts['steps']}\n\n"
        f"## Acceptance Criteria\n{parts['criteria']}\n\n"
        f"## Tests\n{parts['tests']}\n\n"
        f"## Affected areas\n{parts['areas']}\n\n"
        f"## Risks\n{parts['risks']}\n\n"
        f"### Requirement Traceability\n{parts['trace']}\n"
    )


def test_a_complete_plan_has_no_content_finding() -> None:
    assert content_findings(_plan()) == []


@pytest.mark.parametrize(
    ("section", "text", "expected"),
    [
        ("trace", "| Requirement ID | Test |\n|---|---|\n| REQ-001 | |", "empty Test"),
        ("criteria", "- `AC-1`: x", "absent from Acceptance Criteria"),
        ("areas", "| File | Change |\n|---|---|\n| `c.py` | |", "not a target row"),
        ("areas", "| File | Change |\n|---|---|\n| `a.py` | |", "empty Change"),
        ("areas", "no table here", "no readable table"),
        ("risks", "- **Risk**: r.", "no Mitigation"),
        ("steps", "1. (REQ-001; `b.md`, `a.py`)", "cited before"),
        ("steps", "1. (REQ-001; `a.py`)", "b.md is not cited"),
    ],
)
def test_each_violation_yields_a_finding(
    section: str, text: str, expected: str
) -> None:
    findings = content_findings(_plan(**{section: text}))
    assert any(expected in finding for finding in findings), findings
