#!/usr/bin/env python3
"""check_known_deviation_sync.py — Verify ADR Known Deviations stay in sync with docs/.

Every ADR's `## Known Deviations` section cites Known Issue IDs (e.g. `EVENTBUS-008`)
that are tracked in
`docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 1.
Six failure modes are reported:

  1. A `- **Resolved**:` bullet appears in an ADR's Known Deviations. The
     Current-Specification-Only Policy keeps no resolved items in active
     documents: a resolved deviation is removed, with any still-applicable
     requirement stated in the ADR's current sections instead (ERROR).
  2. An ADR references an ID that has no matching entry heading in the
     canonical document -- a dangling reference (e.g. a typo or a removed
     entry) (WARNING).
  3. A Known Issue whose `Target` is an ADR is not cited in that ADR's
     `## Known Deviations` -- the reverse direction of check 2 (WARNING).
  4. Any other document under docs/ (an ADR's sections outside Known Deviations
     included) cites a Known Issue ID that has no entry in the canonical document --
     typically an ID that was deleted when the issue was resolved, whose references
     were not cleaned up (ERROR). The ID prefixes come from the canonical document's
     own ordering convention.
  5. A top-level bullet in an ADR's `## Known Deviations` cites no Known Issue
     ID -- an open deviation recorded without its canonical ledger ID (ERROR).
  6. An `UNK-` or `NC-` identifier cited anywhere in an ADR does not resolve to
     exactly one `#### <ID>` heading in the canonical document -- a plan-local
     identifier, a removed entry, or a duplicated heading (ERROR). Headings are
     counted across all Parts of the canonical document, including the Part 2
     Needs Confirmation Inventory.

Rule ID: GV-022 (docs/00_governance/governance_04_documentation-checks.md).

Usage:
    python tools/check_known_deviation_sync.py
    python tools/check_known_deviation_sync.py --format json
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import orjson

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._docs_consistency_lib import (
    Issue,
    report_and_exit,
)
from tools._docs_markdown import DocFile, discover_md_files
from tools._known_deviation_identifiers import (
    _CANONICAL_ID_HEADER_RE,
    collect_governance_heading_counts,
    find_unresolved_identifiers,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
ADR_DIR = DOCS_DIR / "10_adr"

# Canonical documents are discovered by suffix, not a hardcoded three-document
# list -- EVENTBUS-008 is cited by ADR-006/ADR-008 but only resolves against
# docs/06_eventbus_90_inconsistencies_and_known_issues.md, which is not one of
# the three areas (mcp/agent/shared) the originating issue named explicitly.
#
# The five area-specific `*_90_inconsistencies_and_known_issues.md` files this
# suffix originally matched were consolidated into
# `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 1 and
# deleted on 2026-09-03 (see that document's own Part 1 Consolidation Note) --
# the suffix match below now finds nothing on its own and is kept only as a
# harmless no-op in case a future per-area file reappears; the governance
# document is the current, real canonical source and is always included
# explicitly, independent of the suffix.
_CANONICAL_SUFFIX = "_90_inconsistencies_and_known_issues.md"
_GOVERNANCE_KNOWN_ISSUES_DOC = "governance_03_issue-and-uncertainty-management.md"
_GOVERNANCE_KNOWN_ISSUES_PATH = (
    DOCS_DIR / "00_governance" / _GOVERNANCE_KNOWN_ISSUES_DOC
)

# The governance document's Part 2 ("Needs Confirmation Inventory") also uses
# `#### NC-<N>` headings that match the ID shape above (letters-dash-digits)
# but are a different inventory entirely -- entries at or after this heading
# must not be parsed as Known Issues.
_PART_BOUNDARY_RE = re.compile(r"^## Part 2\b")
# Bullet-list form, e.g. "- **Status**: resolved" (04_mcp_90, 05_agent_90, and
# the consolidated governance document, which also uses this form).
_CANONICAL_BULLET_STATUS_RE = re.compile(r"^-\s+\*\*Status\*\*:\s*(\S+)")
# "- **Target**: `docs/10_adr/adr_02_01_004_....md`" -- only ADR targets matter for
# the reverse (ledger -> ADR) check.
_CANONICAL_TARGET_RE = re.compile(r"^-\s+\*\*Target\*\*:\s*(.*)$")
_ADR_TARGET_PATH_RE = re.compile(r"docs/10_adr/([\w.\-]+\.md)")
# Inline-prose fallback, e.g. "... Status: partially resolved / Severity: High
# / Type: design-gap. ..." (90_shared_90).
_CANONICAL_INLINE_STATUS_RE = re.compile(
    r"Status:\s*([A-Za-z][A-Za-z ]*?)\s*/\s*Severity", re.IGNORECASE
)

# A candidate ID token must be immediately followed by whitespace, an em-dash,
# or end-of-line -- otherwise "ADR-004-D1-profile-config-model-still-present"
# would be misread as the ID "ADR-004".
_ID_LOOKAHEAD_RE = re.compile(r"([A-Z]+-\d+)(?=\s|—|$)")
# "- **Known Issue**: <ID> ..." bullets inside `## Known Deviations` cite an
# active Known Issue.
_LABELED_BULLET_RE = re.compile(r"^\s*-\s+\*\*Known Issue\*\*:\s*(.*)$")
# Any "- **Resolved ...**:" bullet, or a "- **Status**: Resolved" continuation
# bullet, inside `## Known Deviations` records a resolved item, which the
# Current-Specification-Only Policy does not allow in active documents.
_RESOLVED_BULLET_RE = re.compile(
    r"^\s*-\s+(?:\*\*Resolved[^*]*\*\*:|\*\*Status\*\*:\s*Resolved\b)",
    re.IGNORECASE,
)
# A `## Known Deviations` bullet must start at column 0: indented `- ` lines are
# sub-bullets, and indented prose is a continuation line — neither is checked
# for a missing ID.
_TOP_LEVEL_BULLET_RE = re.compile(r"^- ")
# The section's `- Not applicable` bullet form (the corpus's prose form needs no
# regex: it is not a bullet).
_NOT_APPLICABLE_BULLET_RE = re.compile(r"^-\s*Not applicable\b", re.IGNORECASE)


# "entries are grouped by ID-prefix (RAG-*, DESIGN-*, ...)" in the canonical document's
# Active Items convention names every prefix a Known Issue ID may use.
_PREFIX_CONVENTION_RE = re.compile(r"ID-prefix \(([^)]*)\)")
_PREFIX_ITEM_RE = re.compile(r"([A-Z]+)-\*")


@dataclass(frozen=True)
class CanonicalStatus:
    """A canonical Known Issue entry's Status, as recorded in one doc."""

    doc: str  # canonical doc's rel_path, relative to docs/
    raw_status: str


@dataclass(frozen=True)
class AdrReference:
    """One Known Issue ID reference found inside an ADR document."""

    id: str
    adr_file: str  # "adr/<name>.md", relative to docs/
    line_no: int
    section: str


# ---------------------------------------------------------------------------
# Discovery
# ---------------------------------------------------------------------------


def discover_canonical_docs(docs_dir: Path = DOCS_DIR) -> list[DocFile]:
    """All docs/*_90_inconsistencies_and_known_issues.md files, plus the
    consolidated `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
    (the current real canonical source — see the module-level comment above
    `_CANONICAL_SUFFIX`)."""
    result: list[DocFile] = []
    # Search subfolders for per-area inconsistency docs (post-reorg).
    for subdir in docs_dir.iterdir():
        if subdir.is_dir():
            result.extend(
                doc
                for doc in discover_md_files(subdir, prefix="")
                if doc.path.name.endswith(_CANONICAL_SUFFIX)
            )
    # Also check root level for legacy files during transition.
    for p in sorted(docs_dir.glob("*.md")):
        if p.name.endswith(_CANONICAL_SUFFIX):
            content = p.read_text(encoding="utf-8")
            result.append(DocFile(path=p, rel_path=p.name, lines=content.splitlines()))
    # Add the governance ledger explicitly, unless the scans above already
    # found it (it lives under `<docs_dir>/00_governance/`).
    ledger_path = docs_dir / "00_governance" / _GOVERNANCE_KNOWN_ISSUES_DOC
    if any(doc.path == ledger_path for doc in result):
        return result
    try:
        content = ledger_path.read_text(encoding="utf-8")
        result.append(
            DocFile(
                path=ledger_path,
                rel_path=_GOVERNANCE_KNOWN_ISSUES_DOC,
                lines=content.splitlines(),
            )
        )
    except OSError:
        pass
    return result


def discover_adr_docs() -> list[DocFile]:
    """All docs/10_adr/*.md files."""
    return discover_md_files(ADR_DIR, prefix="")


def discover_reference_docs(docs_dir: Path = DOCS_DIR) -> list[DocFile]:
    """Every docs/**/*.md file except the canonical Known Issue documents."""
    canonical_paths = {doc.path for doc in discover_canonical_docs(docs_dir)}
    return [
        doc
        for doc in discover_md_files(docs_dir, prefix="")
        if doc.path not in canonical_paths
    ]


# ---------------------------------------------------------------------------
# Section extraction
# ---------------------------------------------------------------------------


def _heading_level(line: str) -> int | None:
    stripped = line.strip()
    if not stripped.startswith("#"):
        return None
    return len(stripped) - len(stripped.lstrip("#"))


def _section_body(lines: list[str], heading: str, level: int) -> list[tuple[int, str]]:
    """Return (1-indexed line_no, line) pairs for the body of the first
    section whose heading line equals *heading* exactly, stopping before the
    next heading of level <= *level* (or end of file)."""
    start: int | None = None
    for i, line in enumerate(lines):
        if line.strip() == heading:
            start = i
            break
    if start is None:
        return []
    body: list[tuple[int, str]] = []
    for i in range(start + 1, len(lines)):
        line_level = _heading_level(lines[i])
        if line_level is not None and line_level <= level:
            break
        body.append((i + 1, lines[i]))
    return body


# ---------------------------------------------------------------------------
# Canonical-doc parsing
# ---------------------------------------------------------------------------


def parse_canonical_statuses(
    files: list[DocFile],
) -> tuple[dict[str, CanonicalStatus], list[Issue]]:
    """Parse every `### <ID>: <title>` entry's Status field across *files*.

    Returns the {ID: CanonicalStatus} map plus a WARNING Issue for any entry
    whose Status could not be parsed in either recognized format -- flagged
    explicitly rather than silently skipped.
    """
    statuses: dict[str, CanonicalStatus] = {}
    issues: list[Issue] = []
    for doc in files:
        # Stop scanning at a "## Part 2" boundary (the governance document's
        # Needs Confirmation Inventory) -- its `#### NC-<N>` headings are
        # ID-shaped but belong to a different inventory, not Known Issues.
        boundary = next(
            (i for i, line in enumerate(doc.lines) if _PART_BOUNDARY_RE.match(line)),
            len(doc.lines),
        )
        scan_lines = doc.lines[:boundary]
        headers = [
            (m.group(1), i)
            for i, line in enumerate(scan_lines)
            if (m := _CANONICAL_ID_HEADER_RE.match(line))
        ]
        for idx, (entry_id, header_idx) in enumerate(headers):
            end_idx = headers[idx + 1][1] if idx + 1 < len(headers) else boundary
            body = doc.lines[header_idx + 1 : end_idx]

            raw_status: str | None = None
            for line in body:
                bullet_match = _CANONICAL_BULLET_STATUS_RE.match(line)
                if bullet_match:
                    raw_status = bullet_match.group(1)
                    break
            if raw_status is None:
                inline_match = _CANONICAL_INLINE_STATUS_RE.search(" ".join(body))
                if inline_match:
                    raw_status = inline_match.group(1).strip()

            if raw_status is None:
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=header_idx + 1,
                        severity="WARNING",
                        message=(
                            f"{entry_id}'s Status field could not be parsed in "
                            f"either the bullet-list or inline-prose format "
                            f"(skipped from cross-check)"
                        ),
                    )
                )
                continue

            statuses[entry_id] = CanonicalStatus(
                doc=doc.rel_path, raw_status=raw_status
            )
    return statuses, issues


def parse_canonical_adr_targets(
    files: list[DocFile],
) -> dict[str, tuple[str, int, set[str]]]:
    """Map each Known Issue ID to (canonical doc rel_path, header line_no, ADR file names
    named by its `Target` field)."""
    targets: dict[str, tuple[str, int, set[str]]] = {}
    for doc in files:
        boundary = next(
            (i for i, line in enumerate(doc.lines) if _PART_BOUNDARY_RE.match(line)),
            len(doc.lines),
        )
        headers = [
            (m.group(1), i)
            for i, line in enumerate(doc.lines[:boundary])
            if (m := _CANONICAL_ID_HEADER_RE.match(line))
        ]
        for idx, (entry_id, header_idx) in enumerate(headers):
            end_idx = headers[idx + 1][1] if idx + 1 < len(headers) else boundary
            for line in doc.lines[header_idx + 1 : end_idx]:
                target_match = _CANONICAL_TARGET_RE.match(line)
                if not target_match:
                    continue
                adr_files = set(_ADR_TARGET_PATH_RE.findall(target_match.group(1)))
                if adr_files:
                    targets[entry_id] = (doc.rel_path, header_idx + 1, adr_files)
                break
    return targets


# ---------------------------------------------------------------------------
# ADR-side parsing
# ---------------------------------------------------------------------------


def parse_adr_references(files: list[DocFile]) -> list[AdrReference]:
    """Extract Known Issue ID references from each ADR's two scoped sections."""
    refs: list[AdrReference] = []
    for doc in files:
        adr_file = f"adr/{doc.rel_path}"

        known_deviations = _section_body(doc.lines, "## Known Deviations", 2)
        for line_no, line in known_deviations:
            labeled_match = _LABELED_BULLET_RE.match(line)
            if not labeled_match:
                continue
            rest = labeled_match.group(1)
            # Anchored match, not search: the ID (if any) is always the very
            # first token after the label (e.g. "MCP-003 — ..."). A search
            # would also catch an unrelated ID-shaped token appearing later
            # in a free-form description (e.g. an "INV-03" invariant mention
            # inside a bullet that cites no real Known Issue ID at all).
            id_match = _ID_LOOKAHEAD_RE.match(rest.lstrip())
            if not id_match:
                continue
            refs.append(
                AdrReference(
                    id=id_match.group(1),
                    adr_file=adr_file,
                    line_no=line_no,
                    section="Known Deviations",
                )
            )
    return refs


def find_resolved_bullets(files: list[DocFile]) -> list[Issue]:
    """Report resolved-item bullets in each ADR's `## Known Deviations` (ERROR)."""
    issues: list[Issue] = []
    for doc in files:
        for line_no, line in _section_body(doc.lines, "## Known Deviations", 2):
            if _RESOLVED_BULLET_RE.match(line):
                issues.append(
                    Issue(
                        file=f"adr/{doc.rel_path}",
                        line_no=line_no,
                        severity="ERROR",
                        message=(
                            "resolved item in Known Deviations is not allowed "
                            "(Current-Specification-Only Policy); remove it and "
                            "state any still-applicable requirement in the ADR's "
                            "current sections"
                        ),
                    )
                )
    return issues


def find_bullets_without_id(files: list[DocFile]) -> list[Issue]:
    """Report top-level bullets in each ADR's `## Known Deviations` that cite no
    ledger ID (ERROR).

    An ID is detected with `_ID_LOOKAHEAD_RE.search` on the whole line — not
    `_LABELED_BULLET_RE` and not the anchored `match` used by
    `parse_adr_references()` — because the corpus uses both the
    `- **Known Issue**: <ID>` and `- **Known Issue:** <ID>` label forms.
    Indented lines (continuation lines and sub-bullets) are not top-level
    bullets; the `Not applicable` marker is not a bullet.
    """
    issues: list[Issue] = []
    for doc in files:
        for line_no, line in _section_body(doc.lines, "## Known Deviations", 2):
            if not _TOP_LEVEL_BULLET_RE.match(line):
                continue
            if _NOT_APPLICABLE_BULLET_RE.match(line):
                continue
            if _ID_LOOKAHEAD_RE.search(line):
                continue
            issues.append(
                Issue(
                    file=f"adr/{doc.rel_path}",
                    line_no=line_no,
                    severity="ERROR",
                    message=(
                        "Known Deviations bullet has no Known Issue ID; every "
                        "open deviation must cite its canonical ledger ID (or "
                        "the section must state `Not applicable`)"
                    ),
                )
            )
    return issues


# ---------------------------------------------------------------------------
# Identifier resolution (rule 6)
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Cross-check
# ---------------------------------------------------------------------------


def cross_check(
    canonical: dict[str, CanonicalStatus], adr_refs: list[AdrReference]
) -> list[Issue]:
    issues: list[Issue] = []
    for ref in adr_refs:
        canonical_entry = canonical.get(ref.id)
        if canonical_entry is None:
            issues.append(
                Issue(
                    file=ref.adr_file,
                    line_no=ref.line_no,
                    severity="WARNING",
                    message=(
                        f"{ref.id} referenced in {ref.section} has no matching "
                        f"`### {ref.id}` entry in any docs/*{_CANONICAL_SUFFIX} "
                        f"canonical document (dangling reference)"
                    ),
                )
            )
            continue
    return issues


def reverse_cross_check(
    targets: dict[str, tuple[str, int, set[str]]], adr_refs: list[AdrReference]
) -> list[Issue]:
    """Report Known Issues targeting an ADR that the ADR's Known Deviations omits."""
    cited = {(ref.adr_file, ref.id) for ref in adr_refs}
    issues: list[Issue] = []
    for entry_id, (doc, line_no, adr_files) in targets.items():
        for adr_name in sorted(adr_files):
            if (f"adr/{adr_name}", entry_id) in cited:
                continue
            issues.append(
                Issue(
                    file=doc,
                    line_no=line_no,
                    severity="WARNING",
                    message=(
                        f"{entry_id} targets {adr_name} but that ADR's "
                        f"`## Known Deviations` does not cite it"
                    ),
                )
            )
    return issues


def discover_known_issue_prefixes(
    canonical_docs: list[DocFile], canonical: dict[str, CanonicalStatus]
) -> frozenset[str]:
    """ID prefixes a Known Issue may use: the canonical convention, plus the prefixes
    of every parsed entry (so a prefix missing from the convention still counts)."""
    prefixes: set[str] = {entry_id.rsplit("-", 1)[0] for entry_id in canonical}
    for doc in canonical_docs:
        for line in doc.lines:
            match = _PREFIX_CONVENTION_RE.search(line)
            if match:
                prefixes.update(_PREFIX_ITEM_RE.findall(match.group(1)))
    return frozenset(prefixes)


def find_dangling_general_references(
    files: list[DocFile],
    canonical: dict[str, CanonicalStatus],
    prefixes: frozenset[str],
) -> list[Issue]:
    """Report Known Issue IDs cited outside the canonical document that have no entry.

    An ADR's `## Known Deviations` lines are skipped: cross_check() already reports
    them (as a WARNING). A document's `### Approval Record` body is skipped too:
    it is the historical approval record of a removed ID, not a live citation
    (same convention as tools/check_adr_structure.py not reading approval bodies).
    """
    if not prefixes:
        return []
    id_re = re.compile(rf"\b(?:{'|'.join(sorted(prefixes))})-\d+\b(?!-?\w)")
    issues: list[Issue] = []
    for doc in files:
        skipped = {
            line_no for line_no, _ in _section_body(doc.lines, "## Known Deviations", 2)
        }
        skipped.update(
            line_no for line_no, _ in _section_body(doc.lines, "### Approval Record", 3)
        )
        for line_no, line in enumerate(doc.lines, start=1):
            if line_no in skipped:
                continue
            for match in id_re.finditer(line):
                if match.group(0) in canonical:
                    continue
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=line_no,
                        severity="ERROR",
                        message=(
                            f"{match.group(0)} has no entry in the canonical Known "
                            f"Issue document (a resolved issue's ID must not stay "
                            f"referenced in current specifications)"
                        ),
                    )
                )
    return issues


def empty_scan_guard_issues(canonical_count: int, reference_count: int) -> list[Issue]:
    """Guard: a reference scan covering no document is reported as ERROR.

    An empty reference scan means the tool found no corpus to check (a wrong
    docs root or an empty corpus); it must not pass silently. A non-empty
    scan keeps today's behavior.
    """
    if reference_count:
        return []
    return [
        Issue(
            file="docs/",
            line_no=0,
            severity="ERROR",
            message=(
                f"reference scan covered no reference document "
                f"(canonical {canonical_count}, reference {reference_count})"
            ),
        )
    ]


def collect_issues() -> list[Issue]:
    canonical_docs = discover_canonical_docs()
    canonical, parse_issues = parse_canonical_statuses(canonical_docs)
    adr_docs = discover_adr_docs()
    adr_refs = parse_adr_references(adr_docs)
    issues = list(parse_issues)
    issues.extend(find_resolved_bullets(adr_docs))
    issues.extend(find_bullets_without_id(adr_docs))
    issues.extend(cross_check(canonical, adr_refs))
    issues.extend(
        reverse_cross_check(parse_canonical_adr_targets(canonical_docs), adr_refs)
    )
    issues.extend(
        find_dangling_general_references(
            discover_reference_docs(),
            canonical,
            discover_known_issue_prefixes(canonical_docs, canonical),
        )
    )
    issues.extend(
        find_unresolved_identifiers(
            adr_docs, collect_governance_heading_counts(canonical_docs)
        )
    )
    return issues


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------


def _issue_to_dict(issue: Issue) -> dict[str, object]:
    return {
        "file": issue.file,
        "line_no": issue.line_no,
        "severity": issue.severity,
        "message": issue.message,
    }


def render_json(issues: list[Issue]) -> str:
    payload = [
        _issue_to_dict(issue)
        for issue in sorted(issues, key=lambda i: (i.file, i.line_no))
    ]
    return orjson.dumps(payload, option=orjson.OPT_INDENT_2).decode()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Read-only cross-check of every ADR's Known Deviations "
            "references against the "
            "Known Issue entries in governance_03, rejection of "
            "`- **Resolved**:` bullets in Known Deviations, and resolution "
            "of `UNK-`/`NC-` identifiers cited in ADRs to exactly one "
            "governance_03 heading."
        )
    )
    parser.add_argument(
        "--format",
        choices=["json"],
        default=None,
        help="Machine-readable output format (default: human-readable text)",
    )
    args = parser.parse_args(argv)

    canonical_count = len(discover_canonical_docs())
    reference_count = len(discover_reference_docs())
    issues = collect_issues()
    issues.extend(empty_scan_guard_issues(canonical_count, reference_count))

    if args.format == "json":
        print(render_json(issues))
        return 1 if any(issue.severity == "ERROR" for issue in issues) else 0

    print(
        f"Scanned {canonical_count} canonical and {reference_count} reference documents."
    )
    return report_and_exit(issues)


if __name__ == "__main__":
    raise SystemExit(main())
