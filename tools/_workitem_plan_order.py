"""tools/_workitem_plan_order.py - Plan phase order of a Plan's procedures.

Shared by `manage_workitem_stage.py` and `view_workitem.py`. The functions are pure
except `resolve_plan_file`, which only checks that candidate files exist. File discovery
and reading stay with the caller, because the two tools resolve `plans/` and
`implementations/` from different roots.

A procedure belongs to a Plan when its `Source plan` names that Plan (`plans/` and
`plans/done/` count as the same path). Its phase is the first `## Implementation steps`
item that cites one of its target files; a procedure no item cites sorts last.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from tools._workitem_fields import related_target_files, source_plan
from tools._workitem_status_table import parse_execution_status_rows

Phase = int | float

NO_PHASE: Phase = float("inf")

_PHASE_LINE_RE = re.compile(r"^(\d+)\.\s")
_STEPS_HEADING_RE = re.compile(r"(?m)^## Implementation steps\s*$")
_NEXT_SECTION_RE = re.compile(r"(?m)^## ")
_SEQ_RE = re.compile(r"\d{8}-\d{6}_(\d+)_")
_GATED_PREFIX = "Gated:"


@dataclass(frozen=True)
class OrderedProcedure:
    """One procedure of a Plan with its phase and sequence number."""

    phase: Phase
    seq: int
    path: Path
    content: str


def plan_phase_map(plan_text: str) -> list[tuple[int, str]]:
    """Return `(phase number, item text)` for each `## Implementation steps` item.

    An item opens at a line starting `N. ` and runs through its sub-bullets.
    """
    match = _STEPS_HEADING_RE.search(plan_text)
    if match is None:
        return []
    following = _NEXT_SECTION_RE.search(plan_text, match.end())
    section = plan_text[match.end() : following.start() if following else None]
    phases: list[tuple[int, list[str]]] = []
    for line in section.splitlines():
        opener = _PHASE_LINE_RE.match(line)
        if opener is not None:
            phases.append((int(opener.group(1)), [line]))
        elif phases:
            phases[-1][1].append(line)
    return [(number, "\n".join(lines)) for number, lines in phases]


def phase_of_targets(targets: list[str], phases: list[tuple[int, str]]) -> Phase:
    """Return the first Plan phase citing any of `targets`, or `NO_PHASE`."""
    for number, text in phases:
        for target in targets:
            if re.search(rf"(?<![\w/.-]){re.escape(target)}(?![\w/-])", text):
                return number
    return NO_PHASE


def normalize_plan_path(path: str) -> str:
    """Treat `plans/done/x.md` and `plans/x.md` as the same Plan."""
    return path.replace("plans/done/", "plans/", 1)


def resolve_plan_file(plan_arg: str, root: Path | None = None) -> Path | None:
    """Return the Plan file at `plan_arg`, or its `plans/` / `plans/done/` twin.

    Paths are resolved under `root`; `None` keeps them relative to the current
    directory.
    """
    plan = Path(plan_arg)
    normalized = Path(normalize_plan_path(plan.as_posix()))
    candidates = (plan, normalized, normalized.parent / "done" / plan.name)
    for candidate in candidates:
        resolved = candidate if root is None else root / candidate
        if resolved.is_file():
            return resolved
    return None


def procedure_is_gated(content: str) -> bool:
    """True when a row of the procedure's Execution Status carries a `Gated:` note."""
    rows = parse_execution_status_rows(content) or []
    return any(row.get("Notes", "").startswith(_GATED_PREFIX) for row in rows)


def source_plan_path(content: str) -> str | None:
    """Return the normalized `**Source plan**` path, or None when absent or `N/A`."""
    value = source_plan(content)
    return None if value is None else normalize_plan_path(value)


def order_procedures(
    plan_key: str,
    plan_text: str,
    procedures: Iterable[tuple[Path, str]],
) -> list[OrderedProcedure]:
    """Order the procedures of one Plan by `(phase, seq)`.

    `plan_key` is the normalized Plan path, `plan_text` the Plan's text, and
    `procedures` the `(path, content)` pairs to consider; a procedure of another Plan
    is left out.
    """
    phases = plan_phase_map(plan_text)
    ordered: list[OrderedProcedure] = []
    for path, content in procedures:
        if source_plan_path(content) != plan_key:
            continue
        related = (related_target_files(content) or "").replace("`", "")
        targets = [item.strip() for item in related.split(",") if item.strip()]
        seq_match = _SEQ_RE.match(path.name)
        seq = int(seq_match.group(1)) if seq_match else 0
        ordered.append(
            OrderedProcedure(phase_of_targets(targets, phases), seq, path, content)
        )
    return sorted(ordered, key=lambda entry: (entry.phase, entry.seq))
