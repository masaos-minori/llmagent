"""Tests for the issue header findings and their wiring in the structure checker.

Covers `find_issue_header_findings` in tools/_workitem_leftover_rules.py
(`first-line-not-heading`, `generated-at-invalid`) and its use by
tools/check_workitem_structure.py for non-archived issues only. The checker reads
``ROOT_DIR`` to locate templates, so the wiring tests point it at ``tmp_path`` and
install copies of the real templates there; nothing is written into the repository.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tools import check_workitem_structure as cwis
from tools._workitem_leftover_rules import find_issue_header_findings

_SRC_ROOT = Path(__file__).resolve().parent.parent.parent
_TEMPLATE_NAMES = (
    "issue.md",
    "plan.md",
    "implementation-procedure.md",
    "unknowns-issue.md",
    "risks-issue.md",
)
_HEADER_CATEGORIES = {"first-line-not-heading", "generated-at-invalid"}
_GOOD_NAME = "20260104-000000_demo_issue.md"


def _issue(first: str = "# Title", value: str | None = "20260104-000000") -> str:
    lines = [first, "", "## Traceability"]
    if value is not None:
        lines.append(f"- **Generated at**: {value}")
    return "\n".join(lines) + "\n"


def _write(root: Path, rel: str, text: str) -> Path:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def _install_templates(root: Path) -> None:
    for name in _TEMPLATE_NAMES:
        _write(
            root,
            f"templates/{name}",
            (_SRC_ROOT / "templates" / name).read_text(encoding="utf-8"),
        )


def _header(findings: list[dict[str, str]]) -> list[dict[str, str]]:
    return [f for f in findings if f["category"] in _HEADER_CATEGORIES]


def test_valid_header_has_no_finding(tmp_path: Path) -> None:
    doc = _write(tmp_path, f"issues/{_GOOD_NAME}", _issue())
    assert find_issue_header_findings(doc, tmp_path) == []


def test_value_that_is_not_a_timestamp_is_reported(tmp_path: Path) -> None:
    doc = _write(tmp_path, f"issues/{_GOOD_NAME}", _issue(value="PLACEHOLDER"))
    findings = find_issue_header_findings(doc, tmp_path)
    assert [f["category"] for f in findings] == ["generated-at-invalid"]
    assert "PLACEHOLDER" in findings[0]["detail"]
    assert findings[0]["file"] == f"issues/{_GOOD_NAME}"


def test_value_differing_from_the_filename_timestamp_is_reported(
    tmp_path: Path,
) -> None:
    doc = _write(tmp_path, f"issues/{_GOOD_NAME}", _issue(value="20260104-000009"))
    findings = find_issue_header_findings(doc, tmp_path)
    assert [f["category"] for f in findings] == ["generated-at-invalid"]
    assert "differs from the filename timestamp" in findings[0]["detail"]


def test_filename_without_timestamp_checks_the_value_format_only(
    tmp_path: Path,
) -> None:
    good = _write(tmp_path, "issues/issue.md", _issue(value="20261117-000000"))
    assert find_issue_header_findings(good, tmp_path) == []
    bad = _write(tmp_path, "issues/other.md", _issue(value="soon"))
    assert [f["category"] for f in find_issue_header_findings(bad, tmp_path)] == [
        "generated-at-invalid"
    ]


def test_first_line_that_is_not_a_heading_is_reported(tmp_path: Path) -> None:
    doc = _write(tmp_path, f"issues/{_GOOD_NAME}", _issue(first="## Priority"))
    findings = find_issue_header_findings(doc, tmp_path)
    assert [f["category"] for f in findings] == ["first-line-not-heading"]
    assert "## Priority" in findings[0]["detail"]


def test_document_without_the_bold_bullet_is_not_reported_for_generated_at(
    tmp_path: Path,
) -> None:
    text = "# Unknowns\n\n- Generated at: whenever\n"
    doc = _write(tmp_path, f"issues/{_GOOD_NAME}", text)
    assert find_issue_header_findings(doc, tmp_path) == []


def test_both_findings_are_reported_together(tmp_path: Path) -> None:
    doc = _write(
        tmp_path, f"issues/{_GOOD_NAME}", _issue(first="Generated at: x", value="n/a")
    )
    categories = [f["category"] for f in find_issue_header_findings(doc, tmp_path)]
    assert categories == ["first-line-not-heading", "generated-at-invalid"]


@pytest.fixture
def issue_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    _install_templates(tmp_path)
    monkeypatch.setattr(cwis, "ROOT_DIR", tmp_path)
    return tmp_path


def test_single_file_run_reports_active_issue_but_not_archived_one(
    issue_root: Path,
) -> None:
    bad = _issue(first="## Priority", value="PLACEHOLDER")
    active = _write(issue_root, f"issues/{_GOOD_NAME}", bad)
    archived = _write(issue_root, f"issues/done/{_GOOD_NAME}", bad)
    assert {
        f["category"] for f in _header(cwis.collect_single_file_findings(active))
    } == (_HEADER_CATEGORIES)
    assert _header(cwis.collect_single_file_findings(archived)) == []


def test_directory_scan_reports_only_the_active_issue(issue_root: Path) -> None:
    bad = _issue(value="PLACEHOLDER")
    _write(issue_root, f"issues/{_GOOD_NAME}", bad)
    _write(issue_root, "issues/done/20260104-000001_old_issue.md", bad)
    findings = _header(cwis.collect_findings({"issue"}, include_done=True))
    assert [f["file"] for f in findings] == [f"issues/{_GOOD_NAME}"]
