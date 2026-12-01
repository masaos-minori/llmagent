#!/usr/bin/env python3
"""tools/_adr_decision_identifier_rules.py — Decision-item identifier rules for ADR bodies.

Split fallout (2026-12-01, adrr011 procedure 03): `tools/check_adr_structure.py` with the
new `check_decision_identifiers` rule group exceeded the 24576 B `tools/` module size gate,
so the notation regexes, the list/skip helpers, and the rule group itself moved here,
following the `tools/_adr_authority_core.py` and `tools/_adr_matrix_core.py` precedent.

Owns:
- the notation constants the rules parse with (`_DECISION_HOST_RES`, `_DD_ITEM_RE`,
  `_DD_ITEM_ID_RE`, `_DD_ID_RE`, `_DD_ATTRIBUTION_RE`, `_DD_GAP_RE`, `_PROTECTED_SECTIONS`);
- the helpers that scope a document to its one decision-item list (`_unscanned_lines`,
  `_decision_list`, `_adr_id`);
- `check_decision_identifiers`, the six checks the governance_01 "ADR Decision and
  Invariant Identifiers" subsection states, each reported as an ERROR.

`tools/check_adr_structure.py` imports `check_decision_identifiers` and chains it as the
last term of `collect_issues()`, so the names its tests import stay resolved through that
module.
"""

from __future__ import annotations

import re
from pathlib import Path

from tools._adr_authority_core import ADR_FILE_RE
from tools._docs_consistency_lib import Issue
from tools._docs_markdown import DocFile

# Decision-item identifier notation (governance_01 "ADR Decision and Invariant
# Identifiers"); every rule reads only the `DD-NN` form, so a list that is still
# positional produces no finding.
_DECISION_HOST_RES = {
    "## Decision": re.compile(r"^## Decision\s*$"),
    "### Decision Details": re.compile(r"^### Decision Details\s*$"),
}
_DD_ITEM_RE = re.compile(r"^(\d+)\.\s+")  # top-level decision item
_DD_ITEM_ID_RE = re.compile(r"^(\d+)\.\s+(DD-\d{2}):")  # identifier glued to its number
_DD_ID_RE = re.compile(r"\bDD-\d{2}\b")
_DD_ATTRIBUTION_RE = re.compile(
    r"\bADR-\d{3}[ ]*$"
)  # text before an attributed citation
_DD_GAP_RE = re.compile(r"^(DD-\d{2}) is not used\.$")
_PROTECTED_SECTIONS = ("Approval", "Known Deviations")


def _unscanned_lines(lines: list[str]) -> set[int]:
    """1-based line numbers the identifier rules must not read: fenced code bodies
    and the `## Approval` and `## Known Deviations` sections."""
    skipped: set[int] = set()
    headings: list[tuple[int, str]] = []
    in_fence = False
    for i, line in enumerate(lines, start=1):
        if line.startswith("```"):
            in_fence = not in_fence
            skipped.add(i)
        elif in_fence:
            skipped.add(i)
        elif line.startswith("## "):
            headings.append((i, line[3:].strip()))
    for n, (start, title) in enumerate(headings):
        if title in _PROTECTED_SECTIONS:
            end = headings[n + 1][0] if n + 1 < len(headings) else len(lines) + 1
            skipped.update(range(start, end))
    return skipped


def _decision_list(
    lines: list[str], skipped: set[int]
) -> tuple[str, int, int, list[tuple[int, int, int]]] | None:
    """The document's one decision-item list as (host, start_line, end_line, items).

    Host is `## Decision` when the document has that heading, else
    `### Decision Details`. Each item is (item_line, item_number,
    last_line_of_the_item_block); items are the top-level numbered lines in the
    host span, which covers every `###` subsection nested under it. Returns None
    when neither host exists.
    """
    headings = [
        (i, line)
        for i, line in enumerate(lines, start=1)
        if i not in skipped and line.startswith("#")
    ]
    host = ""
    host_line = 0
    for title in ("## Decision", "### Decision Details"):
        for i, line in headings:
            if _DECISION_HOST_RES[title].match(line):
                host, host_line = title, i
                break
        if host_line:
            break
    if not host_line:
        return None
    end = len(lines)
    for i, line in headings:
        if i > host_line and (
            line.startswith("## ")
            or (host.startswith("###") and line.startswith("### "))
        ):
            end = i - 1
            break
    starts: list[tuple[int, int]] = []
    for i in range(host_line + 1, end + 1):
        if i in skipped:
            continue
        item = _DD_ITEM_RE.match(lines[i - 1])
        if item:
            starts.append((i, int(item.group(1))))
    items = [
        (line, num, (starts[k + 1][0] - 1) if k + 1 < len(starts) else end)
        for k, (line, num) in enumerate(starts)
    ]
    return host, host_line, end, items


def _adr_id(rel_path: str) -> str | None:
    """`ADR-NNN` for an ADR body filename, from the shared filename pattern."""
    match = ADR_FILE_RE.match(Path(rel_path).name)
    return f"ADR-{int(match.group(1)):03d}" if match else None


def check_decision_identifiers(docs: list[DocFile]) -> list[Issue]:
    """Flag (ERROR) the six decision-item identifier violations: an identifier that
    does not equal its list number, a duplicated identifier, a missing identifier in
    a partly identified list, an identifier citation that names no ADR, a citation to
    a number declared unused, and a citation to an item the named ADR does not
    identify."""
    issues: list[Issue] = []
    identified: dict[str, set[str]] = {}
    retired: dict[str, set[str]] = {}
    known: dict[str, str] = {}
    citations: list[tuple[DocFile, int, str, str]] = []
    for doc in docs:
        adr_id = _adr_id(doc.rel_path)
        if adr_id is None:
            continue
        known[adr_id] = Path(doc.rel_path).name
        skipped = _unscanned_lines(doc.lines)
        found = _decision_list(doc.lines, skipped)
        own: dict[int, tuple[str, int, int]] = {}
        gaps: dict[int, str] = {}
        item_lines: set[int] = set()
        if found:
            host, start, end, items = found
            listed: set[int] = set()
            item_ids: dict[str, list[int]] = {}
            for line, num, _last in items:
                item_lines.add(line)
                text = doc.lines[line - 1]
                if match := _DD_ITEM_ID_RE.match(text):
                    identifier = match.group(2)
                    listed.add(line)
                    if identifier != f"DD-{num:02d}":
                        issues.append(
                            Issue(
                                file=doc.rel_path,
                                line_no=line,
                                severity="ERROR",
                                message=(
                                    f"decision item {num}: {identifier} does not equal "
                                    f"its list number, which must be written "
                                    f"'{num}. DD-{num:02d}:'"
                                ),
                            )
                        )
                    else:
                        own[line] = (identifier, match.start(2), match.end(2))
                elif bare := next(
                    (
                        m
                        for m in _DD_ID_RE.finditer(text)
                        if not _DD_ATTRIBUTION_RE.search(text[: m.start()])
                    ),
                    None,
                ):
                    listed.add(line)
                    issues.append(
                        Issue(
                            file=doc.rel_path,
                            line_no=line,
                            severity="ERROR",
                            message=(
                                f"decision item {num}: {bare.group(0)} must sit "
                                f"immediately after the item number and equal it, "
                                f"as '{num}. DD-{num:02d}:'"
                            ),
                        )
                    )
            for line, _num, _last in items:
                text = doc.lines[line - 1]
                for found_id in _DD_ID_RE.finditer(text):
                    if _DD_ATTRIBUTION_RE.search(text[: found_id.start()]):
                        continue
                    item_ids.setdefault(found_id.group(0), []).append(line)
            for identifier, id_lines in sorted(item_ids.items()):
                if len(id_lines) > 1:
                    issues.append(
                        Issue(
                            file=doc.rel_path,
                            line_no=id_lines[1],
                            severity="ERROR",
                            message=(
                                f"{identifier} identifies the decision items at lines "
                                f"{', '.join(str(n) for n in id_lines)}: one identifier "
                                "names exactly one item"
                            ),
                        )
                    )
            used_ids = set(item_ids)
            if used_ids and len(listed) != len(items):
                for line, num, _last in items:
                    if line not in listed:
                        issues.append(
                            Issue(
                                file=doc.rel_path,
                                line_no=line,
                                severity="ERROR",
                                message=(
                                    f"decision item {num} carries no DD-NN identifier "
                                    f"while other items of the same {host} list do"
                                ),
                            )
                        )
            for i in range(start + 1, end + 1):
                if i in skipped:
                    continue
                if gap := _DD_GAP_RE.match(doc.lines[i - 1]):
                    gaps[i] = gap.group(1)
                    if gaps[i] in used_ids:
                        issues.append(
                            Issue(
                                file=doc.rel_path,
                                line_no=i,
                                severity="ERROR",
                                message=(
                                    f"{gaps[i]} is declared unused and used by a "
                                    "decision item"
                                ),
                            )
                        )
            identified[adr_id] = used_ids
            retired[adr_id] = set(gaps.values())
        for i, text in enumerate(doc.lines, start=1):
            if i in skipped or i in gaps or "DD-" not in text:
                continue
            own_span = own[i][1:] if i in own else None
            for match in _DD_ID_RE.finditer(text):
                if own_span and (match.start(), match.end()) == own_span:
                    continue
                prefix = _DD_ATTRIBUTION_RE.search(text[: match.start()])
                if prefix:
                    citations.append((doc, i, prefix.group(0).strip(), match.group(0)))
                    continue
                if i in item_lines:
                    # the item-level identifier rule already reported this line
                    continue
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=i,
                        severity="ERROR",
                        message=(
                            f"{match.group(0)} is not a decision-item identifier here: "
                            f"cite the item as 'ADR-NNN {match.group(0)}' or declare an "
                            f"unused identifier as '{match.group(0)} is not used.' "
                            "inside the decision list"
                        ),
                    )
                )
    for doc, line, adr, identifier in citations:
        if adr not in known:
            issues.append(
                Issue(
                    file=doc.rel_path,
                    line_no=line,
                    severity="ERROR",
                    message=f"{adr} {identifier}: no ADR body file defines {adr}",
                )
            )
        elif identifier in retired.get(adr, set()):
            issues.append(
                Issue(
                    file=doc.rel_path,
                    line_no=line,
                    severity="ERROR",
                    message=(
                        f"{adr} {identifier} is declared unused in {known[adr]}: a "
                        f"citation must name a decision item that carries {identifier}"
                    ),
                )
            )
        elif identifier not in identified.get(adr, set()):
            issues.append(
                Issue(
                    file=doc.rel_path,
                    line_no=line,
                    severity="ERROR",
                    message=(
                        f"{adr} {identifier}: {known[adr]} does not identify that "
                        f"decision item (no item carries {identifier} and it is not "
                        "declared unused)"
                    ),
                )
            )
    return issues
