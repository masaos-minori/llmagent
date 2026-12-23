"""tools/_workitem_plan_scaffold.py - The duplicate guard and prefill of the Plan scaffold.

`generate_workitem.py --kind plan` refuses a second Plan for one Issue and copies into the new
Plan the Issue fields that need no judgment: its path and the `Priority`, `Background`,
`Problem`, and `Reason for Change` sections. The prefilled text is revised after verification.
"""

from __future__ import annotations

from pathlib import Path

from tools._workitem_fields import source_issue
from tools._workitem_markdown import section_bounds, section_text

PREFILLED_SECTIONS = (
    "## Priority",
    "## Background",
    "## Problem",
    "## Reason for Change",
)
_SOURCE_ISSUE_PLACEHOLDER = "- **Source issue**: {path}"


def existing_plan_for_issue(plans_dir: Path, issue_path: Path) -> Path | None:
    """The Plan under `plans/` or `plans/done/` whose Traceability names this Issue.

    An Issue is the same under `issues/` and `issues/done/`, so file names are compared.
    """
    for directory in (plans_dir, plans_dir / "done"):
        for plan in sorted(directory.glob("*.md")):
            text = section_text(plan.read_text(encoding="utf-8"), "## Traceability")
            named = source_issue(text) if text else None
            if named and Path(named).name == issue_path.name:
                return plan
    return None


def prefill_plan(skeleton: str, issue_text: str, issue_name: str) -> str:
    """Fill the Issue path and the sections the Issue has; others keep the placeholder."""
    lines = skeleton.replace(
        _SOURCE_ISSUE_PLACEHOLDER, f"- **Source issue**: {issue_name}"
    ).split("\n")
    for heading in PREFILLED_SECTIONS:
        body = (section_text(issue_text, heading) or "").strip()
        bounds = section_bounds(lines, heading)
        if body and bounds:
            lines[bounds[0] + 1 : bounds[1]] = [*body.split("\n"), ""]
    return "\n".join(lines)
