"""Tests for tools/check_skills_references.py.

Covers the `wrong-file-citation` rule (a section named after a reference that is a
heading of another scanned file but not of the cited file) and the existing
`dangling-reference` rule, plus a run over the real repository tree.
"""

from __future__ import annotations

from tools.check_skills_references import (
    check_references,
    collect_issues,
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


def test_repository_tree_has_no_reference_issue() -> None:
    assert collect_issues() == []
