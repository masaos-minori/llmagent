"""tests/tools/test_move_markdown_section.py
Tests for tools/move_markdown_section.py: the verbatim move, its refusals, and the dry run.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools.move_markdown_section as tool

SOURCE = """# Source

## Alpha

Intro line.

- nested bullet one
  continues here
- nested bullet two

## Beta

Beta text.
"""

DEST = """# Dest

## Target

Target text.

## Other

Other text.
"""


def _files(tmp_path: Path, source: str = SOURCE, dest: str = DEST) -> tuple[Path, Path]:
    src = tmp_path / "src.md"
    dst = tmp_path / "dst.md"
    src.write_text(source, encoding="utf-8")
    dst.write_text(dest, encoding="utf-8")
    return src, dst


def _run(src: Path, dst: Path, *extra: str, start: str = "Intro line.") -> int:
    return tool.main(
        ["--source", str(src), "--start", start, "--dest", str(dst), *extra]
    )


def test_a_region_moves_unchanged_across_a_reindentation(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src, dst = _files(tmp_path)
    code = _run(
        src,
        dst,
        "--end",
        "nested bullet two",
        "--after-heading",
        "## Target",
    )

    assert code == 0
    out = capsys.readouterr().out
    assert "equality: ok" in out and "source:" in out and "dest:" in out
    moved = dst.read_text(encoding="utf-8")
    assert (
        "Intro line.\n\n- nested bullet one\n  continues here\n- nested bullet two"
        in moved
    )
    assert moved.index("nested bullet two") < moved.index("## Other")
    remaining = src.read_text(encoding="utf-8")
    assert "Intro line." not in remaining and "## Beta" in remaining
    assert "\n\n\n" not in remaining


def test_without_an_end_anchor_the_region_runs_to_the_end_of_the_section(
    tmp_path: Path,
) -> None:
    src, dst = _files(tmp_path)

    assert _run(src, dst, "--after-heading", "## Target") == 0

    assert "nested bullet two" in dst.read_text(encoding="utf-8")
    assert "Beta text." in src.read_text(encoding="utf-8")
    assert "nested bullet two" not in src.read_text(encoding="utf-8")


def test_create_heading_appends_a_new_section(tmp_path: Path) -> None:
    src, dst = _files(tmp_path)

    assert _run(src, dst, "--create-heading", "## Moved") == 0

    assert dst.read_text(encoding="utf-8").rstrip().endswith("nested bullet two")
    assert "## Moved\n\nIntro line." in dst.read_text(encoding="utf-8")


def test_replace_with_substitutes_the_region_in_the_source(tmp_path: Path) -> None:
    src, dst = _files(tmp_path)

    assert (
        _run(src, dst, "--after-heading", "## Target", "--replace-with", "See dst.md.")
        == 0
    )

    assert "See dst.md." in src.read_text(encoding="utf-8")
    assert "Intro line." in dst.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("start", "reason"),
    [("no such text", "not found"), ("nested bullet", "occurs 2 times")],
)
def test_a_missing_or_ambiguous_anchor_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], start: str, reason: str
) -> None:
    src, dst = _files(tmp_path)

    assert _run(src, dst, "--after-heading", "## Target", start=start) == 1

    assert reason in capsys.readouterr().err
    assert src.read_text(encoding="utf-8") == SOURCE
    assert dst.read_text(encoding="utf-8") == DEST


def test_a_missing_destination_heading_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src, dst = _files(tmp_path)

    assert _run(src, dst, "--after-heading", "## Nowhere") == 1

    assert "destination heading not found" in capsys.readouterr().err
    assert src.read_text(encoding="utf-8") == SOURCE
    assert dst.read_text(encoding="utf-8") == DEST


def test_the_same_file_twice_is_refused(tmp_path: Path) -> None:
    src, _ = _files(tmp_path)

    assert _run(src, src, "--after-heading", "## Beta") == 1

    assert src.read_text(encoding="utf-8") == SOURCE


def test_a_failed_equality_check_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    src, dst = _files(tmp_path)

    def _fail(*args: object, **kwargs: object) -> None:
        raise tool.Refusal("equality check failed: forced")

    monkeypatch.setattr(tool, "verify", _fail)

    assert _run(src, dst, "--after-heading", "## Target") == 1

    assert "equality check failed" in capsys.readouterr().err
    assert src.read_text(encoding="utf-8") == SOURCE
    assert dst.read_text(encoding="utf-8") == DEST


def test_dry_run_prints_both_diffs_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src, dst = _files(tmp_path)

    assert _run(src, dst, "--after-heading", "## Target", "--dry-run") == 0

    out = capsys.readouterr().out
    assert "--- a/" in out and "+++ b/" in out
    assert src.read_text(encoding="utf-8") == SOURCE
    assert dst.read_text(encoding="utf-8") == DEST


def test_a_usage_error_exits_2(tmp_path: Path) -> None:
    src, dst = _files(tmp_path)

    with pytest.raises(SystemExit) as exc_info:
        tool.main(["--source", str(src), "--start", "x", "--dest", str(dst)])

    assert exc_info.value.code == 2


def test_headings_inside_fenced_code_are_ignored() -> None:
    text = "# A\n\n```\n## not a heading\n```\n\n## B\n"

    assert [line for _o, _l, line in tool.parse_headings(text)] == ["# A", "## B"]
