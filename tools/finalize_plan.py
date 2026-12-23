#!/usr/bin/env python3
"""tools/finalize_plan.py
Run the Step 8 acceptance checks of `issue-to-plan` for one Plan in a single call.

Two stages, chosen with `--stage`:

- `pre-freeze` (default): the checks that run before the `Implementation Target Files`
  section is marked `Frozen`, each with its default arguments and unchanged exit semantics:
  - `tools/backtick_plan_related_tests.py` (a pending citation to wrap is a finding;
    `--apply` writes the wrap, which is idempotent);
  - `tools/check_workitem_structure.py --file <plan>`;
  - `tools/audit_plan_target_paths.py <plan>`;
  - `tools/_plan_content_checks.py <plan>` (traceability, `Affected areas`, risks, step order).
- `post-freeze`: `tools/check_plan_target_overlaps.py --plan <plan>`. It is report-only: a
  listed overlap is printed for the judgment of `issue-to-plan` Step 8b (compatible,
  sequencing dependency, or conflict) and never changes the exit code.

Every check runs even after a failure. Only failing rows are printed
(`plan | tool | exit N | first finding`), followed by the full output of each failing
check. When everything passes, exactly one `OK:` line is printed.

The tool never freezes a Plan, fills `Requirement Traceability` or `Affected areas`, or
records the `Evidence revision`; those stay with their own tools and with the workflow.

Usage:
    python tools/finalize_plan.py plans/<plan>.md [--stage pre-freeze|post-freeze]
        [--apply] [--dry-run] [--root DIR]

Exit codes: 0 every check passes (post-freeze: always, overlaps are only reported);
1 a check fails; 2 usage error or an unreadable Plan.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import add_dry_run_argument
from tools.finalize_procedures import CheckResult, run_check

ROOT_DIR = Path(__file__).resolve().parent.parent

PRE_FREEZE = "pre-freeze"
POST_FREEZE = "post-freeze"
NO_OVERLAP_OUTPUT = "No findings."
BACKTICK_TOOL = "backtick_plan_related_tests.py"


def has_pending_wrap(dry_run_output: str) -> bool:
    """True when `backtick_plan_related_tests.py --dry-run` printed a diff."""
    return any(line.startswith("+++ ") for line in dry_run_output.splitlines())


def backtick_result(root: Path, plan: str, apply: bool, dry_run: bool) -> CheckResult:
    """Run the citation wrap; a pending wrap is a finding unless it is being applied."""
    if apply and not dry_run:
        return run_check(root, BACKTICK_TOOL, plan)
    result = run_check(root, BACKTICK_TOOL, "--dry-run", plan)
    if result.failed or apply or not has_pending_wrap(result.output):
        return result
    detail = "citations are not backticked; re-run with --apply"
    return CheckResult(BACKTICK_TOOL, plan, 1, f"{detail}\n{result.output}")


def pre_freeze_checks(
    root: Path, plan: str, apply: bool, dry_run: bool
) -> list[CheckResult]:
    return [
        backtick_result(root, plan, apply, dry_run),
        run_check(root, "check_workitem_structure.py", "--file", plan),
        run_check(root, "audit_plan_target_paths.py", plan),
        run_check(root, "_plan_content_checks.py", plan),
    ]


def print_failures(plan: str, results: list[CheckResult]) -> int:
    failing = [r for r in results if r.failed]
    for result in failing:
        print(f"{plan} | {result.tool} | exit {result.exit_code} | {result.first_line}")
        for line in result.output.splitlines()[1:]:
            print(f"    {line}")
    return len(failing)


def run_post_freeze(root: Path, plan: str, show_rows: bool = False) -> int:
    args = ["--plan", plan]
    if show_rows:
        args.append("--show-rows")
    result = run_check(root, "check_plan_target_overlaps.py", *args)
    if result.failed:
        print_failures(plan, [result])
        return 1
    text = result.output.strip()
    if text == NO_OVERLAP_OUTPUT:
        print(f"OK: {plan} has no overlap with another Frozen Plan")
        return 0
    print(f"{plan} | check_plan_target_overlaps.py | review | judge each (Step 8b)")
    for line in text.splitlines():
        print(f"    {line}")
    return 0


def run(
    plan: Path,
    root: Path,
    stage: str,
    apply: bool,
    dry_run: bool,
    show_rows: bool = False,
) -> int:
    rel = plan.as_posix()
    if stage == POST_FREEZE:
        return run_post_freeze(root, rel, show_rows)
    results = pre_freeze_checks(root, rel, apply, dry_run)
    if print_failures(rel, results):
        return 1
    print(f"OK: {rel} passed {len(results)} pre-freeze check(s)")
    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the issue-to-plan Step 8 checks for one Plan."
    )
    parser.add_argument("plan", type=Path, help="plans/<plan>.md")
    parser.add_argument(
        "--stage",
        choices=(PRE_FREEZE, POST_FREEZE),
        default=PRE_FREEZE,
        help="pre-freeze checks (default) or the post-freeze overlap report",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Wrap plain path citations (default: report a pending wrap as a finding)",
    )
    parser.add_argument("--root", type=Path, default=ROOT_DIR, help="Repository root")
    parser.add_argument(
        "--show-rows",
        action="store_true",
        help="post-freeze stage: pass --show-rows to the overlap tool (text-mode row cells)",
    )
    add_dry_run_argument(parser)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    if not (args.root / args.plan).is_file() and not args.plan.is_file():
        print(f"error: not a file: {args.plan}", file=sys.stderr)
        return 2
    return run(
        args.plan,
        args.root,
        args.stage,
        args.apply,
        args.dry_run,
        show_rows=args.show_rows,
    )


if __name__ == "__main__":
    sys.exit(main())
