"""tests/tools/test_check_plan_target_rows.py
Tests for tools/check_plan_target_rows.py: backticked paths, 1-indexed seq, per-row lines,
companion detection, and the `,` and `;` test separators.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

import tools.check_plan_target_rows as tool

HEADER = (
    "## Implementation Target Files\n"
    "| File Path | Change | Reason | Req | Evidence | Related Tests | Status |\n"
    "|---|---|---|---|---|---|---|\n"
)


def _row(path: str, tests: str = "N/A: none", ticks: bool = True) -> str:
    cell = f"`{path}`" if ticks else path
    return f"| {cell} | Modify | r | `REQ-001` | e | {tests} | Verified |\n"


def _run(
    tmp_path: Path,
    rows: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> list[str]:
    plan = tmp_path / "plan.md"
    plan.write_text(
        "# Plan\n\n" + HEADER + "".join(rows) + "\n## Next\n", encoding="utf-8"
    )
    monkeypatch.setattr(sys, "argv", ["check_plan_target_rows.py", str(plan)])
    assert tool.main() == 0
    return capsys.readouterr().out.splitlines()


def test_a_backticked_plan_reports_its_companion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [
        _row("tools/a.py", "`tests/tools/test_a.py`"),
        _row("tests/tools/test_a.py"),
    ]

    out = _run(tmp_path, rows, monkeypatch, capsys)

    assert "companion test rows: 1" in out
    assert "documents to generate: 1" in out
    assert "companion: seq 2 tests/tools/test_a.py <- row 1" in out


def test_an_unbackticked_plan_gives_the_same_result(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [
        _row("tools/a.py", "tests/tools/test_a.py", ticks=False),
        _row("tests/tools/test_a.py", ticks=False),
    ]

    out = _run(tmp_path, rows, monkeypatch, capsys)

    assert "companion test rows: 1" in out


def test_each_row_is_printed_with_a_one_indexed_seq(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [_row("tools/a.py", "`tests/tools/test_a.py`"), _row("docs/b.md")]

    out = _run(tmp_path, rows, monkeypatch, capsys)

    assert "row 1 tools/a.py | tests: `tests/tools/test_a.py`" in out
    assert "row 2 docs/b.md | tests: N/A: none" in out
    assert out.index("rows: 2") < out.index(
        "row 1 tools/a.py | tests: `tests/tools/test_a.py`"
    )


def test_a_test_row_named_by_two_rows_is_not_a_companion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [
        _row("tools/a.py", "`tests/tools/test_x.py`"),
        _row("tools/b.py", "`tests/tools/test_x.py`"),
        _row("tests/tools/test_x.py"),
    ]

    out = _run(tmp_path, rows, monkeypatch, capsys)

    assert "companion test rows: 0" in out
    assert "documents to generate: 3" in out


def test_the_itself_marker_is_ignored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [_row("tests/tools/test_a.py", "itself")]

    out = _run(tmp_path, rows, monkeypatch, capsys)

    assert "companion test rows: 0" in out


def test_a_row_naming_its_own_path_is_not_its_companion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [
        _row("tests/tools/test_a.py", "`tests/tools/test_a.py`"),
        _row("tests/tools/test_b.py", "itself"),
    ]

    out = _run(tmp_path, rows, monkeypatch, capsys)

    assert "companion test rows: 0" in out
    assert "documents to generate: 2" in out


def test_a_self_naming_cell_does_not_stop_another_row_naming_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [
        _row("tools/a.py", "`tests/tools/test_x.py`"),
        _row("tests/tools/test_x.py", "`tests/tools/test_x.py`"),
    ]

    out = _run(tmp_path, rows, monkeypatch, capsys)

    assert "companion: seq 2 tests/tools/test_x.py <- row 1" in out
    assert "documents to generate: 1" in out


def test_itself_adds_no_reference_next_to_a_real_companion_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [
        _row("tools/a.py", "`tests/tools/test_x.py`"),
        _row("tests/tools/test_x.py", "itself"),
    ]

    out = _run(tmp_path, rows, monkeypatch, capsys)

    assert "companion: seq 2 tests/tools/test_x.py <- row 1" in out
    assert "companion test rows: 1" in out
    assert "documents to generate: 1" in out


def test_a_semicolon_list_names_both_tests(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [
        _row("tools/a.py", "`tests/tools/test_a.py`; `tests/tools/test_b.py`"),
        _row("tests/tools/test_a.py"),
        _row("tests/tools/test_b.py"),
    ]

    out = _run(tmp_path, rows, monkeypatch, capsys)

    assert "companion test rows: 2" in out
    assert "documents to generate: 1" in out


def test_a_duplicate_file_path_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [_row("tools/a.py"), _row("tools/a.py")]

    out = _run(tmp_path, rows, monkeypatch, capsys)

    assert "duplicate rows: tools/a.py at 1, 2" in out


def _run_with(
    tmp_path: Path,
    rows: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    *extra: str,
) -> list[str]:
    plan = tmp_path / "plan.md"
    plan.write_text(
        "# Plan\n\n" + HEADER + "".join(rows) + "\n## Next\n", encoding="utf-8"
    )
    monkeypatch.setattr(sys, "argv", ["check_plan_target_rows.py", str(plan), *extra])
    assert tool.main() == 0
    return capsys.readouterr().out.splitlines()


_LONG_TESTS = "`tests/tools/test_a.py`, " + "x" * 130


def test_a_long_related_tests_cell_is_cut_but_the_companion_still_found(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [_row("tools/a.py", _LONG_TESTS), _row("tests/tools/test_a.py")]

    out = _run_with(tmp_path, rows, monkeypatch, capsys)

    line = next(entry for entry in out if entry.startswith("row 1 "))
    cell = line.split(" | tests: ", 1)[1]
    assert len(cell) == 100 and cell.endswith("...")
    assert "companion: seq 2 tests/tools/test_a.py <- row 1" in out


def test_full_prints_the_whole_cell(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [_row("tools/a.py", _LONG_TESTS), _row("tests/tools/test_a.py")]

    out = _run_with(tmp_path, rows, monkeypatch, capsys, "--full")

    assert f"row 1 tools/a.py | tests: {_LONG_TESTS}" in out


def test_clip_cuts_a_long_path_the_same_way() -> None:
    assert tool._clip("p" * 100, False) == "p" * 100
    assert tool._clip("p" * 101, False) == "p" * 97 + "..."
    assert tool._clip("p" * 101, True) == "p" * 101


def test_a_row_with_extra_cells_prints_a_warning_and_exit_stays_zero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = (
        "| `tools/b.py` | Modify | r | `REQ-001` | e | N/A: none | Verified | extra |\n"
    )

    out = _run_with(tmp_path, [_row("tools/a.py"), bad], monkeypatch, capsys)

    warnings = [entry for entry in out if entry.startswith("warning:")]
    assert len(warnings) == 1
    assert warnings[0].startswith("warning: row 2 has 8 cells, the header has 7")
    assert out.index("rows: 2") < out.index(warnings[0])


def test_a_well_formed_plan_prints_no_warning(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run_with(tmp_path, [_row("tools/a.py")], monkeypatch, capsys)

    assert not any(entry.startswith("warning:") for entry in out)


def test_a_placeholder_row_with_other_cell_count_prints_no_warning(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _run_with(tmp_path, [_row("tools/a.py"), "| — | x |\n"], monkeypatch, capsys)

    assert not any(entry.startswith("warning:") for entry in out)


def test_cell_count_mismatches_returns_seq_cells_and_header_count() -> None:
    text = (
        "# Plan\n\n"
        + HEADER
        + _row("tools/a.py")
        + "| `tools/b.py` | Modify | r | `REQ-001` | e | N/A | Verified | extra |\n"
        + "\n## Next\n"
    )

    assert tool.cell_count_mismatches(text) == [(2, 8, 7)]
