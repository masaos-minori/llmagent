"""tests/tools/test_workitem_slug_rules.py
Companion for tools/_workitem_slug_rules.py (toolcov002 REQ-004;
issues/20261225-194709_toolcov002_coverage-measure-tools.md).

Pins the Issue filename slug rule shared by generate_workitem.py and
check_workitem_structure.py: the slug regex and four-word cap, the title
normalizer (lowercasing, run collapsing, word cap), the three-part filename
parser (two-part names and digit-only ids return None), and the `filename-slug`
finding builder.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools._workitem_slug_rules as helper

pytestmark = pytest.mark.contract


class TestSlugRegexAndCap:
    def test_cap_is_four_words(self) -> None:
        assert helper.ISSUE_SLUG_MAX_WORDS == 4

    def test_regex_accepts_up_to_four_words_with_either_separator(self) -> None:
        for slug in ("a", "a_b", "a-b", "a1_b2-c3_d4"):
            assert helper.ISSUE_SLUG_RE.fullmatch(slug) is not None
        assert helper.ISSUE_SLUG_RE.fullmatch("a_b_c_d_e") is None
        assert helper.ISSUE_SLUG_RE.fullmatch("A_b") is None
        assert helper.ISSUE_SLUG_RE.fullmatch("a__b") is None


class TestNormalizeIssueSlug:
    def test_title_lowercases_and_collapses_runs_to_single_dashes(self) -> None:
        assert helper.normalize_issue_slug("Fix My Tool!") == "fix-my-tool"
        assert helper.normalize_issue_slug("Coverage:  measure tools!!") == (
            "coverage-measure-tools"
        )

    def test_separators_inside_words_survive_as_dashes(self) -> None:
        assert (
            helper.normalize_issue_slug("diff-cover parity check")
            == "diff-cover-parity-check"
        )

    def test_first_four_words_are_kept(self) -> None:
        assert helper.normalize_issue_slug("a b c d e f") == "a-b-c-d"

    def test_leading_and_trailing_junk_is_stripped(self) -> None:
        assert helper.normalize_issue_slug("  -- Title --  ") == "title"
        assert helper.normalize_issue_slug("...x") == "x"

    def test_title_without_slug_characters_yields_empty_string(self) -> None:
        assert helper.normalize_issue_slug("!!! ???") == ""


class TestParseIssueFilename:
    def test_three_part_name_parses(self) -> None:
        parsed = helper.parse_issue_filename("20260101-000000_toolcov002_some-slug.md")
        assert parsed == ("20260101-000000", "toolcov002", "some-slug")

    def test_two_part_followup_names_return_none(self) -> None:
        assert helper.parse_issue_filename("20260104-000000_unknowns.md") is None
        assert helper.parse_issue_filename("20260104-000000_issue.md") is None

    def test_digit_only_id_returns_none(self) -> None:
        assert helper.parse_issue_filename("20260104-000000_01_risks.md") is None

    def test_malformed_timestamp_returns_none(self) -> None:
        assert helper.parse_issue_filename("20260104_000000_x_y.md") is None

    def test_extra_parts_fold_into_the_slug(self) -> None:
        parsed = helper.parse_issue_filename("20260101-000000_x_a_b_c.md")
        assert parsed == ("20260101-000000", "x", "a_b_c")


class TestFindFilenameSlugFindings:
    def _find(self, tmp_path: Path, name: str) -> list[dict[str, str]]:
        doc = tmp_path / name
        doc.write_text("## Goal\n", encoding="utf-8")
        return helper.find_filename_slug_findings(doc, tmp_path)

    def test_compliant_slug_reports_nothing(self, tmp_path: Path) -> None:
        assert self._find(tmp_path, "20260101-000000_t01_some-slug.md") == []

    def test_unparseable_filename_reports_nothing(self, tmp_path: Path) -> None:
        assert self._find(tmp_path, "20260104-000000_unknowns.md") == []

    def test_over_cap_slug_is_reported(self, tmp_path: Path) -> None:
        findings = self._find(tmp_path, "20260101-000000_t01_a_b_c_d_e.md")
        assert len(findings) == 1
        assert findings[0]["category"] == "filename-slug"
        assert findings[0]["file"] == "20260101-000000_t01_a_b_c_d_e.md"
        assert "at most 4 words" in findings[0]["detail"]

    def test_slug_with_invalid_characters_is_reported(self, tmp_path: Path) -> None:
        findings = self._find(tmp_path, "20260101-000000_t01_Bad Slug.md")
        assert findings[0]["detail"].startswith("issue filename slug 'Bad Slug'")
