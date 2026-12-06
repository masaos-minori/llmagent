"""tests/tools/test_check_issue_inventory_conformance.py

Fixture-backed unit tests for tools/check_issue_inventory_conformance.py.

Each fixture contains a minimal example that triggers exactly one violation class.
Modeled on tests/tools/test_check_needs_confirmation_inventory.py's tmp_path-fixture
pattern: build minimal fixture sets under isolated tmp_path subdirectories and call
the tool's functions directly, matching assertions against the returned Issue objects.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tools._docs_markdown import DocFile
from tools.check_issue_inventory_conformance import (
    GOVERNANCE_DOC_NAME,
    GOVERNANCE_DOC_PATH,
    check_closing_summary,
    check_ledger_approved_active,
    check_ledger_duplicate_ids,
    check_ledger_fields,
    check_ledger_order,
    check_orphaned_bullets,
    check_referential_integrity,
    check_status_values,
    check_template_field_count,
    check_vocabulary,
)


def _make_doc(path: Path) -> DocFile:
    """Helper to construct a DocFile from a path, reading its contents."""
    content = path.read_text(encoding="utf-8")
    return DocFile(path, rel_path=GOVERNANCE_DOC_NAME, lines=content.splitlines())


# ── Fixtures ──────────────────────────────────────────────────────────────────────


@pytest.fixture()
def vocabulary_violation_doc(tmp_path: Path) -> Path:
    """Document with invalid Status value ('resolved' instead of 'open/investigating/deferred')."""
    doc = tmp_path / GOVERNANCE_DOC_NAME
    doc.write_text(
        "## Part 1: Known Issues\n\n"
        "### Active Items\n\n"
        "#### RAG-XXX\n\n"
        "- **ID**: RAG-XXX\n"
        "- **Title**: Test entry\n"
        "- **Status**: resolved\n"
        "- **Type**: document-code-mismatch\n"
        "- **Severity**: High\n"
        "- **Area**: Overview\n"
        "- **Owner**: Unassigned\n"
        "- **First Found**: 2026-09-01\n"
        "- **Target**: 2026-09-15\n"
        "- **Summary**: Test summary\n"
        "- **Current Description**: Test description\n"
        "- **Observed Implementation**: Test implementation\n"
        "- **Impact**: Test impact\n"
        "- **Recommended Action**: Test action\n"
        "- **Resolution Target**: Test target\n"
        "- **Source**: Test source\n"
        "- **Related**: None\n"
    )
    return doc


@pytest.fixture()
def template_field_count_violation_doc(tmp_path: Path) -> Path:
    """Document with fewer than 17 fields (Part 1 full entry)."""
    doc = tmp_path / GOVERNANCE_DOC_NAME
    doc.write_text(
        "## Part 1: Known Issues\n\n"
        "### Active Items\n\n"
        "#### RAG-XXX\n\n"
        "- **ID**: RAG-XXX\n"
        "- **Title**: Test entry\n"
        "- **Status**: open\n"
        "- **Type**: document-code-mismatch\n"
        "- **Severity**: High\n"
        "- **Area**: Overview\n"
        "- **Owner**: Unassigned\n"
        "- **First Found**: 2026-09-01\n"
        "- **Target**: 2026-09-15\n"
        "- **Summary**: Test summary\n"
        "- **Current Description**: Test description\n"
        "- **Observed Implementation**: Test implementation\n"
        "- **Impact**: Test impact\n"
        "- **Recommended Action**: Test action\n"
        "- **Resolution Target**: Test target\n"
        "- **Related**: None\n"
    )
    return doc


@pytest.fixture()
def orphaned_bullet_doc(tmp_path: Path) -> Path:
    """Document with orphaned bullet after removal placeholder."""
    doc = tmp_path / GOVERNANCE_DOC_NAME
    doc.write_text(
        "## Part 1: Known Issues\n\n"
        "### Active Items\n\n"
        "RAG-001 has been removed — do not create a `#### RAG-001` heading.\n\n"
        "#### RAG-002\n\n"
        "- **ID**: RAG-002\n"
        "- **Title**: Test entry\n"
        "- **Status**: open\n"
        "- **Type**: document-code-mismatch\n"
        "- **Severity**: High\n"
        "- **Area**: Overview\n"
        "- **Owner**: Unassigned\n"
        "- **First Found**: 2026-09-01\n"
        "- **Target**: 2026-09-15\n"
        "- **Summary**: Test summary\n"
        "- **Current Description**: Test description\n"
        "- **Observed Implementation**: Test implementation\n"
        "- **Impact**: Test impact\n"
        "- **Recommended Action**: Test action\n"
        "- **Resolution Target**: Test target\n"
        "- **Source**: Test source\n"
        "- **Related**: None\n"
    )
    return doc


@pytest.fixture()
def closing_summary_mismatch_doc(tmp_path: Path) -> Path:
    """Document with closing summary ID list mismatch."""
    doc = tmp_path / GOVERNANCE_DOC_NAME
    doc.write_text(
        "## Part 1: Known Issues\n\n"
        "### Active Items\n\n"
        "#### RAG-XXX\n\n"
        "- **ID**: RAG-XXX\n"
        "- **Title**: Test entry\n"
        "- **Status**: open\n"
        "- **Type**: document-code-mismatch\n"
        "- **Severity**: High\n"
        "- **Area**: Overview\n"
        "- **Owner**: Unassigned\n"
        "- **First Found**: 2026-09-01\n"
        "- **Target**: 2026-09-15\n"
        "- **Summary**: Test summary\n"
        "- **Current Description**: Test description\n"
        "- **Observed Implementation**: Test implementation\n"
        "- **Impact**: Test impact\n"
        "- **Recommended Action**: Test action\n"
        "- **Resolution Target**: Test target\n"
        "- **Source**: Test source\n"
        "- **Related**: None\n"
        "\n"
        "---\n"
        "\n"
        "No other active items beyond RAG-YYY above.\n"
    )
    return doc


@pytest.fixture()
def dangling_reference_doc(tmp_path: Path) -> Path:
    """Document with dangling Related reference to non-existent ID."""
    doc = tmp_path / GOVERNANCE_DOC_NAME
    doc.write_text(
        "## Part 1: Known Issues\n\n"
        "### Active Items\n\n"
        "#### RAG-XXX\n\n"
        "- **ID**: RAG-XXX\n"
        "- **Title**: Test entry\n"
        "- **Status**: open\n"
        "- **Type**: document-code-mismatch\n"
        "- **Severity**: High\n"
        "- **Area**: Overview\n"
        "- **Owner**: Unassigned\n"
        "- **First Found**: 2026-09-01\n"
        "- **Target**: 2026-09-15\n"
        "- **Summary**: Test summary\n"
        "- **Current Description**: Test description\n"
        "- **Observed Implementation**: Test implementation\n"
        "- **Impact**: Test impact\n"
        "- **Recommended Action**: Test action\n"
        "- **Resolution Target**: Test target\n"
        "- **Source**: Test source\n"
        "- **Related**: NC-999\n"
    )
    return doc


@pytest.fixture()
def valid_part1_doc(tmp_path: Path) -> Path:
    """Valid Part 1 entry with all 17 fields and no violations."""
    doc = tmp_path / GOVERNANCE_DOC_NAME
    doc.write_text(
        "## Part 1: Known Issues\n\n"
        "### Active Items\n\n"
        "#### RAG-XXX\n\n"
        "- **ID**: RAG-XXX\n"
        "- **Title**: Test entry\n"
        "- **Status**: open\n"
        "- **Type**: document-code-mismatch\n"
        "- **Severity**: High\n"
        "- **Area**: Overview\n"
        "- **Owner**: Unassigned\n"
        "- **First Found**: 2026-09-01\n"
        "- **Target**: 2026-09-15\n"
        "- **Summary**: Test summary\n"
        "- **Current Description**: Test description\n"
        "- **Observed Implementation**: Test implementation\n"
        "- **Impact**: Test impact\n"
        "- **Recommended Action**: Test action\n"
        "- **Resolution Target**: Test target\n"
        "- **Source**: Test source\n"
        "- **Related**: None\n"
    )
    return doc


@pytest.fixture()
def valid_part2_doc(tmp_path: Path) -> Path:
    """Valid Part 2 entry with all 15 fields and no violations."""
    doc = tmp_path / GOVERNANCE_DOC_NAME
    doc.write_text(
        "## Part 2: Needs Confirmation Inventory\n\n"
        "### Active Items\n\n"
        "#### NC-036\n\n"
        "- **Source File**: `test.md`\n"
        "- **Section**: Test section\n"
        "- **Line Number**: ~42\n"
        "- **Question**: Test question?\n"
        "- **Evidence**: Test evidence\n"
        "- **Impact**: Test impact\n"
        "- **Required Action**: Test action\n"
        "- **Status**: open\n"
        "- **Assigned To**: Unassigned\n"
        "- **Last Reviewed**: 2026-09-06\n"
        "- **Priority**: Medium\n"
        "- **Related NC**: None\n"
        "- **Resolution Target**: Confirm test target\n"
        "- **Blocking**: No\n"
    )
    return doc


# ── Part 5 fixtures ───────────────────────────────────────────────────────────────


@pytest.fixture()
def valid_part5_doc(tmp_path: Path) -> Path:
    """Valid Part 5 Active Items entry with the six named fields and no violation."""
    doc = tmp_path / GOVERNANCE_DOC_NAME
    doc.write_text(
        "## Part 5: ADR Approval Ledger\n\n"
        "### Entry Fields\n\n"
        "Each entry MUST contain these six fields: ID, ADR, Decision, Approver, Date, Scope.\n\n"
        "### Active Items\n\n"
        "#### AAL-021\n\n"
        "- **ID:** AAL-021\n"
        "- **ADR:** ADR-003\n"
        "- **Decision:** Test decision\n"
        "- **Approver:** Not recorded\n"
        "- **Date:** Not recorded\n"
        "- **Scope:** Decision Detail #15\n"
    )
    return doc


@pytest.fixture()
def part5_missing_field_doc(tmp_path: Path) -> Path:
    """Part 5 entry missing the Scope field."""
    doc = tmp_path / GOVERNANCE_DOC_NAME
    doc.write_text(
        "## Part 5: ADR Approval Ledger\n\n"
        "### Active Items\n\n"
        "#### AAL-021\n\n"
        "- **ID:** AAL-021\n"
        "- **ADR:** ADR-003\n"
        "- **Decision:** Test decision\n"
        "- **Approver:** Not recorded\n"
        "- **Date:** Not recorded\n"
    )
    return doc


@pytest.fixture()
def part5_id_mismatch_doc(tmp_path: Path) -> Path:
    """Part 5 entry whose ID field value differs from its heading."""
    doc = tmp_path / GOVERNANCE_DOC_NAME
    doc.write_text(
        "## Part 5: ADR Approval Ledger\n\n"
        "### Active Items\n\n"
        "#### AAL-022\n\n"
        "- **ID:** AAL-021\n"
        "- **ADR:** ADR-003\n"
        "- **Decision:** Test decision\n"
        "- **Approver:** Not recorded\n"
        "- **Date:** Not recorded\n"
        "- **Scope:** Decision Detail #15\n"
    )
    return doc


@pytest.fixture()
def part5_non_aal_heading_doc(tmp_path: Path) -> Path:
    """Part 5 Active Items entry with a heading that is not an AAL-NNN id."""
    doc = tmp_path / GOVERNANCE_DOC_NAME
    doc.write_text(
        "## Part 5: ADR Approval Ledger\n\n"
        "### Active Items\n\n"
        "#### NC-036\n\n"
        "- **ID:** NC-036\n"
        "- **ADR:** ADR-003\n"
        "- **Decision:** Test decision\n"
        "- **Approver:** Not recorded\n"
        "- **Date:** Not recorded\n"
        "- **Scope:** Decision Detail #15\n"
    )
    return doc


@pytest.fixture()
def part5_duplicate_id_doc(tmp_path: Path) -> Path:
    """Part 5 with the same entry id twice."""
    doc = tmp_path / GOVERNANCE_DOC_NAME
    doc.write_text(
        "## Part 5: ADR Approval Ledger\n\n"
        "### Active Items\n\n"
        "#### AAL-021\n\n"
        "- **ID:** AAL-021\n"
        "- **ADR:** ADR-003\n"
        "- **Decision:** Test decision\n"
        "- **Approver:** Not recorded\n"
        "- **Date:** Not recorded\n"
        "- **Scope:** Decision Detail #15\n\n"
        "#### AAL-021\n\n"
        "- **ID:** AAL-021\n"
        "- **ADR:** ADR-003\n"
        "- **Decision:** Second test decision\n"
        "- **Approver:** Not recorded\n"
        "- **Date:** Not recorded\n"
        "- **Scope:** Decision Detail #16\n"
    )
    return doc


@pytest.fixture()
def part5_order_violation_doc(tmp_path: Path) -> Path:
    """Part 5 entries that do not ascend in document order."""
    doc = tmp_path / GOVERNANCE_DOC_NAME
    doc.write_text(
        "## Part 5: ADR Approval Ledger\n\n"
        "### Active Items\n\n"
        "#### AAL-022\n\n"
        "- **ID:** AAL-022\n"
        "- **ADR:** ADR-003\n"
        "- **Decision:** Test decision\n"
        "- **Approver:** Not recorded\n"
        "- **Date:** Not recorded\n"
        "- **Scope:** Decision Detail #15\n\n"
        "#### AAL-021\n\n"
        "- **ID:** AAL-021\n"
        "- **ADR:** ADR-003\n"
        "- **Decision:** Second test decision\n"
        "- **Approver:** Not recorded\n"
        "- **Date:** Not recorded\n"
        "- **Scope:** Decision Detail #16\n"
    )
    return doc


@pytest.fixture()
def part5_recorded_approval_doc(tmp_path: Path) -> Path:
    """Part 5 Active Items entry with a recorded Approver (removal condition already met)."""
    doc = tmp_path / GOVERNANCE_DOC_NAME
    doc.write_text(
        "## Part 5: ADR Approval Ledger\n\n"
        "### Active Items\n\n"
        "#### AAL-021\n\n"
        "- **ID:** AAL-021\n"
        "- **ADR:** ADR-003\n"
        "- **Decision:** Test decision\n"
        "- **Approver:** Repository owner\n"
        "- **Date:** Not recorded\n"
        "- **Scope:** Decision Detail #15\n"
    )
    return doc


# ── Tests ─────────────────────────────────────────────────────────────────────────


class TestVocabularyViolation:
    """Verify that vocabulary conformance check detects invalid values."""

    def test_invalid_status_is_detected(self, vocabulary_violation_doc: Path) -> None:
        doc = _make_doc(vocabulary_violation_doc)
        issues = check_vocabulary(doc)
        assert any("invalid Status" in i.message for i in issues), (
            "Invalid Status value should be detected"
        )

    def test_valid_status_is_not_flagged(self, valid_part1_doc: Path) -> None:
        doc = _make_doc(valid_part1_doc)
        issues = check_vocabulary(doc)
        assert not any("invalid Status" in i.message for i in issues), (
            "Valid Status value should not be flagged"
        )

    def test_invalid_severity_is_detected(self, tmp_path: Path) -> None:
        """Test with invalid Severity value ('low' instead of 'High/Medium/Low')."""
        doc = tmp_path / GOVERNANCE_DOC_NAME
        doc.write_text(
            "## Part 1: Known Issues\n\n"
            "### Active Items\n\n"
            "#### RAG-XXX\n\n"
            "- **ID**: RAG-XXX\n"
            "- **Title**: Test entry\n"
            "- **Status**: open\n"
            "- **Type**: document-code-mismatch\n"
            "- **Severity**: low\n"
            "- **Area**: Overview\n"
            "- **Owner**: Unassigned\n"
            "- **First Found**: 2026-09-01\n"
            "- **Target**: 2026-09-15\n"
            "- **Summary**: Test summary\n"
            "- **Current Description**: Test description\n"
            "- **Observed Implementation**: Test implementation\n"
            "- **Impact**: Test impact\n"
            "- **Recommended Action**: Test action\n"
            "- **Resolution Target**: Test target\n"
            "- **Source**: Test source\n"
            "- **Related**: None\n"
        )
        df = _make_doc(doc)
        issues = check_vocabulary(df)
        assert any("invalid Severity" in i.message for i in issues), (
            "Invalid Severity value should be detected"
        )

    def test_invalid_area_is_detected(self, tmp_path: Path) -> None:
        """Test with invalid Area value ('unknown' instead of defined set)."""
        doc = tmp_path / GOVERNANCE_DOC_NAME
        doc.write_text(
            "## Part 1: Known Issues\n\n"
            "### Active Items\n\n"
            "#### RAG-XXX\n\n"
            "- **ID**: RAG-XXX\n"
            "- **Title**: Test entry\n"
            "- **Status**: open\n"
            "- **Type**: document-code-mismatch\n"
            "- **Severity**: High\n"
            "- **Area**: unknown\n"
            "- **Owner**: Unassigned\n"
            "- **First Found**: 2026-09-01\n"
            "- **Target**: 2026-09-15\n"
            "- **Summary**: Test summary\n"
            "- **Current Description**: Test description\n"
            "- **Observed Implementation**: Test implementation\n"
            "- **Impact**: Test impact\n"
            "- **Recommended Action**: Test action\n"
            "- **Resolution Target**: Test target\n"
            "- **Source**: Test source\n"
            "- **Related**: None\n"
        )
        df = _make_doc(doc)
        issues = check_vocabulary(df)
        assert any("invalid Area" in i.message for i in issues), (
            "Invalid Area value should be detected"
        )

    def test_repository_owner_is_accepted(self, tmp_path: Path) -> None:
        """Repository owner is an allowed Owner value."""
        doc = tmp_path / GOVERNANCE_DOC_NAME
        doc.write_text(
            "## Part 1: Known Issues\n\n"
            "### Active Items\n\n"
            "#### RAG-XXX\n\n"
            "- **ID**: RAG-XXX\n"
            "- **Title**: Test entry\n"
            "- **Status**: open\n"
            "- **Type**: document-code-mismatch\n"
            "- **Severity**: High\n"
            "- **Area**: Overview\n"
            "- **Owner**: Repository owner\n"
            "- **First Found**: 2026-09-01\n"
            "- **Target**: 2026-09-15\n"
            "- **Summary**: Test summary\n"
            "- **Current Description**: Test description\n"
            "- **Observed Implementation**: Test implementation\n"
            "- **Impact**: Test impact\n"
            "- **Recommended Action**: Test action\n"
            "- **Resolution Target**: Test target\n"
            "- **Source**: Test source\n"
            "- **Related**: None\n"
        )
        issues = check_vocabulary(_make_doc(doc))
        assert not any("invalid Owner" in i.message for i in issues)

    def test_invalid_owner_is_detected(self, tmp_path: Path) -> None:
        """Test with invalid Owner value ('@invalid-user' instead of an allowed Owner value)."""
        doc = tmp_path / GOVERNANCE_DOC_NAME
        doc.write_text(
            "## Part 1: Known Issues\n\n"
            "### Active Items\n\n"
            "#### RAG-XXX\n\n"
            "- **ID**: RAG-XXX\n"
            "- **Title**: Test entry\n"
            "- **Status**: open\n"
            "- **Type**: document-code-mismatch\n"
            "- **Severity**: High\n"
            "- **Area**: Overview\n"
            "- **Owner**: @invalid-user\n"
            "- **First Found**: 2026-09-01\n"
            "- **Target**: 2026-09-15\n"
            "- **Summary**: Test summary\n"
            "- **Current Description**: Test description\n"
            "- **Observed Implementation**: Test implementation\n"
            "- **Impact**: Test impact\n"
            "- **Recommended Action**: Test action\n"
            "- **Resolution Target**: Test target\n"
            "- **Source**: Test source\n"
            "- **Related**: None\n"
        )
        df = _make_doc(doc)
        issues = check_vocabulary(df)
        assert any("invalid Owner" in i.message for i in issues), (
            "Invalid Owner value should be detected"
        )

    def test_invalid_type_is_detected(self, tmp_path: Path) -> None:
        """Test with invalid Type value ('typo-type' instead of defined set)."""
        doc = tmp_path / GOVERNANCE_DOC_NAME
        doc.write_text(
            "## Part 1: Known Issues\n\n"
            "### Active Items\n\n"
            "#### RAG-XXX\n\n"
            "- **ID**: RAG-XXX\n"
            "- **Title**: Test entry\n"
            "- **Status**: open\n"
            "- **Type**: typo-type\n"
            "- **Severity**: High\n"
            "- **Area**: Overview\n"
            "- **Owner**: Unassigned\n"
            "- **First Found**: 2026-09-01\n"
            "- **Target**: 2026-09-15\n"
            "- **Summary**: Test summary\n"
            "- **Current Description**: Test description\n"
            "- **Observed Implementation**: Test implementation\n"
            "- **Impact**: Test impact\n"
            "- **Recommended Action**: Test action\n"
            "- **Resolution Target**: Test target\n"
            "- **Source**: Test source\n"
            "- **Related**: None\n"
        )
        df = _make_doc(doc)
        issues = check_vocabulary(df)
        assert any("invalid Type" in i.message for i in issues), (
            "Invalid Type value should be detected"
        )

    def test_valid_part2_status_is_not_flagged(self, valid_part2_doc: Path) -> None:
        """Part 2 only validates Status field."""
        doc = _make_doc(valid_part2_doc)
        issues = check_vocabulary(doc)
        assert not any("invalid Status" in i.message for i in issues), (
            "Valid Part 2 Status should not be flagged"
        )

    def test_invalid_part2_status_is_detected(self, tmp_path: Path) -> None:
        """Test Part 2 with invalid Status value."""
        doc = tmp_path / GOVERNANCE_DOC_NAME
        doc.write_text(
            "## Part 2: Needs Confirmation Inventory\n\n"
            "### Active Items\n\n"
            "#### NC-XXX\n\n"
            "- **Source File**: `test.md`\n"
            "- **Section**: Test section\n"
            "- **Line Number**: ~42\n"
            "- **Question**: Test question?\n"
            "- **Evidence**: Test evidence\n"
            "- **Impact**: Test impact\n"
            "- **Required Action**: Test action\n"
            "- **Status**: resolved\n"
            "- **Assigned To**: Unassigned\n"
            "- **Last Reviewed**: 2026-09-06\n"
            "- **Priority**: Medium\n"
            "- **Related NC**: None\n"
            "- **Resolution Target**: Confirm test target\n"
            "- **Blocking**: No\n"
        )
        df = _make_doc(doc)
        issues = check_vocabulary(df)
        assert any("invalid Status" in i.message for i in issues), (
            "Invalid Part 2 Status should be detected"
        )


class TestStatusValues:
    """Status values are validated in definitions, tables and Part 3/4 entries."""

    @staticmethod
    def _doc(text: str) -> DocFile:
        return DocFile(
            Path("x.md"), rel_path=GOVERNANCE_DOC_NAME, lines=text.splitlines()
        )

    def test_resolved_definition_in_part3_is_detected(self) -> None:
        doc = self._doc(
            "## Part 3: Canonical Source Conflict\n\n"
            "### Status Values\n\n"
            "- **open** — acknowledged\n"
            "- **resolved** — closed\n"
        )
        issues = check_status_values(doc)
        assert len(issues) == 1
        assert "'resolved'" in issues[0].message

    def test_resolved_status_in_part4_entry_is_detected(self) -> None:
        doc = self._doc(
            "## Part 4: Configuration Drift\n\n#### DRIFT-1\n\n- **Status**: resolved\n"
        )
        assert len(check_status_values(doc)) == 1

    def test_part1_table_row_status_is_checked(self) -> None:
        doc = self._doc(
            "## Part 1: Known Issues\n\n"
            "| ID | Title | Status |\n|---|---|---|\n"
            "| X-001 | t | Resolved |\n"
            "| X-002 | t | open |\n"
        )
        issues = check_status_values(doc)
        assert len(issues) == 1
        assert "X-001" in issues[0].message

    def test_valid_statuses_pass(self) -> None:
        doc = self._doc(
            "## Part 1: Known Issues\n\n"
            "### Status Values\n\n"
            "- **open** — a\n- **investigating** — b\n- **deferred** — c\n\n"
            "## Part 3: Canonical Source Conflict\n\n"
            "### Status Values\n\n"
            "- **open** — a\n- **investigating** — b\n"
        )
        assert check_status_values(doc) == []

    def test_live_governance_document_is_clean(self) -> None:
        assert check_status_values(_make_doc(GOVERNANCE_DOC_PATH)) == []


class TestTemplateFieldCountViolation:
    """Verify that template field-count check detects missing/extra fields."""

    def test_missing_fields_detected(
        self, template_field_count_violation_doc: Path
    ) -> None:
        doc = _make_doc(template_field_count_violation_doc)
        issues = check_template_field_count(doc)
        assert any("expected 17 fields" in i.message for i in issues), (
            "Missing fields should be detected"
        )

    def test_no_extra_fields_in_valid_doc(self, valid_part1_doc: Path) -> None:
        doc = _make_doc(valid_part1_doc)
        issues = check_template_field_count(doc)
        assert not any("expected 17 fields" in i.message for i in issues), (
            "Valid Part 1 entry should have exactly 17 fields"
        )

    def test_valid_part2_field_count(self, valid_part2_doc: Path) -> None:
        doc = _make_doc(valid_part2_doc)
        issues = check_template_field_count(doc)
        assert not any("expected 14 fields" in i.message for i in issues), (
            "Valid Part 2 entry should have exactly 15 fields"
        )

    @staticmethod
    def _part3_doc(extra: bool = False) -> DocFile:
        fields = [
            "ID",
            "Decision target",
            "Claim type",
            "Canonical source",
            "Conflicting source or evidence",
            "Conflict category",
            "Impact",
            "Severity",
            "Blocking status",
            "Required action",
            "Owner",
            "Validation evidence",
            "Status",
        ]
        if extra:
            fields.append("Extra")
        body = "\n".join(f"- **{name}**: v" for name in fields)
        text = f"## Part 3: Canonical Source Conflict\n\n#### CSC-001\n\n{body}\n"
        return DocFile(
            Path("x.md"), rel_path=GOVERNANCE_DOC_NAME, lines=text.splitlines()
        )

    def test_part3_entry_with_13_fields_passes(self) -> None:
        """A 13-field Part 3 entry must not be checked against the Part 2 count."""
        assert check_template_field_count(self._part3_doc()) == []

    def test_part3_entry_with_wrong_field_count_detected(self) -> None:
        issues = check_template_field_count(self._part3_doc(extra=True))
        assert any("expected 13 fields" in i.message for i in issues), (
            "A 14-field Part 3 entry should be detected"
        )

    def test_removal_placeholder_exempt_from_field_count(
        self, orphaned_bullet_doc: Path
    ) -> None:
        """Removal placeholders should not trigger field-count violations."""
        doc = _make_doc(orphaned_bullet_doc)
        issues = check_template_field_count(doc)
        # Only the second entry should be checked; the removal placeholder is exempt
        for issue in issues:
            if "expected 17 fields" in issue.message:
                assert "RAG-002" in issue.message or "RAG-XXX" in issue.message, (
                    "Only actual entries should be checked for field count"
                )


class TestOrphanedBullets:
    """Verify that orphaned bullet detection works correctly."""

    def test_orphaned_bullets_detected(self, orphaned_bullet_doc: Path) -> None:
        doc = _make_doc(orphaned_bullet_doc)
        issues = check_orphaned_bullets(doc)
        assert any("orphaned bullets" in i.message.lower() for i in issues), (
            "Orphaned bullets after removal placeholder should be detected"
        )

    def test_no_orphaned_bullets_in_valid_doc(self, valid_part1_doc: Path) -> None:
        doc = _make_doc(valid_part1_doc)
        issues = check_orphaned_bullets(doc)
        assert not any("orphaned bullets" in i.message.lower() for i in issues), (
            "No orphaned bullets in valid document"
        )

    def test_normal_entry_after_heading_not_flagged(self, tmp_path: Path) -> None:
        """A normal entry after a heading should not be flagged as orphaned."""
        doc = tmp_path / GOVERNANCE_DOC_NAME
        doc.write_text(
            "## Part 1: Known Issues\n\n"
            "### Active Items\n\n"
            "#### RAG-001\n\n"
            "- **ID**: RAG-001\n"
            "- **Title**: Test entry\n"
            "- **Status**: open\n"
            "- **Type**: document-code-mismatch\n"
            "- **Severity**: High\n"
            "- **Area**: Overview\n"
            "- **Owner**: Unassigned\n"
            "- **First Found**: 2026-09-01\n"
            "- **Target**: 2026-09-15\n"
            "- **Summary**: Test summary\n"
            "- **Current Description**: Test description\n"
            "- **Observed Implementation**: Test implementation\n"
            "- **Impact**: Test impact\n"
            "- **Recommended Action**: Test action\n"
            "- **Resolution Target**: Test target\n"
            "- **Source**: Test source\n"
            "- **Related**: None\n"
            "\n"
            "#### RAG-002\n\n"
            "- **ID**: RAG-002\n"
            "- **Title**: Test entry\n"
            "- **Status**: open\n"
            "- **Type**: document-code-mismatch\n"
            "- **Severity**: High\n"
            "- **Area**: Overview\n"
            "- **Owner**: Unassigned\n"
            "- **First Found**: 2026-09-01\n"
            "- **Target**: 2026-09-15\n"
            "- **Summary**: Test summary\n"
            "- **Current Description**: Test description\n"
            "- **Observed Implementation**: Test implementation\n"
            "- **Impact**: Test impact\n"
            "- **Recommended Action**: Test action\n"
            "- **Resolution Target**: Test target\n"
            "- **Source**: Test source\n"
            "- **Related**: None\n"
        )
        df = _make_doc(doc)
        issues = check_orphaned_bullets(df)
        assert not any("orphaned bullets" in i.message.lower() for i in issues), (
            "Normal entries after headings should not be flagged"
        )


class TestClosingSummaryConsistency:
    """Verify that closing-summary consistency check works correctly."""

    def test_closing_summary_mismatch_detected(
        self, closing_summary_mismatch_doc: Path
    ) -> None:
        doc = _make_doc(closing_summary_mismatch_doc)
        issues = check_closing_summary(doc)
        assert any("closing summary" in i.message.lower() for i in issues), (
            "Closing summary mismatch should be detected"
        )

    def test_no_closing_summary_in_minimal_doc(self, valid_part1_doc: Path) -> None:
        """Minimal docs without a closing summary should not trigger violations."""
        doc = _make_doc(valid_part1_doc)
        issues = check_closing_summary(doc)
        assert not any("closing summary" in i.message.lower() for i in issues), (
            "Docs without closing summary should not trigger violations"
        )


class TestReferentialIntegrity:
    """Verify that referential integrity check works correctly."""

    def test_dangling_reference_detected(self, dangling_reference_doc: Path) -> None:
        doc = _make_doc(dangling_reference_doc)
        issues = check_referential_integrity(doc)
        assert any(
            "NC-999" in i.message and "unresolved" in i.message.lower() for i in issues
        ), "Dangling reference to non-existent ID should be detected"

    def test_no_dangling_references_in_valid_doc(self, valid_part1_doc: Path) -> None:
        doc = _make_doc(valid_part1_doc)
        issues = check_referential_integrity(doc)
        # Valid Part 1 entry has Related: None, so no references to resolve
        assert not any("unresolved" in i.message.lower() for i in issues), (
            "Valid entry with Related: None should not have unresolved references"
        )

    def test_related_none_is_not_flagged(self, valid_part1_doc: Path) -> None:
        """Related: None should not be treated as a reference."""
        doc = _make_doc(valid_part1_doc)
        issues = check_referential_integrity(doc)
        assert not any("None" in i.message for i in issues), (
            "Related: None should not be flagged as a dangling reference"
        )


class TestLedgerFields:
    """Verify the Part 5 entry-field check."""

    def test_missing_field_detected(self, part5_missing_field_doc: Path) -> None:
        issues = check_ledger_fields(_make_doc(part5_missing_field_doc))
        assert len(issues) == 1
        assert "missing ledger field 'Scope'" in issues[0].message

    def test_id_field_mismatch_detected(self, part5_id_mismatch_doc: Path) -> None:
        issues = check_ledger_fields(_make_doc(part5_id_mismatch_doc))
        assert len(issues) == 1
        assert "does not equal the heading" in issues[0].message

    def test_non_aal_heading_detected(self, part5_non_aal_heading_doc: Path) -> None:
        issues = check_ledger_fields(_make_doc(part5_non_aal_heading_doc))
        assert len(issues) == 1
        assert "not AAL-NNN" in issues[0].message

    def test_valid_entry_is_not_flagged(self, valid_part5_doc: Path) -> None:
        assert check_ledger_fields(_make_doc(valid_part5_doc)) == []

    def test_fields_outside_active_items_are_not_scanned(self, tmp_path: Path) -> None:
        """The Entry Fields definition section is not an entry, so its bullets are ignored."""
        doc = tmp_path / GOVERNANCE_DOC_NAME
        doc.write_text(
            "## Part 5: ADR Approval Ledger\n\n"
            "### Entry Fields\n\n"
            "- **ID:** not an entry\n"
        )
        assert check_ledger_fields(_make_doc(doc)) == []

    def test_live_governance_document_is_clean(self) -> None:
        for check in (
            check_ledger_fields,
            check_ledger_duplicate_ids,
            check_ledger_order,
            check_ledger_approved_active,
        ):
            assert check(_make_doc(GOVERNANCE_DOC_PATH)) == []


class TestLedgerDuplicateIds:
    """Verify the Part 5 duplicate-id check."""

    def test_duplicate_id_detected(self, part5_duplicate_id_doc: Path) -> None:
        issues = check_ledger_duplicate_ids(_make_doc(part5_duplicate_id_doc))
        assert len(issues) == 1
        assert "duplicate ledger entry id" in issues[0].message

    def test_distinct_ids_are_not_flagged(
        self, part5_order_violation_doc: Path
    ) -> None:
        assert check_ledger_duplicate_ids(_make_doc(part5_order_violation_doc)) == []


class TestLedgerOrder:
    """Verify the Part 5 ascending-id check."""

    def test_non_ascending_ids_detected(self, part5_order_violation_doc: Path) -> None:
        issues = check_ledger_order(_make_doc(part5_order_violation_doc))
        assert len(issues) == 1
        assert "must ascend" in issues[0].message

    def test_equal_ids_are_flagged_as_non_ascending(
        self, part5_duplicate_id_doc: Path
    ) -> None:
        """Strictly ascending means a repeated id is also an ordering violation."""
        issues = check_ledger_order(_make_doc(part5_duplicate_id_doc))
        assert len(issues) == 1
        assert "must ascend" in issues[0].message

    def test_ascending_ids_are_not_flagged(self, valid_part5_doc: Path) -> None:
        assert check_ledger_order(_make_doc(valid_part5_doc)) == []

    def test_heading_that_is_not_an_aal_id_is_skipped(self, tmp_path: Path) -> None:
        """Shape belongs to the field check, so the order check ignores a non-AAL heading."""
        doc = tmp_path / GOVERNANCE_DOC_NAME
        doc.write_text(
            "## Part 5: ADR Approval Ledger\n\n"
            "### Active Items\n\n"
            "#### SHARED-001\n\n"
            "- **ID:** SHARED-001\n\n"
            "#### AAL-021\n\n"
            "- **ID:** AAL-021\n"
        )
        assert check_ledger_order(_make_doc(doc)) == []


class TestLedgerApprovedActive:
    """Verify the Part 5 recorded-approval-in-Active-Items check."""

    def test_recorded_approver_detected(
        self, part5_recorded_approval_doc: Path
    ) -> None:
        issues = check_ledger_approved_active(_make_doc(part5_recorded_approval_doc))
        assert len(issues) == 1
        assert "should have been removed" in issues[0].message

    def test_not_recorded_values_are_not_flagged(self, valid_part5_doc: Path) -> None:
        assert check_ledger_approved_active(_make_doc(valid_part5_doc)) == []


class TestGovernanceDocPathIntegration:
    """Exercises GOVERNANCE_DOC_PATH against the actual repository tree. Depends on
    docsreorg05's plans/done/20260924-115855_plan.md seq 01/03 (the governance docs move)
    and seq 07 (this tool's GOVERNANCE_DOC_PATH constant) having already been
    applied; if run before those land, this test fails with a clear assertion
    message rather than silently skipping.
    """

    def test_governance_doc_path_resolves_on_disk(self) -> None:
        assert GOVERNANCE_DOC_PATH.is_file(), f"{GOVERNANCE_DOC_PATH} not found"
