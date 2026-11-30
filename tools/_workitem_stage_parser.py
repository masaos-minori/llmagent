"""tools/_workitem_stage_parser.py

Command-line parser of tools/manage_workitem_stage.py: every subcommand and option.
Not a CLI; the entry module dispatches on `args.subcommand`.
"""

from __future__ import annotations

import argparse

from tools._workitem_status_table import _normalize_status


def _step_list(raw: str) -> tuple[str, ...]:
    """Parse `--step`: one step label or a comma-separated list (e.g. `1,4` or `2a`)."""
    steps = tuple(part.strip() for part in raw.split(",") if part.strip())
    if not steps:
        raise argparse.ArgumentTypeError("--step needs at least one step number")
    return steps


def _note_assignment(raw: str) -> tuple[str, str]:
    """Parse `--note STEP:TEXT`."""
    step, _, text = raw.partition(":")
    if not step.strip() or not text.strip():
        raise argparse.ArgumentTypeError("--note needs the form STEP:TEXT")
    return step.strip(), text.strip()


def _add_row_update_args(parser: argparse.ArgumentParser, rows: str) -> None:
    """Add the arguments shared by `set-status` and `set-step-status`."""
    parser.add_argument(
        "kind",
        choices=["implementation-procedure", "plan"],
        help="Kind of workitem file",
    )
    parser.add_argument("path", help="Path to the file")
    parser.add_argument(
        "status",
        type=_valid_status_type,
        help=f"New status for {rows} (e.g. 'In Progress', 'InProgress', 'in_progress')",
    )
    parser.add_argument(
        "--notes",
        default=None,
        help=f"Text to append to the Notes of {rows}, unless the cell already ends with it",
    )
    parser.add_argument(
        "--note",
        action="append",
        type=_note_assignment,
        default=[],
        help="STEP:TEXT: replace the Notes of that step with TEXT (repeatable)",
    )
    parser.add_argument(
        "--started",
        default=None,
        help=f"Started timestamp for {rows} (overwrites) - `date +%%Y%%m%%d-%%H%%M%%S`",
    )
    parser.add_argument(
        "--completed",
        default=None,
        help=f"Completed timestamp for {rows} (overwrites) - `date +%%Y%%m%%d-%%H%%M%%S`",
    )
    parser.add_argument(
        "--date",
        default=None,
        help="Fill an empty Started cell with it and, for Completed, set Completed to it",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the planned change as a diff and write nothing",
    )


def _add_commit_mode_args(parser: argparse.ArgumentParser) -> None:
    """Add the mutually exclusive `--stage-only` / `--commit` pair of a close-* subcommand.

    Staging is the default, so the archival rename lands in the next real commit
    with its work and no `chore: auto-commit ...` commit is created. `--stage-only`
    is kept as an accepted no-op for existing callers; `--commit` restores the
    old behavior of committing an uncommitted source before the move.
    """
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--stage-only",
        action="store_true",
        help="Stage (not commit) an uncommitted source before the move (default)",
    )
    group.add_argument(
        "--commit",
        action="store_true",
        help="Commit an uncommitted source (chore: auto-commit ...) before the move",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Archive workflow-stage transitions via git mv",
    )
    subparsers = parser.add_subparsers(dest="subcommand")

    issue_parser = subparsers.add_parser(
        "close-issue", help="Move an issues/*.md file to issues/done/"
    )
    issue_parser.add_argument("issue_path", help="Path to the issue file")
    issue_parser.add_argument(
        "--force",
        action="store_true",
        help="Override a non-Frozen Plan block (requires --reason)",
    )
    issue_parser.add_argument(
        "--reason", help="Justification for --force (required alongside --force)"
    )
    _add_commit_mode_args(issue_parser)

    plan_parser = subparsers.add_parser(
        "close-plan", help="Move a plans/*.md file to plans/done/"
    )
    plan_parser.add_argument("plan_path", help="Path to the plan file")
    _add_commit_mode_args(plan_parser)

    impl_parser = subparsers.add_parser(
        "close-implementation",
        help="Move an implementations/*.md file to implementations/done/",
    )
    impl_parser.add_argument(
        "implementation_path", help="Path to the implementation procedure file"
    )
    impl_mode = impl_parser.add_mutually_exclusive_group()
    impl_mode.add_argument(
        "--force",
        action="store_true",
        help="Override a Pending Execution Status block (requires --reason)",
    )
    impl_mode.add_argument(
        "--superseded",
        action="store_true",
        help="Mark every unfinished row Superseded (the procedure will not be "
        "implemented), then archive (requires --reason)",
    )
    impl_parser.add_argument(
        "--reason",
        help="Justification for --force, or why the procedure is superseded "
        "(required alongside --force or --superseded)",
    )
    _add_commit_mode_args(impl_parser)

    # set-status: every row; set-step-status: the rows a step list or a description selects
    set_status_parser = subparsers.add_parser(
        "set-status",
        help="Update every row of the Execution Status table of a procedure or plan",
    )
    _add_row_update_args(set_status_parser, "every row")
    set_step_parser = subparsers.add_parser(
        "set-step-status",
        help="Update the rows of the Execution Status table that a step list or a "
        "description selects",
    )
    set_step_parser.add_argument(
        "--step",
        type=_step_list,
        default=None,
        help="Step label, or a comma-separated list (e.g. 1,4 or 2a); exclusive with --description",
    )
    set_step_parser.add_argument(
        "--description",
        default=None,
        help="Substring match against Description column (mutually exclusive with --step)",
    )
    _add_row_update_args(set_step_parser, "the selected rows")

    # detect-stale: find stale workitems
    detect_parser = subparsers.add_parser(
        "detect-stale",
        help="Detect stale in-progress or pending workitems",
    )
    detect_parser.add_argument(
        "--days",
        type=int,
        default=7,
        help="Number of days since last modification to consider stale (default: 7)",
    )

    # detect-unexecuted-archive: report recently-archived procedures with open rows
    # (report-only; never moves or edits a work item).
    unexecuted_parser = subparsers.add_parser(
        "detect-unexecuted-archive",
        help="Report recently-archived procedures with open Execution Status rows "
        "(report-only; procedures with no archive-date commit are skipped)",
    )
    unexecuted_parser.add_argument(
        "--days",
        type=int,
        default=7,
        help="Number of days since archive to consider recent (default: 7)",
    )

    # list: list workitems by status/kind
    list_parser = subparsers.add_parser(
        "list",
        help="List workitems filtered by kind and/or status",
    )
    list_parser.add_argument(
        "--kind",
        choices=["implementation-procedure", "plan"],
        default=None,
        help="Filter by kind (omit to show both)",
    )
    list_parser.add_argument(
        "--status",
        type=_valid_status_type,
        default=None,
        help="Filter by status (omit to show all; e.g. 'In Progress', 'InProgress', 'in_progress')",
    )
    list_parser.add_argument(
        "--plan",
        default=None,
        help="With --order: the Plan whose procedures are listed (plans/ or plans/done/)",
    )
    list_parser.add_argument(
        "--order",
        action="store_true",
        help="With --plan: list that Plan's procedures grouped by Plan phase order",
    )

    # show: display Execution Status table
    show_parser = subparsers.add_parser(
        "show",
        help="Display the Execution Status table from a workitem file",
    )
    show_parser.add_argument(
        "kind",
        choices=["implementation-procedure", "plan"],
        help="Kind of workitem file",
    )
    show_parser.add_argument("path", help="Path to the file")

    return parser


def _valid_status_type(value: str) -> str:
    """argparse ``type`` callback: validate + normalize a status argument."""
    try:
        return _normalize_status(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc
