"""Tests for tools/view_md_sections.py.

The tool resolves paths against ``REPO_ROOT``; tests that write files point it at an
isolated ``tmp_path``. The drift-guard tests run against the real instruction files
and fail when a heading the `issue-creator` skill reads by section is renamed.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tools import view_md_sections as vms

_DOC = (
    "# Title\n\n"
    "## Alpha\nalpha body\n\n"
    "### Alpha child\nchild body\n\n"
    "## Beta\nbeta body\n"
)

_DESIGN_HEADINGS = [
    "### Evidence labels",
    "### Confidence levels",
    "### No secrets in output",
    "### Avoid implementation-reference duplication",
    "### Docs content policy — remove",
]
_AI_EXECUTION_HEADINGS = [
    "## Sequential Target Processing (Base)",
    "## Repository Tool Usage",
]


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(vms, "REPO_ROOT", tmp_path)
    return tmp_path


def _run(
    repo: Path, text: str, *headings: str, name: str = "doc.md"
) -> tuple[int, str]:
    (repo / name).write_text(text, encoding="utf-8")
    argv = [name]
    for heading in headings:
        argv += ["--section", heading]
    return vms.main(argv), name


def test_sections_are_printed_verbatim_in_request_order(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _ = _run(repo, _DOC, "## Beta", "### Alpha child")
    out = capsys.readouterr().out
    assert code == 0
    assert out == "## Beta\nbeta body\n\n### Alpha child\nchild body\n"


def test_section_contains_its_deeper_headings_and_ends_at_the_next_peer(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _ = _run(repo, _DOC, "## Alpha")
    out = capsys.readouterr().out
    assert code == 0
    assert out == "## Alpha\nalpha body\n\n### Alpha child\nchild body\n"


def test_heading_like_line_inside_a_fence_does_not_end_a_section(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = "## Alpha\nintro\n```bash\n## not a heading\n```\nafter fence\n## Beta\nx\n"
    code, _ = _run(repo, text, "## Alpha")
    out = capsys.readouterr().out
    assert code == 0
    assert "## not a heading" in out
    assert "after fence" in out
    assert "## Beta" not in out


def test_missing_heading_prints_nothing_and_exits_1(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _ = _run(repo, _DOC, "## Alpha", "## Renamed")
    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert "heading not found: ## Renamed" in captured.err


def test_non_markdown_path_exits_2(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _ = _run(repo, _DOC, "## Alpha", name="doc.txt")
    assert code == 2
    assert "not a Markdown file" in capsys.readouterr().err


def test_path_outside_the_repository_exits_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    inner = tmp_path / "repo"
    inner.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text(_DOC, encoding="utf-8")
    monkeypatch.setattr(vms, "REPO_ROOT", inner)
    assert vms.main([str(outside), "--section", "## Alpha"]) == 2
    assert "outside the repository" in capsys.readouterr().err


def test_missing_file_exits_2(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert vms.main(["absent.md", "--section", "## Alpha"]) == 2
    assert "cannot read" in capsys.readouterr().err


def test_missing_section_option_is_a_usage_error() -> None:
    with pytest.raises(SystemExit) as raised:
        vms.main(["doc.md"])
    assert raised.value.code == 2


@pytest.mark.parametrize(
    ("path", "headings"),
    [
        ("skills/DESIGN.md", _DESIGN_HEADINGS),
        ("rules/ai-execution.md", _AI_EXECUTION_HEADINGS),
    ],
)
def test_issue_creator_headings_exist_in_the_real_files(
    path: str, headings: list[str]
) -> None:
    text = (vms.REPO_ROOT / path).read_text(encoding="utf-8")
    found, missing = vms.extract_sections(text.splitlines(), headings)
    assert missing == []
    assert all(len(section.splitlines()) > 1 for section in found)


@pytest.mark.parametrize(
    ("path", "headings"),
    [
        ("skills/DESIGN.md", _DESIGN_HEADINGS),
        ("rules/ai-execution.md", _AI_EXECUTION_HEADINGS),
    ],
)
def test_cli_prints_the_real_sections_and_exits_0(
    path: str, headings: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    argv = [path]
    for heading in headings:
        argv += ["--section", heading]
    assert vms.main(argv) == 0
    out = capsys.readouterr().out
    assert all(heading in out for heading in headings)
