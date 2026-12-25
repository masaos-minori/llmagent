"""tests/tools/test_adr_decision_identifier_rules.py
Companion for tools/_adr_decision_identifier_rules.py (toolcov002 REQ-002;
issues/20261225-194709_toolcov002_coverage-measure-tools.md).

The helper is imported directly, not through `tools/check_adr_structure.py`, so its
notation constants, list-scoping helpers, and the six `check_decision_identifiers`
finding kinds are each pinned by name. Documents are in-memory `DocFile` fixtures;
the live `docs/10_adr/` tree is checked by the parent checker gate, not here.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools._adr_decision_identifier_rules as helper
from tools._docs_markdown import DocFile

pytestmark = pytest.mark.contract


def _adr(name: str, *lines: str) -> DocFile:
    return DocFile(path=Path(name), rel_path=name, lines=list(lines))


class TestNotationConstants:
    """The regexes and section names the rules parse with."""

    def test_host_headings_are_decision_and_decision_details(self) -> None:
        assert set(helper._DECISION_HOST_RES) == {"## Decision", "### Decision Details"}
        assert helper._DECISION_HOST_RES["## Decision"].match("## Decision")
        assert helper._DECISION_HOST_RES["## Decision"].match("## Decision  ")
        assert helper._DECISION_HOST_RES["## Decision"].match("## Decisions") is None
        assert helper._DECISION_HOST_RES["### Decision Details"].match(
            "### Decision Details"
        )

    def test_item_and_identifier_regexes(self) -> None:
        item = helper._DD_ITEM_RE.match("12. some item")
        assert item is not None and item.group(1) == "12"
        assert helper._DD_ITEM_RE.match("12.item") is None
        glued = helper._DD_ITEM_ID_RE.match("1. DD-01: item")
        assert glued is not None and glued.group(2) == "DD-01"
        assert helper._DD_ITEM_ID_RE.match("1. DD-1: item") is None
        found = helper._DD_ID_RE.search("see DD-07 here")
        assert found is not None and found.group(0) == "DD-07"

    def test_attribution_and_gap_regexes(self) -> None:
        # An attributed citation is an `ADR-NNN ` prefix directly before the token.
        assert helper._DD_ATTRIBUTION_RE.search("cites ADR-017 ") is not None
        assert helper._DD_ATTRIBUTION_RE.search("cites ADR-017 inline") is None
        gap = helper._DD_GAP_RE.match("DD-03 is not used.")
        assert gap is not None and gap.group(1) == "DD-03"
        assert helper._DD_GAP_RE.match("DD-03 is not used") is None

    def test_protected_sections(self) -> None:
        assert helper._PROTECTED_SECTIONS == ("Approval", "Known Deviations")


class TestUnscannedLines:
    """Fenced code bodies and the protected sections are never identifier input."""

    def test_fenced_block_is_skipped(self) -> None:
        skipped = helper._unscanned_lines(
            ["## Decision", "```", "1. DD-99: in fence", "```", "body"]
        )
        assert skipped == {2, 3, 4}

    def test_protected_sections_are_skipped_to_the_next_heading(self) -> None:
        lines = [
            "## Decision",
            "item",
            "## Approval",
            "DD-01 in approval",
            "## Known Deviations",
            "DD-02 in deviations",
        ]
        skipped = helper._unscanned_lines(lines)
        assert skipped == {3, 4, 5, 6}


class TestDecisionList:
    """Scoping the document to its one decision-item list."""

    def test_no_host_returns_none(self) -> None:
        assert helper._decision_list(["## Context", "1. text"], set()) is None

    def test_decision_heading_wins_over_decision_details(self) -> None:
        doc = _adr(
            "adr_02_11_101_alpha.md",
            "## Decision",
            "1. DD-01: alpha item",
            "### Decision Details",
            "1. DD-01: nested item",
        ).lines
        found = helper._decision_list(doc, set())
        assert found is not None
        host, _start, end, items = found
        assert host == "## Decision"
        # The `##` host span covers the nested `###` subsection.
        assert end == len(doc)
        assert items == [(2, 1, 3), (4, 1, 4)]

    def test_decision_details_host_ends_at_the_next_heading(self) -> None:
        doc = ["### Decision Details", "1. DD-01: a", "2. DD-02: b", "## Approval"]
        found = helper._decision_list(doc, set())
        assert found is not None
        host, _start, end, items = found
        assert host == "### Decision Details"
        assert end == 3
        assert items == [(2, 1, 2), (3, 2, 3)]

    def test_item_blocks_run_to_the_next_item(self) -> None:
        doc = ["## Decision", "1. DD-01: a", "continuation", "2. DD-02: b"]
        found = helper._decision_list(doc, set())
        assert found is not None
        assert found[3] == [(2, 1, 3), (4, 2, 4)]


class TestAdrId:
    def test_adr_body_filename_maps_to_identifier(self) -> None:
        assert helper._adr_id("docs/10_adr/adr_02_11_101_alpha.md") == "ADR-101"
        assert helper._adr_id("adr_02_01_017_x.md") == "ADR-017"

    def test_non_adr_name_returns_none(self) -> None:
        assert helper._adr_id("adr_01_index.md") is None


class TestCheckDecisionIdentifiers:
    """Each of the six checks reports its ERROR kind; a clean list reports nothing."""

    _CLEAN = _adr(
        "adr_02_11_101_alpha.md",
        "## Decision",
        "1. DD-01: first item",
        "2. DD-02: second item",
        "DD-03 is not used.",
        "## Approval",
        "Approved 2026-01-01.",
        "## Known Deviations",
        "None.",
    )

    def test_clean_document_reports_nothing(self) -> None:
        assert helper.check_decision_identifiers([self._CLEAN]) == []

    def test_positional_list_reports_nothing(self) -> None:
        doc = _adr("adr_02_11_101_alpha.md", "## Decision", "1. a", "2. b")
        assert helper.check_decision_identifiers([doc]) == []

    def test_identifier_not_equal_to_list_number(self) -> None:
        doc = _adr("adr_02_11_101_alpha.md", "## Decision", "3. DD-04: item")
        issues = helper.check_decision_identifiers([doc])
        assert any(
            "does not equal its list number" in issue.message for issue in issues
        )

    def test_identifier_not_glued_to_the_number(self) -> None:
        doc = _adr("adr_02_11_101_alpha.md", "## Decision", "2. item mentions DD-02")
        issues = helper.check_decision_identifiers([doc])
        assert any(
            "must sit immediately after the item number" in issue.message
            for issue in issues
        )

    def test_duplicated_identifier(self) -> None:
        doc = _adr(
            "adr_02_11_101_alpha.md",
            "## Decision",
            "1. DD-01: a",
            "2. DD-01: b",
        )
        issues = helper.check_decision_identifiers([doc])
        assert any(
            "one identifier names exactly one item" in issue.message for issue in issues
        )

    def test_missing_identifier_in_partly_identified_list(self) -> None:
        doc = _adr(
            "adr_02_11_101_alpha.md",
            "## Decision",
            "1. DD-01: a",
            "2. plain item",
        )
        issues = helper.check_decision_identifiers([doc])
        assert any(
            "carries no DD-NN identifier while other items" in issue.message
            for issue in issues
        )

    def test_gap_declared_unused_but_used(self) -> None:
        doc = _adr(
            "adr_02_11_101_alpha.md",
            "## Decision",
            "1. DD-03: used item",
            "DD-03 is not used.",
        )
        issues = helper.check_decision_identifiers([doc])
        assert any(
            "is declared unused and used by a decision item" in issue.message
            for issue in issues
        )

    def test_bare_identifier_outside_an_item_line(self) -> None:
        doc = _adr(
            "adr_02_11_101_alpha.md",
            "## Decision",
            "1. DD-01: a",
            "prose mentions DD-02 here",
        )
        issues = helper.check_decision_identifiers([doc])
        assert any(
            "is not a decision-item identifier here" in issue.message
            for issue in issues
        )

    def test_citation_to_unknown_adr(self) -> None:
        doc = _adr(
            "adr_02_12_102_beta.md",
            "## Decision",
            "1. DD-01: a",
            "cites ADR-999 DD-01",
        )
        issues = helper.check_decision_identifiers([doc])
        assert any(
            "no ADR body file defines ADR-999" in issue.message for issue in issues
        )

    def test_citation_to_declared_unused_identifier(self) -> None:
        alpha = self._CLEAN
        beta = _adr(
            "adr_02_12_102_beta.md",
            "## Decision",
            "1. DD-01: b",
            "cites ADR-101 DD-03",
        )
        issues = helper.check_decision_identifiers([alpha, beta])
        assert any(
            "ADR-101 DD-03 is declared unused" in issue.message for issue in issues
        )

    def test_citation_to_undeclared_identifier(self) -> None:
        alpha = self._CLEAN
        beta = _adr(
            "adr_02_12_102_beta.md",
            "## Decision",
            "1. DD-01: b",
            "cites ADR-101 DD-09",
        )
        issues = helper.check_decision_identifiers([alpha, beta])
        assert any(
            "ADR-101 DD-09: adr_02_11_101_alpha.md does not identify" in issue.message
            for issue in issues
        )

    def test_valid_citation_reports_nothing(self) -> None:
        alpha = self._CLEAN
        beta = _adr(
            "adr_02_12_102_beta.md",
            "## Decision",
            "1. DD-01: b",
            "cites ADR-101 DD-01",
        )
        assert helper.check_decision_identifiers([alpha, beta]) == []

    def test_non_adr_documents_are_skipped(self) -> None:
        doc = _adr("notes.md", "prose mentions DD-07 and UNK-01 here")
        assert helper.check_decision_identifiers([doc]) == []
