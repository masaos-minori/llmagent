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


# ── --drift ───────────────────────────────────────────────────────────────────

_SOURCE = "\n".join(
    ["# header", ""]
    + [f"filler {n}" for n in range(3, 30)]
    + ["def target_fn():", "    return 1", ""]
    + [f"more {n}" for n in range(33, 60)]
)  # `target_fn` is at line 30


@pytest.fixture()
def drift_root(tmp_path: Path) -> Path:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "m.py").write_text(_SOURCE, encoding="utf-8")
    return tmp_path


def _drift(root: Path, text: str, *extra: str) -> tuple[int, list[str]]:
    plan = _plan(root, text)
    import contextlib
    import io

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = cpc.main([str(plan), "--root", str(root), "--drift", *extra])
    return code, buffer.getvalue().splitlines()


def test_symbol_inside_range_is_at(drift_root: Path) -> None:
    code, out = _drift(drift_root, "`scripts/m.py:29-31` holds `target_fn`")
    assert out[0] == "at scripts/m.py:29-31 symbol=target_fn"
    assert out[-1] == "summary: 1 citations, at 1, near 0, far 0, absent 0, unchecked 0"
    assert code == 0


@pytest.mark.parametrize(
    ("cite", "expected"),
    [
        ("`scripts/m.py:32-33`", "near scripts/m.py:32-33 symbol=target_fn offset=-2"),
        ("`scripts/m.py:27-28`", "near scripts/m.py:27-28 symbol=target_fn offset=+2"),
    ],
)
def test_symbol_close_to_range_is_near_with_signed_offset(
    drift_root: Path, cite: str, expected: str
) -> None:
    code, out = _drift(drift_root, f"{cite} calls `target_fn`")
    assert out[0] == expected
    assert code == 1


def test_far_and_the_near_option(drift_root: Path) -> None:
    text = "`scripts/m.py:40-41` is `target_fn`"
    code, out = _drift(drift_root, text)
    assert out[0].startswith("near ") and "offset=-10" in out[0]
    code, out = _drift(drift_root, text, "--near", "5")
    assert out[0].startswith("far ") and code == 1
    assert out[-1].startswith("summary: 1 citations, at 0, near 0, far 1")


def test_absent_symbol(drift_root: Path) -> None:
    code, out = _drift(drift_root, "`scripts/m.py:3-4` names `gone_fn`")
    assert out[0] == "absent scripts/m.py:3-4 symbol=gone_fn"
    assert code == 1


@pytest.mark.parametrize("token", ["None", "True", "False", "self", "N/A"])
def test_ignored_tokens_leave_the_citation_unchecked(
    drift_root: Path, token: str
) -> None:
    code, out = _drift(drift_root, f"`scripts/m.py:3-4` with `{token}`")
    assert out[0] == "unchecked scripts/m.py:3-4"
    assert code == 0


def test_table_cells_do_not_borrow_each_others_symbols(drift_root: Path) -> None:
    (drift_root / "scripts" / "n.py").write_text("x = 1\n" * 10, encoding="utf-8")
    text = (
        "| a | b |\n|---|---|\n"
        "| `scripts/m.py:29-31` `target_fn` | `scripts/n.py:1-2` plain |\n"
    )
    code, out = _drift(drift_root, text)
    assert out[0] == "at scripts/m.py:29-31 symbol=target_fn"
    assert out[1] == "unchecked scripts/n.py:1-2"
    assert code == 0


def test_line_context_outside_a_table(drift_root: Path) -> None:
    text = "Intro `other_fn`.\n`scripts/m.py:29-31` holds `target_fn`\n"
    _, out = _drift(drift_root, text)
    assert out[0] == "at scripts/m.py:29-31 symbol=target_fn"


def test_best_symbol_of_the_cell_decides(drift_root: Path) -> None:
    _, out = _drift(drift_root, "`scripts/m.py:29-31` `gone_fn` `target_fn`")
    assert out[0] == "at scripts/m.py:29-31 symbol=target_fn"


def test_repeated_citation_prints_once_in_drift_mode(drift_root: Path) -> None:
    text = "`scripts/m.py:29-31` `target_fn` and again `scripts/m.py:29-31` `target_fn`"
    _, out = _drift(drift_root, text)
    assert len([line for line in out if line.startswith("at ")]) == 1


def test_missing_file_is_a_finding_in_drift_mode(drift_root: Path) -> None:
    code, out = _drift(drift_root, "`scripts/none.py:1` `target_fn`")
    assert out[0] == "MISSING FILE: scripts/none.py"
    assert code == 1


def test_out_of_range_is_a_finding_in_drift_mode(drift_root: Path) -> None:
    code, out = _drift(drift_root, "`scripts/m.py:900` `target_fn`")
    assert out[0].startswith("OUT OF RANGE: scripts/m.py:900")
    assert code == 1


def test_near_without_drift_is_a_usage_error(drift_root: Path) -> None:
    plan = _plan(drift_root, "`scripts/m.py:1`")
    with pytest.raises(SystemExit) as raised:
        cpc.main([str(plan), "--root", str(drift_root), "--near", "5"])
    assert raised.value.code == 2


def test_unreadable_plan_exits_2_in_drift_mode(drift_root: Path) -> None:
    assert cpc.main([str(drift_root / "none.md"), "--drift"]) == 2


def test_default_mode_output_is_unchanged(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _plan(root, "Claim: `scripts/a.py:2-3` and `scripts/zz.py:1`")
    code = cpc.main([str(plan), "--root", str(root)])
    assert capsys.readouterr().out == (
        "--- scripts/a.py:2-3 (3 lines total)\n"
        "  2: line2\n"
        "  3: line3\n"
        "MISSING FILE: scripts/zz.py\n"
    )
    assert code == 1


def test_neither_mode_writes_a_file(drift_root: Path) -> None:
    plan = _plan(drift_root, "`scripts/m.py:29-31` `target_fn`")
    before = sorted(p.name for p in drift_root.rglob("*"))
    cpc.main([str(plan), "--root", str(drift_root)])
    cpc.main([str(plan), "--root", str(drift_root), "--drift"])
    assert sorted(p.name for p in drift_root.rglob("*")) == before
    assert plan.read_text(encoding="utf-8") == "`scripts/m.py:29-31` `target_fn`"
