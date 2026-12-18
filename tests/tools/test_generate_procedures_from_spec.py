"""tests/tools/test_generate_procedures_from_spec.py
Unit tests for tools/generate_procedures_from_spec.py.

Each test builds a throwaway repository root under `tmp_path` with a Plan of two
`Implementation Target Files` rows and passes it with `--root`; the tool builds its
output paths under `<root>/implementations`. The post-write checkers are stubbed
through `run_checker`: the real checkers resolve paths against the repository root.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools.generate_procedures_from_spec as gps
from tools._workitem_fields import release_unit
from tools.append_plan_work_items import (
    DocInfo,
    _phase_findings,
    parse_phase_citations,
    parse_release_units,
)
from tools.check_workitem_traceability import (
    WorkItemDocument,
    extract_related_target_files_list,
    find_target_file_mismatches,
)

PLAN_NAME = "20261211-000000_demo_plan.md"
ISSUE = "issues/20261211-000000_demo_issue.md"
PATHS = ("tests/tools/test_demo.py", "tools/demo.py")
STAMP = "20261211-123456"
MARKER = f"<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: {STAMP} -->"

_BODY = """## Goal
Do the thing for {path}.

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`
- **Source issue**: {{issue}}
- **Source requirement**: N/A: none
- **Source plan**: {{plan}}
- **Source implementation procedure**: N/A: none
- **Generated at**: {{stamp}}
- **Related target files**: `{{path}}`
"""


def _plan_text(marker: bool = True) -> str:
    rows = "\n".join(
        f"| `{p}` | change | reason | `REQ-001` | evidence | tests | ok |"
        for p in PATHS
    )
    text = (
        "# Plan\n\n## Implementation Target Files\n**Freeze status**: Frozen\n\n"
        "| File Path | Change Responsibility | Reason for Modification | "
        "Related Requirement / Acceptance Criterion | Repository Evidence | "
        "Related Tests | Validation Status |\n|---|---|---|---|---|---|---|\n"
        f"{rows}\n\n## Traceability\n- **Source issue**: {ISSUE}\n"
    )
    return text + (f"\n{MARKER}\n" if marker else "")


def _spec(*blocks: tuple[str, str]) -> str:
    return "\n".join(
        f"<!-- procedure: {seq} {path} -->\n" + _BODY.format(path=path)
        for seq, path in blocks
    )


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "plans").mkdir()
    (tmp_path / "implementations").mkdir()
    (tmp_path / "plans" / PLAN_NAME).write_text(_plan_text(), encoding="utf-8")
    monkeypatch.setattr(gps, "run_checker", lambda *a, **k: (0, "No findings.", ""))
    return tmp_path


def _run(root: Path, spec: str, *extra: str) -> int:
    spec_file = root / "spec.md"
    spec_file.write_text(spec, encoding="utf-8")
    plan = root / "plans" / PLAN_NAME
    return gps.main([str(spec_file), "--plan", str(plan), "--root", str(root), *extra])


def _written(root: Path) -> list[str]:
    return sorted(p.name for p in (root / "implementations").glob("*.md"))


def test_writes_one_document_per_block_with_the_pass_timestamp(root: Path) -> None:
    assert _run(root, _spec(("01", PATHS[0]), ("02", PATHS[1]))) == 0
    assert _written(root) == [
        f"{STAMP}_01_tests_tools_test_demo.py.md",
        f"{STAMP}_02_tools_demo.py.md",
    ]


def test_traceability_fields_come_from_the_plan(root: Path) -> None:
    assert _run(root, _spec(("02", PATHS[1]))) == 0
    text = (root / "implementations" / f"{STAMP}_02_tools_demo.py.md").read_text(
        encoding="utf-8"
    )
    assert f"- **Source plan**: plans/{PLAN_NAME}\n" in text
    assert f"- **Source issue**: {ISSUE}\n" in text
    assert f"- **Generated at**: {STAMP}\n" in text
    assert f"- **Related target files**: `{PATHS[1]}`\n" in text
    assert "Do the thing for tools/demo.py." in text
    assert "- **Requirement ID**: `REQ-001`\n" in text


@pytest.mark.parametrize(
    "blocks",
    [
        (("09", PATHS[0]),),
        (("01", PATHS[1]),),
        (("01", PATHS[0]), ("01", PATHS[0])),
    ],
    ids=["unknown-seq", "path-not-equal-to-row", "duplicate-seq"],
)
def test_unknown_seq_or_path_is_refused_and_nothing_is_written(
    root: Path, blocks: tuple[tuple[str, str], ...]
) -> None:
    plan = root / "plans" / PLAN_NAME
    plan_before = plan.read_text(encoding="utf-8")
    assert _run(root, _spec(*blocks)) == 2
    assert _written(root) == []
    assert plan.read_text(encoding="utf-8") == plan_before


def test_existing_output_path_is_refused(root: Path) -> None:
    existing = root / "implementations" / f"{STAMP}_02_tools_demo.py.md"
    existing.write_text("keep", encoding="utf-8")
    assert _run(root, _spec(("01", PATHS[0]), ("02", PATHS[1]))) == 2
    assert _written(root) == [existing.name]
    assert existing.read_text(encoding="utf-8") == "keep"


def test_dry_run_writes_nothing(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    plan = root / "plans" / PLAN_NAME
    plan.write_text(_plan_text(marker=False), encoding="utf-8")
    before = plan.read_text(encoding="utf-8")
    assert _run(root, _spec(("01", PATHS[0])), "--dry-run") == 0
    assert _written(root) == []
    assert plan.read_text(encoding="utf-8") == before
    assert "_01_tests_tools_test_demo.py.md" in capsys.readouterr().out


def test_checker_findings_give_exit_1(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(gps, "run_checker", lambda *a, **k: (1, "a finding", ""))
    assert _run(root, _spec(("01", PATHS[0]))) == 1
    assert _written(root) == [f"{STAMP}_01_tests_tools_test_demo.py.md"]
    assert "a finding" in capsys.readouterr().out


COMPANIONS = ("tests/tools/test_demo.py", "tests/tools/test_demo_extra.py")


def _with_companions(path: str, companions: tuple[str, ...]) -> str:
    """`_BODY` plus a `### Target file` heading and a `### Companion test files` section."""
    section = "".join(
        f"- `{c}`\n  - Procedure: p\n  - Validation: v\n" for c in companions
    )
    inserted = (
        f"## Implementation\n### Target file\n`{path}`\n\n"
        f"### Companion test files\n{section}\n## Traceability"
    )
    return _BODY.format(path=path).replace("## Traceability", inserted, 1)


def _render(body: str, path: str) -> str:
    block = gps.Block("02", path, body)
    return gps.render_document(block, f"plans/{PLAN_NAME}", ISSUE, STAMP)


@pytest.mark.parametrize(
    "companions", [COMPANIONS, COMPANIONS[:1]], ids=["two-companions", "one-companion"]
)
def test_related_target_files_lists_the_target_then_each_companion(
    companions: tuple[str, ...],
) -> None:
    text = _render(_with_companions(PATHS[1], companions), PATHS[1])
    listed = ", ".join(f"`{p}`" for p in (PATHS[1], *companions))
    assert f"- **Related target files**: {listed}\n" in text
    assert extract_related_target_files_list(text) == [PATHS[1], *companions]


def test_block_without_companions_keeps_the_single_path_value() -> None:
    body = _BODY.format(path=PATHS[1])
    expected = (
        body.replace("{issue}", ISSUE)
        .replace("{plan}", f"plans/{PLAN_NAME}")
        .replace("{stamp}", STAMP)
        .replace("`{path}`", f"`{PATHS[1]}`")
    )
    assert _render(body, PATHS[1]) == expected


def test_generated_companion_document_passes_the_traceability_check() -> None:
    text = _render(_with_companions(PATHS[1], COMPANIONS), PATHS[1])
    doc = WorkItemDocument(
        path=Path("x.md"),
        rel_path="implementations/x.md",
        kind="implementation",
        is_done=False,
        text=text,
        traceability_found=True,
    )
    assert find_target_file_mismatches([doc]) == []


def test_written_document_lists_the_companions(root: Path) -> None:
    spec = f"<!-- procedure: 02 {PATHS[1]} -->\n" + _with_companions(
        PATHS[1], COMPANIONS
    )
    assert _run(root, spec) == 0
    text = (root / "implementations" / f"{STAMP}_02_tools_demo.py.md").read_text(
        encoding="utf-8"
    )
    assert extract_related_target_files_list(text) == [PATHS[1], *COMPANIONS]


# ── Release unit set from the Plan ───────────────────────────────────────────

_NA_LINE = "**Release unit**: N/A: not part of a release unit"
_STEPS = (
    "## Implementation steps\n"
    "1. **Phase 1: code**\n   - [ ] change `tools/demo.py`\n"
    "2. **Phase 2: tests**\n   - [ ] change `tests/tools/test_demo.py`\n"
    "3. **Phase 3: again**\n   - [ ] change `tools/demo.py`\n\n"
)


def _unit_plan(*units: tuple[str, str], steps: bool = True) -> str:
    """A Plan with `### Release units` entries `(name, phases)`."""
    block = "### Release units\n" + "".join(
        f"**Unit**: {name} | **Phases**: {phases} | **Reason**: r\n"
        for name, phases in units
    )
    text = _plan_text()
    marker = "## Traceability\n"
    middle = (_STEPS if steps else "") + (block + "\n" if units else "")
    return text.replace(marker, middle + marker, 1)


def _unit_spec(line: str, *paths: tuple[str, str]) -> str:
    body = _BODY.replace("## Traceability", f"## Scope\n{line}\n\n## Traceability")
    return "\n".join(
        f"<!-- procedure: {seq} {path} -->\n" + body.format(path=path)
        for seq, path in paths
    )


def _generate_with(
    root: Path, plan: str, spec: str, capsys: pytest.CaptureFixture[str]
) -> tuple[int, str]:
    (root / "plans" / PLAN_NAME).write_text(plan, encoding="utf-8")
    code = _run(root, spec)
    return code, capsys.readouterr().err


def _document(root: Path, name: str) -> str:
    return (root / "implementations" / name).read_text(encoding="utf-8")


def test_release_unit_is_filled_from_the_plan(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _unit_plan(("alpha", "1, 2"))
    code, _ = _generate_with(root, plan, _unit_spec(_NA_LINE, ("02", PATHS[1])), capsys)
    assert code == 0
    text = _document(root, f"{STAMP}_02_tools_demo.py.md")
    assert "**Release unit**: alpha\n" in text
    assert _NA_LINE not in text


def test_matching_unit_name_is_kept(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _unit_plan(("alpha", "1, 2"))
    spec = _unit_spec("**Release unit**: alpha", ("02", PATHS[1]))
    assert _generate_with(root, plan, spec, capsys)[0] == 0
    assert "**Release unit**: alpha\n" in _document(
        root, f"{STAMP}_02_tools_demo.py.md"
    )


@pytest.mark.parametrize(
    ("plan_units", "line", "needle"),
    [
        ((("alpha", "1"),), "**Release unit**: ghost", "ghost"),
        ((("alpha", "1"), ("beta", "2")), "**Release unit**: beta", "beta"),
        ((("beta", "2"),), "**Release unit**: beta", "beta"),
    ],
    ids=["undeclared", "unit-does-not-cite-the-row", "row-outside-every-unit"],
)
def test_conflicting_unit_is_refused_before_any_write(
    root: Path,
    capsys: pytest.CaptureFixture[str],
    plan_units: tuple[tuple[str, str], ...],
    line: str,
    needle: str,
) -> None:
    plan = _unit_plan(*plan_units)
    code, err = _generate_with(root, plan, _unit_spec(line, ("02", PATHS[1])), capsys)
    assert code == 2
    assert needle in err
    assert PATHS[1] in err
    assert _written(root) == []


def test_ambiguous_row_with_na_lists_the_candidates_and_a_name_resolves_it(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _unit_plan(("alpha", "1"), ("gamma", "3"))
    code, err = _generate_with(
        root, plan, _unit_spec(_NA_LINE, ("02", PATHS[1])), capsys
    )
    assert code == 2
    assert "alpha" in err
    assert "gamma" in err
    assert _written(root) == []
    named = _unit_spec("**Release unit**: gamma", ("02", PATHS[1]))
    assert _run(root, named) == 0
    assert "**Release unit**: gamma\n" in _document(
        root, f"{STAMP}_02_tools_demo.py.md"
    )


def test_row_outside_every_unit_keeps_na(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _unit_plan(("beta", "2"))
    code, _ = _generate_with(root, plan, _unit_spec(_NA_LINE, ("02", PATHS[1])), capsys)
    assert code == 0
    assert _NA_LINE in _document(root, f"{STAMP}_02_tools_demo.py.md")


def test_plan_without_units_gives_the_unchanged_document(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for plan in (_plan_text(), _unit_plan(steps=False)):
        (root / "plans" / PLAN_NAME).write_text(plan, encoding="utf-8")
        assert _run(root, _unit_spec(_NA_LINE, ("02", PATHS[1]))) == 0
        text = _document(root, f"{STAMP}_02_tools_demo.py.md")
        assert _NA_LINE in text
        (root / "implementations" / f"{STAMP}_02_tools_demo.py.md").unlink()


def test_plan_with_units_but_no_steps_section_is_an_error_not_a_traceback(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _unit_plan(("alpha", "1"), steps=False)
    code, err = _generate_with(
        root, plan, _unit_spec(_NA_LINE, ("02", PATHS[1])), capsys
    )
    assert code == 2
    assert "Implementation steps" in err
    assert _written(root) == []


def test_generated_documents_pass_the_release_unit_rule_of_the_appender(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _unit_plan(("alpha", "1, 2"))
    spec = _unit_spec(_NA_LINE, ("01", PATHS[0]), ("02", PATHS[1]))
    assert _generate_with(root, plan, spec, capsys)[0] == 0
    units = parse_release_units(plan)
    phases = parse_phase_citations(plan)
    for seq, path in (("01", PATHS[0]), ("02", PATHS[1])):
        name = f"{STAMP}_{seq}_{path.replace('/', '_')}.md"
        doc: DocInfo = {
            "name": name,
            "target": path,
            "companions": [],
            "statuses": ["Pending"],
            "unit": release_unit(_document(root, name)),
        }
        assert _phase_findings(doc, phases[path], units) == []
