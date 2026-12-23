#!/usr/bin/env python3
"""tools/propose_step_mapping.py - Read-only proposal of the Plan step mapping.

`plan-to-implementation-procedure` Step 4 maps each `Implementation steps` item of a Plan
to the Execution Status rows it advances: a step that modifies a cited `File Path` is
mapped, a step citing a companion test maps to the code row's document, and a step that
only runs checks, records, deploys, or waits is left alone. This tool applies that rule
to one Plan and prints what it concludes; it never decides an unclear step and never
writes anything.

Usage:
    python tools/propose_step_mapping.py PLAN [--format {text,json}] [--root DIR]

Output (text): one line per step, `step {N} | {verdict} | {status or -} | cited: {paths or -}
| {reason}` plus ` | command: {command}` for a mapped step with a determinable status;
`gap {path}` lines for target rows that no mapped step modifies (Plan Gap candidates);
one `summary` line. `--format json` prints `{"plan", "steps", "gaps"}` with sorted keys.

Verdicts: `mapped` (the step modifies cited files), `unmapped` (it cites nothing or only
runs checks, records, deploys, or waits), `uncertain` (mixed or unrecognized text, or an
orphan companion; no command is printed). The status is `Completed` when every owning
row's procedure is archived in `implementations/done/`, `In Progress` when at least one is
still in `implementations/`, and none when a row has no procedure document.

Exit codes: 0 when no step is `uncertain` and no gap exists, 1 otherwise, 2 when the Plan
is unreadable or has no `## Implementation steps` section.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._workitem_fields import source_plan
from tools._workitem_markdown import TargetRow, section_bounds, target_rows
from tools.close_procedures_batch import (
    PlanStep,
    parse_plan_steps,
    parse_related_targets,
)

CHECK_VERBS = (
    "run",
    "confirm",
    "verify",
    "check",
    "record",
    "hand off",
    "deploy",
    "deployment",
    "wait",
    "compare",
    "measure",
    "read",
    "review",
    "list",
    "present",
    "ask",
    "re-run",
)
MODIFY_VERBS = (
    "add",
    "create",
    "write",
    "edit",
    "replace",
    "remove",
    "delete",
    "rewrite",
    "set",
    "update",
    "change",
    "extend",
    "reword",
    "move",
    "rename",
    "fix",
    "repoint",
    "retarget",
    "retype",
    "inline",
    "drop",
    "insert",
    "implement",
    "shorten",
    "fold",
    "state",
    "describe",
    "append",
    "split",
    "merge",
    "register",
    "name",
    "retire",
)

_CHECKBOX = re.compile(r"^\s*-\s*\[[ xX]\]\s*(.*)$")
_BACKTICKED = re.compile(r"`[^`]*`")
# A later instruction can start only after one of these; a later word alone is not one.
_CLAUSE_BOUNDARY = re.compile(r"[,;]|\.\s|\b(?:and|then|to)\b")
_PARENTHETICAL = re.compile(r"\([^)]*\)")
_WORD = re.compile(r"[a-z]+(?:-[a-z]+)*")
_COMPANION_SPLIT = re.compile(r"[,;]")
_IN_PROGRESS = "In Progress"
_COMPLETED = "Completed"


@dataclass(frozen=True)
class StepProposal:
    """The verdict for one `Implementation steps` item."""

    step: int
    verdict: str
    cited: tuple[str, ...]
    owners: tuple[str, ...]
    reason: str
    status: str | None
    command: str | None


@dataclass(frozen=True)
class Proposal:
    """The verdicts for every step of one Plan and its Plan Gap candidates."""

    plan: str
    steps: tuple[StepProposal, ...]
    gaps: tuple[str, ...]


@dataclass(frozen=True)
class _Context:
    """What every step of one Plan is judged against."""

    companions: dict[str, str]
    orphans: set[str]
    index: dict[str, bool]
    delete_paths: set[str]
    modify_rows: set[str]
    row_paths: tuple[str, ...]


class ProposalError(Exception):
    """The Plan is unreadable or has no `## Implementation steps` section."""


def _item_lines(plan_text: str) -> dict[int, list[str]]:
    """The checklist items of each numbered `Implementation steps` item, by step number."""
    lines = plan_text.splitlines()
    bounds = section_bounds(lines, "## Implementation steps", ignore_case=True)
    if bounds is None:
        raise ProposalError("the Plan has no '## Implementation steps' section")
    items: dict[int, list[str]] = {}
    current: int | None = None
    for line in lines[bounds[0] + 1 : bounds[1]]:
        numbered = re.match(r"^(\d+)\.\s", line)
        if numbered:
            current = int(numbered.group(1))
            items[current] = []
            continue
        checkbox = _CHECKBOX.match(line)
        if checkbox and current is not None:
            items[current].append(checkbox.group(1))
    return items


def _plain(text: str) -> str:
    """Lower-case item text, without backticked names and parenthetical citations.

    A leading `In {place},` clause is dropped, so `In Step 4 of X, name Y` starts at `name`.
    """
    plain = _PARENTHETICAL.sub(" ", _BACKTICKED.sub(" ", text.replace("**", "")))
    lowered = plain.lower().strip()
    if lowered.startswith("in ") and "," in lowered:
        lowered = lowered.split(",", 1)[1]
    return lowered


def _words(text: str) -> list[str]:
    return _WORD.findall(_plain(text))


def _later_clause_edits(line: str) -> bool:
    """Whether a clause after the first one begins with a modify verb."""
    for clause in _CLAUSE_BOUNDARY.split(_plain(line))[1:]:
        words = _WORD.findall(clause)
        while words and words[0] in ("also", "then"):
            words = words[1:]
        if words and words[0] in MODIFY_VERBS:
            return True
    return False


def _item_kind(line: str) -> str:
    """`modify`, `check`, `mixed` (a check item that also edits), or `unknown`."""
    words = _words(line)
    if not words:
        return "unknown"
    first = " ".join(words[:2]) if words[:2] == ["hand", "off"] else words[0]
    if first in MODIFY_VERBS:
        return "modify"
    if first in CHECK_VERBS:
        return "mixed" if _later_clause_edits(line) else "check"
    return "unknown"


def _delete_row_paths(rows: list[TargetRow]) -> set[str]:
    """Row paths whose Change Responsibility starts with `Delete` (the structured rule)."""
    return {row.path for row in rows if row.responsibility.strip().startswith("Delete")}


def _modify_row_paths(rows: list[TargetRow]) -> set[str]:
    """Row paths whose Change Responsibility starts with `Modify`."""
    return {row.path for row in rows if row.responsibility.strip().startswith("Modify")}


def _item_named_paths(line: str, row_paths: tuple[str, ...]) -> tuple[str, ...]:
    """Row paths the checklist item names by containing the full row path."""
    return tuple(path for path in row_paths if path in line)


def _companion_map(rows: list[TargetRow]) -> dict[str, str]:
    """Map each companion test path to its code row's path.

    A `tests/` row named by exactly one other row's Related Tests cell is that row's
    companion (the rule of `tools/check_plan_target_rows.py`).
    """
    named_by: dict[str, list[str]] = {}
    for row in rows:
        for cell in _COMPANION_SPLIT.split(row.tests):
            test = cell.strip().strip("`")
            if test.startswith("tests/") and test != row.path:
                named_by.setdefault(test, []).append(row.path)
    return {test: owners[0] for test, owners in named_by.items() if len(owners) == 1}


def _orphans(rows: list[TargetRow], companions: dict[str, str]) -> set[str]:
    """`tests/` rows that no row names and whose own cell does not say `itself`."""
    return {
        row.path
        for row in rows
        if row.path.startswith("tests/")
        and row.path not in companions
        and row.tests.strip().strip("`") not in ("itself", row.path)
    }


def classify(
    step: PlanStep, items: list[tuple[str, tuple[str, ...]]], context: _Context
) -> tuple[str, str]:
    """Return `(verdict, reason)` for one step under the Step 4 mapping rule.

    `items` pairs each checklist item with its kind and the target rows it names.
    A cited row is covered when it is a `Delete` row, when only modify-kind items
    name it, when its responsibility is `Modify` and a mixed-kind item names it, or
    when no item names it and the step has a modify-kind item.
    """
    kinds = [kind for kind, _ in items]
    if not step.cited:
        return "unmapped", "cites no Implementation Target Files path"
    if not kinds:
        return "uncertain", "no checklist item to classify"
    stray = [path for path in step.cited if path in context.orphans]
    if stray:
        return "uncertain", "cites a test row that no code row owns: " + ", ".join(
            stray
        )
    has_modify_item = "modify" in kinds
    uncovered: list[str] = []
    for path in step.cited:
        if path in context.delete_paths:
            continue
        naming = [kind for kind, named in items if path in named]
        if naming:
            if "mixed" in naming and path in context.modify_rows:
                continue
            if "modify" in naming and not any(k in ("check", "mixed") for k in naming):
                continue
        elif has_modify_item:
            continue
        uncovered.append(path)
    if not uncovered:
        return "mapped", "modifies " + ", ".join(step.cited)
    if set(kinds) == {"check"}:
        return "unmapped", "only runs checks, records, deploys, or waits (Step 4)"
    return (
        "uncertain",
        "items are "
        + ", ".join(sorted(set(kinds)))
        + "; Step 4 maps a step only when it modifies a cited File Path",
    )


def _procedure_index(plan_name: str, root: Path) -> dict[str, bool]:
    """Owner path -> True when its procedure for this Plan is archived, False when active."""
    index: dict[str, bool] = {}
    for directory, archived in (
        (root / "implementations", False),
        (root / "implementations" / "done", True),
    ):
        if not directory.is_dir():
            continue
        for document in sorted(directory.glob("*.md")):
            content = document.read_text(encoding="utf-8")
            source = source_plan(content)
            if source is None or Path(source).name != plan_name:
                continue
            related = parse_related_targets(content)
            if related:
                owner = related[0]
                index[owner] = index.get(owner, True) and archived
    return index


def _status_for(
    owners: tuple[str, ...], index: dict[str, bool]
) -> tuple[str | None, str]:
    """The status a mapped step takes and an extra reason, or `(None, why)`."""
    missing = [path for path in owners if path not in index]
    if missing:
        return None, "no procedure document for " + ", ".join(missing)
    if all(index[path] for path in owners):
        return _COMPLETED, ""
    return _IN_PROGRESS, ""


def _propose_step(
    step: PlanStep,
    items: list[tuple[str, tuple[str, ...]]],
    plan_path: Path | str,
    context: _Context,
) -> StepProposal:
    """The verdict, owners, status, and command of one step."""
    verdict, reason = classify(step, items, context)
    if verdict != "mapped":
        return StepProposal(step.number, verdict, step.cited, (), reason, None, None)
    owners = tuple(dict.fromkeys(context.companions.get(p, p) for p in step.cited))
    status, extra = _status_for(owners, context.index)
    if status is None:
        return StepProposal(
            step.number, verdict, step.cited, owners, f"{reason}; {extra}", None, None
        )
    command = (
        "uv run python tools/manage_workitem_stage.py set-step-status "
        f"plan {plan_path} --step {step.number} {status}"
    )
    return StepProposal(
        step.number, verdict, step.cited, owners, reason, status, command
    )


def propose(plan_path: Path | str, root: Path | str = ".") -> Proposal:
    """Apply the Step 4 mapping rule to one Plan; read-only."""
    plan_file = Path(plan_path)
    try:
        plan_text = plan_file.read_text(encoding="utf-8")
    except OSError as exc:
        raise ProposalError(f"cannot read the Plan: {exc}") from exc
    items = _item_lines(plan_text)
    rows = target_rows(plan_text)
    steps = parse_plan_steps(plan_text, [row.path for row in rows])
    companions = _companion_map(rows)
    context = _Context(
        companions,
        _orphans(rows, companions),
        _procedure_index(plan_file.name, Path(root)),
        _delete_row_paths(rows),
        _modify_row_paths(rows),
        tuple(row.path for row in rows),
    )
    proposals = tuple(
        _propose_step(
            step,
            [
                (_item_kind(line), _item_named_paths(line, context.row_paths))
                for line in items.get(step.number, [])
            ],
            plan_path,
            context,
        )
        for step in steps
    )
    covered = {owner for item in proposals for owner in item.owners}
    gaps = tuple(
        row.path
        for row in rows
        if row.path not in companions and row.path not in covered
    )
    return Proposal(str(plan_path), proposals, gaps)


def render_text(proposal: Proposal) -> str:
    """One `step` line per step, `gap` lines, and one `summary` line."""
    lines: list[str] = []
    for item in proposal.steps:
        line = (
            f"step {item.step} | {item.verdict} | {item.status or '-'} | cited: "
            f"{', '.join(item.cited) or '-'} | {item.reason}"
        )
        if item.command:
            line += f" | command: {item.command}"
        lines.append(line)
    lines.extend(
        f"gap Plan Gap candidate: no Implementation step modifies {path}"
        for path in proposal.gaps
    )
    counts = {
        verdict: sum(1 for item in proposal.steps if item.verdict == verdict)
        for verdict in ("mapped", "unmapped", "uncertain")
    }
    lines.append(
        "summary "
        + " ".join(f"{verdict}={count}" for verdict, count in counts.items())
        + f" gaps={len(proposal.gaps)}"
    )
    return "\n".join(lines)


def render_json(proposal: Proposal) -> str:
    """Stable JSON: sorted keys, two-space indent."""
    data = {
        "plan": proposal.plan,
        "steps": [asdict(item) for item in proposal.steps],
        "gaps": list(proposal.gaps),
    }
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False)


def main(argv: list[str] | None = None) -> int:
    """Print the proposal; return the exit status of the module docstring."""
    parser = argparse.ArgumentParser(description="Propose the Plan step mapping")
    parser.add_argument("plan", help="path of the Plan file")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument(
        "--root", default=".", help="repository root (implementations/)"
    )
    args = parser.parse_args(argv)
    try:
        proposal = propose(args.plan, args.root)
    except ProposalError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    render = render_json if args.format == "json" else render_text
    print(render(proposal))
    uncertain = any(item.verdict == "uncertain" for item in proposal.steps)
    return 1 if uncertain or proposal.gaps else 0


if __name__ == "__main__":
    sys.exit(main())
