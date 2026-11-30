#!/usr/bin/env python3
"""tests/tools/test_close_phase4_cycles.py

Tests for tools/close_phase4_cycles.py: closing procedures from the cycle report a Phase 4 run wrote,
so each procedure's row carries its own cycle's evidence. Runs as a unit test only.
"""

import sys
from pathlib import Path

import git
import pytest

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import tools.close_phase4_cycles as closer
from tools._workitem_status_table import COMPLETED_STATUS, parse_execution_status_rows

pytestmark = pytest.mark.unit

PLAN_NAME = "20261127-203046_mdqmcp010_mdq-release-readiness.md"
PLAN_REL = f"plans/{PLAN_NAME}"
MODULE = "tests/mcp_servers/mdq/test_audit_target.py"
OTHER = "tests/mcp_servers/mdq/test_auth.py"
PROC = (
    "implementations/20261128-095153_48_tests_mcp_servers_mdq_test_audit_target.py.md"
)
OTHER_PROC = "implementations/20261128-095153_49_tests_mcp_servers_mdq_test_auth.py.md"
RECORD = '{"add_import": false, "path": "tests/mcp_servers/mdq/test_audit_target.py", "pytestmark": "contract", "tests": []}'
OTHER_RECORD = '{"add_import": false, "path": "tests/mcp_servers/mdq/test_auth.py", "pytestmark": "contract", "tests": []}'
STAMP = "20261130-163250"
CITATION_STEP = "2. Add the `REQ-003` citation clause to the module docstring."
CITED_MODULE = '"""Classification: `contract`, cited under REQ-003."""\n'


def plan_text(procedures: list[str], targets: list[str]) -> str:
    """A Plan with one step, its Execution Status row, and one work item row per procedure."""
    step = "1. **Phase 4: test-taxonomy markers**\n" + "\n".join(
        f"   - [ ] Add the marker (`REQ-003`; `{target}`)" for target in targets
    )
    item_rows = "\n".join(
        f"| `{p}` | 1 | Procedure | Pending | — | — |" for p in procedures
    )
    return (
        "## Goal\n- fixture\n\n## Implementation Target Files\n"
        "| File Path | Change |\n|---|---|\n"
        + "\n".join(f"| `{target}` | change |" for target in targets)
        + "\n\n## Implementation steps\n"
        + step
        + "\n\n## Execution Status\n\n### Execution Status\n"
        "| Step | Description | Status | Started | Completed | Notes |\n"
        "|------|-------------|--------|---------|-----------|-------|\n"
        "| 1 | Phase 4: test-taxonomy markers | Pending | — | — | fixture |\n\n"
        "### Work Items Created\n"
        "| Item ID | Related Step | Type | Status | Owner | Due Date |\n"
        "|---------|--------------|------|--------|-------|----------|\n"
        f"{item_rows}\n\n## Traceability\n- **Related target files**: x\n"
    )


def procedure_text(
    record: str, *, module: str, citation_step: bool = False, target_files: str
) -> str:
    """A procedure with the sections the closer and the citation check read."""
    steps = ["1. Add the marker."]
    if citation_step:
        steps.append(CITATION_STEP)
    return (
        "## Goal\n- fixture\n\n## Implementation\n### Target file\n`"
        + module
        + "`\n\n### Procedure\n"
        + "\n".join(steps)
        + "\n\n### Details\n\n- Records record: `"
        + record
        + "`\n\n## Execution Status\n\n### Execution Status\n"
        "| Step | Description | Status | Started | Completed | Notes |\n"
        "|------|-------------|--------|---------|-----------|-------|\n"
        "| 1 | Implement the change described in Implementation > Procedure/Method/Details | "
        "Pending | — | — | Plan Phase 4 |\n\n"
        "## Traceability\n"
        f"- **Source plan**: `{PLAN_REL}`\n"
        f"- **Related target files**: {target_files}\n"
    )


def report_text(
    procedure: str,
    record: str,
    *,
    result: str = "14 passed, 1 warning in 0.47s",
    preflight: str = "",
) -> str:
    """The report a cycle run writes for one procedure."""
    lines = [f"[cycle] {procedure}"]
    if preflight:
        lines.append(f"  preflight: {preflight}")
    lines += [f"  record: {record}", "  apply: written", f"  pytest: {result}"]
    return "\n".join(lines) + "\n"


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A throwaway git repository that is also the working directory."""
    repo = git.Repo.init(tmp_path)
    # git identity is repository-local config; a throwaway repo inherits no
    # machine identity, so commits in it need their own (hermetic tests).
    with repo.config_writer() as writer:
        writer.set_value("user", "name", "Test Fixture")
        writer.set_value("user", "email", "fixture@example.invalid")
    for name in ("plans/done", "implementations/done"):
        (tmp_path / name).mkdir(parents=True)
        (tmp_path / name / ".gitkeep").write_text("")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def write(repo: Path, rel: str, text: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def commit_all(repo: Path) -> None:
    handle = git.Repo(repo)
    handle.git.add("-A")
    handle.git.commit("-m", "fixture", "--no-verify")


def setup(repo: Path, procedures: dict[str, tuple[str, str]]) -> None:
    """Plan, procedures, and the modules they name, in the throwaway repo.

    `procedures` maps a procedure path to (record, module, cited).
    """
    write(
        repo,
        PLAN_REL,
        plan_text(
            sorted(procedures), sorted({module for _, module, _ in procedures.values()})
        ),
    )
    for path, (record, module, cited) in procedures.items():
        write(repo, module, CITED_MODULE if cited else '"""fixture module."""\n')
        write(
            repo,
            path,
            procedure_text(record, module=module, target_files=f"`{module}`"),
        )
    commit_all(repo)


def close(
    repo: Path, report: str, *, dry_run: bool = False
) -> tuple[list[str], list[str], list[str]]:
    """Run the closer over one report on the fixture plan."""
    return closer.close_cycles(
        closer.parse_report(report),
        repo / PLAN_REL,
        [1],
        frozenset(),
        dry_run=dry_run,
        stamp=STAMP,
    )


def archived(repo: Path, procedure: str) -> str:
    """The archived procedure's text."""
    return (repo / "implementations/done" / Path(procedure).name).read_text(
        encoding="utf-8"
    )


def test_parse_report_reads_the_fields_a_cycle_writes():
    text = report_text(PROC, RECORD, preflight="already assigns `pytestmark`")
    cycles = closer.parse_report(text)
    assert len(cycles) == 1
    cycle = cycles[0]
    assert cycle.procedure == PROC
    assert cycle.field("preflight") == "already assigns `pytestmark`"
    assert cycle.field("record") == RECORD
    assert cycle.field("applied") == "written"
    assert cycle.field("pytest") == "14 passed, 1 warning in 0.47s"
    assert cycle.completed()
    # The report has no module bullet, so the module comes from the record.
    assert cycle.module() == MODULE


def test_completed_is_false_for_a_refused_or_failed_cycle():
    refused = closer.Cycle(
        procedure="a.md", fields={"applied": "refused: cannot write"}
    )
    assert refused.completed() is False
    failed = closer.Cycle(
        procedure="b.md", fields={"applied": "written", "pytest": "failed"}
    )
    assert failed.completed() is False
    untested = closer.Cycle(procedure="c.md", fields={"applied": "written"})
    assert untested.completed() is False


def test_note_records_the_cycle_the_preflight_and_the_citation():
    cycle = closer.Cycle(
        procedure="a.md",
        fields={
            "record": RECORD,
            "applied": "skipped: already carries the recorded kind",
            "pytest": "3 passed in 0.09s",
        },
    )
    note = cycle.note()
    assert "skipped: already carries the recorded kind" in note
    assert f"{MODULE}: 3 passed in 0.09s" in note
    assert "the gate" in note
    assert "preflight findings" not in note

    with_preflight = closer.Cycle(
        procedure="a.md",
        fields={"record": RECORD, "applied": "written", "preflight": "add_import"},
    )
    assert "preflight findings recorded in Assumptions" in with_preflight.note(
        "citation"
    )


def test_close_cycles_writes_each_procedure_its_own_note(repo: Path):
    setup(repo, {PROC: (RECORD, MODULE, False)})
    closed, refused, _ = close(repo, report_text(PROC, RECORD))
    assert refused == [] and closed == [PROC]
    rows = parse_execution_status_rows(archived(repo, PROC))
    assert rows is not None and len(rows) == 1
    assert rows[0]["Status"] == COMPLETED_STATUS
    assert rows[0]["Completed"] == STAMP
    assert "14 passed, 1 warning in 0.47s" in rows[0]["Notes"]
    assert "apply_phase4_cycle.py" in rows[0]["Notes"]


def test_two_procedures_from_one_report_do_not_share_a_note(repo: Path):
    setup(
        repo, {PROC: (RECORD, MODULE, False), OTHER_PROC: (OTHER_RECORD, OTHER, False)}
    )
    report = report_text(PROC, RECORD) + report_text(
        OTHER_PROC, OTHER_RECORD, result="9 passed in 0.52s"
    )
    closed, refused, _ = close(repo, report)
    assert refused == [] and closed == [PROC, OTHER_PROC]
    first, other = archived(repo, PROC), archived(repo, OTHER_PROC)
    assert "14 passed, 1 warning in 0.47s" in first
    assert "14 passed, 1 warning in 0.47s" not in other
    assert f"{OTHER}: 9 passed in 0.52s" in other


def test_close_cycles_keeps_the_preflight_in_the_note(repo: Path):
    setup(repo, {PROC: (RECORD, MODULE, False)})
    report = report_text(
        PROC, RECORD, preflight="already assigns `pytestmark` at line 34"
    )
    closed, refused, _ = close(repo, report)
    assert refused == [] and closed == [PROC]
    assert "preflight findings recorded in Assumptions" in archived(repo, PROC)


def test_close_cycles_records_a_citation_the_module_carries(repo: Path):
    setup(repo, {PROC: (RECORD, MODULE, True)})
    doc = repo / PROC
    doc.write_text(
        doc.read_text(encoding="utf-8").replace(
            "### Procedure\n1. Add the marker.",
            f"### Procedure\n1. Add the marker.\n{CITATION_STEP}",
        ),
        encoding="utf-8",
    )
    closed, refused, _ = close(repo, report_text(PROC, RECORD))
    assert refused == [] and closed == [PROC]
    assert "citation clause `REQ-003` at line 1" in archived(repo, PROC)


def test_close_cycles_refuses_a_citation_step_the_module_does_not_carry(repo: Path):
    setup(repo, {PROC: (RECORD, MODULE, False)})
    doc = repo / PROC
    doc.write_text(
        doc.read_text(encoding="utf-8").replace(
            "1. Add the marker.", f"1. Add the marker.\n{CITATION_STEP}"
        ),
        encoding="utf-8",
    )
    closed, refused, _ = close(repo, report_text(PROC, RECORD))
    assert closed == []
    assert "no accepted citation" in refused[0]
    assert (repo / PROC).is_file()


def test_close_cycles_refuses_a_cycle_that_did_not_complete(repo: Path):
    setup(repo, {PROC: (RECORD, MODULE, False)})
    report = report_text(PROC, RECORD).replace(
        "  apply: written", "  apply: refused: already assigns `pytestmark`"
    )
    closed, refused, _ = close(repo, report)
    assert closed == []
    assert refused and refused[0].startswith(PROC)
    # The procedure stays open, with the note the batch would have written.
    assert "Plan Phase 4" in (repo / PROC).read_text(encoding="utf-8")


def test_close_cycles_refuses_a_procedure_whose_record_changed_after_the_cycle(
    repo: Path,
):
    setup(repo, {PROC: (RECORD, MODULE, False)})
    changed = RECORD.replace('"add_import": false', '"add_import": true')
    doc = repo / PROC
    doc.write_text(
        doc.read_text(encoding="utf-8").replace(RECORD, changed), encoding="utf-8"
    )
    closed, refused, _ = close(repo, report_text(PROC, RECORD))
    assert closed == []
    assert "record line is no longer the record the cycle reported" in refused[0]


def test_close_cycles_dry_run_writes_nothing(repo: Path):
    setup(repo, {PROC: (RECORD, MODULE, False)})
    closed, refused, lines = close(repo, report_text(PROC, RECORD), dry_run=True)
    assert closed == [PROC] and refused == []
    assert any("[dry-run]" in line for line in lines)
    assert (repo / PROC).is_file()
    assert not (repo / "implementations/done" / Path(PROC).name).exists()


def test_close_cycles_marks_the_plan_row_and_the_step(repo: Path):
    setup(repo, {PROC: (RECORD, MODULE, False)})
    closed, _, lines = close(repo, report_text(PROC, RECORD))
    assert closed == [PROC]
    plan = (repo / PLAN_REL).read_text(encoding="utf-8")
    row = next(line for line in plan.splitlines() if PROC in line)
    assert COMPLETED_STATUS in row
    assert "[dry-run]" not in "\n".join(lines)
    step_rows = parse_execution_status_rows(plan)
    assert step_rows and step_rows[0]["Status"] == COMPLETED_STATUS
    assert step_rows[0]["Completed"] == STAMP


def test_close_cycles_leaves_a_step_unmarked_when_a_cited_target_is_open(repo: Path):
    setup(
        repo, {PROC: (RECORD, MODULE, False), OTHER_PROC: (OTHER_RECORD, OTHER, False)}
    )
    # Only the first procedure's cycle ran, so the second target has no archived procedure.
    _, _, lines = close(repo, report_text(PROC, RECORD))
    joined = "\n".join(lines)
    assert "left unchanged" in joined
    assert OTHER in joined
