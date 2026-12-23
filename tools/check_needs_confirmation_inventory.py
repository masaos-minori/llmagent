#!/usr/bin/env python3
"""check_needs_confirmation_inventory.py — Verify the NC inventory stays in sync with docs/.

docs/00_governance/governance_03_issue-and-uncertainty-management.md Part 2 is meant
to be the single, centralized place where every "Needs confirmation" item across
docs/ is tracked to resolution. Two failure modes were found by manual
review (docs_review_governance.md):

  1. An NC entry is marked "resolved" in the inventory, but its cited
     Source File still contains an inline "Needs confirmation" marker --
     the source doc was never updated to remove the now-stale caveat.
  2. A doc contains an inline "Needs confirmation" marker for a file that
     has no corresponding entry in the inventory at all -- an untracked
     item that the inventory's stated purpose ("centralized inventory ...
     preventing them from being silently accepted as facts") fails to
     cover.

A third, self-contained check catches the inventory document contradicting
itself: governance_03 states its entries "must contain the following
eleven fields" while actually enumerating a different number.

A fourth check reads each open entry's `Line Number`: it warns when the value
is not a non-blank line inside the entry's cited `Section` of its Source File,
or when that file or section cannot be found. A drift onto another non-blank
line of the same section is not detected.

Exit-status contract: warnings (including untracked inline markers) do not
cause a non-zero exit; only ERROR findings produce a non-zero exit. This
is a deliberate detection-mode design (not enforcement): the checker's role
is detection/remediation-triggering, not gating. See the source plan's
Design section for the full rationale.

Usage:
    python tools/check_needs_confirmation_inventory.py
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._docs_consistency_lib import (
    Issue,
    report_and_exit,
)
from tools._docs_markdown import DocFile, discover_md_files

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
INVENTORY_DOC_NAME = "governance_03_issue-and-uncertainty-management.md"
INVENTORY_DOC_PATH = DOCS_DIR / "00_governance" / INVENTORY_DOC_NAME

# Meta/governance docs that discuss the "Needs confirmation" label itself
# (defining it, cross-referencing it) rather than flagging an actual
# unverified statement in domain content.
#
# Corrected 2026-09-03: this set previously named seven predecessor
# filenames (00_governance_01_documentation-governance.md through
# 00_governance_08_known-issues-migration-plan.md) that no longer exist —
# those governance docs were since renamed/consolidated into the four files
# that actually exist under docs/00_governance_*.md today.
#
# Corrected 2026-09-27: INVENTORY_DOC_NAME above still carried the old
# "00_governance_03_..." filename after that same rename — it was never
# actually a coincidental match, it was simply unchecked (no test resolves
# INVENTORY_DOC_PATH against a real file); fixed to the same non-prefixed
# name as this set.
_GOVERNANCE_META_DOCS = frozenset(
    {
        "governance_00_document-guide.md",
        "governance_01_documentation-policy.md",
        "governance_02_documentation-metadata.md",
        "governance_03_issue-and-uncertainty-management.md",
        "governance_04_documentation-checks.md",
        "governance_05_change-impact-and-dependency-graphs.md",
    }
)

_INLINE_MARKER_RE = re.compile(r"needs confirmation", re.IGNORECASE)
_NC_ENTRY_RE = re.compile(r"^#### (NC-\d+)\s*$")
_PART2_HEADER_RE = re.compile(r"^## Part 2:")
_SECTION_HEADER_RE = re.compile(r"^## ")
_SOURCE_FILE_RE = re.compile(
    r"(?:\*\*Source File:\*\*|\*\*Source File\*\*:)\s*`([^`]+)`"
)
_STATUS_RE = re.compile(r"(?:\*\*Status:\*\*|\*\*Status\*\*:)\s*(\S+)")
_ASSIGNED_TO_RE = re.compile(r"(?:\*\*Assigned To:\*\*|\*\*Assigned To\*\*:)\s*(\S+)")
_RESOLUTION_TARGET_RE = re.compile(
    r"(?:\*\*Resolution Target:\*\*|\*\*Resolution Target\*\*:)\s*(.+)$"
)
_LAST_REVIEWED_RE = re.compile(r"\*\*Last Reviewed:\*\*\s*(.+)$")
_PRIORITY_RE = re.compile(r"\*\*Priority:\*\*\s*(.+)$")
_BLOCKING_RE = re.compile(r"\*\*Blocking:\*\*\s*(.+)$")
_BLOCKING_NONE = "None"

_SECTION_RE = re.compile(r"\*\*Section:\*\*\s*(.+)$")
_LINE_NUMBER_RE = re.compile(r"\*\*Line Number:\*\*\s*(.*)$")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_FENCE_RE = re.compile(r"^\s*(```|~~~)")
_TRAILING_PARENTHETICAL_RE = re.compile(r"\s*\([^()]*(?:\([^()]*\)[^()]*)*\)\s*$")

_DEFINITIONAL_PHRASES = [
    r"(?:defines|refers\s+to|see|indicates|means|describes)\s+(?:the\s+)?(?:label|term|phrase|concept)",
    r"(?:the\s+)?(?:label|term|phrase|concept)\s+(?:is|refers\s+to|means|indicates|describes)",
    r"(?:known\s+as|also\s+kown\s+as|called|titled)\s+[\"']?needs\s+confirmation[\"']?",
    r"(?:discusses|mentions|references|cites)\s+(?:the\s+)?(?:label|term|phrase|concept)",
]
_DEFINITIONAL_RE = re.compile("|".join(_DEFINITIONAL_PHRASES), re.IGNORECASE)

_TABLE_CELL_STATUS_RE = re.compile(
    r"\|\s*(?:status|ステータス)\s*\|\s*(?:needs\s+confirmation)\s*\|", re.IGNORECASE
)
_PARENTHESIZED_RE = re.compile(r"\(\s*needs\s+confirmation\s*\)", re.IGNORECASE)


def _is_definitional_mention(line: str, rel_path: str) -> bool:
    """Return True if the line contains a definitional/discussion use of 'Needs Confirmation'
    rather than an unresolved-item marker.

    Classification rules:
    - Prose references to the label itself (e.g., "defines the term 'Needs Confirmation'")
      → definitional (exempt)
    - Table cell status values (e.g., "| Status | Needs Confirmation |")
      → unresolved-item marker (report)
    - Parenthesized annotations (e.g., "(Needs Confirmation)")
      → unresolved-item marker (report)
    """
    # If it matches a definitional phrase pattern, it's exempt
    if _DEFINITIONAL_RE.search(line):
        return True
    # If it looks like a table cell status value, it's a marker (not definitional)
    if _TABLE_CELL_STATUS_RE.search(line):
        return False
    # If it's a parenthesized annotation, it's a marker (not definitional)
    if _PARENTHESIZED_RE.search(line):
        return False
    # Default: treat as definitional to avoid false positives
    return True


_NUMBER_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
}
_DECLARED_COUNT_RE = re.compile(
    r"following (" + "|".join(_NUMBER_WORDS) + r") (?:required )?fields", re.IGNORECASE
)
_NUMBERED_ITEM_RE = re.compile(r"^\d+\.\s+\*\*")


class NcEntry:
    def __init__(
        self,
        nc_id: str,
        source_file: str | None,
        status: str | None,
        assigned_to: str | None = None,
        resolution_target: str | None = None,
        last_reviewed: str | None = None,
        priority: str | None = None,
        blocking: str | None = None,
        section: str | None = None,
        line_number: str | None = None,
    ):
        self.nc_id = nc_id
        self.source_file = source_file
        self.status = status
        self.assigned_to = assigned_to
        self.resolution_target = resolution_target
        self.last_reviewed = last_reviewed
        self.priority = priority
        self.blocking = blocking
        self.section = section
        self.line_number = line_number


def _parse_inventory_entries(inventory: DocFile) -> list[NcEntry]:
    """Split the inventory's '## Inventory Items' section into per-NC entries."""
    entries: list[NcEntry] = []
    current_id: str | None = None
    current_source: str | None = None
    current_status: str | None = None
    current_assigned_to: str | None = None
    current_resolution_target: str | None = None
    current_last_reviewed: str | None = None
    current_priority: str | None = None
    current_blocking: str | None = None
    current_section: str | None = None
    current_line_number: str | None = None
    in_part2 = False

    def flush() -> None:
        if current_id is not None:
            entries.append(
                NcEntry(
                    current_id,
                    current_source,
                    current_status,
                    current_assigned_to,
                    current_resolution_target,
                    current_last_reviewed,
                    current_priority,
                    current_blocking,
                    current_section,
                    current_line_number,
                )
            )

    for line in inventory.lines:
        if not in_part2:
            if _PART2_HEADER_RE.match(line):
                in_part2 = True
                continue
            continue
        if _SECTION_HEADER_RE.match(line):
            break
        match = _NC_ENTRY_RE.match(line)
        if match:
            flush()
            current_id = match.group(1)
            current_source = None
            current_status = None
            current_assigned_to = None
            current_resolution_target = None
            current_last_reviewed = None
            current_priority = None
            current_blocking = None
            current_section = None
            current_line_number = None
            continue
        if current_id is None:
            continue
        src_match = _SOURCE_FILE_RE.search(line)
        if src_match:
            current_source = src_match.group(1)
        status_match = _STATUS_RE.search(line)
        if status_match:
            current_status = status_match.group(1)
        assigned_match = _ASSIGNED_TO_RE.search(line)
        if assigned_match:
            current_assigned_to = assigned_match.group(1)
        resolution_match = _RESOLUTION_TARGET_RE.search(line)
        if resolution_match:
            current_resolution_target = resolution_match.group(1)
        last_reviewed_match = _LAST_REVIEWED_RE.search(line)
        if last_reviewed_match:
            current_last_reviewed = last_reviewed_match.group(1)
        priority_match = _PRIORITY_RE.search(line)
        if priority_match:
            current_priority = priority_match.group(1)
        blocking_match = _BLOCKING_RE.search(line)
        if blocking_match:
            current_blocking = blocking_match.group(1)
        section_match = _SECTION_RE.search(line)
        if section_match:
            current_section = section_match.group(1).strip()
        line_number_match = _LINE_NUMBER_RE.search(line)
        if line_number_match:
            current_line_number = line_number_match.group(1).strip()
    flush()
    return entries


def check_stale_resolved_markers(
    docs_dir: Path, files: list[DocFile], entries: list[NcEntry]
) -> list[Issue]:
    """Flag a 'resolved' NC entry whose Source File still carries the marker."""
    by_name = {f.name: f for f in docs_dir.glob("*.md")}
    issues: list[Issue] = []
    for entry in entries:
        if entry.status not in ("resolved", "fixed") or not entry.source_file:
            continue
        target = by_name.get(entry.source_file)
        if target is None:
            continue
        content = target.read_text(encoding="utf-8")
        if _INLINE_MARKER_RE.search(content):
            issues.append(
                Issue(
                    file=entry.source_file,
                    line_no=0,
                    severity="ERROR",
                    message=(
                        f"{entry.nc_id} is marked resolved in "
                        f"{INVENTORY_DOC_NAME}, but this source file still "
                        f"contains a 'Needs confirmation' marker "
                        f"(source doc was not updated after resolution)"
                    ),
                )
            )
    return issues


def check_untracked_inline_markers(
    docs_dir: Path, files: list[DocFile], entries: list[NcEntry]
) -> list[Issue]:
    """Flag an inline 'Needs confirmation' marker whose file has no inventory entry."""
    tracked_files = {e.source_file for e in entries if e.source_file}
    issues: list[Issue] = []
    for doc in files:
        if doc.rel_path in _GOVERNANCE_META_DOCS:
            # Only process governance docs for unresolved-item markers
            for line_no, line in enumerate(doc.lines, start=1):
                if _INLINE_MARKER_RE.search(line):
                    if _is_definitional_mention(line, doc.rel_path):
                        continue  # Skip definitional mentions
                    # Report unresolved-item marker
                    issues.append(
                        Issue(
                            file=doc.rel_path,
                            line_no=line_no,
                            severity="WARNING",
                            message=(
                                f"inline 'Needs confirmation' marker has no matching "
                                f"entry in {INVENTORY_DOC_NAME} (untracked item)"
                            ),
                        )
                    )
            continue  # Already processed this doc
        for line_no, line in enumerate(doc.lines, start=1):
            if _INLINE_MARKER_RE.search(line) and doc.rel_path not in tracked_files:
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=line_no,
                        severity="WARNING",
                        message=(
                            f"inline 'Needs confirmation' marker has no matching "
                            f"entry in {INVENTORY_DOC_NAME} (untracked item)"
                        ),
                    )
                )
    return issues


def check_declared_field_count(docs_dir: Path, files: list[DocFile]) -> list[Issue]:
    """Flag 'the following N fields' claims contradicted by the actual list length."""
    issues: list[Issue] = []
    for doc in files:
        for line_no, line in enumerate(doc.lines, start=1):
            match = _DECLARED_COUNT_RE.search(line)
            if not match:
                continue
            declared = _NUMBER_WORDS[match.group(1).lower()]
            actual = 0
            for later_line in doc.lines[line_no:]:
                if _NUMBERED_ITEM_RE.match(later_line.strip()):
                    actual += 1
                elif actual and not later_line.strip():
                    break
            if actual and actual != declared:
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=line_no,
                        severity="ERROR",
                        message=(
                            f"declares '{match.group(1)} fields' ({declared}) but "
                            f"the following numbered list has {actual} item(s)"
                        ),
                    )
                )
    return issues


def check_missing_nc_fields(entries: list[NcEntry]) -> list[Issue]:
    """Flag active NC items missing required 'Assigned To' or 'Resolution Target' fields."""
    issues: list[Issue] = []
    for entry in entries:
        if entry.status != "open":
            continue
        if not entry.assigned_to or entry.assigned_to == "Unassigned":
            issues.append(
                Issue(
                    file=INVENTORY_DOC_NAME,
                    line_no=0,
                    severity="WARNING",
                    message=(f"{entry.nc_id}: missing required field 'Assigned To'"),
                )
            )
        if not entry.resolution_target:
            issues.append(
                Issue(
                    file=INVENTORY_DOC_NAME,
                    line_no=0,
                    severity="WARNING",
                    message=(
                        f"{entry.nc_id}: missing required field 'Resolution Target'"
                    ),
                )
            )
    return issues


def check_last_reviewed(entries: list[NcEntry]) -> list[Issue]:
    """Flag active NC items whose 'Last Reviewed' is missing or not an ISO date.

    Presence + well-formedness only; recency is intentionally not enforced
    (no policy defines a threshold). Malformed or missing -> WARNING.
    """
    issues: list[Issue] = []
    for entry in entries:
        if entry.status != "open":
            continue
        value = entry.last_reviewed
        if not value:
            issues.append(
                Issue(
                    file=INVENTORY_DOC_NAME,
                    line_no=0,
                    severity="WARNING",
                    message=f"{entry.nc_id}: missing required field 'Last Reviewed'",
                )
            )
            continue
        try:
            datetime.strptime(value.strip(), "%Y-%m-%d")
        except ValueError:
            issues.append(
                Issue(
                    file=INVENTORY_DOC_NAME,
                    line_no=0,
                    severity="WARNING",
                    message=(
                        f"{entry.nc_id}: 'Last Reviewed' value '{value.strip()}' "
                        f"is not an ISO YYYY-MM-DD date"
                    ),
                )
            )
    return issues


def check_priority_valid(entries: list[NcEntry]) -> list[Issue]:
    """Flag active NC items whose 'Priority' is missing or outside the enum.

    Case-insensitive membership against the governance_03 Priority Values
    (High/Medium/Low). Anything outside that set -> WARNING.
    """
    valid = {"high", "medium", "low"}
    issues: list[Issue] = []
    for entry in entries:
        if entry.status != "open":
            continue
        priority = entry.priority
        if not priority or priority.strip().lower() not in valid:
            issues.append(
                Issue(
                    file=INVENTORY_DOC_NAME,
                    line_no=0,
                    severity="WARNING",
                    message=(
                        f"{entry.nc_id}: 'Priority' value '{priority}' is not one "
                        f"of High/Medium/Low"
                    ),
                )
            )
    return issues


def check_blocking_reference(entries: list[NcEntry]) -> list[Issue]:
    """Flag active NC items whose 'Blocking' references a non-existent NC id.

    Validates the Blocking field (not a 'Blocked' status, which does not exist
    in governance_03's Status Values). Allowed values: a known NC id, or `None`
    (assessed, blocks no other item). An unset/empty Blocking means not yet
    assessed and produces no issue.
    """
    known_ids = {e.nc_id for e in entries}
    issues: list[Issue] = []
    for entry in entries:
        if entry.status != "open":
            continue
        blocking = entry.blocking
        if not blocking or not blocking.strip():
            continue
        if blocking.strip() == _BLOCKING_NONE:
            continue
        if blocking.strip() not in known_ids:
            issues.append(
                Issue(
                    file=INVENTORY_DOC_NAME,
                    line_no=0,
                    severity="WARNING",
                    message=(
                        f"{entry.nc_id}: 'Blocking' value '{blocking.strip()}' "
                        f"does not reference a known NC id"
                    ),
                )
            )
    return issues


def _headings(lines: list[str]) -> list[tuple[int, int, str]]:
    """Return (index, level, title) of every heading outside fenced code blocks."""
    headings: list[tuple[int, int, str]] = []
    fence: str | None = None
    for index, line in enumerate(lines):
        fence_match = _FENCE_RE.match(line)
        if fence_match:
            if fence is None:
                fence = fence_match.group(1)
            elif fence == fence_match.group(1):
                fence = None
            continue
        if fence is None and (match := _HEADING_RE.match(line)):
            headings.append((index, len(match.group(1)), match.group(2)))
    return headings


def _section_spans(lines: list[str], section: str) -> list[tuple[int, int]]:
    """Return the [start, end) line-index spans that `section` can name.

    Segments split on " > " match nested headings; trailing segments that are no
    heading are ignored. A first segment that is no heading is matched as a
    bold label, whose span ends at the next heading.
    """
    first, *rest = _TRAILING_PARENTHETICAL_RE.sub("", section).split(" > ")
    headings = _headings(lines)

    def end_of(start: int, level: int) -> int:
        return next(
            (i for i, lv, _ in headings if i > start and lv <= level), len(lines)
        )

    spans: list[tuple[int, int]] = []
    for start, level, title in headings:
        if title != first:
            continue
        end = end_of(start, level)
        for segment in rest:
            nested = next(
                (h for h in headings if start < h[0] < end and h[2] == segment), None
            )
            if nested is None:
                break
            start, level = nested[0], nested[1]
            end = end_of(start, level)
        spans.append((start, end))
    if spans:
        return spans
    return [
        (index, next((i for i, _, _ in headings if i > index), len(lines)))
        for index, line in enumerate(lines)
        if line.startswith(f"**{first}**")
    ]


def _resolve_source(repo_root: Path, source_file: str) -> Path | None:
    """Resolve a Source File value: a repository path, or a unique docs/ basename."""
    if "/" in source_file:
        path = repo_root / source_file
        return path if path.is_file() else None
    matches = list((repo_root / "docs").rglob(source_file))
    return matches[0] if len(matches) == 1 else None


def _line_number_problem(repo_root: Path, entry: NcEntry) -> str | None:
    """Describe why the entry's Line Number is stale, or return None."""
    path = _resolve_source(repo_root, entry.source_file) if entry.source_file else None
    if path is None:
        return f"'Source File' value '{entry.source_file}' does not resolve to one file"
    if not entry.line_number:
        return "missing required field 'Line Number'"
    try:
        number = int(entry.line_number)
    except ValueError:
        return f"'Line Number' value '{entry.line_number}' is not an integer"
    lines = path.read_text(encoding="utf-8").splitlines()
    if not 1 <= number <= len(lines):
        return f"'Line Number' {number} is out of range for {entry.source_file}"
    if not lines[number - 1].strip():
        return f"'Line Number' {number} is a blank line in {entry.source_file}"
    spans = _section_spans(lines, entry.section) if entry.section else []
    if not spans:
        return f"section '{entry.section}' not found in {entry.source_file}"
    if not any(start <= number - 1 < end for start, end in spans):
        return f"'Line Number' {number} is outside section '{entry.section}'"
    return None


def check_line_numbers(repo_root: Path, entries: list[NcEntry]) -> list[Issue]:
    """Flag open NC items whose 'Line Number' is not inside the cited section."""
    return [
        Issue(
            file=INVENTORY_DOC_NAME,
            line_no=0,
            severity="WARNING",
            message=f"{entry.nc_id}: {problem}",
        )
        for entry in entries
        if entry.status == "open"
        and (problem := _line_number_problem(repo_root, entry))
    ]


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(__doc__ or "").strip().splitlines()[0]
    )
    return parser.parse_args([] if argv is None else argv)


def main(argv: list[str] | None = None) -> int:
    _parse_args(argv)
    inventory = None
    try:
        content = INVENTORY_DOC_PATH.read_text(encoding="utf-8")
        lines = content.splitlines()
        inventory = DocFile(
            path=INVENTORY_DOC_PATH, rel_path=INVENTORY_DOC_NAME, lines=lines
        )
    except OSError:
        pass
    if inventory is None:
        print(f"ERROR: {INVENTORY_DOC_NAME} not found under docs/.", file=sys.stderr)
        return 1

    entries = _parse_inventory_entries(inventory)

    # Discover all .md files under docs/ including subfolders (post-reorg).
    all_files: list[DocFile] = []
    for subdir in DOCS_DIR.iterdir():
        if subdir.is_dir():
            all_files.extend(discover_md_files(subdir, prefix=""))
        elif subdir.suffix == ".md":
            content = subdir.read_text(encoding="utf-8")
            all_files.append(
                DocFile(path=subdir, rel_path=subdir.name, lines=content.splitlines())
            )

    all_issues: list[Issue] = []
    all_issues += check_stale_resolved_markers(
        DOCS_DIR / "00_governance", all_files, entries
    )
    all_issues += check_untracked_inline_markers(DOCS_DIR, all_files, entries)
    all_issues += check_declared_field_count(DOCS_DIR, all_files)
    all_issues += check_missing_nc_fields(entries)
    all_issues += check_last_reviewed(entries)
    all_issues += check_priority_valid(entries)
    all_issues += check_blocking_reference(entries)
    all_issues += check_line_numbers(DOCS_DIR.parent, entries)

    return report_and_exit(all_issues)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
