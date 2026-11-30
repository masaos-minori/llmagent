#!/usr/bin/env python3
"""tools/close_phase4_cycles.py - Close each Phase 4 procedure from the report its cycle wrote.

Each Phase 4 cycle run by `tools/apply_phase4_cycle.py` reports one procedure: the record it read,
whether the marker was written, and the targeted pytest result for the module the record names. Closing
the procedure after its cycle is the same three writes for each of them, so this tool reads the saved
report and applies them per procedure, which keeps each row's evidence the cycle that produced it
instead of a note shared by the whole batch:

1. Complete the procedure's `Execution Status` rows with the cycle's evidence.
2. Archive the procedure with the rename staged, through `close_procedures_batch.py`'s functions.
3. Mark the matching `Work Items Created` row of the owning Plan, and mark a `--plan-steps` step only
   when `check_step_marking` allows it, which is the same rule `close_procedures_batch.py` applies.

Report format (the driver's output as saved to a file):

    [cycle] implementations/<procedure>.md
      preflight: ...
      record: {...}
      apply: written
      pytest: 4 passed in 0.65s

Behavior:
- A cycle that did not complete is refused and its procedure is left untouched: `apply` is `refused`
  (the writer refused the record, or the marker has to be written as the list form the writer cannot
  write), or pytest failed or never ran because the write was refused. A procedure whose rows are
  already `Completed` keeps its existing notes and is archived.
- A procedure is closed only when its record line still equals the record the cycle reported, so a
  procedure whose record changed after its cycle ran is refused rather than closed with stale evidence.
- The module is taken from the record, because a report names the procedure, not the module.
- A procedure that documents a citation step is closed only when the module carries an accepted
  citation, read with `fix_procedure_records.py`'s `citation_line()` over the registry paths
  `check_test_taxonomy.py` reads. A documented step the module contradicts is refused, since closing
  the row would claim a step that was not executed. The clause and its line are part of the row's note,
  which the report cannot carry because a cycle writes the marker only.
- `--dry-run` prints every intended change and writes nothing.

Exit codes: 0 when every procedure closed, 1 when any procedure was refused or failed to archive,
2 on a usage or input error. A plan step left unmarked does not make the exit non-zero.

Usage:
    python tools/close_phase4_cycles.py REPORT [--plan PLAN] [--plan-steps N[,M]] [--dry-run]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tools.build_taxonomy_records as builder
import tools.check_test_taxonomy as taxonomy
import tools.close_procedures_batch as closer
import tools.fix_procedure_records as finder
from tools._atomic_write import atomic_write_text
from tools._workitem_status_table import (
    COMPLETED_STATUS,
    StatusUpdateError,
    parse_execution_status_rows,
    update_status_table,
)

CYCLE_LINE = re.compile(r"^\[cycle\] (.*)$")
BULLET_LINE = re.compile(r"^\s+(\w+): (.*)$")
GATE_NOTE = (
    "the gate sequence is run once at the mdq-taxonomy-gate release-unit boundary"
)


@dataclass
class Cycle:
    """One procedure's cycle as the report records it."""

    procedure: str
    fields: dict[str, str] = field(default_factory=dict)

    def field(self, name: str) -> str:
        return self.fields.get(name, "")

    def module(self) -> str:
        """The test module the cycle's record names."""
        try:
            return str(json.loads(self.field("record"))["path"])
        except (json.JSONDecodeError, KeyError, TypeError):
            return self.field("module")

    def completed(self) -> bool:
        """Whether the cycle wrote the marker, or confirmed it present, and the module then passed."""
        applied = self.field("applied")
        result = self.field("pytest")
        if not applied or applied.startswith("refused"):
            return False
        return bool(result) and not result.startswith("failed")

    def note(self, citation: str | None = None) -> str:
        """The evidence a procedure's row records for its cycle."""
        parts = [
            f"Plan Phase 4 cycle (tools/apply_phase4_cycle.py): {self.field('applied')}",
            f"{self.module()}: {self.field('pytest').strip('=')}",
        ]
        if citation:
            parts.append(citation)
        if self.field("preflight"):
            parts.append("preflight findings recorded in Assumptions")
        parts.append(GATE_NOTE)
        return "; ".join(parts)


def parse_report(text: str) -> list[Cycle]:
    """The cycles in a report, in the order the report lists them."""
    cycles: list[Cycle] = []
    for line in text.splitlines():
        match = CYCLE_LINE.match(line)
        if match:
            cycles.append(Cycle(procedure=match.group(1).strip()))
            continue
        bullet = BULLET_LINE.match(line)
        if bullet and cycles:
            key = "applied" if bullet.group(1) == "apply" else bullet.group(1)
            cycles[-1].fields[key] = bullet.group(2).strip()
    return cycles


def _stamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def _record_of(path: Path) -> str | None:
    """The record line of a procedure, in the form the report prints it."""
    record = builder.parse_record(path)
    return None if record is None else json.dumps(record, sort_keys=True)


def citation_evidence(
    doc: Path, module: Path, registry_paths: frozenset[str]
) -> str | None:
    """The citation clause a procedure documents, read from the module it names.

    None when the procedure documents no citation step. The cycle report cannot carry this, because
    the cycle writes the marker only; the clause is a separate step, so it is verified here against
    the module text the checker reads. A procedure that documents the step and a module that carries
    no accepted citation has an unexecuted step, which the caller refuses.
    """
    if not finder.CITATION_STEP_RE.search(doc.read_text(encoding="utf-8")):
        return None
    citation = finder.citation_line(module.read_text(encoding="utf-8"), registry_paths)
    return (
        None
        if citation is None
        else f"citation clause `{citation[1]}` at line {citation[0]}"
    )


def close_cycles(
    cycles: list[Cycle],
    plan_path: Path,
    steps: list[int],
    registry_paths: frozenset[str],
    *,
    dry_run: bool,
    stamp: str,
) -> tuple[list[str], list[str], list[str]]:
    """Close each completed cycle; return (closed, refused, plan lines)."""
    closed: list[str] = []
    refused: list[str] = []
    related: dict[str, tuple[str, ...]] = {}
    for cycle in cycles:
        path = Path(cycle.procedure)
        if not cycle.completed():
            refused.append(
                f"{cycle.procedure}: cycle not completed ({cycle.field('applied')})"
            )
            continue
        if _record_of(path) != cycle.field("record"):
            refused.append(
                f"{cycle.procedure}: the record line is no longer the record the cycle reported"
            )
            continue
        text = path.read_text(encoding="utf-8")
        citation = None
        if finder.CITATION_STEP_RE.search(text):
            citation = citation_evidence(path, Path(cycle.module()), registry_paths)
            if citation is None:
                refused.append(
                    f"{cycle.procedure}: documents a citation step, but {cycle.module()} "
                    "carries no accepted citation"
                )
                continue
        check = closer.verify_procedure(path, complete_rows=True, plan_path=plan_path)
        if check.refusal:
            refused.append(f"{cycle.procedure}: {check.refusal}")
            continue
        if dry_run:
            closed.append(cycle.procedure)
            related[cycle.procedure] = check.related
            print(f"[dry-run] {cycle.procedure}\n  note: {cycle.note(citation)}")
            continue
        result = closer.apply_procedure(check, note=cycle.note(citation), stamp=stamp)
        if result.error:
            refused.append(f"{cycle.procedure}: {result.error}")
            continue
        closed.append(cycle.procedure)
        related[cycle.procedure] = check.related

    lines: list[str] = []
    if closed:
        plan_text = plan_path.read_text(encoding="utf-8")
        new_text, _, unmatched = closer.update_work_items(plan_text, closed)
        if unmatched:
            lines.append(
                "plan rows without a matching Work Items Created row: "
                + ", ".join(unmatched)
            )
        if new_text != plan_text and not dry_run:
            atomic_write_text(plan_path, new_text)

        # A step is only Completed when every target file it cites has an archived procedure:
        # the procedures this run closed plus the ones archived by an earlier run.
        covered = closer.archived_targets(plan_path)
        for paths in related.values():
            covered.update(paths)
        status_of = {
            row.get("Step", ""): row.get("Status", "")
            for row in parse_execution_status_rows(
                plan_path.read_text(encoding="utf-8")
            )
            or []
        }
        by_number = {
            step.number: step
            for step in closer.parse_plan_steps(
                new_text, closer.parse_target_paths(new_text)
            )
        }
        for number in steps:
            step = by_number.get(number)
            if step is None:
                lines.append(f"step {number}: no such Implementation steps item")
                continue
            if str(number) not in status_of:
                lines.append(f"step {number}: no Execution Status row for this step")
                continue
            if status_of[str(number)] == COMPLETED_STATUS:
                lines.append(f"step {number}: already Completed")
                continue
            reason = closer.check_step_marking(step, covered)
            if reason:
                lines.append(f"step {number} left unchanged: {reason}")
                continue
            if dry_run:
                lines.append(f"[dry-run] step {number} -> Completed")
                continue
            if not _complete_step(plan_path, number, stamp):
                refused.append(f"plan step {number} not marked")

    return closed, refused, lines


def _parse_steps(raw: str) -> list[int]:
    """The `--plan-steps` value: one or more step numbers."""
    try:
        steps = sorted({int(part) for part in raw.split(",") if part.strip()})
    except ValueError as exc:
        raise argparse.ArgumentTypeError("--plan-steps needs integers: N,M") from exc
    if not steps:
        raise argparse.ArgumentTypeError("--plan-steps needs at least one number")
    return steps


def _complete_step(plan_path: Path, number: int, stamp: str) -> bool:
    """Mark one plan Execution Status step Completed; report why it cannot be."""
    try:
        update_status_table(
            plan_path, status=COMPLETED_STATUS, steps=[number], completed=stamp
        )
    except StatusUpdateError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return False
    return True


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", type=Path, help="the cycle report file")
    parser.add_argument(
        "--plan", type=Path, help="owning Plan (default: the procedures' Source plan)"
    )
    parser.add_argument("--plan-steps", type=closer._parse_steps, default=None)
    parser.add_argument("--dry-run", action="store_true")
    return parser


def _source_plan(cycles: list[Cycle]) -> Path | None:
    """The Plan the cycles' procedures name, when all of them name the same one."""
    sources = {
        Path(source).name
        for cycle in cycles
        if (
            source := closer.parse_source_plan(
                Path(cycle.procedure).read_text(encoding="utf-8")
            )
        )
    }
    if not sources:
        return None
    if len(sources) > 1:
        print(
            f"ERROR: procedures name different Source plans: {sorted(sources)}",
            file=sys.stderr,
        )
        return None
    return closer.resolve_plan(next(iter(sources)))


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.report.is_file():
        print(f"ERROR: report not found: {args.report}", file=sys.stderr)
        return 2

    cycles = parse_report(args.report.read_text(encoding="utf-8"))
    if not cycles:
        print("ERROR: the report has no [cycle] lines", file=sys.stderr)
        return 2

    plan_path = args.plan or _source_plan(cycles)
    if plan_path is None or not plan_path.is_file():
        print("ERROR: Plan not found", file=sys.stderr)
        return 2

    closed, refused, lines = close_cycles(
        cycles,
        plan_path,
        args.plan_steps or [],
        taxonomy.load_registry_paths(Path.cwd()),
        dry_run=args.dry_run,
        stamp=_stamp(),
    )
    for line in lines:
        print(line)
    for procedure in refused:
        print(f"refused: {procedure}")
    print(f"closed: {len(closed)}  refused: {len(refused)}")
    return 1 if refused else 0


if __name__ == "__main__":
    raise SystemExit(main())
