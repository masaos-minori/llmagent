#!/usr/bin/env python3
"""tools/check_issue_inventory_conformance.py

Conformance checker for docs/00_governance/governance_03_issue-and-uncertainty-management.md.

Validates:
  (a) Vocabulary conformance — Status/Type/Severity/Area/Owner against defined value sets
   (b) Template field-count — 17 fields per Part 1 entry, 15 per Part 2 entry,
      13 per Part 3 entry, 6 per Part 4 entry; exempt removal placeholders.
  (c) Orphaned bullets — - **Field:** bullets after removal placeholders
  (d) Closing-summary consistency — Part 1 closing ID list vs. actual headings
  (e) Referential integrity — Related/Related NC/Target ID resolution
  (f) Part 5 ADR approval ledger — the six named fields per entry (ID, ADR, Decision,
      Approver, Date, Scope), no duplicated AAL ids, strictly ascending ids in document
      order, and no recorded Approver or Date value in an Active Items entry

Removal placeholders (prose paragraphs ending in 'do not create a #### {ID} heading')
are exempt from field-count checks and classified as Warning (not Blocking) for
referential-integrity lookups.

Modeled on tools/check_known_deviation_sync.py and tools/check_needs_confirmation_inventory.py.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, replace
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Reused from _docs_consistency_lib.py
from tools._docs_consistency_lib import Issue, report_and_exit
from tools._docs_markdown import DocFile

# ── Vocabulary value sets ────────────────────────────────────────────────────────

PART1_STATUS_VALUES = {"open", "investigating", "deferred"}
PART1_TYPE_VALUES = {
    "document-code-mismatch",
    "document-document-mismatch",
    "obsolete-description",
    "missing-documentation",
    "ambiguous-behavior",
    "implementation-bug",
    "design-gap",
    "operational-gap",
}
PART1_SEVERITY_VALUES = {"High", "Medium", "Low"}
PART1_AREA_VALUES = {
    "Overview",
    "Deployment",
    "RAG",
    "MCP",
    "Agent",
    "EventBus",
    "Shared/DB",
    "Governance",
}
PART1_OWNER_VALUES = {"Unassigned", "[Name]", "Team", "Repository owner"}

PART2_STATUS_VALUES = {"open", "investigating", "deferred"}
# Parts 3/4 track conflicts and drift; a resolved item is removed, never kept
# with a closed-out status (Current-Specification-Only Policy).
PART3_STATUS_VALUES = {"open", "investigating"}
PART4_STATUS_VALUES = {"open", "investigating"}
_ALLOWED_STATUS_BY_PART = {
    "Part 1": PART1_STATUS_VALUES,
    "Part 2": PART2_STATUS_VALUES,
    "Part 3": PART3_STATUS_VALUES,
    "Part 4": PART4_STATUS_VALUES,
}
_PART_HEADING_RE = re.compile(r"^## (Part [1-4])\b")
_STATUS_DEFINITION_RE = re.compile(r"^- \*\*([A-Za-z-]+)\*\*\s+—")
_STATUS_BULLET_RE = re.compile(r"^- \*\*Status\*\*:\s*(\S+)")
_ACTIVE_TABLE_ROW_RE = re.compile(r"^\|\s*[A-Z]+-\d+\s*\|")

# ── Document structure constants ─────────────────────────────────────────────────

GOVERNANCE_DOC_NAME = "governance_03_issue-and-uncertainty-management.md"
REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
GOVERNANCE_DOC_PATH = DOCS_DIR / "00_governance" / GOVERNANCE_DOC_NAME
REMOVAL_PLACEHOLDER_RE = re.compile(r"do not create a `#### ([A-Z]+-\d+)` heading")
LEDGER_PART = "Part 5"
_PART5_HEADING_RE = re.compile(r"^## Part 5\b")
_ACTIVE_ITEMS_HEADING_RE = re.compile(r"^### Active Items\s*$")
LEDGER_FIELD_NAMES = ("ID", "ADR", "Decision", "Approver", "Date", "Scope")
AAL_ID_RE = re.compile(r"^AAL-\d{3}$")
NOT_RECORDED = "Not recorded"
FIELD_BULLET_RE = re.compile(r"- \*\*([^*]+):\*\*|- \*\*([^*]+)\*\*: ")
HEADING_RE = re.compile(r"^#### (.+)$")
CLOSING_SUMMARY_RE = re.compile(
    r"No other active .* beyond (\S+)(?: through (\S+))? above\."
)

# ── Entry parsing helpers ────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Entry:
    """Parsed entry from the governance document."""

    id: str
    part: str  # "Part 1" or "Part 2"
    line_start: int
    line_end: int
    fields: dict[str, str]  # field_name -> value
    is_removal_placeholder: bool = False


def parse_entries(doc: DocFile) -> list[Entry]:
    """Parse all entries from the governance document."""
    entries: list[Entry] = []
    current_part: str | None = None
    current_entry: Entry | None = None

    for line_no, line in enumerate(doc.lines, start=1):
        # Track which part we're in
        if line.startswith("## Part 1"):
            current_part = "Part 1"
        elif line.startswith("## Part 2"):
            current_part = "Part 2"
        elif line.startswith("## Part 3"):
            current_part = "Part 3"
        elif line.startswith("## Part 4"):
            current_part = "Part 4"

        # A section heading (## or ###) ends the current entry, so field-style
        # bullets in later sections are not attributed to the last entry.
        if re.match(r"^#{2,3} ", line) and current_entry is not None:
            entries.append(current_entry)
            current_entry = None

        # Check for new entry heading
        heading_match = HEADING_RE.match(line.strip())
        if heading_match:
            # Save previous entry if exists
            if current_entry is not None:
                entries.append(current_entry)

            entry_id = heading_match.group(1).strip()
            current_entry = Entry(
                id=entry_id,
                part=current_part or "Unknown",
                line_start=line_no,
                line_end=line_no,
                fields={},
                is_removal_placeholder=False,
            )
        elif current_entry is not None:
            # Parse field bullet
            field_match = FIELD_BULLET_RE.match(line.strip())
            if field_match:
                field_name = (field_match.group(1) or field_match.group(2)).strip()
                field_value = line.strip()[field_match.end() :].strip()
                current_entry.fields[field_name] = field_value
                current_entry = replace(current_entry, line_end=line_no)

            # Check for removal placeholder paragraph
            if not field_match and current_part == "Part 1":
                placeholder_match = REMOVAL_PLACEHOLDER_RE.search(line)
                if placeholder_match:
                    current_entry = replace(current_entry, is_removal_placeholder=True)
        else:
            # Check for removal placeholder paragraph even without a preceding entry
            if current_part == "Part 1":
                placeholder_match = REMOVAL_PLACEHOLDER_RE.search(line)
                if placeholder_match:
                    # Create synthetic entry for orphaned-bullet detection
                    entry_id = placeholder_match.group(1)
                    synthetic = Entry(
                        id=entry_id,
                        part="Part 1",
                        line_start=line_no,
                        line_end=line_no,
                        fields={},
                        is_removal_placeholder=True,
                    )
                    entries.append(synthetic)

    # Don't forget the last entry
    if current_entry is not None:
        entries.append(current_entry)

    return entries


def _ledger_section_lines(doc: DocFile) -> list[tuple[int, str]]:
    """Line numbers and text of Part 5's `### Active Items` subsection."""
    lines: list[tuple[int, str]] = []
    in_part5 = False
    in_active_items = False
    for line_no, line in enumerate(doc.lines, start=1):
        if _PART5_HEADING_RE.match(line):
            in_part5, in_active_items = True, False
        elif not in_part5:
            continue
        elif line.startswith("## "):
            break
        elif _ACTIVE_ITEMS_HEADING_RE.match(line):
            in_active_items = True
        elif line.startswith("### "):
            in_active_items = False
        elif in_active_items:
            lines.append((line_no, line))
    return lines


def parse_ledger_entries(doc: DocFile) -> list[Entry]:
    """Parse the Part 5 Active Items entries (the ADR approval ledger) as Entry records."""
    entries: list[Entry] = []
    current: Entry | None = None
    for line_no, line in _ledger_section_lines(doc):
        heading = HEADING_RE.match(line.strip())
        if heading:
            if current is not None:
                entries.append(current)
            current = Entry(
                id=heading.group(1).strip(),
                part=LEDGER_PART,
                line_start=line_no,
                line_end=line_no,
                fields={},
                is_removal_placeholder=False,
            )
            continue
        if current is None:
            continue
        field_match = FIELD_BULLET_RE.match(line.strip())
        if field_match:
            field_name = (field_match.group(1) or field_match.group(2)).strip()
            current.fields[field_name] = line.strip()[field_match.end() :].strip()
            current = replace(current, line_end=line_no)
    if current is not None:
        entries.append(current)
    return entries


# ── Check functions ──────────────────────────────────────────────────────────────


def check_vocabulary(doc: DocFile) -> list[Issue]:
    """Validate Status/Type/Severity/Area/Owner against defined value sets."""
    issues: list[Issue] = []
    entries = parse_entries(doc)

    for entry in entries:
        if entry.is_removal_placeholder:
            continue

        if entry.part == "Part 1":
            # Validate Part 1 fields
            status_val = entry.fields.get("Status", "")
            if status_val not in PART1_STATUS_VALUES:
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=entry.line_start,
                        severity="ERROR",
                        message=f"{entry.id}: invalid Status value '{status_val}'",
                    )
                )

            type_val = entry.fields.get("Type", "")
            if type_val not in PART1_TYPE_VALUES:
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=entry.line_start,
                        severity="ERROR",
                        message=f"{entry.id}: invalid Type value '{type_val}'",
                    )
                )

            severity_val = entry.fields.get("Severity", "")
            if severity_val not in PART1_SEVERITY_VALUES:
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=entry.line_start,
                        severity="ERROR",
                        message=f"{entry.id}: invalid Severity value '{severity_val}'",
                    )
                )

            area_val = entry.fields.get("Area", "")
            if area_val not in PART1_AREA_VALUES:
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=entry.line_start,
                        severity="ERROR",
                        message=f"{entry.id}: invalid Area value '{area_val}'",
                    )
                )

            owner_val = entry.fields.get("Owner", "")
            if owner_val not in PART1_OWNER_VALUES:
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=entry.line_start,
                        severity="ERROR",
                        message=f"{entry.id}: invalid Owner value '{owner_val}'",
                    )
                )

        elif entry.part == "Part 2":
            # Validate Part 2 Status only
            status_val = entry.fields.get("Status", "")
            if status_val not in PART2_STATUS_VALUES:
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=entry.line_start,
                        severity="ERROR",
                        message=f"{entry.id}: invalid Status value '{status_val}'",
                    )
                )

    return issues


def check_status_values(doc: DocFile) -> list[Issue]:
    """Validate every Status value in the document against its Part's value set.

    Covers three places the entry-level vocabulary check does not: the
    `### Status Values` definition bullets of each Part, the Status column of
    the Part 1 Active Items table, and `- **Status**:` bullets inside Part 3/4.
    A `resolved` (or any other closed-out) status is therefore rejected
    everywhere, not just in Part 1/2 entries.
    """
    issues: list[Issue] = []
    part: str | None = None
    in_status_values = False

    def _flag(line_no: int, value: str, where: str) -> None:
        issues.append(
            Issue(
                file=doc.rel_path,
                line_no=line_no,
                severity="ERROR",
                message=(
                    f"{where}: Status '{value}' is not allowed in {part} "
                    f"(allowed: {sorted(_ALLOWED_STATUS_BY_PART[part or 'Part 1'])})"
                ),
            )
        )

    for line_no, line in enumerate(doc.lines, start=1):
        part_match = _PART_HEADING_RE.match(line)
        if part_match:
            part = part_match.group(1)
            in_status_values = False
            continue
        if part is None:
            continue
        if re.match(r"^#{2,3} ", line):
            in_status_values = line.startswith("### Status Values")
            continue
        allowed = _ALLOWED_STATUS_BY_PART[part]
        if in_status_values:
            definition = _STATUS_DEFINITION_RE.match(line)
            if definition and definition.group(1) not in allowed:
                _flag(line_no, definition.group(1), "Status Values definition")
        elif part == "Part 1" and _ACTIVE_TABLE_ROW_RE.match(line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) > 2 and cells[2] not in allowed:
                _flag(line_no, cells[2], f"{cells[0]} Active Items row")
        elif part in ("Part 3", "Part 4"):
            bullet = _STATUS_BULLET_RE.match(line)
            if bullet and bullet.group(1) not in allowed:
                _flag(line_no, bullet.group(1), "entry Status")
    return issues


def check_template_field_count(doc: DocFile) -> list[Issue]:
    """Count - **Field:** bullets per entry; require 17/15/13/6 per Part; exempt placeholders."""
    issues: list[Issue] = []
    entries = parse_entries(doc)

    required_by_part = {"Part 1": 17, "Part 2": 15, "Part 3": 13, "Part 4": 6}

    for entry in entries:
        if entry.is_removal_placeholder:
            continue

        required_fields = required_by_part.get(entry.part)
        if required_fields is None:
            continue
        actual_fields = len(entry.fields)

        if actual_fields != required_fields:
            issues.append(
                Issue(
                    file=doc.rel_path,
                    line_no=entry.line_start,
                    severity="ERROR",
                    message=f"{entry.id}: expected {required_fields} fields, found {actual_fields}",
                )
            )

    return issues


def check_orphaned_bullets(doc: DocFile) -> list[Issue]:
    """Detect - **Field:** bullets after a removal-placeholder with no intervening #### heading."""
    issues: list[Issue] = []
    entries = parse_entries(doc)

    for i, entry in enumerate(entries):
        if entry.is_removal_placeholder:
            # Check if next entry has any fields (orphaned bullets)
            if i + 1 < len(entries):
                next_entry = entries[i + 1]
                if next_entry.fields:
                    issues.append(
                        Issue(
                            file=doc.rel_path,
                            line_no=next_entry.line_start,
                            severity="WARNING",
                            message=f"{next_entry.id}: orphaned bullets after removal placeholder",
                        )
                    )

    return issues


def check_closing_summary(doc: DocFile) -> list[Issue]:
    """Verify Part 1 closing ID list matches actual #### headings."""
    issues: list[Issue] = []

    # Find Part 1 closing summary
    closing_line: str | None = None
    closing_line_no: int = 0

    for line_no, line in enumerate(doc.lines, start=1):
        if line.startswith("## Part 2"):
            break
        match = CLOSING_SUMMARY_RE.search(line)
        if match:
            closing_line = line
            closing_line_no = line_no

    if closing_line is None:
        return issues

    # Extract IDs from closing summary
    first_id = closing_line.split("beyond")[1].split("above")[0].strip().split()[0]
    ids_in_summary: set[str] = set()
    ids_in_summary.add(first_id)

    # Check if there's a range
    if "through" in closing_line:
        range_match = CLOSING_SUMMARY_RE.search(closing_line)
        if range_match and range_match.group(2):
            second_id = range_match.group(2)
            # Generate all IDs in the range (simplified for sequential IDs)
            prefix = re.match(r"([A-Z]+)-(\d+)", first_id)
            if prefix:
                prefix_str, start_num = prefix.groups()
                end_match = re.match(r"\d+", second_id)
                if end_match:
                    end_num = int(end_match.group())
                    for num in range(int(start_num), end_num + 1):
                        ids_in_summary.add(f"{prefix_str}-{num}")

    # Get actual headings in Part 1
    actual_ids: set[str] = set()
    in_part1 = False

    for line in doc.lines:
        if line.startswith("## Part 1"):
            in_part1 = True
        elif line.startswith("## Part 2"):
            break
        elif in_part1:
            heading_match = HEADING_RE.match(line.strip())
            if heading_match:
                actual_ids.add(heading_match.group(1).strip())

    # Compare
    missing_in_heading = ids_in_summary - actual_ids
    extra_in_heading = actual_ids - ids_in_summary

    if missing_in_heading:
        issues.append(
            Issue(
                file=doc.rel_path,
                line_no=closing_line_no,
                severity="ERROR",
                message=f"Closing summary references IDs not found as headings: {missing_in_heading}",
            )
        )

    if extra_in_heading:
        issues.append(
            Issue(
                file=doc.rel_path,
                line_no=closing_line_no,
                severity="WARNING",
                message=f"Heading IDs not referenced in closing summary: {extra_in_heading}",
            )
        )

    return issues


def check_referential_integrity(doc: DocFile) -> list[Issue]:
    """Resolve Related/Related NC/Target IDs against headings and placeholder-prose IDs."""
    issues: list[Issue] = []
    entries = parse_entries(doc)

    # Build set of all valid IDs (headings + placeholder IDs)
    valid_ids: set[str] = set()
    placeholder_ids: set[str] = set()

    for entry in entries:
        valid_ids.add(entry.id)
        if entry.is_removal_placeholder:
            # Extract ID from placeholder text
            placeholder_match = REMOVAL_PLACEHOLDER_RE.search(
                doc.lines[entry.line_start - 1] if entry.line_start > 0 else ""
            )
            if placeholder_match:
                placeholder_ids.add(placeholder_match.group(1))

    # Also add placeholder IDs from parsing
    for entry in entries:
        if entry.is_removal_placeholder:
            placeholder_match = REMOVAL_PLACEHOLDER_RE.search(
                doc.lines[entry.line_start - 1] if entry.line_start > 0 else ""
            )
            if placeholder_match and placeholder_match.group(1):
                placeholder_ids.add(placeholder_match.group(1))

    # Check each entry's Related/Related NC/Target fields
    for entry in entries:
        if entry.is_removal_placeholder:
            continue

        for field_name in ("Related", "Related NC", "Target"):
            related_val = entry.fields.get(field_name, "")
            if not related_val or related_val == "None":
                continue

            # Split multiple values (comma-separated)
            for ref_id in re.split(r"[,\s]+", related_val):
                ref_id = ref_id.strip().strip("`")
                if not ref_id:
                    continue

                # Skip values that don't look like IDs (e.g., dates, file paths)
                if not re.match(r"^[A-Z]+-\d+$", ref_id):
                    continue

                if ref_id in valid_ids:
                    # Resolves to existing heading — OK
                    pass
                elif ref_id in placeholder_ids:
                    # Resolves to removal placeholder — Warning
                    issues.append(
                        Issue(
                            file=doc.rel_path,
                            line_no=entry.line_start,
                            severity="WARNING",
                            message=f"{entry.id}: {field_name} → {ref_id} resolves to removal placeholder (not Blocking)",
                        )
                    )
                else:
                    # Neither heading nor placeholder — Blocking
                    issues.append(
                        Issue(
                            file=doc.rel_path,
                            line_no=entry.line_start,
                            severity="ERROR",
                            message=f"{entry.id}: {field_name} → {ref_id} unresolved (neither heading nor placeholder exists)",
                        )
                    )

    return issues


def check_ledger_fields(doc: DocFile) -> list[Issue]:
    """Flag (ERROR) a Part 5 entry missing one of the six named fields, an id that is not
    `AAL-NNN`, or an ID field value that does not equal its heading."""
    issues: list[Issue] = []
    for entry in parse_ledger_entries(doc):
        if not AAL_ID_RE.match(entry.id):
            issues.append(
                Issue(
                    file=doc.rel_path,
                    line_no=entry.line_start,
                    severity="ERROR",
                    message=f"{entry.id}: ledger heading is not AAL-NNN",
                )
            )
        for field_name in LEDGER_FIELD_NAMES:
            if field_name not in entry.fields:
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=entry.line_start,
                        severity="ERROR",
                        message=f"{entry.id}: missing ledger field '{field_name}'",
                    )
                )
        id_value = entry.fields.get("ID", "")
        if id_value != entry.id:
            issues.append(
                Issue(
                    file=doc.rel_path,
                    line_no=entry.line_start,
                    severity="ERROR",
                    message=f"{entry.id}: ID field value '{id_value}' does not equal the heading",
                )
            )
    return issues


def check_ledger_duplicate_ids(doc: DocFile) -> list[Issue]:
    """Flag (ERROR) a Part 5 entry heading id that appears more than once."""
    issues: list[Issue] = []
    seen: set[str] = set()
    for entry in parse_ledger_entries(doc):
        if entry.id in seen:
            issues.append(
                Issue(
                    file=doc.rel_path,
                    line_no=entry.line_start,
                    severity="ERROR",
                    message=f"{entry.id}: duplicate ledger entry id",
                )
            )
        seen.add(entry.id)
    return issues


def check_ledger_order(doc: DocFile) -> list[Issue]:
    """Flag (ERROR) a Part 5 entry whose id is not greater than the one before it."""
    issues: list[Issue] = []
    previous: Entry | None = None
    for entry in parse_ledger_entries(doc):
        if not AAL_ID_RE.match(entry.id):
            # Shape is reported by check_ledger_fields; ordering needs an AAL-NNN id.
            continue
        if previous is not None and int(entry.id[4:]) <= int(previous.id[4:]):
            issues.append(
                Issue(
                    file=doc.rel_path,
                    line_no=entry.line_start,
                    severity="ERROR",
                    message=f"{entry.id}: ledger ids must ascend (previous {previous.id})",
                )
            )
        previous = entry
    return issues


def check_ledger_approved_active(doc: DocFile) -> list[Issue]:
    """Flag (ERROR) an Active Items entry whose Approver or Date value is recorded: the
    policy's removal condition already holds, so the entry should have been removed."""
    issues: list[Issue] = []
    for entry in parse_ledger_entries(doc):
        for field_name in ("Approver", "Date"):
            value = entry.fields.get(field_name, NOT_RECORDED)
            if value != NOT_RECORDED:
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=entry.line_start,
                        severity="ERROR",
                        message=(
                            f"{entry.id}: {field_name} is recorded ({value}), so the entry "
                            "should have been removed"
                        ),
                    )
                )
    return issues


# ── Main ─────────────────────────────────────────────────────────────────────────


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "doc_path", nargs="?", default=None, help="Path to the governance document"
    )
    args = parser.parse_args()

    doc_path = Path(args.doc_path) if args.doc_path else GOVERNANCE_DOC_PATH

    # Parse the document
    content = doc_path.read_text(encoding="utf-8")
    lines = content.splitlines()
    doc = DocFile(doc_path, rel_path=GOVERNANCE_DOC_NAME, lines=lines)

    issues: list[Issue] = []
    issues.extend(check_vocabulary(doc))
    issues.extend(check_status_values(doc))
    issues.extend(check_template_field_count(doc))
    issues.extend(check_orphaned_bullets(doc))
    issues.extend(check_closing_summary(doc))
    issues.extend(check_referential_integrity(doc))
    issues.extend(check_ledger_fields(doc))
    issues.extend(check_ledger_duplicate_ids(doc))
    issues.extend(check_ledger_order(doc))
    issues.extend(check_ledger_approved_active(doc))

    if issues:
        print(f"\nFound {len(issues)} conformance violation(s):\n", file=sys.stderr)
        for issue in issues:
            print(f"  [{issue.severity}] {issue.message}", file=sys.stderr)
        report_and_exit(issues)
        sys.exit(1)
    else:
        print("All conformance checks passed.", file=sys.stdout)
        sys.exit(0)


if __name__ == "__main__":
    main()
