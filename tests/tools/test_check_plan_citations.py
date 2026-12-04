"""tests/tools/test_check_plan_citations.py

Tests for tools/check_plan_citations.py: printed citations, deduplication, the
finding codes (missing file, line past EOF), `--root` resolution, and the exit
codes (0 pass, 1 findings, 2 usage or environment error).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tools import check_plan_citations as cpc


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    src = tmp_path / "scripts"
    src.mkdir()
    (src / "a.py").write_text("line1\nline2\nline3\n", encoding="utf-8")
    return tmp_path


def _plan(root: Path, text: str) -> Path:
    plan = root / "plans" / "p.md"
    plan.parent.mkdir(exist_ok=True)
    plan.write_text(text, encoding="utf-8")
    return plan


def test_clean_citation_prints_lines_and_exits_0(
    root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _plan(root, "Claim: `scripts/a.py:2-3`")
    assert cpc.main([str(plan), "--root", str(root)]) == 0
    out = capsys.readouterr().out
    assert "  2: line2" in out
    assert "  3: line3" in out


def test_repeated_citation_prints_once(
    root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _plan(root, "`scripts/a.py:1` and `scripts/a.py:1`")
    assert cpc.main([str(plan), "--root", str(root)]) == 0
    assert capsys.readouterr().out.count("a.py:1-1") == 1


def test_missing_file_and_out_of_range_are_findings(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _plan(root, "`scripts/missing.py:1` `scripts/a.py:99`")
    assert cpc.main([str(plan), "--root", str(root)]) == 1
    out = capsys.readouterr().out
    assert "MISSING FILE: scripts/missing.py" in out
    assert "OUT OF RANGE: scripts/a.py:99" in out


def test_findings_exit_is_one_not_the_count(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _plan(
        root,
        "`scripts/m1.py:1` `scripts/m2.py:1` `scripts/m3.py:1` `scripts/a.py:99`",
    )
    assert cpc.main([str(plan), "--root", str(root)]) == 1
    assert capsys.readouterr().out.count("MISSING FILE") == 3


def test_no_arguments_exits_2() -> None:
    with pytest.raises(SystemExit) as excinfo:
        cpc.main([])
    assert excinfo.value.code == 2


def test_unreadable_plan_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cpc.main([str(tmp_path / "nope.md")]) == 2
    assert "ERROR" in capsys.readouterr().err


def test_cited_paths_resolve_against_root_not_cwd(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _plan(root, "`scripts/a.py:1`")
    monkeypatch.setattr(cpc, "REPO_ROOT", root)
    monkeypatch.chdir(root.parent)
    assert cpc.main([str(plan)]) == 0
    assert "  1: line1" in capsys.readouterr().out
