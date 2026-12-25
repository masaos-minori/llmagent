"""Tests for tools/check_tool_descriptions_sync.py: CI/hook references and the naming check."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tools.check_tool_descriptions_sync import (
    DESCRIPTIONS_DOC,
    WEAK_VERB_TOOLS,
    _live_tool_files,
    find_dangling_config_references,
    find_naming_violations,
)


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_reports_only_references_to_missing_tools(tmp_path: Path) -> None:
    _write(tmp_path / "tools" / "check_a.py", "")
    _write(
        tmp_path / ".github" / "workflows" / "w.yml",
        'paths:\n  - "tools/check_a.py"\n  - "tools/check_gone.py"\n'
        "run: python tools/check_old.py docs/x.md\n",
    )
    _write(
        tmp_path / ".pre-commit-config.yaml",
        "entry: python -m tools.check_a\nentry: python -m tools.check_moved\n",
    )
    _write(tmp_path / "tox.ini", "uv run python tools/check_a.py\n")

    assert find_dangling_config_references(tmp_path) == [
        (".github/workflows/w.yml", 3, "check_gone.py"),
        (".github/workflows/w.yml", 4, "check_old.py"),
        (".pre-commit-config.yaml", 2, "check_moved.py"),
    ]


def test_no_config_files_yields_no_findings(tmp_path: Path) -> None:
    _write(tmp_path / "tools" / "check_a.py", "")

    assert find_dangling_config_references(tmp_path) == []


@pytest.mark.repo_scan
def test_repository_configuration_has_no_dangling_references() -> None:
    assert find_dangling_config_references() == []


def test_an_allowed_verb_and_a_private_module_pass() -> None:
    assert (
        find_naming_violations({"check_x.py", "_helper.py", "view_y.py"}, weak={}) == []
    )


def test_a_disallowed_first_word_fails_with_the_fix_options() -> None:
    (error,) = find_naming_violations({"frobnicate_x.py"}, weak={})
    assert "frobnicate_x.py" in error and "not an allowed verb" in error


def test_a_weak_verb_tool_passes_only_with_a_reason() -> None:
    assert (
        find_naming_violations({"manage_x.py"}, weak={"manage_x.py": "umbrella"}) == []
    )
    errors = find_naming_violations({"manage_x.py"}, weak={"manage_x.py": " "})
    assert errors == ["manage_x.py: WEAK_VERB_TOOLS entry has no reason"]


def test_a_stale_allow_list_entry_is_reported() -> None:
    gone = find_naming_violations({"check_x.py"}, weak={"manage_gone.py": "reason"})
    assert gone == [
        "manage_gone.py: WEAK_VERB_TOOLS entry for a tool that does not exist"
    ]
    allowed = find_naming_violations({"check_x.py"}, weak={"check_x.py": "reason"})
    assert allowed == ["check_x.py: WEAK_VERB_TOOLS entry, but its verb is allowed"]


@pytest.mark.repo_scan
def test_every_current_tool_passes_the_naming_check() -> None:
    assert find_naming_violations(_live_tool_files()) == []


_NUM_WORDS = {
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


def test_the_weak_verb_prose_count_matches_the_dict() -> None:
    """AC-8: the pinned count in the naming-convention line cannot drift from WEAK_VERB_TOOLS."""
    prose = DESCRIPTIONS_DOC.read_text(encoding="utf-8")
    match = re.search(
        r"the (\w+) tools that start with `manage` or `run` are listed in `WEAK_VERB_TOOLS`",
        prose,
    )
    assert match is not None, "the naming-convention sentence lost its pinned count"
    assert _NUM_WORDS[match.group(1)] == len(WEAK_VERB_TOOLS)
