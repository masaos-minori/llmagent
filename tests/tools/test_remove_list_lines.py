"""tests/tools/test_remove_list_lines.py
Tests for tools/remove_list_lines.py: the exact `- NAME` / `NAME` matching rule,
the not-found report with exit 1 while found removals are still written,
order-preserving rewrites, the single trailing newline, the `--prefix` mode's
archived-only guard, and `--dry-run`.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools.remove_list_lines as tool


def _write(tmp_path: Path, text: str) -> str:
    list_file = tmp_path / "worklist.md"
    list_file.write_text(text, encoding="utf-8")
    return str(list_file)


def test_exact_entry_line_removal(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    list_file = _write(
        tmp_path,
        "- implementations/20260101_01_tools_one.py.md\n"
        "implementations/20260101_02_tools_two.py.md\n"
        "- implementations/20260101_012_tools_three.py.md\n",
    )
    code = tool.main(
        [
            list_file,
            "implementations/20260101_01_tools_one.py.md",
            "implementations/20260101_02_tools_two.py.md",
        ]
    )
    assert code == 0
    content = (tmp_path / "worklist.md").read_text(encoding="utf-8")
    assert content == "- implementations/20260101_012_tools_three.py.md\n"
    assert "removed 2 line(s), 1 entry line(s) remain" in capsys.readouterr().out


def test_similar_name_is_untouched(tmp_path: Path) -> None:
    list_file = _write(tmp_path, "- tools/gone.py\n- tools/gone_too.py\n")
    code = tool.main([list_file, "tools/gone.py"])
    assert code == 0
    content = (tmp_path / "worklist.md").read_text(encoding="utf-8")
    assert content == "- tools/gone_too.py\n"


def test_unmatched_name_reports_and_still_removes_found_lines(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    list_file = _write(tmp_path, "- tools/kept.py\n- tools/removed.py\n")
    code = tool.main([list_file, "tools/removed.py", "tools/absent.py"])
    assert code == 1
    content = (tmp_path / "worklist.md").read_text(encoding="utf-8")
    assert content == "- tools/kept.py\n"
    captured = capsys.readouterr()
    assert "[WARN] not found in" in captured.err
    assert "tools/absent.py" in captured.err


def test_other_lines_keep_order_and_content(tmp_path: Path) -> None:
    original = (
        "# Work list\n"
        "\n"
        "Owner notes stay verbatim.\n"
        "  - tools/a.py  \n"
        "## Later section\n"
        "- tools/b.py\n"
        "trailing prose\n"
    )
    list_file = _write(tmp_path, original)
    code = tool.main([list_file, "tools/a.py", "tools/b.py"])
    assert code == 0
    content = (tmp_path / "worklist.md").read_text(encoding="utf-8")
    assert content == (
        "# Work list\n\nOwner notes stay verbatim.\n## Later section\ntrailing prose\n"
    )


def test_missing_trailing_newline_gains_exactly_one(
    tmp_path: Path,
) -> None:
    list_file = _write(tmp_path, "- tools/a.py\n- tools/b.py")
    code = tool.main([list_file, "tools/b.py"])
    assert code == 0
    content = (tmp_path / "worklist.md").read_text(encoding="utf-8")
    assert content == "- tools/a.py\n"


def test_blank_lines_are_preserved_content(tmp_path: Path) -> None:
    list_file = _write(tmp_path, "- tools/a.py\n- tools/b.py\n\n")
    code = tool.main([list_file, "tools/b.py"])
    assert code == 0
    content = (tmp_path / "worklist.md").read_text(encoding="utf-8")
    assert content == "- tools/a.py\n\n"


PREFIX = "implementations/20261126-225455_"


def _archive(tmp_path: Path, name: str) -> None:
    done = tmp_path / "implementations/done"
    done.mkdir(parents=True, exist_ok=True)
    (done / name).write_text("x", encoding="utf-8")


def test_prefix_removes_archived_matches_only_of_that_prefix(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    list_file = _write(
        tmp_path,
        "header\n"
        "- implementations/20261126-225455_01_a.py.md\n"
        "- implementations/20261126-230743_01_c.py.md\n",
    )
    _archive(tmp_path, "20261126-225455_01_a.py.md")

    assert tool.main([list_file, "--prefix", PREFIX]) == 0

    content = (tmp_path / "worklist.md").read_text(encoding="utf-8")
    assert content == "header\n- implementations/20261126-230743_01_c.py.md\n"


def test_prefix_with_one_pending_match_removes_nothing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    original = (
        "- implementations/20261126-225455_01_a.py.md\n"
        "- implementations/20261126-225455_02_b.py.md\n"
    )
    list_file = _write(tmp_path, original)
    _archive(tmp_path, "20261126-225455_01_a.py.md")
    (tmp_path / "implementations/20261126-225455_02_b.py.md").write_text("x")

    assert tool.main([list_file, "--prefix", PREFIX]) == 1

    assert "not archived" in capsys.readouterr().err
    assert (tmp_path / "worklist.md").read_text(encoding="utf-8") == original


def test_prefix_without_a_matching_line_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    list_file = _write(tmp_path, "header\n")

    assert tool.main([list_file, "--prefix", PREFIX]) == 1

    assert "no line matches" in capsys.readouterr().err


@pytest.mark.parametrize(
    "selection", [["--prefix", PREFIX], ["implementations/20261126-225455_01_a.py.md"]]
)
def test_dry_run_writes_nothing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    selection: list[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    original = "- implementations/20261126-225455_01_a.py.md\n"
    list_file = _write(tmp_path, original)
    _archive(tmp_path, "20261126-225455_01_a.py.md")

    assert tool.main([list_file, *selection, "--dry-run"]) == 0

    assert (tmp_path / "worklist.md").read_text(encoding="utf-8") == original
    assert "-- implementations/" in capsys.readouterr().out


@pytest.mark.parametrize("selection", [[], ["a.py", "--prefix", PREFIX]])
def test_names_and_prefix_are_exclusive_and_one_is_required(
    tmp_path: Path, selection: list[str]
) -> None:
    list_file = _write(tmp_path, "- a.py\n")

    with pytest.raises(SystemExit) as exc:
        tool.main([list_file, *selection])

    assert exc.value.code == 2
