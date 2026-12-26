"""tools/_workitem_route.py - Implementation route of a Plan: the `direct` route rules.

A Plan may carry two single-line fields next to `**Freeze status**`:
`**Task path**: A` and `**Implementation route**: direct`. `direct` is the default for a Path A Plan
of at most `MAX_DIRECT_ROWS` target rows: such a Plan states its route, and `procedure` needs a reason
on the same line. A Plan without a task path stays valid and uses the procedure route.
`find_route_findings` reports a small Path A Plan that breaks that, and checks a `direct`
Plan's entry condition: task path `A`, at most `MAX_DIRECT_ROWS` target rows, `Frozen`, no
`Blocking? = True` Unknown, and a `### Direct route details` section that holds one entry per target
file with its change location, method, and validation command. `is_direct` is the reader the
`close-plan` gate uses (`tools/manage_workitem_stage.py`).

Dependency direction: imports only the field and table readers of `tools`.
"""

from __future__ import annotations

import re
from pathlib import Path

from tools._workitem_fields import freeze_status
from tools._workitem_markdown import (
    cell_path,
    find_heading,
    parse_table,
    section_bounds,
    section_text,
    target_rows,
)

MAX_DIRECT_ROWS = 3
DIRECT_ROUTE = "direct"
PROCEDURE_ROUTE = "procedure"
DETAILS_HEADING = "### Direct route details"
UNKNOWNS_HEADING = "## Unknowns"
_DETAIL_FIELDS = ("location", "method", "validation")

_TASK_PATH_RE = re.compile(r"^\*\*Task path\*\*:[ \t]*(\S+)", re.MULTILINE)
_ROUTE_RE = re.compile(r"^\*\*Implementation route\*\*:[ \t]*(\S+)(.*)$", re.MULTILINE)
_REASON_SEPARATORS = " \t-:()\u2013\u2014"
_BACKTICKED_LEAD_RE = re.compile(r"^\s*[-*]\s*`([^`]+)`")


def task_path(text: str) -> str | None:
    """The first token after `**Task path**:`, or `None` when the line is absent."""
    match = _TASK_PATH_RE.search(text)
    return match.group(1) if match else None


def implementation_route(text: str) -> str | None:
    """The first token after `**Implementation route**:`, or `None` when the line is absent."""
    match = _ROUTE_RE.search(text)
    return match.group(1) if match else None


def _route_reason(text: str) -> str:
    """The text after the route token on its line, without separators."""
    match = _ROUTE_RE.search(text)
    return match.group(2).strip(_REASON_SEPARATORS) if match else ""


def _default_route_problems(text: str, route: str | None) -> list[str]:
    """Problems of a Plan that leaves the default route of a small Path A Plan."""
    if task_path(text) != "A":
        return []
    if not 1 <= len(target_rows(text.splitlines())) <= MAX_DIRECT_ROWS:
        return []
    if route is None:
        return [
            f"a Path A Plan with at most {MAX_DIRECT_ROWS} target rows states "
            "`**Implementation route**` (`direct` is the default)"
        ]
    if not _route_reason(text):
        return ["`procedure` on this Plan needs a reason: `procedure - {reason}`"]
    return []


def is_direct(text: str) -> bool:
    """True when the Plan declares the `direct` route."""
    return implementation_route(text) == DIRECT_ROUTE


def _has_blocking_unknown(lines: list[str]) -> bool:
    bounds = section_bounds(lines, UNKNOWNS_HEADING)
    if bounds is None:
        return False
    table = parse_table(lines, bounds[0] + 1, bounds[1])
    column = None if table is None else table.column("blocking")
    if table is None or column is None:
        return False
    return any(
        column < len(row.cells) and row.cells[column].strip().lower() == "true"
        for row in table.rows
    )


def _detail_entries(text: str) -> dict[str, str]:
    """Map each path that leads a bullet of the details section to that bullet's text."""
    body = section_text(text, DETAILS_HEADING)
    if body is None:
        return {}
    entries: dict[str, str] = {}
    current: str | None = None
    for line in body.splitlines():
        lead = _BACKTICKED_LEAD_RE.match(line)
        if lead is not None:
            current = cell_path(lead.group(1))
            entries[current] = line
        elif current is not None and line.strip() and line.startswith((" ", "\t")):
            entries[current] += f" {line.strip()}"
    return entries


def route_problems(text: str) -> list[str]:
    """Why the Plan breaks the route rules; empty for a valid Plan."""
    route = implementation_route(text)
    if route is None or route == PROCEDURE_ROUTE:
        return _default_route_problems(text, route)
    if route != DIRECT_ROUTE:
        return [f"unknown implementation route `{route}`; use `direct` or `procedure`"]
    lines = text.splitlines()
    problems: list[str] = []
    if task_path(text) != "A":
        problems.append("a direct route needs `**Task path**: A`")
    if freeze_status(text) != "Frozen":
        problems.append("a direct route needs `**Freeze status**: Frozen`")
    paths = [row.path for row in target_rows(lines)]
    if len(paths) > MAX_DIRECT_ROWS:
        problems.append(
            f"a direct route allows at most {MAX_DIRECT_ROWS} target rows, found {len(paths)}"
        )
    if _has_blocking_unknown(lines):
        problems.append("a direct route cannot hold a `Blocking? = True` Unknown")
    if find_heading(lines, DETAILS_HEADING) is None:
        problems.append(f"missing `{DETAILS_HEADING}` section")
        return problems
    entries = _detail_entries(text)
    for path in paths:
        entry = entries.get(path)
        if entry is None:
            problems.append(f"`{DETAILS_HEADING}` has no entry for `{path}`")
            continue
        missing = [name for name in _DETAIL_FIELDS if f"{name}:" not in entry.lower()]
        if missing:
            problems.append(f"entry for `{path}` lacks: {', '.join(missing)}")
    return problems


def find_route_findings(doc_path: Path, root: Path) -> list[dict[str, str]]:
    """Findings of a Plan's route rules (category `direct-route`)."""
    text = doc_path.read_text(encoding="utf-8")
    rel_path = doc_path.relative_to(root).as_posix()
    return [
        {
            "category": "direct-route",
            "file": rel_path,
            "detail": f"implementation route: {problem}",
        }
        for problem in route_problems(text)
    ]


__all__ = [
    "DETAILS_HEADING",
    "MAX_DIRECT_ROWS",
    "find_route_findings",
    "implementation_route",
    "is_direct",
    "route_problems",
    "task_path",
]
