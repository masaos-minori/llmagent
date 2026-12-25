"""tests/tools/test_known_deviation_identifiers.py
Companion for tools/_known_deviation_identifiers.py (toolcov002 REQ-002;
issues/20261225-194709_toolcov002_coverage-measure-tools.md).

Pins the canonical `###/#### <ID>` heading regex, the heading-count collector, and
the `find_unresolved_identifiers` verdicts: a cited `UNK-`/`NC-` token must resolve
to exactly one governance heading, and a longer dashed token such as
`UNK-01-D1-profile-config` is not the citation token `UNK-01`.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools._known_deviation_identifiers as helper
from tools._docs_markdown import DocFile

pytestmark = pytest.mark.contract


def _doc(name: str, *lines: str) -> DocFile:
    return DocFile(path=Path(name), rel_path=name, lines=list(lines))


class TestCanonicalIdHeaderRegex:
    def test_legacy_heading_with_colon_title(self) -> None:
        match = helper._CANONICAL_ID_HEADER_RE.match("### MCP-004: Some title")
        assert match is not None and match.group(1) == "MCP-004"

    def test_consolidated_heading_without_title(self) -> None:
        match = helper._CANONICAL_ID_HEADER_RE.match("#### RAG-003")
        assert match is not None and match.group(1) == "RAG-003"

    def test_wrong_heading_level_or_title_without_colon(self) -> None:
        assert helper._CANONICAL_ID_HEADER_RE.match("## RAG-003") is None
        assert helper._CANONICAL_ID_HEADER_RE.match("##### RAG-003") is None
        assert helper._CANONICAL_ID_HEADER_RE.match("### RAG-003 title") is None


class TestCollectGovernanceHeadingCounts:
    def test_counts_across_documents_and_duplicates(self) -> None:
        counts = helper.collect_governance_heading_counts(
            [
                _doc("governance.md", "### UNK-01: one", "#### NC-22"),
                _doc("area.md", "### UNK-01: duplicate", "### MCP-004: other"),
            ]
        )
        assert counts == {"UNK-01": 2, "NC-22": 1, "MCP-004": 1}

    def test_part_two_headings_are_not_excluded(self) -> None:
        counts = helper.collect_governance_heading_counts(
            [
                _doc(
                    "governance.md",
                    "## Part 2: Needs Confirmation Inventory",
                    "#### NC-01",
                )
            ]
        )
        assert counts == {"NC-01": 1}


class TestFindUnresolvedIdentifiers:
    def test_identifier_with_exactly_one_heading_is_clean(self) -> None:
        adr = _doc("adr_02_01_017_x.md", "See UNK-01 and NC-22.")
        counts = {"UNK-01": 1, "NC-22": 1}
        assert helper.find_unresolved_identifiers([adr], counts) == []

    def test_identifier_without_heading_is_reported(self) -> None:
        adr = _doc("adr_02_01_017_x.md", "See UNK-09.")
        issues = helper.find_unresolved_identifiers([adr], {})
        assert [(i.file, i.line_no, i.severity) for i in issues] == [
            ("adr/adr_02_01_017_x.md", 1, "ERROR")
        ]
        assert "has no entry in the canonical Known Issue document" in issues[0].message

    def test_identifier_with_several_headings_is_reported(self) -> None:
        adr = _doc("adr_02_01_017_x.md", "See NC-03.")
        issues = helper.find_unresolved_identifiers([adr], {"NC-03": 2})
        assert (
            "has 2 entries in the canonical Known Issue document" in issues[0].message
        )

    def test_longer_dashed_token_is_not_the_citation_token(self) -> None:
        adr = _doc(
            "adr_02_01_017_x.md", "Plan-local UNK-01-D1-profile-config stays local."
        )
        assert helper.find_unresolved_identifiers([adr], {}) == []
