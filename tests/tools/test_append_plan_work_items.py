"""tests/tools/test_append_plan_work_items.py
Tests for tools/append_plan_work_items.py.

The tool maps each procedure document of a pass to the `Implementation steps` entry that
names its target file. `IMPL_DIR` is a module constant, so each test points it at an isolated
`tmp_path` batch directory, and `main()` reads `sys.argv`, so the tests call it through a
patched argv with the pass prefix and the plan path.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

import tools.append_plan_work_items as tool
from tools._workitem_items_table import HEADING

TIMESTAMP = "20261121-120000"
PLACEHOLDER = "| — | — | — | — | — | — |"

PLAN_TEMPLATE = """# Plan

## Implementation Target Files

| File Path | Type | Row | Phase | Notes | Test | Companion |
|---|---|---|---|---|---|---|
{target_rows}

## Implementation steps

1. **Phase 1: Decision gate**
   - [ ] Record the approval record (`docs/a.md`).

2. **Phase 2: Contract**
   - [ ] Create the vocabulary (`scripts/b.py`).

3. **Phase 3: Tests**
   - [ ] Cover the row (`tests/c.py`).
4. **Phase 4: Skill**
   - [ ] Edit the skill (`skills/d/workflow.md`).

### Release units
{units}

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---|---|---|---|---|---|
{rows}

## Traceability

- **Source issue**: issues/{marker}.md
"""


NO_UNIT = "N/A: no release unit"


def _plan(
    tmp_path: Path,
    target_rows: str = "",
    rows: str = PLACEHOLDER,
    marker: str = "plan",
    units: str = NO_UNIT,
) -> Path:
    plan = tmp_path / "plans" / "plan.md"
    plan.parent.mkdir(parents=True, exist_ok=True)
    plan.write_text(
        PLAN_TEMPLATE.format(
            target_rows=target_rows, rows=rows, marker=marker, units=units
        ),
        encoding="utf-8",
    )
    return plan


def _target_row(path: str) -> str:
    return f"| `{path}` | code | 1 | 1 | — | — | — |"


def _doc(
    batch: Path,
    name: str,
    target: str,
    unit: str = "N/A: not part of a release unit",
    source_plan: str | None = None,
    companions: tuple[str, ...] = (),
) -> Path:
    doc = batch / name
    source = f"- **Source plan**: {source_plan}\n\n" if source_plan else ""
    comp_block = "\n".join(f"- `{c}`" for c in companions) or "- none"
    doc.write_text(
        f"**Release unit**: {unit}\n\n{source}"
        "### Target file\n"
        f"`{target}`\n\n"
        "### Companion test files\n\n"
        f"{comp_block}\n\n"
        "### Execution Status\n"
        "| Step | Description | Status | Started | Completed | Notes |\n"
        "|------|-------------|--------|---------|-----------|-------|\n"
        "| 1 | Do the work | Pending | — | — | — |\n",
        encoding="utf-8",
    )
    return doc


@pytest.fixture
def batch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "implementations"
    directory.mkdir()
    monkeypatch.setattr(tool, "IMPL_DIR", directory)
    return directory


def _run(
    monkeypatch: pytest.MonkeyPatch, plan: Path, extra: list[str] | None = None
) -> int:
    argv = ["append_plan_work_items.py", TIMESTAMP, str(plan)] + (extra or [])
    monkeypatch.setattr(sys, "argv", argv)
    return tool.main()


def _rows(plan: Path) -> list[list[str]]:
    """Return the plan's Work Items Created rows, excluding the placeholder row."""
    lines = plan.read_text(encoding="utf-8").splitlines()
    start = lines.index(HEADING)
    rows: list[list[str]] = []
    for line in lines[start + 1 :]:
        if line.startswith("| Item ID") or line.startswith("|---"):
            continue
        if line.startswith("| ") and line != PLACEHOLDER:
            rows.append([c.strip() for c in line.strip("|").split("|")])
    return rows


def test_appends_one_row_per_document_of_the_pass(
    batch: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = _plan(
        tmp_path,
        "\n".join(_target_row(p) for p in ("docs/a.md", "scripts/b.py", "tests/c.py")),
    )
    _doc(batch, f"{TIMESTAMP}_01_docs_a.md.md", "docs/a.md")
    _doc(batch, f"{TIMESTAMP}_02_scripts_b.py.md", "scripts/b.py")
    _doc(batch, f"{TIMESTAMP}_03_tests_c.py.md", "tests/c.py")

    assert _run(monkeypatch, plan) == 0
    rows = _rows(plan)
    assert [row[1] for row in rows] == ["1", "2", "3"]
    assert all(row[2] == "Procedure" and row[3] == "Pending" for row in rows)
    assert rows[0][0] == f"implementations/{TIMESTAMP}_01_docs_a.md.md"


def test_a_resumed_pass_does_not_add_the_rows_again(
    batch: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = _plan(tmp_path, _target_row("docs/a.md"))
    _doc(batch, f"{TIMESTAMP}_01_docs_a.md.md", "docs/a.md")

    assert _run(monkeypatch, plan) == 0
    first = _rows(plan)
    # A resumed pass finds every Item ID already present and changes nothing.
    assert _run(monkeypatch, plan) == 0
    assert _rows(plan) == first


def test_a_document_whose_target_is_not_a_plan_row_is_a_finding(
    batch: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = _plan(tmp_path, _target_row("docs/a.md"))
    _doc(batch, f"{TIMESTAMP}_01_docs_a.md.md", "docs/a.md")
    _doc(batch, f"{TIMESTAMP}_02_docs_x.md.md", "docs/x.md")

    assert _run(monkeypatch, plan) == 1
    assert _rows(plan) == []


def test_an_uncovered_row_is_reported_and_stops_the_write(
    batch: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = _plan(tmp_path, _target_row("docs/q.md"))
    before = plan.read_text(encoding="utf-8")

    assert _run(monkeypatch, plan) == 1
    assert plan.read_text(encoding="utf-8") == before


def test_a_plan_without_the_work_items_placeholder_gets_the_rows_appended(
    batch: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = _plan(tmp_path, _target_row("docs/a.md"), rows="| 1 | — | — | — | — | — |")
    _doc(batch, f"{TIMESTAMP}_01_docs_a.md.md", "docs/a.md")

    assert _run(monkeypatch, plan) == 0
    assert [row[0] for row in _rows(plan)] == [
        "1",
        f"implementations/{TIMESTAMP}_01_docs_a.md.md",
    ]


def test_a_malformed_work_items_row_stops_the_write(
    batch: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = _plan(tmp_path, _target_row("docs/a.md"), rows="| 1 | — |")
    _doc(batch, f"{TIMESTAMP}_01_docs_a.md.md", "docs/a.md")
    before = plan.read_text(encoding="utf-8")

    with pytest.raises(SystemExit):
        _run(monkeypatch, plan)
    assert plan.read_text(encoding="utf-8") == before


def test_dry_run_prints_the_rows_and_writes_nothing(
    batch: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = _plan(tmp_path, _target_row("docs/a.md"))
    _doc(batch, f"{TIMESTAMP}_01_docs_a.md.md", "docs/a.md")
    before = plan.read_text(encoding="utf-8")

    assert _run(monkeypatch, plan, ["--dry-run"]) == 0
    assert plan.read_text(encoding="utf-8") == before


UNITS = "**Unit**: pair | **Phases**: 1, 2 | **Reason**: land together"


def test_a_named_declared_unit_that_cites_the_row_passes(
    batch: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = _plan(tmp_path, _target_row("docs/a.md"), units=UNITS)
    _doc(batch, f"{TIMESTAMP}_01_docs_a.md.md", "docs/a.md", unit="pair")

    assert _run(monkeypatch, plan, ["--dry-run"]) == 0


def test_a_unit_that_the_plan_does_not_declare_is_a_finding(
    batch: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    plan = _plan(tmp_path, _target_row("docs/a.md"), units=UNITS)
    _doc(batch, f"{TIMESTAMP}_01_docs_a.md.md", "docs/a.md", unit="other")

    assert _run(monkeypatch, plan, ["--dry-run"]) == 1
    assert "not declared in Release units" in capsys.readouterr().out


def test_a_unit_whose_phases_do_not_cite_the_row_is_a_finding(
    batch: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    plan = _plan(tmp_path, _target_row("tests/c.py"), units=UNITS)
    _doc(batch, f"{TIMESTAMP}_01_tests_c.py.md", "tests/c.py", unit="pair")

    assert _run(monkeypatch, plan, ["--dry-run"]) == 1
    assert "the plan cites the row in [3]" in capsys.readouterr().out


def test_na_with_a_row_phase_inside_a_unit_is_a_finding(
    batch: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    plan = _plan(tmp_path, _target_row("docs/a.md"), units=UNITS)
    _doc(batch, f"{TIMESTAMP}_01_docs_a.md.md", "docs/a.md")

    assert _run(monkeypatch, plan, ["--dry-run"]) == 1
    assert (
        "Release unit is N/A but Phase 1 belongs to unit pair"
        in capsys.readouterr().out
    )


def test_a_row_outside_the_listed_directories_gets_its_phase(
    batch: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    plan = _plan(tmp_path, _target_row("skills/d/workflow.md"))
    _doc(batch, f"{TIMESTAMP}_01_skills_d_workflow.md.md", "skills/d/workflow.md")

    assert _run(monkeypatch, plan, ["--dry-run"]) == 0
    assert "| 4 | Procedure | Pending |" in capsys.readouterr().out


def test_a_row_covered_by_an_archived_document_of_the_same_plan_is_skipped(
    batch: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = _plan(
        tmp_path, "\n".join(_target_row(p) for p in ("docs/a.md", "scripts/b.py"))
    )
    _doc(batch, f"{TIMESTAMP}_02_scripts_b.py.md", "scripts/b.py")
    done = batch / "done"
    done.mkdir()
    _doc(
        done,
        "20261101-000000_01_docs_a.md.md",
        "docs/a.md",
        source_plan="plans/done/plan.md",
    )

    assert _run(monkeypatch, plan, ["--dry-run"]) == 0


def test_a_row_covered_only_by_another_plans_document_is_a_finding(
    batch: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = _plan(tmp_path, _target_row("docs/a.md"))
    _doc(
        batch, "20261101-000000_01_docs_a.md.md", "docs/a.md", source_plan="plans/x.md"
    )

    assert _run(monkeypatch, plan, ["--dry-run"]) == 1


def test_phase_citations_read_the_capitalized_steps_heading() -> None:
    """Older Plans spell the heading `## Implementation Steps`; it reads like `steps`."""
    plan = "## Implementation Steps\n1. **Phase 1**\n   Edit `tools/a.py` and `tools/b.py`.\n"
    assert tool.parse_phase_citations(plan) == {"tools/a.py": [1], "tools/b.py": [1]}


def test_a_plan_without_the_steps_section_still_exits_with_a_reason() -> None:
    with pytest.raises(SystemExit, match="plan has no ## Implementation steps"):
        tool.parse_phase_citations("## Goal\nx\n")


def test_a_document_covering_two_companion_test_rows_passes(
    batch: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """SKILL.md allows one code document to cover every qualifying companion row."""
    plan = _plan(
        tmp_path,
        "\n".join(_target_row(p) for p in ("scripts/b.py", "tests/c.py", "tests/e.py")),
    )
    _doc(
        batch,
        f"{TIMESTAMP}_01_scripts_b.py.md",
        "scripts/b.py",
        companions=("tests/c.py", "tests/e.py"),
    )

    assert _run(monkeypatch, plan) == 0
    rows = _rows(plan)
    assert len(rows) == 1
    assert rows[0][0] == f"implementations/{TIMESTAMP}_01_scripts_b.py.md"


def test_a_companion_listed_by_two_documents_is_a_finding(
    batch: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = _plan(
        tmp_path,
        "\n".join(
            _target_row(p)
            for p in ("scripts/b.py", "tests/c.py", "skills/d/workflow.md")
        ),
    )
    _doc(
        batch,
        f"{TIMESTAMP}_01_scripts_b.py.md",
        "scripts/b.py",
        companions=("tests/c.py",),
    )
    _doc(
        batch,
        f"{TIMESTAMP}_03_skills_d_workflow.md.md",
        "skills/d/workflow.md",
        companions=("tests/c.py",),
    )
    before = plan.read_text(encoding="utf-8")

    assert _run(monkeypatch, plan) == 1
    assert plan.read_text(encoding="utf-8") == before
