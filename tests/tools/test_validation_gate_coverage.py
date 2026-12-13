"""tests/tools/test_validation_gate_coverage.py
Tests for tools/_validation_gate_coverage.py: the full-mode gates measure coverage and run
diff-cover only when a `scripts/` Python file changed, and the runner applies that choice.
"""

from __future__ import annotations

import pytest

from tools import run_validation_gates as rvg
from tools._validation_gate_coverage import (
    COVERAGE_ALWAYS,
    COVERAGE_AUTO,
    SKIPPED_NOTE,
    adapt_coverage,
    touches_covered_sources,
)
from tools._validation_gate_defs import MODE_FAST, MODE_FULL, Gate

COV_ARGS = ("--cov=scripts", "--cov-report=")


def _full(changed: list[str]) -> list[Gate]:
    return rvg.select_gates(changed, MODE_FULL)


def _by_name(gates: list[Gate]) -> dict[str, Gate]:
    return {gate.name: gate for gate in gates}


@pytest.mark.parametrize(
    ("changed", "expected"),
    [
        (["scripts/agent/orchestrator.py"], True),
        (["docs/a.md", "scripts/db/schema_sql.py"], True),
        (["scripts/mcp_servers/config.toml"], False),
        (["tools/amend_plan.py"], False),
        (["tests/tools/test_amend_plan.py"], False),
        (["config/agent.toml", "templates/plan.md"], False),
        ([], False),
    ],
)
def test_only_a_scripts_python_file_counts_as_a_covered_source(
    changed: list[str], expected: bool
) -> None:
    assert touches_covered_sources(changed) is expected


def test_a_change_outside_scripts_runs_pytest_without_coverage_and_skips_diff_cover() -> (
    None
):
    changed = ["tests/tools/test_amend_plan.py", "tools/amend_plan.py"]
    gates = _full(changed)
    assert "diff-cover" in _by_name(gates)

    adapted, skipped = adapt_coverage(gates, changed, COVERAGE_AUTO)

    by_name = _by_name(adapted)
    assert skipped is True
    assert "diff-cover" not in by_name
    first, second = by_name["pytest"].command
    assert not set(COV_ARGS) & set(first)
    assert {"-n", "logical", "-m"} <= set(first)
    assert second == _by_name(gates)["pytest"].command[1]
    assert [g.name for g in adapted] == [
        g.name for g in gates if g.name != "diff-cover"
    ]


def test_a_scripts_python_change_keeps_coverage_and_diff_cover() -> None:
    changed = ["scripts/agent/orchestrator.py", "tests/agent/test_orchestrator.py"]
    gates = _full(changed)

    adapted, skipped = adapt_coverage(gates, changed, COVERAGE_AUTO)

    assert skipped is False
    assert adapted == gates
    assert set(COV_ARGS) <= set(_by_name(adapted)["pytest"].command[0])


def test_always_keeps_coverage_whatever_changed() -> None:
    changed = ["docs/a.md"]
    gates = _full(changed)

    adapted, skipped = adapt_coverage(gates, changed, COVERAGE_ALWAYS)

    assert skipped is False
    assert adapted == gates


def test_fast_mode_holds_neither_gate_so_nothing_is_reported() -> None:
    changed = ["tools/amend_plan.py"]
    gates = rvg.select_gates(changed, MODE_FAST)

    adapted, skipped = adapt_coverage(gates, changed, COVERAGE_AUTO)

    assert skipped is False
    assert adapted == gates


def test_the_adaptation_does_not_change_the_gate_table() -> None:
    before = _by_name(_full(["docs/a.md"]))["pytest"].command

    adapt_coverage(_full(["docs/a.md"]), ["docs/a.md"], COVERAGE_AUTO)

    assert _by_name(_full(["docs/a.md"]))["pytest"].command == before


def _run(
    monkeypatch: pytest.MonkeyPatch, changed: list[str], coverage: str = COVERAGE_AUTO
) -> list[str]:
    """Run `_run_gates` with the git diff and the gates stubbed; return the names run."""
    ran: list[str] = []

    def fake_run_gates(gates: list[Gate], **_: object) -> list[rvg.GateResult]:
        ran.extend(gate.name for gate in gates)
        return []

    monkeypatch.setattr(rvg, "_changed_files", lambda base: changed)
    monkeypatch.setattr(rvg, "run_gates", fake_run_gates)
    monkeypatch.setattr(rvg, "render_summary", lambda *a, **k: None)
    code = rvg._run_gates("master", MODE_FULL, coverage=coverage)
    assert code == 0
    return ran


def test_the_runner_skips_diff_cover_and_says_so(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ran = _run(monkeypatch, ["tests/tools/test_amend_plan.py"])

    assert "pytest" in ran and "diff-cover" not in ran
    assert SKIPPED_NOTE in capsys.readouterr().out


def test_the_runner_keeps_diff_cover_for_a_scripts_change_and_prints_no_note(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ran = _run(monkeypatch, ["scripts/shared/config_loader.py"])

    assert "diff-cover" in ran
    assert SKIPPED_NOTE not in capsys.readouterr().out


def test_the_runner_option_always_keeps_diff_cover(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ran = _run(monkeypatch, ["docs/a.md"], COVERAGE_ALWAYS)

    assert "diff-cover" in ran
    assert SKIPPED_NOTE not in capsys.readouterr().out


def test_the_command_line_accepts_the_coverage_option() -> None:
    args = rvg.build_parser().parse_args(["--full", "--coverage", "always"])
    assert args.coverage == COVERAGE_ALWAYS
    assert rvg.build_parser().parse_args(["--full"]).coverage == COVERAGE_AUTO
    with pytest.raises(SystemExit):
        rvg.build_parser().parse_args(["--coverage", "never"])
