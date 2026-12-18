#!/usr/bin/env python3
"""tools/finish_plan_procedures.py - Run the closing stages of plan-to-implementation-procedure.

After a Plan's procedure documents are written, Step 4 is four commands in a fixed order:
the acceptance check, the `Work Items Created` append, the step status updates, and the
Plan archive. This tool runs them through the existing tools' own command lines, stops at
the first non-zero exit, and never reaches the archive after a failure.

Usage:
    python tools/finish_plan_procedures.py PLAN --prefix TS [--prefix TS ...]
        [--in-progress N,M] [--completed N,M | --proposal] [--dry-run] [--root DIR]

Stages, in order:
1. `tools/finalize_procedures.py PLAN` (acceptance check, no `--apply`: nothing is edited);
2. `tools/append_plan_work_items.py TS PLAN` once per `--prefix`;
3. `tools/manage_workitem_stage.py set-step-status plan PLAN --step ...` once for each
   non-empty status list;
4. `tools/manage_workitem_stage.py close-plan PLAN`.

`--proposal` takes the two step lists from `tools/propose_step_mapping.py` instead of the
options; it refuses (exit 1, nothing run) when a step is `uncertain`, a Plan Gap candidate
exists, or a mapped step has no determinable status. `--dry-run` runs the checks and
passes `--dry-run` to the append, and only prints the status and archive stages.

Exit codes: 0 every stage returned 0; 1 a stage returned non-zero or `--proposal`
refused; 2 invalid arguments (nothing run).
"""

from __future__ import annotations

import argparse
import subprocess  # nosec B404 — starts only this repository's own scripts, fixed argv, no shell
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._workitem_status_table import parse_execution_status_rows

if TYPE_CHECKING:
    from tools.propose_step_mapping import Proposal

ROOT_DIR = Path(__file__).resolve().parent.parent
IN_PROGRESS = "In Progress"
COMPLETED = "Completed"

Runner = Callable[[Sequence[str], Path], int]


@dataclass(frozen=True)
class Stage:
    """One command of the closing sequence; `writes` stages are skipped by `--dry-run`."""

    name: str
    argv: tuple[str, ...]
    writes: bool = False


class Refusal(Exception):
    """The arguments or the proposal forbid starting any stage."""


def _script(name: str, *args: str) -> tuple[str, ...]:
    return (sys.executable, f"tools/{name}", *args)


def build_stages(
    plan: str,
    prefixes: Sequence[str],
    in_progress: Sequence[int],
    completed: Sequence[int],
    dry_run: bool,
    root: Path = ROOT_DIR,
) -> list[Stage]:
    """The commands to run, in order; the archive stage is always the last element."""
    finalize = _script("finalize_procedures.py", plan)
    if root != ROOT_DIR:
        finalize += ("--root", str(root))
    stages = [Stage("finalize_procedures", finalize)]
    for prefix in prefixes:
        extra = ("--dry-run",) if dry_run else ()
        stages.append(
            Stage(
                "append_plan_work_items",
                _script("append_plan_work_items.py", prefix, plan, *extra),
            )
        )
    for status, steps in ((IN_PROGRESS, in_progress), (COMPLETED, completed)):
        if steps:
            numbers = ",".join(str(number) for number in steps)
            stages.append(
                Stage(
                    "set-step-status",
                    _script(
                        "manage_workitem_stage.py",
                        "set-step-status",
                        "plan",
                        plan,
                        "--step",
                        numbers,
                        status,
                    ),
                    writes=True,
                )
            )
    stages.append(
        Stage(
            "close-plan",
            _script("manage_workitem_stage.py", "close-plan", plan),
            writes=True,
        )
    )
    return stages


def run_stages(
    stages: Sequence[Stage], runner: Runner, dry_run: bool, cwd: Path
) -> int:
    """Run the stages in order; return 0, or 1 at the first non-zero stage."""
    for number, stage in enumerate(stages, 1):
        if dry_run and stage.writes:
            print(f"stage {number} {stage.name}: would run: {' '.join(stage.argv)}")
            continue
        code = runner(stage.argv, cwd)
        print(f"stage {number} {stage.name}: exit {code}")
        if code != 0:
            for later_number, later in enumerate(stages[number:], number + 1):
                print(f"stage {later_number} {later.name}: not run")
            return 1
    return 0


def _default_runner(argv: Sequence[str], cwd: Path) -> int:
    completed = subprocess.run(  # nosec B603 — fixed argv, no shell
        list(argv), cwd=cwd, check=False
    )
    return completed.returncode


def _step_labels(plan_text: str) -> set[str]:
    rows = parse_execution_status_rows(plan_text) or []
    return {row.get("Step", "").strip() for row in rows}


def _parse_steps(raw: str | None) -> list[int]:
    if not raw:
        return []
    try:
        return [int(part) for part in raw.split(",") if part.strip()]
    except ValueError as exc:
        raise Refusal(f"step list is not numeric: {raw}") from exc


def _step_problem(args: argparse.Namespace, plan_text: str) -> str | None:
    """A message for a malformed, repeated, or unknown step in the two lists."""
    try:
        named = _parse_steps(args.in_progress) + _parse_steps(args.completed)
    except Refusal as exc:
        return str(exc)
    if len(named) != len(set(named)):
        return "a step is named twice or in both lists"
    labels = _step_labels(plan_text)
    unknown = [str(number) for number in named if str(number) not in labels]
    if unknown:
        return "step not in the Plan's Execution Status: " + ", ".join(unknown)
    return None


def validate(args: argparse.Namespace) -> str | None:
    """A message naming the first invalid argument, or `None`."""
    plan = Path(args.plan)
    if not plan.is_file():
        return f"Plan not found: {args.plan}"
    if not args.prefix:
        return "at least one --prefix is required"
    if args.proposal and (args.in_progress or args.completed):
        return "--proposal cannot be combined with --in-progress or --completed"
    return _step_problem(args, plan.read_text(encoding="utf-8"))


def _proposal_problems(proposal: Proposal) -> list[str]:
    """Every reason the proposal cannot drive the status stage."""
    problems = [
        f"step {item.step} is {item.verdict}: {item.reason}"
        for item in proposal.steps
        if item.verdict == "uncertain"
        or (item.verdict == "mapped" and item.status is None)
    ]
    return problems + [f"Plan Gap candidate: {path}" for path in proposal.gaps]


def resolve_steps(args: argparse.Namespace) -> tuple[list[int], list[int]]:
    """The `In Progress` and `Completed` step lists, from the options or the proposal."""
    if not args.proposal:
        return _parse_steps(args.in_progress), _parse_steps(args.completed)
    from tools.propose_step_mapping import ProposalError, propose

    try:
        proposal = propose(args.plan, args.root)
    except ProposalError as exc:
        raise Refusal(str(exc)) from exc
    problems = _proposal_problems(proposal)
    if problems:
        raise Refusal("\n".join(problems))
    mapped = [item for item in proposal.steps if item.verdict == "mapped"]
    return (
        [item.step for item in mapped if item.status == IN_PROGRESS],
        [item.step for item in mapped if item.status == COMPLETED],
    )


def build_arg_parser() -> argparse.ArgumentParser:
    """The command line of the module docstring."""
    parser = argparse.ArgumentParser(description="Run the closing stages of a Plan")
    parser.add_argument("plan", help="plans/<plan>.md")
    parser.add_argument("--prefix", action="append", default=[], help="pass timestamp")
    parser.add_argument("--in-progress", help="comma-separated step numbers")
    parser.add_argument("--completed", help="comma-separated step numbers")
    parser.add_argument("--proposal", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--root", type=Path, default=ROOT_DIR)
    return parser


def main(argv: Sequence[str] | None = None, runner: Runner | None = None) -> int:
    """Validate, resolve the step lists, then run the stages."""
    args = build_arg_parser().parse_args(argv)
    problem = validate(args)
    if problem is not None:
        print(f"ERROR: {problem}", file=sys.stderr)
        return 2
    try:
        in_progress, completed = resolve_steps(args)
    except Refusal as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1
    stages = build_stages(
        args.plan, args.prefix, in_progress, completed, args.dry_run, args.root
    )
    return run_stages(stages, runner or _default_runner, args.dry_run, ROOT_DIR)


if __name__ == "__main__":
    sys.exit(main())
