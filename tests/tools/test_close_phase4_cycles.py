"""tests/tools/test_close_phase4_cycles.py
Tests for tools/close_phase4_cycles.py.

The tool reads a saved cycle report and writes three things per procedure: the `Execution Status` rows,
the archive move, and the matching plan row. The fixture is a throwaway git repository with
`implementations/` and `plans/`, because `move_to_done` stages the rename in git, and each test builds
the report the tool reads plus the procedure whose record line the report names.
"""

from __future__ import annotations

from pathlib import Path

import git
import pytest

from tools import close_phase4_cycles as tool

PLAN_NAME = "20260101-000000_plan_x.md"
PROC_A = "implementations/20260101-000001_01_tests_a.py.md"
PROC_B = "implementations/20260101-000001_02_tests_b.py.md"
RECORD_A = (
    '{"add_import": false, "path": "tests/a.py", "pytestmark": "contract", "tests": []}'
)
RECORD_B = (
    '{"add_import": false, "path": "tests/b.py", '
    '"pytestmark": "characterization", "tests": []}'
)
DONE = Path("implementations/done")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A throwaway git repository that is also the working directory."""
    handle = git.Repo.init(tmp_path)
    # git identity is repository-local config; a throwaway repo inherits no machine identity, so
    # commits in it need their own (hermetic tests).
    with handle.config_writer() as writer:
        writer.set_value("user", "name", "Test Fixture")
        writer.set_value("user", "email", "fixture@example.invalid")
    for name in ("plans", "implementations/done"):
        (tmp_path / name).mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def procedure_text(record: str, statuses: list[str], notes: str) -> str:
    """A procedure with the record line the cycle reported and one row per status."""
    rows = "\n".join(
        f"| {i} | Do part {i} | {status} | — | — | {notes} |"
        for i, status in enumerate(statuses, start=1)
    )
    target = record.split('"path": "')[1].split('"')[0]
    return (
        "## Goal\n- fixture\n\n## Implementation\n### Target file\n"
        f"`{target}`\n\n### Details\n\n"
        f"- Records record: `{record}`.\n\n## Execution Status\n\n### Execution Status\n"
        "| Step | Description | Status | Started | Completed | Notes |\n"
        "|------|-------------|--------|---------|-----------|-------|\n"
        f"{rows}\n\n## Traceability\n"
        f"- **Source plan**: plans/{PLAN_NAME}\n"
        f"- **Related target files**: {target}\n"
    )


def plan_text(items: list[str], cited: list[str]) -> str:
    """A plan with one step citing the test modules and one work item row per procedure."""
    targets = "\n".join(f"| `{path}` | change |" for path in cited)
    cites = "\n".join(
        f"   - [ ] add the marker (`REQ-003`; `{path}`)" for path in cited
    )
    rows = "\n".join(
        f"| `{item}` | 1 | Procedure | Pending | — | — |" for item in items
    )
    return (
        "## Goal\n- fixture\n\n## Implementation Target Files\n"
        "| File Path | Change |\n|---|---|\n"
        f"{targets}\n\n## Implementation steps\n1. **Phase 4: markers**\n{cites}\n\n"
        "## Execution Status\n\n### Execution Status\n"
        "| Step | Description | Status | Started | Completed | Notes |\n"
        "|------|-------------|--------|---------|-----------|-------|\n"
        "| 1 | Phase 4: markers | In Progress | — | — | — |\n\n"
        "### Work Items Created\n"
        "| Item ID | Related Step | Type | Status | Owner | Due Date |\n"
        "|---------|--------------|------|--------|-------|----------|\n"
        f"{rows}\n"
    )


def report_text(cycles: list[tuple[str, str, str, str]]) -> str:
    """A cycle report: procedure, record, apply, pytest result for each cycle."""
    return "".join(
        f"[cycle] {proc}\n  record: {record}\n  apply: {applied}\n  pytest: {outcome}\n"
        for proc, record, applied, outcome in cycles
    )


def setup(repo: Path, *, items: list[str], cited: list[str]) -> Path:
    """The procedures and the plan the tests close, written into the repository."""
    for item, record in ((PROC_A, RECORD_A), (PROC_B, RECORD_B)):
        if item in items:
            body = procedure_text(record, ["Pending", "Pending"], "Plan Phase 4")
            (repo / item).write_text(body, encoding="utf-8")
    (repo / "plans" / PLAN_NAME).write_text(plan_text(items, cited), encoding="utf-8")
    return repo / "report.txt"


def closed_procedure(repo: Path, item: str) -> str:
    """The archived procedure's text, or fail when it was not archived."""
    path = repo / DONE / Path(item).name
    assert path.is_file(), f"{item} was not archived"
    return path.read_text(encoding="utf-8")


def test_a_completed_cycle_closes_the_procedure_with_its_cycle_evidence(
    repo: Path,
) -> None:
    report_file = setup(repo, items=[PROC_A], cited=["tests/a.py"])
    report_file.write_text(
        report_text([(PROC_A, RECORD_A, "written", "4 passed in 0.65s")]),
        encoding="utf-8",
    )
    assert tool.main([str(report_file), "--plan-steps", "1"]) == 0

    closed = closed_procedure(repo, PROC_A)
    assert "tests/a.py: 4 passed in 0.65s" in closed
    assert closed.count("| 1 | Do part 1 | Completed |") == 1
    assert closed.count("| 2 | Do part 2 | Completed |") == 1
    plan = (repo / "plans" / PLAN_NAME).read_text(encoding="utf-8")
    assert f"| `{PROC_A}` | 1 | Procedure | Completed |" in plan
    assert "| 1 | Phase 4: markers | Completed |" in plan


def test_a_skipped_cycle_records_the_marker_that_was_already_present(
    repo: Path,
) -> None:
    report_file = setup(repo, items=[PROC_A], cited=["tests/a.py"])
    report_file.write_text(
        report_text(
            [
                (
                    PROC_A,
                    RECORD_A,
                    "skipped: the module already carries the `contract` marker",
                    "7 passed in 1.2s",
                )
            ]
        ),
        encoding="utf-8",
    )
    assert tool.main([str(report_file)]) == 0
    assert "already carries" in closed_procedure(repo, PROC_A)


def test_a_refused_cycle_leaves_the_procedure_untouched(repo: Path) -> None:
    report_file = setup(repo, items=[PROC_A], cited=["tests/a.py"])
    report_file.write_text(
        report_text(
            [(PROC_A, RECORD_A, "refused: the module already assigns `pytestmark`", "")]
        ),
        encoding="utf-8",
    )
    assert tool.main([str(report_file)]) == 1
    assert (repo / PROC_A).read_text(encoding="utf-8").count("Pending") == 2
    assert not (repo / DONE / Path(PROC_A).name).exists()
    plan = (repo / "plans" / PLAN_NAME).read_text(encoding="utf-8")
    assert f"| `{PROC_A}` | 1 | Procedure | Pending |" in plan


def test_a_failing_module_is_refused(repo: Path) -> None:
    report_file = setup(repo, items=[PROC_A], cited=["tests/a.py"])
    report_file.write_text(
        report_text([(PROC_A, RECORD_A, "written", "failed (1 failed in 0.02s)")]),
        encoding="utf-8",
    )
    assert tool.main([str(report_file)]) == 1
    assert not (repo / DONE / Path(PROC_A).name).exists()


def test_a_procedure_whose_record_changed_after_its_cycle_is_refused(
    repo: Path,
) -> None:
    report_file = setup(repo, items=[PROC_A], cited=["tests/a.py"])
    report_file.write_text(
        report_text([(PROC_A, RECORD_B, "written", "4 passed in 0.65s")]),
        encoding="utf-8",
    )
    assert tool.main([str(report_file)]) == 1
    assert not (repo / DONE / Path(PROC_A).name).exists()


def test_a_plan_step_is_left_unmarked_while_a_cited_module_is_not_archived(
    repo: Path,
) -> None:
    report_file = setup(
        repo, items=[PROC_A, PROC_B], cited=["tests/a.py", "tests/b.py"]
    )
    report_file.write_text(
        report_text(
            [
                (PROC_A, RECORD_A, "written", "4 passed in 0.65s"),
                (
                    PROC_B,
                    RECORD_B,
                    "refused: the module already assigns `pytestmark`",
                    "",
                ),
            ]
        ),
        encoding="utf-8",
    )
    assert tool.main([str(report_file), "--plan-steps", "1"]) == 1
    plan = (repo / "plans" / PLAN_NAME).read_text(encoding="utf-8")
    assert "| 1 | Phase 4: markers | In Progress |" in plan
    assert f"| `{PROC_A}` | 1 | Procedure | Completed |" in plan


def test_rows_that_are_already_completed_keep_their_notes(repo: Path) -> None:
    report_file = setup(repo, items=[PROC_A], cited=["tests/a.py"])
    (repo / PROC_A).write_text(
        procedure_text(RECORD_A, ["Completed", "N/A"], "recorded earlier"),
        encoding="utf-8",
    )
    report_file.write_text(
        report_text([(PROC_A, RECORD_A, "written", "4 passed in 0.65s")]),
        encoding="utf-8",
    )
    assert tool.main([str(report_file)]) == 0
    closed = closed_procedure(repo, PROC_A)
    assert "recorded earlier" in closed
    assert "4 passed" not in closed


def test_dry_run_reports_the_cycle_without_writing(repo: Path) -> None:
    report_file = setup(repo, items=[PROC_A], cited=["tests/a.py"])
    report_file.write_text(
        report_text([(PROC_A, RECORD_A, "written", "4 passed in 0.65s")]),
        encoding="utf-8",
    )
    before = (repo / PROC_A).read_text(encoding="utf-8")
    assert tool.main([str(report_file), "--dry-run"]) == 0
    assert (repo / PROC_A).read_text(encoding="utf-8") == before
    assert not (repo / DONE / Path(PROC_A).name).exists()
    assert "| 1 | Phase 4: markers | In Progress |" in (
        repo / "plans" / PLAN_NAME
    ).read_text(encoding="utf-8")


def test_no_report_cycles_is_a_usage_error(repo: Path) -> None:
    report_file = setup(repo, items=[PROC_A], cited=["tests/a.py"])
    report_file.write_text("", encoding="utf-8")
    assert tool.main([str(report_file)]) == 2


def test_no_procedure_is_a_usage_error() -> None:
    with pytest.raises(SystemExit):
        tool.main([])
