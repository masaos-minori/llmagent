#!/usr/bin/env python3
"""tools/_plan_content_checks.py - The mechanical content checks of `issue-to-plan` Step 8a.

Findings: an empty `Requirement Traceability` cell; a Requirement ID absent from the
`Implementation steps`, the `Acceptance Criteria`, or all of `Tests`, `Validation plan`, and
`Requirement Traceability`; an
`Affected areas` file outside the target rows or an empty column; a Risk without a Mitigation;
and `Implementation steps` that omit a target row or cite rows out of table order. A table or
section that cannot be read is a finding, never a pass.

Usage:
    python tools/_plan_content_checks.py plans/<plan>.md

Exit codes: 0 no finding; 1 findings; 2 an unreadable Plan.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._workitem_markdown import (
    Table,
    cell_path,
    parse_table,
    section_text,
    target_rows,
)

_REQ_RE = re.compile(r"REQ-\d+")
_RISK_RE = re.compile(r"^- \*\*Risk\*\*", re.MULTILINE)


def _body(plan: str, heading: str, findings: list[str]) -> str:
    body = section_text(plan, heading, ignore_case=True)
    if body is None or not body.strip():
        findings.append(f"{heading}: missing or empty")
        return ""
    return body


def _table(body: str, name: str, findings: list[str]) -> Table | None:
    table = parse_table(body.splitlines(), mismatch="keep", contiguous=False)
    if table is None or not table.rows:
        findings.append(f"{name}: no readable table")
        return None
    for number, row in enumerate(table.rows, 1):
        empty = [
            title
            for index, title in enumerate(table.header)
            if index >= len(row.cells) or not row.cells[index]
        ]
        if empty:
            findings.append(f"{name}: row {number} has empty {', '.join(empty)}")
    return table


def _requirement_findings(plan: str, findings: list[str]) -> None:
    requirements = sorted(
        set(_REQ_RE.findall(_body(plan, "## Requirements", findings)))
    )
    if not requirements:
        findings.append("## Requirements: no REQ id")
    places = {
        "Implementation steps": _body(plan, "## Implementation steps", findings),
        "Acceptance Criteria": _body(plan, "## Acceptance Criteria", findings),
        # A documentation requirement names its check only in the traceability table.
        "Tests, Validation plan, or Requirement Traceability": "\n".join(
            section_text(plan, heading, ignore_case=True) or ""
            for heading in (
                "## Tests",
                "## Validation plan",
                "### Requirement Traceability",
            )
        ),
    }
    for requirement in requirements:
        for place, body in places.items():
            if requirement not in body:
                findings.append(f"{requirement}: absent from {place}")
    traceability = _body(plan, "### Requirement Traceability", findings)
    if traceability:
        _table(traceability, "Requirement Traceability", findings)


def _affected_findings(plan: str, paths: list[str], findings: list[str]) -> None:
    body = _body(plan, "## Affected areas", findings)
    if not body or body.strip().startswith("N/A"):
        return
    table = _table(body, "Affected areas", findings)
    if table is None:
        return
    for row in table.rows:
        path = cell_path(row.cells[0])
        if path not in paths:
            findings.append(f"Affected areas: {path} is not a target row")


def _risk_findings(plan: str, findings: list[str]) -> None:
    body = _body(plan, "## Risks", findings)
    starts = [match.start() for match in _RISK_RE.finditer(body)]
    for begin, end in zip(starts, [*starts[1:], len(body)], strict=True):
        if "**Mitigation**" not in body[begin:end]:
            findings.append(f"Risks: no Mitigation: {body[begin:end].splitlines()[0]}")


def _order_findings(plan: str, paths: list[str], findings: list[str]) -> None:
    steps = section_text(plan, "## Implementation steps", ignore_case=True) or ""
    latest, latest_path = -1, ""
    # A test row is usually cited with the code it tests, so only other rows are ordered.
    for path in paths:
        if path.startswith("tests/") and f"`{path}`" in steps:
            continue
        position = steps.find(f"`{path}`")
        if position < 0:
            findings.append(f"Implementation steps: {path} is not cited")
        elif position < latest:
            findings.append(
                f"Implementation steps: {path} is cited before {latest_path}"
            )
        else:
            latest, latest_path = position, path


def content_findings(plan: str) -> list[str]:
    """One line per content violation of a Plan's text."""
    findings: list[str] = []
    paths = [row.path for row in target_rows(plan)]
    if not paths:
        findings.append("## Implementation Target Files: no readable rows")
    _requirement_findings(plan, findings)
    _affected_findings(plan, paths, findings)
    _risk_findings(plan, findings)
    _order_findings(plan, paths, findings)
    return findings


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1 or not Path(args[0]).is_file():
        print("usage: _plan_content_checks.py plans/<plan>.md", file=sys.stderr)
        return 2
    findings = content_findings(Path(args[0]).read_text(encoding="utf-8"))
    if not findings:
        print("No findings.")
        return 0
    print(f"{len(findings)} finding(s)")
    for finding in findings:
        print(f"  {finding}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
