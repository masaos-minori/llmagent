"""tests/tools/test_check_adr_structure.py
Tests for tools/check_adr_structure.py.

Each scenario builds an in-memory DocFile (a small set of lines) and calls
check_known_deviations_heading()/check_notes_references_drift() directly --
matching tests/tools/test_check_adr_reference.py's direct-function-call
pattern. Live docs/10_adr/*.md validation is exercised separately by running the
tool against the real repository, not duplicated here as a unit test.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tools._docs_markdown import DocFile, discover_md_files
from tools.check_adr_structure import (
    _ADR_FILE_RE,
    _ALLOWED_STATUSES,
    _HEADING_ORDER,
    _LEDGER_DOC,
    _OPTIONAL_HEADINGS,
    _REQUIRED_HEADINGS,
    _ledger_ids_from_lines,
    check_approval_record_format,
    check_decision_identifiers,
    check_known_deviations_heading,
    check_notes_references_drift,
    check_pending_approval_form,
    check_reverse_references,
    check_section_headings,
    check_status_values,
    check_template_residue,
    parse_ledger_entry_adrs,
)


def _adr_names_from_index() -> set[str]:
    text = (
        Path(__file__).resolve().parents[2] / "docs" / "10_adr" / "adr_01_index.md"
    ).read_text(encoding="utf-8")
    names = set(re.findall(r"10_adr/(adr_02_\d\d_\d{3}_[a-z0-9-]+\.md)", text))
    assert names, "adr_01_index.md cites no adr_02_* path"
    return names


def _doc(*lines: str) -> DocFile:
    return DocFile(
        path=Path("adr_02_99_999_test.md"),
        rel_path="adr_02_99_999_test.md",
        lines=list(lines),
    )


class TestCheckKnownDeviationsHeading:
    def test_missing_known_deviations_heading_flagged_error(self) -> None:
        doc = _doc(
            "## Implementation Notes",
            "",
            "some notes",
            "",
            "## Review Triggers",
        )
        issues = check_known_deviations_heading([doc])
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_02_99_999_test.md"
        assert "Known Deviations" in issues[0].message

    def test_present_known_deviations_heading_not_flagged(self) -> None:
        doc = _doc(
            "## Implementation Notes",
            "",
            "## Known Deviations",
            "",
            "no deviations",
        )
        assert check_known_deviations_heading([doc]) == []


class TestCheckNotesReferencesDrift:
    def test_notes_path_absent_from_references_flagged_warning(self) -> None:
        doc = _doc(
            "## Implementation Notes",
            "",
            "Uses `scripts/foo.py` to do the thing.",
            "",
            "## Related Documents",
            "",
            "## Implementation References",
            "",
            "- `scripts/bar.py` — unrelated file",
            "",
            "## Completion Checklist",
        )
        issues = check_notes_references_drift([doc])
        assert len(issues) == 1
        assert issues[0].severity == "WARNING"
        assert issues[0].file == "adr_02_99_999_test.md"
        assert "scripts/foo.py" in issues[0].message

    def test_notes_path_present_in_references_not_flagged(self) -> None:
        doc = _doc(
            "## Implementation Notes",
            "",
            "Uses `scripts/foo.py` to do the thing.",
            "",
            "## Related Documents",
            "",
            "## Implementation References",
            "",
            "- `scripts/foo.py` — the same file",
            "",
            "## Completion Checklist",
        )
        assert check_notes_references_drift([doc]) == []

    def test_notes_with_zero_paths_not_flagged_regardless_of_references(
        self,
    ) -> None:
        doc = _doc(
            "## Implementation Notes",
            "",
            "現在の実装がDecisionをどのように実現しているかを簡潔に記載する。",
            "",
            "## Related Documents",
            "",
            "## Implementation References",
            "",
            "- `scripts/unrelated.py` — not cited by Notes at all",
            "",
            "## Completion Checklist",
        )
        assert check_notes_references_drift([doc]) == []


def _full_adr(*, omit: str | None = None, extra: str | None = None) -> DocFile:
    titles = [t for t in _REQUIRED_HEADINGS if t != omit]
    lines = [f"## {t}" for t in titles]
    if extra:
        lines.insert(3, f"## {extra}")
    return _doc(*lines)


class TestCheckSectionHeadings:
    def test_complete_adr_has_no_findings(self) -> None:
        assert check_section_headings([_full_adr()]) == []

    def test_conditional_sections_between_invariants_and_verification_are_allowed(
        self,
    ) -> None:
        titles = list(_HEADING_ORDER)
        doc = _doc(*[f"## {t}" for t in titles])
        assert check_section_headings([doc]) == []

    def test_unknown_heading_is_reported(self) -> None:
        issues = check_section_headings([_full_adr(extra="Traceability")])
        assert any("not an allowed ADR heading" in i.message for i in issues)

    def test_missing_required_heading_is_reported(self) -> None:
        issues = check_section_headings([_full_adr(omit="Status")])
        assert [i.message for i in issues] == ["missing required heading '## Status'"]

    def test_out_of_order_heading_is_reported(self) -> None:
        lines = [f"## {t}" for t in _REQUIRED_HEADINGS]
        lines[0], lines[1] = lines[1], lines[0]
        issues = check_section_headings([_doc(*lines)])
        assert any("out of order" in i.message for i in issues)

    def test_non_adr_files_are_ignored(self) -> None:
        doc = DocFile(
            path=Path("adr_01_index.md"), rel_path="adr_01_index.md", lines=["## X"]
        )
        assert check_section_headings([doc]) == []

    def test_headings_inside_code_fences_are_ignored(self) -> None:
        lines = [f"## {t}" for t in _REQUIRED_HEADINGS]
        lines += ["```", "## Not A Heading", "```"]
        assert check_section_headings([_doc(*lines)]) == []


class TestOptionalHeading:
    def test_adr_without_the_optional_heading_passes(self) -> None:
        assert "Alternatives Considered" not in _REQUIRED_HEADINGS
        assert check_section_headings([_full_adr()]) == []

    def test_optional_heading_after_rationale_passes(self) -> None:
        titles = list(_REQUIRED_HEADINGS)
        at = titles.index("Rationale") + 1
        titles[at:at] = list(_OPTIONAL_HEADINGS)
        assert check_section_headings([_doc(*[f"## {t}" for t in titles])]) == []

    def test_optional_heading_after_consequences_is_out_of_order(self) -> None:
        titles = list(_REQUIRED_HEADINGS)
        at = titles.index("Consequences") + 1
        titles[at:at] = list(_OPTIONAL_HEADINGS)
        issues = check_section_headings([_doc(*[f"## {t}" for t in titles])])
        assert any("out of order" in i.message for i in issues)

    def test_heading_order_places_it_between_rationale_and_consequences(self) -> None:
        order = list(_HEADING_ORDER)
        optional = order.index(_OPTIONAL_HEADINGS[0])
        assert order.index("Rationale") + 1 == optional
        assert optional == order.index("Consequences") - 1


_DATED_RECORD = (
    "- **Approved By**: repository owner",
    "- **Approval Date**: 2026-12-03",
    "- **Approval Reference**: Maintainer statement, session of 2026-12-03",
)


def _accepted(*record: str, status: str = "Accepted", heading: bool = True) -> DocFile:
    lines = ["## Status", "", status, "", "## Approval", ""]
    if heading:
        lines += ["### Approval Record", "", *record]
    return _doc(*lines)


def _messages(doc: DocFile) -> list[str]:
    return [i.message for i in check_approval_record_format([doc])]


class TestCheckApprovalRecordFormat:
    def test_dated_record_passes(self) -> None:
        assert _messages(_accepted(*_DATED_RECORD)) == []

    def test_legacy_not_recorded_date_passes(self) -> None:
        record = (
            "- **Approved By**: Task-level approval decision (repository owner)",
            "- **Approval Date**: Not recorded (individual dates are not recorded)",
            "- **Approval Reference**: governance_01 ADR Acceptance Evidence Standard",
        )
        assert _messages(_accepted(*record)) == []

    def test_two_bullet_sets_pass(self) -> None:
        assert _messages(_accepted(*_DATED_RECORD, "", *_DATED_RECORD)) == []

    def test_missing_record_heading_is_reported(self) -> None:
        issues = check_approval_record_format([_accepted(heading=False)])
        assert [i.message for i in issues] == [
            "Accepted ADR has no '### Approval Record' section"
        ]
        assert issues[0].severity == "ERROR"
        assert issues[0].line_no == 0

    def test_each_missing_key_is_reported(self) -> None:
        keys = ("Approved By", "Approval Date", "Approval Reference")
        for index, key in enumerate(keys):
            record = [b for i, b in enumerate(_DATED_RECORD) if i != index]
            assert _messages(_accepted(*record)) == [
                f"Approval Record has no '{key}' bullet"
            ]

    def test_placeholder_values_are_reported(self) -> None:
        for value in ("pending", "TBD", "", "N/A", "-", "—"):
            record = (
                f"- **Approved By**: {value}".rstrip(),
                _DATED_RECORD[1],
                _DATED_RECORD[2],
            )
            assert _messages(_accepted(*record)) == [
                "Approval Record 'Approved By' is a placeholder"
            ], value

    def test_malformed_date_is_reported(self) -> None:
        for value in ("2026/12/01", "yesterday", "pending"):
            record = (
                _DATED_RECORD[0],
                f"- **Approval Date**: {value}",
                _DATED_RECORD[2],
            )
            assert len(_messages(_accepted(*record))) == 1, value

    def test_proposed_and_withdrawn_adrs_are_not_checked(self) -> None:
        assert _messages(_accepted(heading=False, status="Proposed")) == []
        assert _messages(_accepted(heading=False, status="Withdrawn")) == []

    def test_non_adr_files_are_ignored(self) -> None:
        doc = DocFile(
            path=Path("adr_01_index.md"),
            rel_path="adr_01_index.md",
            lines=["## Status", "", "Accepted"],
        )
        assert check_approval_record_format([doc]) == []


class TestCheckTemplateResidue:
    def test_instruction_text_is_reported(self) -> None:
        issues = check_template_residue([_doc("Briefly describe how it works.")])
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"

    def test_global_invariant_id_is_reported(self) -> None:
        issues = check_template_residue([_doc("See INV-024 for details.")])
        assert len(issues) == 1
        assert "ADR-local" in issues[0].message

    def test_local_invariant_id_is_accepted(self) -> None:
        assert check_template_residue([_doc("See ADR-014 INV-02.")]) == []


class TestAdrFileNamePattern:
    @pytest.mark.repo_scan
    def test_every_real_adr_file_matches(self) -> None:
        adr_dir = Path(__file__).resolve().parents[2] / "docs" / "10_adr"
        names = sorted(p.name for p in adr_dir.glob("adr_02_*.md"))
        assert set(names) == _adr_names_from_index()
        assert [n for n in names if not _ADR_FILE_RE.match(n)] == []

    def test_old_shape_does_not_match(self) -> None:
        assert _ADR_FILE_RE.match("adr_02_001_x.md") is None

    def test_missing_heading_in_new_shape_fixture_is_reported(self) -> None:
        doc = _doc("# ADR-999", "", "## Context")
        issues = check_section_headings([doc])
        assert issues, "check_section_headings skipped a new-shape ADR file"


class TestCheckStatusValues:
    def test_every_allowed_value_is_accepted(self) -> None:
        for value in _ALLOWED_STATUSES:
            doc = _doc("## Status", "", value, "", "## Summary")
            assert check_status_values([doc]) == []

    def test_unknown_value_is_reported(self) -> None:
        issues = check_status_values([_doc("## Status", "", "Draft", "", "## Summary")])
        assert [(i.severity, i.line_no) for i in issues] == [("ERROR", 3)]
        assert "Draft" in issues[0].message

    def test_value_followed_by_a_paragraph_is_accepted(self) -> None:
        doc = _doc("## Status", "", "Withdrawn", "", "The text below is a record.")
        assert check_status_values([doc]) == []

    def test_status_without_a_value_is_reported(self) -> None:
        issues = check_status_values([_doc("## Status", "", "## Summary")])
        assert [i.message for i in issues] == ["'## Status' has no value"]

    def test_missing_status_heading_is_left_to_the_heading_check(self) -> None:
        assert check_status_values([_doc("## Summary", "", "Accepted")]) == []

    def test_non_adr_files_are_ignored(self) -> None:
        doc = DocFile(
            path=Path("adr_01_index.md"),
            rel_path="adr_01_index.md",
            lines=["## Status", "", "Draft"],
        )
        assert check_status_values([doc]) == []

    def test_allowed_values_match_the_policy_document(self) -> None:
        policy = (
            Path(__file__).resolve().parents[2]
            / "docs"
            / "00_governance"
            / "governance_01_documentation-policy.md"
        ).read_text(encoding="utf-8")
        section = policy.split("## ADR Status Definitions", 1)[1].split("\n#", 1)[0]
        defined = {
            line.split("`")[1]
            for line in section.splitlines()
            if line.startswith("- `")
        }
        assert defined == set(_ALLOWED_STATUSES)


_PENDING = (
    "- **Current Decision Approval (pending)**: Changed text awaits approval; "
    "it is tracked by AAL-001. No approval is recorded here."
)


def _approval_doc(*bullets: str) -> DocFile:
    return _doc(
        "## Approval",
        "",
        "### Required Reviewers",
        "",
        "### Approval Record",
        "",
        *bullets,
        "",
        "## Related ADRs",
    )


class TestCheckPendingApprovalForm:
    def test_resolving_id_is_accepted(self) -> None:
        issues = check_pending_approval_form(
            [_approval_doc(_PENDING)], frozenset({"AAL-001"})
        )
        assert issues == []

    def test_bullet_without_an_id_is_reported(self) -> None:
        bullet = "- **Current Decision Approval (pending)**: Changed text."
        issues = check_pending_approval_form([_approval_doc(bullet)], frozenset())
        assert [i.severity for i in issues] == ["ERROR"]
        assert "cites no" in issues[0].message

    def test_unresolved_id_is_reported(self) -> None:
        issues = check_pending_approval_form(
            [_approval_doc(_PENDING)], frozenset({"AAL-002"})
        )
        assert len(issues) == 1
        assert "AAL-001" in issues[0].message

    def test_withdrawal_record_is_not_checked(self) -> None:
        doc = _doc(
            "### Withdrawal Approval Record",
            "",
            "- **Current Decision Approval (pending)**: no ID here",
        )
        assert check_pending_approval_form([doc], frozenset()) == []

    def test_bullet_outside_the_approval_record_is_ignored(self) -> None:
        doc = _doc("## Summary", "", _PENDING)
        assert check_pending_approval_form([doc], frozenset()) == []

    def test_fenced_bullet_is_ignored(self) -> None:
        doc = _doc("### Approval Record", "```", _PENDING, "```")
        assert check_pending_approval_form([doc], frozenset()) == []

    def test_non_adr_files_are_ignored(self) -> None:
        doc = DocFile(
            path=Path("adr_01_index.md"),
            rel_path="adr_01_index.md",
            lines=["### Approval Record", _PENDING],
        )
        assert check_pending_approval_form([doc], frozenset()) == []

    def test_recorded_approval_of_an_existing_entry_is_reported(self) -> None:
        """A non-pending Approval Record bullet citing a listed entry is an approved-but-active entry."""
        bullet = (
            "- **Current Decision Approval (amendment, 2026-12-04)**: Reworded text. "
            "Was AAL-001."
        )
        issues = check_pending_approval_form(
            [_approval_doc(bullet)], frozenset({"AAL-001"})
        )
        assert [i.severity for i in issues] == ["ERROR"]
        assert "still listed in the ledger" in issues[0].message

    def test_historical_id_without_an_entry_is_not_reported(self) -> None:
        """A citation of an id that is no longer listed is not an approved-but-active entry."""
        bullet = (
            "- **Current Decision Approval (amendment, 2026-12-04)**: Reworded text. "
            "Was AAL-002."
        )
        assert (
            check_pending_approval_form([_approval_doc(bullet)], frozenset({"AAL-001"}))
            == []
        )

    def test_pending_bullet_behaviour_is_unchanged_by_the_new_condition(self) -> None:
        issues = check_pending_approval_form(
            [_approval_doc(_PENDING)], frozenset({"AAL-001"})
        )
        assert issues == []


class TestCheckReverseReferences:
    """The reverse direction: every active entry must be cited by a pending bullet."""

    def test_bidirectionally_consistent_fixture_passes(self) -> None:
        doc = _approval_doc(_PENDING)
        assert check_reverse_references([doc], {"AAL-001": ("ADR-999", 6)}) == []

    def test_uncited_entry_is_reported(self) -> None:
        doc = _approval_doc(_PENDING)
        issues = check_reverse_references([doc], {"AAL-002": ("ADR-999", 6)})
        assert [i.severity for i in issues] == ["ERROR"]
        assert "AAL-002" in issues[0].message
        assert issues[0].file == _LEDGER_DOC.name
        assert issues[0].line_no == 6

    def test_a_name_outside_the_approval_record_does_not_count(self) -> None:
        doc = _doc("## Decision", "", "It is tracked by AAL-001.")
        issues = check_reverse_references([doc], {"AAL-001": ("ADR-999", 3)})
        assert len(issues) == 1

    def test_pending_bullet_inside_a_fenced_block_does_not_count(self) -> None:
        doc = _approval_doc("```", _PENDING, "```")
        issues = check_reverse_references([doc], {"AAL-001": ("ADR-999", 6)})
        assert len(issues) == 1

    def test_pending_bullet_in_another_adr_does_not_cover_the_entry(self) -> None:
        doc = _approval_doc(_PENDING)
        issues = check_reverse_references([doc], {"AAL-001": ("ADR-100", 3)})
        assert len(issues) == 1
        assert "ADR-100" in issues[0].message

    def test_non_adr_files_are_ignored(self) -> None:
        doc = DocFile(
            path=Path("adr_01_index.md"),
            rel_path="adr_01_index.md",
            lines=["### Approval Record", _PENDING],
        )
        assert check_reverse_references([doc], {}) == []


class TestParseLedgerEntryAdrs:
    """Only Part 5 Active Items entries are active, so only those are returned."""

    def test_active_items_entries_are_collected(self) -> None:
        lines = [
            "## Part 5: ADR Approval Ledger",
            "",
            "### Rules",
            "",
            "### Active Items",
            "",
            "#### AAL-001",
            "",
            "- **ID:** AAL-001",
            "- **ADR:** ADR-003",
        ]
        assert parse_ledger_entry_adrs(lines) == {"AAL-001": ("ADR-003", 7)}

    def test_entries_outside_active_items_are_skipped(self) -> None:
        lines = [
            "## Part 5: ADR Approval Ledger",
            "",
            "### Entry Fields",
            "",
            "#### AAL-001",
            "",
            "- **ID:** AAL-001",
            "- **ADR:** ADR-003",
        ]
        assert parse_ledger_entry_adrs(lines) == {}

    def test_entry_without_an_adr_field_is_skipped(self) -> None:
        lines = [
            "## Part 5: ADR Approval Ledger",
            "",
            "### Active Items",
            "",
            "#### AAL-001",
            "",
            "- **ID:** AAL-001",
            "- **Approver:** Not recorded",
        ]
        assert parse_ledger_entry_adrs(lines) == {}


class TestLedgerIds:
    def test_entry_headings_are_collected(self) -> None:
        lines = [
            "#### AAL-001",
            "- **ID:** AAL-001",
            "#### AAL-014",
            "#### SHARED-001",
            "### Rules",
        ]
        assert _ledger_ids_from_lines(lines) == frozenset({"AAL-001", "AAL-014"})

    def test_live_ledger_keeps_the_active_items_section(self) -> None:
        # No entry is a valid state: an entry is removed once its approval is recorded.
        # A renamed heading would also read as empty, so pin the headings themselves.
        lines = _LEDGER_DOC.read_text(encoding="utf-8").splitlines()
        part5 = lines.index("## Part 5: ADR Approval Ledger")
        assert "### Active Items" in lines[part5:]


def _adr_doc(name: str, *lines: str) -> DocFile:
    return DocFile(
        path=Path(name),
        rel_path=name,
        lines=list(lines),
    )


_IDENTIFIED = (
    "## Status",
    "Accepted",
    "## Decision",
    "1. DD-01: first rule.",
    "2. DD-02: second rule.",
    "DD-03 is not used.",
    "4. DD-04: fourth rule.",
    "   continues item four, see ADR-902 DD-01.",
    "### Subsection",
    "5. DD-05: see ADR-902 DD-01.",
    "```python",
    'marker = "DD-07"',
    "```",
    "## Consequences",
    "consequences",
    "## Approval",
    "1. Approved 2026-01-01. References DD-99 in the approval record.",
    "## Known Deviations",
    "None.",
    "## Keywords",
    "kw",
)
_TARGET = (
    "# ADR-902: fixture target",
    "## Status",
    "Accepted",
    "## Decision",
    "### Decision Details",
    "1. DD-01: one.",
    "2. DD-02: two.",
    "DD-03 is not used.",
    "## Consequences",
    "consequences",
    "## Known Deviations",
    "None.",
)


class TestCheckDecisionIdentifiers:
    def test_identifier_shaped_list_is_accepted(self) -> None:
        docs = [
            _adr_doc("adr_02_99_901_fixture.md", "# ADR-901: fixture", *_IDENTIFIED),
            _adr_doc("adr_02_99_902_fixture.md", *_TARGET),
        ]
        assert check_decision_identifiers(docs) == []

    def test_identifier_that_does_not_equal_its_list_number_is_reported(self) -> None:
        doc = _adr_doc(
            "adr_02_99_901_fixture.md",
            "# ADR-901: fixture",
            "## Decision",
            "1. DD-01: one.",
            "2. DD-03: two.",
            "## Known Deviations",
            "None.",
        )
        issues = check_decision_identifiers([doc])
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_02_99_901_fixture.md"
        assert issues[0].line_no == 4
        assert "does not equal its list number" in issues[0].message

    def test_duplicate_identifier_is_reported(self) -> None:
        doc = _adr_doc(
            "adr_02_99_901_fixture.md",
            "# ADR-901: fixture",
            "## Decision",
            "1. DD-01: one.",
            "2. DD-01: two.",
            "## Known Deviations",
            "None.",
        )
        issues = check_decision_identifiers([doc])
        assert len(issues) == 2
        assert [i.line_no for i in issues] == [4, 4]
        assert any("one identifier names exactly one item" in i.message for i in issues)

    def test_partially_identified_list_is_reported_on_the_missing_item(self) -> None:
        doc = _adr_doc(
            "adr_02_99_901_fixture.md",
            "# ADR-901: fixture",
            "## Decision",
            "1. DD-01: one.",
            "2. DD-02: two.",
            "3. third item without an identifier.",
            "## Known Deviations",
            "None.",
        )
        issues = check_decision_identifiers([doc])
        assert len(issues) == 1
        assert issues[0].line_no == 5
        assert "carries no DD-NN identifier" in issues[0].message

    def test_list_with_no_identifier_is_accepted(self) -> None:
        doc = _adr_doc(
            "adr_02_99_901_fixture.md",
            "# ADR-901: fixture",
            "## Decision",
            "### Decision Details",
            "1. one.",
            "2. two.",
            "see Decision Detail #2.",
            "## Known Deviations",
            "None.",
        )
        assert check_decision_identifiers([doc]) == []

    def test_citation_to_a_decision_that_does_not_exist_is_reported(self) -> None:
        docs = [
            _adr_doc("adr_02_99_902_fixture.md", *_TARGET),
            _adr_doc(
                "adr_02_99_903_fixture.md",
                "# ADR-903: fixture",
                "## Decision",
                "1. see ADR-902 DD-05 for the rule.",
                "## Known Deviations",
                "None.",
            ),
        ]
        issues = check_decision_identifiers(docs)
        assert len(issues) == 1
        assert issues[0].file == "adr_02_99_903_fixture.md"
        assert issues[0].line_no == 3
        assert "does not identify that decision item" in issues[0].message

    def test_citation_to_a_reserved_identifier_is_reported(self) -> None:
        docs = [
            _adr_doc("adr_02_99_902_fixture.md", *_TARGET),
            _adr_doc(
                "adr_02_99_903_fixture.md",
                "# ADR-903: fixture",
                "## Decision",
                "1. see ADR-902 DD-03 for the rule.",
                "## Known Deviations",
                "None.",
            ),
        ]
        issues = check_decision_identifiers(docs)
        assert len(issues) == 1
        assert issues[0].line_no == 3
        assert "is declared unused in adr_02_99_902_fixture.md" in issues[0].message

    def test_reserved_identifier_used_by_an_item_is_reported(self) -> None:
        doc = _adr_doc(
            "adr_02_99_901_fixture.md",
            "# ADR-901: fixture",
            "## Decision",
            "1. DD-01: one.",
            "DD-01 is not used.",
            "## Known Deviations",
            "None.",
        )
        issues = check_decision_identifiers([doc])
        assert len(issues) == 1
        assert issues[0].line_no == 4
        assert "declared unused and used by a decision item" in issues[0].message

    def test_identifier_citation_without_an_adr_name_is_reported(self) -> None:
        doc = _adr_doc(
            "adr_02_99_901_fixture.md",
            "# ADR-901: fixture",
            "## Decision",
            "1. DD-01: one.",
            "The rule is also stated in DD-02 of the same ADR.",
            "and in ADR-888 DD-07 elsewhere.",
            "## Known Deviations",
            "None.",
        )
        issues = check_decision_identifiers([doc])
        assert len(issues) == 2
        assert issues[0].line_no == 4
        assert "is not a decision-item identifier here" in issues[0].message
        assert issues[1].line_no == 5
        assert "no ADR body file defines ADR-888" in issues[1].message

    def test_approval_and_known_deviations_text_is_not_read(self) -> None:
        doc = _adr_doc(
            "adr_02_99_901_fixture.md",
            "# ADR-901: fixture",
            "## Decision",
            "1. DD-01: one.",
            "## Approval",
            "1. Approved on 2026-01-01 as DD-01, see ADR-888 DD-07.",
            "## Known Deviations",
            "DD-09 is referenced here.",
            "## Keywords",
            "kw",
        )
        assert check_decision_identifiers([doc]) == []

    @pytest.mark.repo_scan
    def test_current_repository_has_no_identifier_and_no_finding(self) -> None:
        adr_dir = Path(__file__).resolve().parents[2] / "docs" / "10_adr"
        docs = discover_md_files(adr_dir, prefix="")
        assert {d.path.name for d in docs} == _adr_names_from_index() | {
            "adr_00_document-guide.md",
            "adr_01_index.md",
        }
        assert check_decision_identifiers(docs) == []
