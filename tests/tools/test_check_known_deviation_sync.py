"""tests/tools/test_check_known_deviation_sync.py
Tests for tools/check_known_deviation_sync.py.

Each scenario builds its own minimal fixture pair (one canonical Known Issues
document, one ADR document) under an isolated `tmp_path` subdirectory, then
calls the tool's parsing/cross-check functions directly -- matching
tests/tools/test_check_compat_shims.py's tmp_path-fixture-test pattern. Live
`docs/`-tree validation (AC-1..AC-5) is out of scope for this file; see the
source implementation procedure's Out of scope section.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import tools.check_known_deviation_sync as kdsync
from tools._docs_consistency_lib import report_and_exit
from tools._docs_markdown import DocFile, discover_md_files
from tools.check_known_deviation_sync import (
    CanonicalStatus,
    collect_governance_heading_counts,
    cross_check,
    discover_canonical_docs,
    discover_known_issue_prefixes,
    discover_reference_docs,
    empty_scan_guard_issues,
    find_bullets_without_id,
    find_dangling_general_references,
    find_resolved_bullets,
    find_unresolved_identifiers,
    parse_adr_references,
    parse_canonical_adr_targets,
    parse_canonical_statuses,
    reverse_cross_check,
)


def _write(dir_path: Path, filename: str, content: str) -> None:
    dir_path.mkdir(parents=True, exist_ok=True)
    (dir_path / filename).write_text(content, encoding="utf-8")


def _discover(dir_path: Path) -> list[DocFile]:
    return discover_md_files(dir_path, prefix="")


class TestStatusMatch:
    """An ADR reference to a tracked Known Issue produces no finding."""

    def test_matching_open_status_produces_no_finding(self, tmp_path: Path) -> None:
        canonical_dir = tmp_path / "docs"
        _write(
            canonical_dir,
            "04_mcp_90_inconsistencies_and_known_issues.md",
            "### ID-001: Some tracked deviation\n\n- **Status**: open\n",
        )
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_001_example.md",
            "## Known Deviations\n\n"
            "- **Known Issue**: ID-001 — still present, tracked upstream\n",
        )

        statuses, parse_issues = parse_canonical_statuses(_discover(canonical_dir))
        assert parse_issues == []
        assert statuses["ID-001"].raw_status == "open"

        adr_refs = parse_adr_references(_discover(adr_dir))
        assert len(adr_refs) == 1
        assert adr_refs[0].id == "ID-001"

        assert cross_check(statuses, adr_refs) == []


class TestResolvedBullet:
    """A resolved-item bullet in an ADR's Known Deviations is an ERROR."""

    def test_resolved_bullets_are_reported(self, tmp_path: Path) -> None:
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_002_example.md",
            "## Known Deviations\n\n"
            "- **Resolved**: Something was fixed.\n"
            "- **Resolved Issue**: Another fix.\n"
            "  - **Status**: Resolved\n"
            "- **Known Issue**: ID-002 — still open\n\n"
            "## Review Triggers\n\n"
            "- **Resolved**: outside the section, ignored\n",
        )

        findings = find_resolved_bullets(_discover(adr_dir))
        assert [f.line_no for f in findings] == [3, 4, 5]
        assert all(f.severity == "ERROR" for f in findings)
        assert "not allowed" in findings[0].message

    def test_open_only_section_has_no_finding(self, tmp_path: Path) -> None:
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_003_example.md",
            "## Known Deviations\n\n- **Known Issue**: ID-003 — tracked\n",
        )
        assert find_resolved_bullets(_discover(adr_dir)) == []


class TestDanglingReference:
    """An ADR-referenced ID with no matching canonical `### <ID>` entry
    anywhere in the discovered set is reported as a dangling reference."""

    def test_unresolvable_id_is_reported_as_dangling(self, tmp_path: Path) -> None:
        canonical_dir = tmp_path / "docs"
        # An unrelated ID exists in the canonical set, but ID-003 (the one the
        # ADR cites) does not -- proving the dangling report is driven by the
        # specific ID's absence, not by an empty canonical set overall.
        _write(
            canonical_dir,
            "05_agent_90_inconsistencies_and_known_issues.md",
            "### ID-999: Unrelated tracked deviation\n\n- **Status**: open\n",
        )
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_003_example.md",
            "## Known Deviations\n\n"
            "- **Known Issue**: ID-003 — referenced but never tracked\n",
        )

        statuses, parse_issues = parse_canonical_statuses(_discover(canonical_dir))
        assert parse_issues == []
        assert "ID-003" not in statuses

        adr_refs = parse_adr_references(_discover(adr_dir))
        assert len(adr_refs) == 1

        findings = cross_check(statuses, adr_refs)
        assert len(findings) == 1
        assert findings[0].severity == "WARNING"
        assert "ID-003" in findings[0].message
        assert "dangling" in findings[0].message.lower()


class TestFalsePositiveAvoidance:
    """A slug-shaped bullet whose ID-shaped substring is immediately followed
    by more hyphenated text (mirroring
    ADR-004-D1-profile-config-model-still-present's shape) must not be
    misread as a bare candidate ID -- regression for the anchoring-rule fix
    that avoided a false positive on ADR-012's INV-03 mention."""

    def test_slug_suffix_is_not_extracted_as_bare_id(self, tmp_path: Path) -> None:
        canonical_dir = tmp_path / "docs"
        _write(
            canonical_dir,
            "90_shared_90_inconsistencies_and_known_issues.md",
            "### ID-004: Tracked deviation with a slug-shaped citation\n\n"
            "- **Status**: open\n",
        )
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_004_example.md",
            "## Known Deviations\n\n"
            "- **Known Issue**: ID-004-EXTRA-slug-suffix — profile config "
            "model still present\n",
        )

        statuses, _parse_issues = parse_canonical_statuses(_discover(canonical_dir))
        assert "ID-004" in statuses

        adr_refs = parse_adr_references(_discover(adr_dir))
        assert adr_refs == []
        assert not any(ref.id == "ID-004" for ref in adr_refs)

        assert cross_check(statuses, adr_refs) == []


class TestConsolidatedGovernanceFormat:
    """The consolidated `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
    format (`#### <ID>` heading, no colon/title on the same line) must resolve
    identically to the legacy `### <ID>: <title>` per-area format — regression
    for the confirmed bug where discover_canonical_docs()/_CANONICAL_ID_HEADER_RE
    only recognized the now-deleted per-area files' heading style, so every
    real ADR reference resolved as a false-positive dangling warning."""

    def test_four_hash_id_only_heading_resolves(self, tmp_path: Path) -> None:
        canonical_dir = tmp_path / "docs"
        _write(
            canonical_dir,
            "governance_03_issue-and-uncertainty-management.md",
            "## Part 1: Known Issues\n\n"
            "#### RAG-999\n\n"
            "- **ID**: RAG-999\n"
            "- **Status**: open\n",
        )
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_006_example.md",
            "## Known Deviations\n\n"
            "- **Known Issue**: RAG-999 — still open per implementation\n",
        )

        statuses, parse_issues = parse_canonical_statuses(_discover(canonical_dir))
        assert parse_issues == []
        assert statuses["RAG-999"].raw_status == "open"

        adr_refs = parse_adr_references(_discover(adr_dir))
        assert cross_check(statuses, adr_refs) == []

    def test_part_2_needs_confirmation_ids_are_not_parsed_as_known_issues(
        self, tmp_path: Path
    ) -> None:
        """A `#### NC-<N>` heading under '## Part 2' is ID-shaped
        (letters-dash-digits) but belongs to a different inventory — it must
        not be captured as a Known Issue status, and must not swallow the
        preceding Part 1 entry's body across the Part boundary."""
        canonical_dir = tmp_path / "docs"
        _write(
            canonical_dir,
            "governance_03_issue-and-uncertainty-management.md",
            "## Part 1: Known Issues\n\n"
            "#### RAG-998\n\n"
            "- **Status**: resolved\n\n"
            "## Part 2: Needs Confirmation Inventory\n\n"
            "#### NC-030\n\n"
            "- **Status**: open\n",
        )

        statuses, parse_issues = parse_canonical_statuses(_discover(canonical_dir))
        assert parse_issues == []
        assert statuses["RAG-998"].raw_status == "resolved"
        assert "NC-030" not in statuses


class TestNoIdHeadings:
    """A canonical document defining zero `### <ID>` headings at all does not
    exempt an ADR reference that would otherwise belong to it -- the
    reference is still reported as dangling, mirroring AC-3."""

    def test_reference_against_headingless_canonical_doc_is_dangling(
        self, tmp_path: Path
    ) -> None:
        canonical_dir = tmp_path / "docs"
        _write(
            canonical_dir,
            "06_eventbus_90_inconsistencies_and_known_issues.md",
            "# Event Bus: Inconsistencies and Known Issues\n\n"
            "This document currently has no tracked entries.\n",
        )
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_005_example.md",
            "## Known Deviations\n\n"
            "- **Known Issue**: ID-005 — would belong to the eventbus doc\n",
        )

        statuses, parse_issues = parse_canonical_statuses(_discover(canonical_dir))
        assert statuses == {}
        assert parse_issues == []

        adr_refs = parse_adr_references(_discover(adr_dir))
        assert len(adr_refs) == 1

        findings = cross_check(statuses, adr_refs)
        assert len(findings) == 1
        assert findings[0].severity == "WARNING"
        assert "ID-005" in findings[0].message
        assert "dangling" in findings[0].message.lower()


class TestSubsectionNoLongerParsed:
    """An ID mentioned only in the removed `### Known Issues` subsection is no
    longer parsed; an identical ID in `## Known Deviations` still is -- the
    regression guard for dropping the subsection parser (rel002 / AC-4)."""

    def test_id_only_in_removed_subsection_is_no_longer_parsed(
        self, tmp_path: Path
    ) -> None:
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_020_example.md",
            "## Implementation Notes\n\n"
            "Some notes.\n\n"
            "### Known Issues\n\n"
            "- **Known Issue**: ID-020 — only in the old subsection\n",
        )
        refs = parse_adr_references(_discover(adr_dir))
        assert not any(ref.id == "ID-020" for ref in refs)

    def test_same_id_in_known_deviations_is_still_parsed(self, tmp_path: Path) -> None:
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_021_example.md",
            "## Known Deviations\n\n"
            "- **Known Issue**: ID-020 — tracked in Known Deviations\n",
        )
        refs = parse_adr_references(_discover(adr_dir))
        assert [ref.id for ref in refs] == ["ID-020"]


class TestReverseCrossCheck:
    """A Known Issue targeting an ADR must be cited in that ADR's Known Deviations."""

    _LEDGER = (
        "#### ID-001\n\n"
        "- **Status**: open\n"
        "- **Target**: `docs/10_adr/adr_02_003_example.md`\n\n"
        "## Part 2\n"
    )

    def test_uncited_target_adr_is_reported(self, tmp_path: Path) -> None:
        _write(tmp_path / "docs", "ledger.md", self._LEDGER)
        _write(
            tmp_path / "10_adr",
            "adr_02_003_example.md",
            "## Known Deviations\n\nNone.\n",
        )
        targets = parse_canonical_adr_targets(_discover(tmp_path / "docs"))
        refs = parse_adr_references(_discover(tmp_path / "10_adr"))

        findings = reverse_cross_check(targets, refs)
        assert len(findings) == 1
        assert findings[0].severity == "WARNING"
        assert "ID-001" in findings[0].message

    def test_cited_target_adr_is_clean(self, tmp_path: Path) -> None:
        _write(tmp_path / "docs", "ledger.md", self._LEDGER)
        _write(
            tmp_path / "10_adr",
            "adr_02_003_example.md",
            "## Known Deviations\n\n- **Known Issue**: ID-001 — tracked\n",
        )
        targets = parse_canonical_adr_targets(_discover(tmp_path / "docs"))
        refs = parse_adr_references(_discover(tmp_path / "10_adr"))

        assert reverse_cross_check(targets, refs) == []


class TestDanglingGeneralReferences:
    """A Known Issue ID cited outside the canonical document must have an entry."""

    _LEDGER = (
        "Active Items follow an ordering convention: entries are grouped by "
        "ID-prefix (RAG-*, DEPLOY-*), each group in ascending order.\n\n"
        "#### RAG-001\n\n- **Status**: open\n"
    )

    def _setup(
        self, tmp_path: Path, doc_text: str
    ) -> tuple[list[DocFile], dict[str, CanonicalStatus], frozenset[str]]:
        _write(tmp_path / "ledger", "ledger.md", self._LEDGER)
        _write(tmp_path / "general", "guide.md", doc_text)
        ledger_docs = _discover(tmp_path / "ledger")
        canonical, _ = parse_canonical_statuses(ledger_docs)
        prefixes = discover_known_issue_prefixes(ledger_docs, canonical)
        return _discover(tmp_path / "general"), canonical, prefixes

    def test_prefixes_come_from_the_convention_and_entries(
        self, tmp_path: Path
    ) -> None:
        _, _, prefixes = self._setup(tmp_path, "x\n")
        assert prefixes == {"RAG", "DEPLOY"}

    def test_deleted_id_is_reported_as_error(self, tmp_path: Path) -> None:
        # DEPLOY has no remaining entry, yet its prefix is still recognized.
        docs, canonical, prefixes = self._setup(
            tmp_path, "Tracked as DEPLOY-001 and RAG-001.\n"
        )
        findings = find_dangling_general_references(docs, canonical, prefixes)
        assert len(findings) == 1
        assert findings[0].severity == "ERROR"
        assert "DEPLOY-001" in findings[0].message

    def test_existing_id_and_unrelated_tokens_are_clean(self, tmp_path: Path) -> None:
        docs, canonical, prefixes = self._setup(
            tmp_path, "RAG-001, INV-07, REQ-003, RAG-001-D1-suffix.\n"
        )
        assert find_dangling_general_references(docs, canonical, prefixes) == []

    def test_known_deviations_section_is_left_to_cross_check(
        self, tmp_path: Path
    ) -> None:
        docs, canonical, prefixes = self._setup(
            tmp_path,
            "## Known Deviations\n\n- **Known Issue**: RAG-009 — gone\n\n"
            "## Notes\n\nSee RAG-010.\n",
        )
        findings = find_dangling_general_references(docs, canonical, prefixes)
        assert [f.message.split()[0] for f in findings] == ["RAG-010"]

    def test_nested_fixture_dangling_id_is_reported(self, tmp_path: Path) -> None:
        docs_dir = tmp_path / "docs"
        _write(
            docs_dir / "04_mcp",
            "04_mcp_90_inconsistencies_and_known_issues.md",
            self._LEDGER,
        )
        _write(
            docs_dir / "04_mcp",
            "guide.md",
            "Tracked as DEPLOY-001 and RAG-001.\n",
        )
        canonical_docs = discover_canonical_docs(docs_dir)
        reference_docs = discover_reference_docs(docs_dir)
        canonical, _ = parse_canonical_statuses(canonical_docs)
        prefixes = discover_known_issue_prefixes(canonical_docs, canonical)
        findings = find_dangling_general_references(reference_docs, canonical, prefixes)

        # Regression assertion: the canonical set is the ledger alone.
        assert [doc.path.name for doc in canonical_docs] == [
            "04_mcp_90_inconsistencies_and_known_issues.md"
        ]
        assert len(findings) == 1
        assert findings[0].file == "04_mcp/guide.md"
        assert "DEPLOY-001" in findings[0].message

    def test_approval_record_region_is_skipped(self, tmp_path: Path) -> None:
        docs, canonical, prefixes = self._setup(
            tmp_path,
            "See RAG-010 outside.\n\n### Approval Record\n\n"
            "Approved citing RAG-011 and DEPLOY-002.\n\n## Notes\n\nSee RAG-012.\n",
        )
        findings = find_dangling_general_references(docs, canonical, prefixes)
        assert [f.message.split()[0] for f in findings] == ["RAG-010", "RAG-012"]


class TestEmptyReferenceScanGuard:
    """A reference scan covering no document must report an ERROR."""

    def test_empty_reference_scan_reports_error(self) -> None:
        issues = empty_scan_guard_issues(1, 0)

        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert "canonical 1" in issues[0].message
        assert "reference 0" in issues[0].message
        # The exit code is derived from ERROR findings only (report_and_exit).
        assert report_and_exit(issues) == 1
        # A non-empty scan keeps today's behavior: no finding from the guard.
        assert empty_scan_guard_issues(1, 178) == []


class TestMainEntryWiring:
    """main() prints the counts in text mode and applies the guard everywhere."""

    def test_main_text_mode_prints_counts_and_guard_exits_1(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        docs_dir = tmp_path / "docs"
        _write(
            docs_dir,
            "index_90_inconsistencies_and_known_issues.md",
            "x\n",
        )
        canonical = discover_canonical_docs(docs_dir)
        references = discover_reference_docs(docs_dir)
        monkeypatch.setattr(kdsync, "discover_canonical_docs", lambda: canonical)
        monkeypatch.setattr(kdsync, "discover_reference_docs", lambda: references)
        monkeypatch.setattr(kdsync, "collect_issues", lambda: [])

        exit_code = kdsync.main([])
        stdout = capsys.readouterr().out

        assert "Scanned 1 canonical and 0 reference documents." in stdout
        assert exit_code == 1

    def test_main_json_mode_omits_counts_and_keeps_findings(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        docs_dir = tmp_path / "docs"
        _write(docs_dir, "guide.md", "x\n")
        canonical = discover_canonical_docs(docs_dir)
        references = discover_reference_docs(docs_dir)
        monkeypatch.setattr(kdsync, "discover_canonical_docs", lambda: canonical)
        monkeypatch.setattr(kdsync, "discover_reference_docs", lambda: references)
        monkeypatch.setattr(kdsync, "collect_issues", lambda: [])

        exit_code = kdsync.main(["--format", "json"])
        stdout = capsys.readouterr().out

        assert "Scanned" not in stdout
        assert json.loads(stdout) == []
        assert exit_code == 0


class TestBulletWithoutId:
    """A top-level Known Deviations bullet with no ledger ID is an ERROR."""

    def test_id_less_bullet_is_error(self, tmp_path: Path) -> None:
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_004_example.md",
            "## Known Deviations\n\n"
            "- **Known Issue**: The timeout is wrong somewhere.\n"
            "- A plain bullet with no label at all.\n",
        )
        findings = find_bullets_without_id(_discover(adr_dir))
        assert [f.line_no for f in findings] == [3, 4]
        assert all(f.severity == "ERROR" for f in findings)
        assert all(f.file == "adr/adr_02_004_example.md" for f in findings)
        assert "no Known Issue ID" in findings[0].message

    def test_not_applicable_marker_has_no_finding(self, tmp_path: Path) -> None:
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_005_example.md",
            "## Known Deviations\n\nNot applicable\n",
        )
        assert find_bullets_without_id(_discover(adr_dir)) == []

    def test_bullet_with_id_is_clean_in_both_label_forms(self, tmp_path: Path) -> None:
        """The corpus uses `**Known Issue**:` and `**Known Issue:**` forms."""
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_006_example.md",
            "## Known Deviations\n\n"
            "- **Known Issue**: SHARED-001 — cited with ID\n"
            "- **Known Issue:** SHARED-002 — colon-inside-label form\n",
        )
        assert find_bullets_without_id(_discover(adr_dir)) == []

    def test_continuation_lines_and_sub_bullets_are_not_bullets(
        self, tmp_path: Path
    ) -> None:
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_007_example.md",
            "## Known Deviations\n\n"
            "- **Known Issue**: ID-001 — open item\n"
            "  continuation text with no ID on this line\n"
            "  - nested sub-bullet with no ID\n",
        )
        assert find_bullets_without_id(_discover(adr_dir)) == []


class TestUnresolvedIdentifiers:
    """`UNK-`/`NC-` tokens cited in an ADR must resolve to exactly one
    `governance_03` heading (rule 6)."""

    def test_unresolved_unk_citation_is_reported(self, tmp_path: Path) -> None:
        canonical_dir = tmp_path / "docs"
        _write(
            canonical_dir,
            "governance_03_fixture.md",
            "## Part 2: Needs Confirmation Inventory\n\n"
            "#### NC-002\n\n- **ID:** NC-002\n",
        )
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_008_example.md",
            "## Decision\n\n"
            "14. The producer and consumer model is not yet defined (UNK-01).\n",
        )
        counts = collect_governance_heading_counts(_discover(canonical_dir))
        findings = find_unresolved_identifiers(_discover(adr_dir), counts)
        assert [f.line_no for f in findings] == [3]
        assert all(f.severity == "ERROR" for f in findings)
        assert "no entry" in findings[0].message

    def test_duplicated_heading_is_reported(self, tmp_path: Path) -> None:
        canonical_dir = tmp_path / "docs"
        _write(
            canonical_dir,
            "governance_03_fixture.md",
            "## Part 2: Needs Confirmation Inventory\n\n"
            "#### NC-005\n\n- **ID:** NC-005\n\n"
            "#### NC-005\n\n- **ID:** NC-005\n",
        )
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_009_example.md",
            "## Decision\n\nThe item is registered as (NC-005).\n",
        )
        counts = collect_governance_heading_counts(_discover(canonical_dir))
        assert counts["NC-005"] == 2
        findings = find_unresolved_identifiers(_discover(adr_dir), counts)
        assert [f.line_no for f in findings] == [3]
        assert findings[0].severity == "ERROR"
        assert "exactly one" in findings[0].message

    def test_unresolved_nc_citation_is_reported(self, tmp_path: Path) -> None:
        canonical_dir = tmp_path / "docs"
        _write(
            canonical_dir,
            "governance_03_fixture.md",
            "#### NC-002\n\n- **ID:** NC-002\n",
        )
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_010_example.md",
            "## Context\n\nRegistered as (NC-009).\n",
        )
        counts = collect_governance_heading_counts(_discover(canonical_dir))
        findings = find_unresolved_identifiers(_discover(adr_dir), counts)
        assert len(findings) == 1
        assert findings[0].severity == "ERROR"

    def test_heading_under_part_2_resolves_clean(self, tmp_path: Path) -> None:
        """Part 2 headings count: the Part 1 scan boundary must not hide them."""
        canonical_dir = tmp_path / "docs"
        _write(
            canonical_dir,
            "governance_03_fixture.md",
            "## Part 1: Known Issues\n\n#### SHARED-002\n\n- **ID:** SHARED-002\n\n"
            "## Part 2: Needs Confirmation Inventory\n\n"
            "#### NC-004\n\n- **ID:** NC-004\n",
        )
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_011_example.md",
            "## Decision\n\nItem (NC-004) is tracked.\n",
        )
        counts = collect_governance_heading_counts(_discover(canonical_dir))
        assert counts["NC-004"] == 1
        assert find_unresolved_identifiers(_discover(adr_dir), counts) == []

    def test_token_with_word_suffix_is_not_matched(self, tmp_path: Path) -> None:
        canonical_dir = tmp_path / "docs"
        _write(
            canonical_dir,
            "governance_03_fixture.md",
            "#### NC-004\n",
        )
        adr_dir = tmp_path / "10_adr"
        _write(
            adr_dir,
            "adr_02_012_example.md",
            "## Decision\n\nSee UNK-01-D1-profile-config and NC-0045x for details.\n",
        )
        counts = collect_governance_heading_counts(_discover(canonical_dir))
        assert find_unresolved_identifiers(_discover(adr_dir), counts) == []
