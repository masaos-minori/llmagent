"""tests/tools/test_check_plan_citations.py

Tests for tools/check_plan_citations.py: printed citations, deduplication, the
finding codes (missing file, start line past EOF, range end past EOF, and the
`.sh`, `.yml`, and `.txt` extensions), `--root` resolution, and the exit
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


def _cited_file(root: Path, rel: str, lines: int) -> None:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        "".join(f"row{n}\n" for n in range(1, lines + 1)), encoding="utf-8"
    )


@pytest.mark.parametrize("ext", ["sh", "yml", "txt"])
def test_new_extension_citation_in_range_exits_zero_ac1(
    root: Path, ext: str, capsys: pytest.CaptureFixture[str]
) -> None:
    _cited_file(root, f"deploy/x.{ext}", 2)
    plan = _plan(root, f"Claim: `deploy/x.{ext}:2`")
    assert cpc.main([str(plan), "--root", str(root)]) == 0
    out = capsys.readouterr().out
    assert f"--- deploy/x.{ext}:2-2 (2 lines total)" in out
    assert "  2: row2" in out


def test_sh_citation_out_of_range_is_a_finding_ac1(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _cited_file(root, "deploy/x.sh", 2)
    plan = _plan(root, "Claim: `deploy/x.sh:9`")
    assert cpc.main([str(plan), "--root", str(root)]) == 1
    assert "OUT OF RANGE: deploy/x.sh:9 (file has 2 lines)" in capsys.readouterr().out


def test_range_end_past_eof_is_a_finding_ac2(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _plan(root, "Claim: `scripts/a.py:1-4`")
    assert cpc.main([str(plan), "--root", str(root)]) == 1
    out = capsys.readouterr().out
    assert "PAST END: scripts/a.py:1-4 (file has 3 lines)" in out
    assert "  1: line1" not in out


def test_range_ending_at_eof_is_not_a_finding_ac2(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _plan(root, "Claim: `scripts/a.py:1-3`")
    assert cpc.main([str(plan), "--root", str(root)]) == 0
    assert "--- scripts/a.py:1-3 (3 lines total)" in capsys.readouterr().out


def test_start_past_eof_keeps_the_out_of_range_label_ac2(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _plan(root, "Claim: `scripts/a.py:4`")
    assert cpc.main([str(plan), "--root", str(root)]) == 1
    out = capsys.readouterr().out
    assert "OUT OF RANGE: scripts/a.py:4 (file has 3 lines)" in out
    assert "PAST END" not in out


def test_host_and_port_text_is_not_a_citation_ac2(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _plan(
        root, "Reach http://192.168.11.228 with port 8080 and `scripts/a.py:1`"
    )
    assert cpc.main([str(plan), "--root", str(root)]) == 0
    out = capsys.readouterr().out
    assert out.count("--- ") == 1
    assert "192.168" not in out
