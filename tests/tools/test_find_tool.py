"""tests/tools/test_find_tool.py
Tests for tools/find_tool.py: table forms, the first sentence, ranking, output forms, and that
the description file is never modified.
"""

from __future__ import annotations

from pathlib import Path

import orjson
import pytest

from tools import find_tool as ft

DOC = """# tools/ Overview

## Index

| File | Category | Purpose |
|---|---|---|
| `check_alpha.py` | Checker | Verify the alpha rule. Exits 1 on findings; see `a.py` for more. |
| `fix_beta.py` | Fixer | Correct the beta drift e.g. in docs and archived plans without a stop |
| `_shared.py` | Shared base | Shared archive helper. |

## Refactor Validation Runner

| File | Target | Description |
|---|---|---|
| `check_alpha.py` | `plans/` | Second row that mentions the stale marker. |
| `run_gamma.py` | `src/` | Runs the gamma sequence in a secondary table only. |

## Notes

| Tool | Observed behavior |
|---|---|
| `fix_beta.py` | Exits 2 when the zzz file is missing |
"""


@pytest.fixture
def doc(tmp_path: Path) -> Path:
    path = tmp_path / "TOOL_DESCRIPTIONS.md"
    path.write_text(DOC, encoding="utf-8")
    return path


def _run(doc: Path, capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str]:
    code = ft.main([*argv, "--file", str(doc)])
    return code, capsys.readouterr().out


def test_every_table_form_is_read_and_a_secondary_only_tool_is_found(doc: Path) -> None:
    entries = ft.parse_entries(DOC)
    assert set(entries) == {
        "check_alpha.py",
        "fix_beta.py",
        "_shared.py",
        "run_gamma.py",
    }
    assert entries["run_gamma.py"].description.startswith("Runs the gamma")
    assert entries["run_gamma.py"].category == "Refactor Validation Runner"


def test_the_index_row_gives_the_description_and_category_not_a_later_table(
    doc: Path,
) -> None:
    entry = ft.parse_entries(DOC)["check_alpha.py"]
    assert entry.category == "Checker" and entry.description.startswith(
        "Verify the alpha"
    )
    assert "stale marker" in entry.text


def test_a_keyword_in_another_row_of_the_tool_matches(
    doc: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = _run(doc, capsys, "stale")
    assert code == 0
    assert out == "check_alpha.py  [Checker]  Verify the alpha rule.\n"


def test_every_keyword_must_match_and_a_miss_exits_1(
    doc: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(doc, capsys, "alpha", "gamma") == (1, "no match\n")
    assert _run(doc, capsys, "ALPHA", "stale")[0] == 0


def test_name_matches_rank_before_text_matches(
    doc: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _code, out = _run(doc, capsys, "archive")
    assert [line.split()[0] for line in out.splitlines()] == [
        "_shared.py",
        "fix_beta.py",
    ]


@pytest.mark.parametrize(
    ("description", "expected"),
    [
        ("Verify it. Then more.", "Verify it."),
        ("Calls `a.py` first. Next.", "Calls `a.py` first."),
        ("Edits docs e.g. plans and more. End", "Edits docs e.g. plans and more."),
        ("No sentence end here", "No sentence end here"),
        ("word " * 60, ("word " * 60)[:157].rsplit(" ", 1)[0] + "..."),
    ],
)
def test_first_sentence(description: str, expected: str) -> None:
    assert ft.first_sentence(description) == expected


def test_limit_counts_the_matches_left_out(
    doc: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _code, out = _run(doc, capsys, "a", "--limit", "1")
    assert out.splitlines()[-1].startswith("... ") and len(out.splitlines()) == 2


def test_json_output(doc: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = _run(doc, capsys, "gamma", "--format", "json")
    assert code == 0
    assert orjson.loads(out) == [
        {
            "name": "run_gamma.py",
            "category": "Refactor Validation Runner",
            "summary": "Runs the gamma sequence in a secondary table only.",
        }
    ]


def test_a_missing_file_is_a_usage_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert ft.main(["x", "--file", str(tmp_path / "none.md")]) == 2
    assert "not found" in capsys.readouterr().err


def test_the_search_writes_nothing(
    doc: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = {p: p.read_bytes() for p in doc.parent.iterdir()}
    _run(doc, capsys, "alpha")
    assert {p: p.read_bytes() for p in doc.parent.iterdir()} == before


def test_archive_and_stale_find_the_expected_tools_in_the_real_file(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert ft.main(["stale"]) == 0
    assert "detect_stale_references.py" in capsys.readouterr().out
    assert ft.main(["archive", "--limit", "40"]) == 0
    assert "manage_workitem_stage.py" in capsys.readouterr().out
