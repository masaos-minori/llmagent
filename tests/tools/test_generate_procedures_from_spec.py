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
