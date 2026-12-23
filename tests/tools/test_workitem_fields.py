"""tests/tools/test_workitem_fields.py
Tests for tools/_workitem_fields.py: the field line form, `N/A` and path cleaning, each reader,
and the freeze status writer.
"""

from __future__ import annotations

import pytest

from tools import _workitem_fields as wf

TRACE = """## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261101-100000_a001_x.md`
- **Source plan**: plans/20261102-110000_plan.md (Frozen)
- **Related target files**: `tools/a.py`, `tools/b.py` - companions
"""


@pytest.mark.parametrize(
    "line",
    [
        "- **Source plan**: plans/x.md",
        "* **Source plan**: plans/x.md",
        "**Source plan**: plans/x.md",
        "  - **Source plan**:   plans/x.md   ",
        "\t**Source plan**:plans/x.md",
    ],
)
def test_field_value_accepts_an_indent_a_bullet_and_loose_spacing(line: str) -> None:
    assert wf.field_value(line, "Source plan") == "plans/x.md"


def test_field_value_is_none_when_absent_and_keeps_an_empty_value() -> None:
    assert wf.field_value("nothing", "Source plan") is None
    assert wf.field_value("- **Source plan**:", "Source plan") == ""


def test_field_value_returns_the_first_matching_line() -> None:
    text = "- **Source plan**: one\n- **Source plan**: two\n"
    assert wf.field_value(text, "Source plan") == "one"


def test_field_value_does_not_match_the_label_inside_prose() -> None:
    text = "The `- **Source plan**:` line names the plan.\n"
    assert wf.field_value(text, "Source plan") is None


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("N/A", True),
        ("n/a: not filed", True),
        ("`N/A: not filed from a Plan`", True),
        ("plans/x.md", False),
        ("not N/A", False),
        ("", False),
    ],
)
def test_is_na(value: str, expected: bool) -> None:
    assert wf.is_na(value) is expected


@pytest.mark.parametrize(
    ("value", "path"),
    [
        ("`plans/x.md`", "plans/x.md"),
        ("plans/x.md", "plans/x.md"),
        ("plans/x.md (Frozen)", "plans/x.md"),
        ("`plans/x.md`.", "plans/x.md"),
        ("\\`plans/x.md\\`", "plans/x.md"),
        ("  `plans/x.md`  note", "plans/x.md"),
        ("`plans/x.md ` (moved after generation)", "plans/x.md"),
        ("`plans/x.md `", "plans/x.md"),
        ("`plans/x.md", "`plans/x.md"),
        ("", ""),
    ],
)
def test_clean_path(value: str, path: str) -> None:
    assert wf.clean_path(value) == path


def test_source_plan_and_source_issue_return_cleaned_paths() -> None:
    assert wf.source_plan(TRACE) == "plans/20261102-110000_plan.md"
    assert wf.source_issue(TRACE) == "issues/20261101-100000_a001_x.md"


@pytest.mark.parametrize(
    "text",
    [
        "",
        "- **Source plan**: N/A: none",
        "- **Source plan**: `N/A`",
        "- **Source plan**:",
    ],
)
def test_a_path_field_is_none_when_absent_na_or_empty(text: str) -> None:
    assert wf.source_plan(text) is None


def test_related_target_files_is_the_raw_list_text() -> None:
    assert wf.related_target_files(TRACE) == "`tools/a.py`, `tools/b.py` - companions"
    assert wf.related_target_files("nothing") is None


@pytest.mark.parametrize(
    ("text", "unit"),
    [
        ("**Release unit**: core", "core"),
        ("- **Release unit**: `core` batch", "core batch"),
        ("**Release unit**: N/A: not part of a release unit", None),
        ("**Release unit**: `N/A`", None),
        ("**Release unit**:", None),
        ("no unit here", None),
    ],
)
def test_release_unit(text: str, unit: str | None) -> None:
    assert wf.release_unit(text) == unit


def test_freeze_status_reads_the_first_token_at_the_line_start() -> None:
    assert wf.freeze_status("x\n**Freeze status**: Frozen (since 1)\n") == "Frozen"
    assert wf.freeze_status("**Freeze status**:   Draft") == "Draft"
    assert wf.freeze_status("nothing") is None


@pytest.mark.parametrize(
    "line", ["  **Freeze status**: Frozen", "- **Freeze status**: Frozen"]
)
def test_freeze_status_ignores_an_indented_or_bulleted_line(line: str) -> None:
    assert wf.freeze_status(line) is None


def test_replace_freeze_status_keeps_the_rest_of_the_line() -> None:
    assert (
        wf.replace_freeze_status("**Freeze status**: Frozen (set at step 8)", "Draft")
        == "**Freeze status**: Draft (set at step 8)"
    )
    assert wf.replace_freeze_status("not a freeze line", "Draft") is None


def test_release_units_reads_the_declared_units_and_stops_at_the_next_heading() -> None:
    plan = (
        "### Release units\n"
        "- **Unit**: core | **Phases**: 1, 2 | **Reason**: land together\n"
        "- **Unit**: docs | **Phases**: 3 | **Reason**: docs\n"
        "### Other\n"
        "- **Unit**: late | **Phases**: 4 | **Reason**: after the block\n"
    )
    assert wf.release_units(plan) == {"core": [1, 2], "docs": [3]}
    assert wf.release_units("no declaration") == {}
