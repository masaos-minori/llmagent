"""tools/_workitem_release_unit_check.py - Validate a Plan's `### Release units` declaration.

A Plan may declare release units in a `### Release units` block inside `## Implementation
steps`: entries read `**Unit**: {name} | **Phases**: {N, N} | **Reason**: {text}` with every
field non-empty and every phase a top-level numbered step of that section. A block that is an
`N/A: ...` line is accepted unless its text says phases land together or in the same commit. A Plan
without the block is unaffected. `tools/check_workitem_structure.py` calls
`find_release_unit_findings` (REQ-004); the lenient reader of the same block is
`_workitem_fields.release_units`.
"""

from __future__ import annotations

import re
from pathlib import Path

_HEADING_RE = re.compile(r"(?mi)^## (.+?)\s*$")
_STEPS_HEADING_RE = re.compile(r"(?mi)^## Implementation steps\s*$")
_RELEASE_UNITS_HEADING_RE = re.compile(r"(?mi)^### Release units\s*$")
_ANY_HEADING_RE = re.compile(r"(?m)^#{1,6} ")
_STEP_NUMBER_RE = re.compile(r"(?m)^(\d+)\. ")
_UNIT_ENTRY_RE = re.compile(
    r"^\*\*Unit\*\*:\s*(?P<name>.*?)\s*\|\s*\*\*Phases\*\*:\s*(?P<phases>.*?)"
    r"\s*\|\s*\*\*Reason\*\*:\s*(?P<reason>.*?)\s*$"
)

# An `N/A` release-unit line that describes phases landing together contradicts itself.
_NA_CONTRADICTION_RE = re.compile(
    r"(?i)land(?:s|ed)?\s+together|same\s+commit|validated\s+together"
    r"|until\s+(?:another|a\s+later)\s+phase"
)


def _section_after(text: str, heading_end: int, boundary_re: re.Pattern[str]) -> str:
    """Return the text from `heading_end` up to the next boundary heading."""
    boundary = boundary_re.search(text, heading_end)
    return text[heading_end : boundary.start() if boundary else len(text)]


def _release_unit_entry_problem(line: str, known_phases: set[int]) -> str | None:
    """Return why one declaration line is malformed, or None when it is valid."""
    match = _UNIT_ENTRY_RE.match(line)
    if match is None:
        return (
            "expected `**Unit**: {name} | **Phases**: {N, N} | **Reason**: {reason}`"
            f", got: {line}"
        )
    if not match["name"]:
        return "missing unit name"
    if not match["reason"]:
        return "missing reason"
    phase_tokens = [token.strip() for token in match["phases"].split(",")]
    if not match["phases"] or not all(token.isdigit() for token in phase_tokens):
        return "missing or non-numeric member phases"
    unknown = sorted({int(t) for t in phase_tokens} - known_phases)
    if unknown:
        return f"phase(s) {unknown} are not top-level steps of Implementation steps"
    return None


def find_release_unit_findings(doc_path: Path, root: Path) -> list[dict[str, str]]:
    """Validate a Plan's optional `### Release units` declaration (REQ-004)."""
    text = doc_path.read_text(encoding="utf-8")
    rel_path = doc_path.relative_to(root).as_posix()

    def finding(detail: str) -> dict[str, str]:
        return {
            "category": "release-unit",
            "file": rel_path,
            "detail": f"release unit declaration: {detail}",
        }

    unit_headings = list(_RELEASE_UNITS_HEADING_RE.finditer(text))
    if not unit_headings:
        return []
    steps_heading = _STEPS_HEADING_RE.search(text)
    steps_start = steps_heading.end() if steps_heading else -1
    steps_text = _section_after(text, steps_start, _HEADING_RE) if steps_heading else ""
    steps_end = steps_start + len(steps_text)
    findings: list[dict[str, str]] = []
    inside = [h for h in unit_headings if steps_start <= h.start() < steps_end]
    if len(inside) < len(unit_headings):
        findings.append(
            finding("`### Release units` is outside `## Implementation steps`")
        )
    if not inside:
        return findings
    block = _section_after(text, inside[0].end(), _ANY_HEADING_RE)
    lines = [line.strip() for line in block.splitlines() if line.strip()]
    if not lines:
        return [*findings, finding("block is empty (use `N/A: no release unit`)")]
    if all(line.startswith("N/A") for line in lines):
        if _NA_CONTRADICTION_RE.search(" ".join(lines)):
            findings.append(
                finding(
                    "`N/A` says phases land together or in the same commit; phases "
                    "that cannot be validated alone are a release unit, declare one"
                )
            )
        return findings
    known_phases = {int(n) for n in _STEP_NUMBER_RE.findall(steps_text)}
    for line in lines:
        problem = _release_unit_entry_problem(line, known_phases)
        if problem is not None:
            findings.append(finding(problem))
    return findings
