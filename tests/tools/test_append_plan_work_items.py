"""tests/tools/test_append_plan_work_items.py

Tests for tools/append_plan_work_items.py: the citation pattern of `parse_phase_citations`,
including a repository-root target row such as `pyproject.toml` that has no directory separator,
and the release-unit finding that reads those citations. The Plans are synthetic.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tools import append_plan_work_items as apw
from tools.append_plan_work_items import DocInfo, _phase_findings, parse_phase_citations

PLAN_STEPS = (
    "## Implementation steps\n"
    "1. **Phase 1: code** (row 1)\n"
    "   - [ ] Change the module (`scripts/rag/ingestion/orchestrator.py`)\n"
    "2. **Phase 2: governance** (row 2)\n"
    "   - [ ] Reword the comment above `ignore` (`pyproject.toml`)\n"
    "3. **Phase 3: validation**\n"
    "   - [ ] Run `ruff check` and `diff-cover` (all rows, including `pyproject.toml`)\n"
)


def _doc(name: str, target: str) -> DocInfo:
    return {
        "name": name,
        "target": target,
        "companions": [],
        "statuses": ["Pending"],
        "unit": None,
    }


def test_a_directory_path_citation_maps_the_row_to_its_phase() -> None:
    cited = parse_phase_citations(PLAN_STEPS)
    assert cited["scripts/rag/ingestion/orchestrator.py"] == [1]


def test_a_repository_root_file_citation_maps_the_row_to_its_phase() -> None:
    cited = parse_phase_citations(PLAN_STEPS)
    assert cited["pyproject.toml"] == [2, 3]


@pytest.mark.parametrize("name", [".importlinter", ".git-blame-ignore-revs"])
def test_a_dot_leading_root_file_citation_maps_the_row_to_its_phase(name: str) -> None:
    plan = f"## Implementation steps\n1. **Phase 1: Edit**\n   - [ ] Edit `{name}`.\n"
    assert parse_phase_citations(plan)[name] == [1]


def test_a_backticked_token_that_is_not_a_file_path_is_not_a_citation() -> None:
    cited = parse_phase_citations(PLAN_STEPS)
    assert "diff-cover" not in cited
    assert "ignore" not in cited


def test_a_root_level_row_cited_by_a_phase_has_no_release_unit_finding() -> None:
    cited = parse_phase_citations(PLAN_STEPS)
    assert (
        _phase_findings(
            _doc("02_pyproject.toml.md", "pyproject.toml"), cited["pyproject.toml"], {}
        )
        == []
    )


def test_a_row_with_no_citation_still_reports_the_finding() -> None:
    cited = parse_phase_citations(PLAN_STEPS)
    assert _phase_findings(
        _doc("03_x.md", "docs/x.md"), cited.get("docs/x.md", []), {}
    ) == ["03_x.md: no phase cites this row"]


def _procedure(directory: Path, name: str, source: str | None) -> None:
    trace = f"- **Source plan**: {source}\n" if source else ""
    (directory / name).write_text(
        f"### Target file\n`tools/x.py`\n\n## Traceability\n{trace}", encoding="utf-8"
    )


def test_a_shared_prefix_yields_only_the_given_plans_documents(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(apw, "IMPL_DIR", tmp_path)
    _procedure(tmp_path, "20260901-120000_01_a.md", "plans/done/a.md")
    _procedure(tmp_path, "20260901-120000_02_b.md", "plans/b.md")
    docs = apw.parse_generated_docs("20260901-120000", Path("plans/a.md"))
    assert [d["name"] for d in docs.values()] == ["20260901-120000_01_a.md"]


def test_a_document_without_a_source_plan_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(apw, "IMPL_DIR", tmp_path)
    _procedure(tmp_path, "20260901-120000_01_a.md", None)
    with pytest.raises(SystemExit, match="no Source plan line"):
        apw.parse_generated_docs("20260901-120000", Path("plans/a.md"))
