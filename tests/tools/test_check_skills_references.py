"""Tests for tools/check_skills_references.py.

Covers the `wrong-file-citation` rule (a section named after a reference that is a
heading of another scanned file but not of the cited file) and the existing
`dangling-reference` rule, plus a run over the real repository tree.
"""

from __future__ import annotations

import pytest

from tools.check_skills_references import (
    check_references,
    collect_issues,
    find_card_issues,
    find_wrong_file_citations,
)

_SOURCE = "skills/a/SKILL.md"
_CITED = "skills/DESIGN.md"
_OWNER = "rules/skill-runtime.md"
_OWNER_TEXT = "### Analysis-only phase constraint\nbody text\n"
_CITED_TEXT = "## Shared\n### Evidence labels\nbody text\n"


def _check(source_text: str, **extra: str) -> list[str]:
    """Run the rule for one scanned source and return the finding messages."""
    files = {
        _SOURCE: source_text,
        _CITED: _CITED_TEXT,
        _OWNER: _OWNER_TEXT,
    }
    for name, text in extra.items():
        files[name.replace("__", "/").replace("_md", ".md")] = text
    return [issue.message for issue in find_wrong_file_citations(files, [_SOURCE])]


def test_unquoted_phrase_owned_by_another_file_is_reported() -> None:
    files = {
        _SOURCE: "## Purpose\nDocument-only — see `skills/DESIGN.md` Analysis-only phase constraint; more.\n",
        _CITED: _CITED_TEXT,
        _OWNER: _OWNER_TEXT,
    }
    issues = find_wrong_file_citations(files, [_SOURCE])
    assert len(issues) == 1
    issue = issues[0]
    assert issue.severity == "ERROR"
    assert issue.file == _SOURCE
    assert issue.line_no == 2
    assert "wrong-file-citation" in issue.message
    assert _OWNER in issue.message and _CITED in issue.message
    assert "Analysis-only phase constraint" in issue.message


def test_phrase_wrapped_across_lines_is_still_reported() -> None:
    messages = _check(
        "see `skills/DESIGN.md`\nAnalysis-only phase\nconstraint; more.\n"
    )
    assert len(messages) == 1


def test_quoted_phrase_owned_by_another_file_is_reported() -> None:
    messages = _check(
        'see `skills/DESIGN.md` section "Analysis-only phase constraint".\n'
    )
    assert len(messages) == 1


def test_template_file_can_own_the_heading() -> None:
    messages = _check(
        "see `skills/DESIGN.md` Release planning checklist now.\n",
        templates__t_md="## Release planning checklist\nbody\n",
    )
    assert len(messages) == 1
    assert "templates/t.md" in messages[0]


def test_correct_citation_is_not_reported() -> None:
    assert (
        _check("see `rules/skill-runtime.md` Analysis-only phase constraint.\n") == []
    )


def test_phrase_that_is_no_heading_anywhere_is_not_reported() -> None:
    assert (
        _check("see `skills/DESIGN.md` for details and Unrelated words here.\n") == []
    )


def test_same_file_reference_is_not_checked() -> None:
    assert _check("see `skills/a/SKILL.md` Analysis-only phase constraint.\n") == []


def test_step_form_is_not_checked() -> None:
    assert (
        _check(
            "see `skills/DESIGN.md` Step 3 in full.\n",
            skills__b_workflow_md="## Step 3: Create implementation procedures\nbody\n",
        )
        == []
    )


def test_short_heading_is_not_reported() -> None:
    assert (
        _check(
            "see `skills/DESIGN.md` Core rules apply.\n",
            skills__b_workflow_md="## Core rules\nbody\n",
        )
        == []
    )


def test_step_prefix_is_not_part_of_the_heading_name() -> None:
    assert (
        _check(
            "see `skills/DESIGN.md` Validation sequence here.\n",
            skills__b_workflow_md="## Step 7: Validation\nbody\n",
        )
        == []
    )


def test_heading_like_line_inside_a_fence_is_not_an_owner() -> None:
    fenced = "```\n### Analysis-only phase constraint\n```\n"
    files = {
        _SOURCE: "see `skills/DESIGN.md` Analysis-only phase constraint.\n",
        _CITED: _CITED_TEXT,
        _OWNER: fenced,
    }
    assert find_wrong_file_citations(files, [_SOURCE]) == []


def test_table_cell_boundary_ends_the_phrase() -> None:
    assert _check("| `skills/DESIGN.md` | Analysis-only phase constraint |\n") == []


def test_list_item_boundary_ends_the_phrase() -> None:
    assert (
        _check("see `skills/DESIGN.md`\n- Analysis-only phase constraint item\n") == []
    )


def test_phrase_naming_a_section_of_the_source_itself_is_not_reported() -> None:
    source = (
        "### Analysis-only phase constraint\nbody\n\n"
        '## Notes\nsee `skills/DESIGN.md`; see "Analysis-only phase constraint" below.\n'
    )
    assert _check(source) == []


def test_phrase_naming_a_section_of_the_following_reference_is_not_reported() -> None:
    source = (
        "## Delegate\nDelegate to `skills/DESIGN.md` (field list). "
        'Its "Analysis-only phase constraint"\n(`rules/skill-runtime.md`) defines it.\n'
    )
    assert _check(source) == []


def test_dangling_target_is_reported_by_the_existing_rule_only() -> None:
    text = "see `skills/missing_zzz_for_test.md` Analysis-only phase constraint.\n"
    assert _check(text) == []
    issues = check_references([(_SOURCE, text.splitlines())])
    assert len(issues) == 1
    assert "dangling-reference" in issues[0].message


@pytest.mark.repo_scan
def test_repository_tree_has_no_reference_issue() -> None:
    assert collect_issues() == []


# --- quick-reference card rules (card-unknown-tool, card-tool-not-in-workflow, card-too-large) ---

_CARD = "skills/a/quickref.md"
_WORKFLOWS = {"skills/a": "Step 1 runs `tools/known_tool.py` first.\n"}
_KNOWN = {"known_tool.py", "other_tool.py"}


def _card_findings(
    text: str,
    workflows: dict[str, str] | None = None,
    known: set[str] | None = None,
) -> list[str]:
    issues = find_card_issues(
        {_CARD: text},
        _WORKFLOWS if workflows is None else workflows,
        _KNOWN if known is None else known,
    )
    return [issue.message for issue in issues]


def test_clean_card_yields_no_finding() -> None:
    assert _card_findings("1. `uv run python tools/known_tool.py`\n") == []


def test_unknown_tool_is_reported_with_its_line() -> None:
    issues = find_card_issues(
        {_CARD: "ok\n2. `tools/no_such_tool.py`\n"}, _WORKFLOWS, _KNOWN
    )
    assert len(issues) == 1
    assert issues[0].line_no == 2
    assert issues[0].severity == "ERROR"
    assert "card-unknown-tool" in issues[0].message
    assert "tools/no_such_tool.py" in issues[0].message


def test_tool_missing_from_the_workflow_is_reported() -> None:
    messages = _card_findings("run `tools/other_tool.py`\n")
    assert len(messages) == 1
    assert "card-tool-not-in-workflow" in messages[0]
    assert "skills/a" in messages[0]


def test_tool_named_by_the_workflow_is_clean() -> None:
    assert _card_findings("run `tools/known_tool.py`\n") == []


def test_skill_without_a_workflow_entry_reports_every_tool() -> None:
    messages = _card_findings(
        "`tools/known_tool.py` and `tools/other_tool.py`\n", workflows={}
    )
    assert len(messages) == 2
    assert all("card-tool-not-in-workflow" in m for m in messages)


def test_card_of_exactly_the_limit_is_clean() -> None:
    assert _card_findings("a" * 4608) == []


def test_card_over_the_limit_is_reported_once() -> None:
    messages = _card_findings("a" * 4609)
    assert len(messages) == 1
    assert "card-too-large" in messages[0]
    assert "4609 B" in messages[0]


def test_size_is_counted_in_bytes_not_characters() -> None:
    text = "\u3042" * 1600  # 1600 characters, 4800 bytes
    assert len(text) < 4608 < len(text.encode("utf-8"))
    assert len(_card_findings(text)) == 1


def test_two_findings_on_separate_lines_are_both_reported() -> None:
    issues = find_card_issues(
        {_CARD: "`tools/nope_a.py`\n`tools/nope_b.py`\n"}, _WORKFLOWS, _KNOWN
    )
    assert [issue.line_no for issue in issues] == [1, 2]


@pytest.mark.repo_scan
def test_repository_cards_have_no_card_finding() -> None:
    assert [i for i in collect_issues() if i.message.startswith("card-")] == []
