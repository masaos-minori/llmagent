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
