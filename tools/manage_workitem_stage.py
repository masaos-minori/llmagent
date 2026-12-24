#!/usr/bin/env python3
"""tools/manage_workitem_stage.py — Archive workflow-stage transitions via git mv.

Performs the `issues/` -> `issues/done/`, `plans/` -> `plans/done/`, and
`implementations/` -> `implementations/done/` archival move for one workitem file at
a time, using GitPython so the move is recorded as a Git rename.

Every subcommand shares these pre-move safety checks (`move_to_done()`): the source
file must exist, the destination must not already exist, and the destination's `done/`
directory must already exist. If the source file has uncommitted local changes
(untracked, staged, or modified-since-commit; other files' changes elsewhere are
ignored), it is staged before the move (`git add`); `--commit` also commits it first
(`chore: auto-commit ...`, pre-commit hooks still run).
If `origin` is a remote, the move fetches it and refuses when the destination already
exists on the remote-tracking branch (a concurrent session likely archived it); a
fetch failure degrades to a no-op. `git status`/`git mv`/auto-commit retry a bounded
number of times on `.git/index.lock` contention. Staging is the default for the `close-*`
subcommands, so the rename lands in the next real commit with its work. `--stage-only` is
an accepted no-op; `--commit` (exclusive with it) restores commit-before-move.

`close-issue` additionally refuses the move while a Plan in `plans/` (not `plans/done/`)
names the issue in its `- **Source issue**:` line and that Plan's `Freeze status` is not
`Frozen` (a `Draft` Plan, or a missing/malformed Freeze status line), unless both
`--force` and `--reason` are supplied. An issue with no matching Plan (e.g. already
resolved) moves as before.

`close-plan` additionally refuses the move while the Plan's Work Items Created table
holds only the placeholder row and a procedure names the Plan, unless both `--force`
and `--reason` are supplied.

`close-implementation` additionally parses the target file's `### Execution Status`
table (see `templates/execution-status.md`) and refuses the move while any row's
`Status` column is `Pending`, unless both `--force` and `--reason` are supplied.

Subcommands:
  close-issue           issues/{file}.md -> issues/done/{file}.md
  close-plan            plans/{file}.md -> plans/done/{file}.md
  close-implementation  implementations/{file}.md -> implementations/done/{file}.md
  set-status            set every row's Status (+ optional Started/Completed/Notes)
                         in a plan's or implementation procedure's Execution Status table
  set-step-status       same, but only for one row (--step N or --description text)
  detect-stale          list plans/implementations not modified in --days (default 7)
                         that are still In Progress or Pending
detect-unexecuted-archive
                      list implementations/done/*.md archived within --days
                      (default 7) that still have an open Execution Status row
                      (report-only; never moves or edits a file)


Usage:
    python tools/manage_workitem_stage.py close-issue issues/20260101_foo.md
    python tools/manage_workitem_stage.py close-plan plans/20260101_plan.md
    python tools/manage_workitem_stage.py close-implementation \\
        implementations/20260101_x.md
    python tools/manage_workitem_stage.py close-implementation \\
        implementations/20260101_x.md --force --reason "manually verified complete"
    python tools/manage_workitem_stage.py set-step-status implementation-procedure \\
        implementations/20260101_x.md --step 3 Completed \\
        --started 20260101-090000 --completed 20260101-091500
    python tools/manage_workitem_stage.py set-status plan plans/20260101_plan.md Completed
    python tools/manage_workitem_stage.py detect-stale --days 14
"""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from typing import TYPE_CHECKING

from tools._detect_unexecuted_archive import cmd_detect_unexecuted_archive
from tools._workitem_fields import freeze_status
from tools._workitem_items_table import WorkItemsError, only_placeholder_rows
from tools._workitem_route import is_direct
from tools._workitem_stage_parser import build_parser
from tools._workitem_status_table import (
    COMPLETED_STATUS,
    EXECUTION_STATUS_HEADING,
    SUPERSEDED_STATUS,
    TERMINAL_STATUSES,
    StatusUpdateError,
    describe_rows,
    parse_execution_status_rows,
    status_summary,
    supersede_procedure,
    unfinished_rows,
    update_status_table,
)
from tools.finalize_procedures import find_procedures

if TYPE_CHECKING:
    import git


# `.git/index.lock` contention markers seen in GitCommandError messages when a
# concurrent git process (e.g. another session) holds the index lock.
_LOCK_CONTENTION_MARKERS = ("index.lock", "Unable to create")
_LOCK_RETRY_ATTEMPTS = 3
_LOCK_RETRY_DELAY_SECONDS = 0.2

_KIND_IMPL = "implementation-procedure"


@dataclass(frozen=True)
class MoveResult:
    """Result of an archival move attempt."""

    success: bool
    destination: Path | None = None
    error: str | None = None


def _run_with_lock_retry[T](operation: Callable[[], T]) -> T:
    """Retry `operation` when it fails on git index-lock contention.

    Concurrent git invocations against the same working tree (e.g. two sessions
    archiving different files at once) can race on `.git/index.lock`. Retries a
    bounded number of times with a short delay before propagating the last error.
    Any other `GitCommandError` is propagated immediately, without retrying.
    """
    import git.exc

    for attempt in range(_LOCK_RETRY_ATTEMPTS):
        try:
            return operation()
        except git.exc.GitCommandError as e:
            if not any(marker in str(e) for marker in _LOCK_CONTENTION_MARKERS):
                raise
            if attempt == _LOCK_RETRY_ATTEMPTS - 1:
                raise
            time.sleep(_LOCK_RETRY_DELAY_SECONDS * (attempt + 1))
    raise AssertionError("unreachable: loop above always returns or raises")


def _last_archived_blob(repo: git.Repo, rel_path: str) -> str | None:
    """The blob of the latest version of `rel_path` that `HEAD`'s history added or changed."""
    import git.exc

    try:
        commit = repo.git.log(
            "HEAD", "-1", "--format=%H", "--diff-filter=AMRC", "--", rel_path
        ).strip()
        return repo.git.rev_parse(f"{commit}:{rel_path}") if commit else None
    except git.exc.GitCommandError:
        return None


def _find_remote_conflict(repo: git.Repo, destination_abs: Path) -> str | None:
    """Check whether `destination_abs` already exists on `origin`'s tracking branch.

    A hit means another session likely already archived this file there. Returns a
    conflict description, or `None` when: no remote is configured, the remote cannot
    be reached (network/auth unavailable — the check degrades to a no-op rather than
    blocking the move), the repository is in a detached-HEAD state, no conflict was
    found, or the file on `origin` is the last version of the destination that this
    checkout's own history holds (a Plan that this checkout archived, reopened with
    `reopen-plan`, and now closes again). A destination that the history never held, or
    whose content on `origin` differs from the history's, is another session's archive.
    """
    import git.exc

    if not repo.remotes:
        return None
    try:
        remote = repo.remote("origin")
    except ValueError:
        return None

    try:
        remote.fetch()
    except git.exc.GitCommandError:
        return None

    try:
        branch = repo.active_branch.name
    except TypeError:
        return None

    if repo.working_tree_dir is None:
        return None  # bare repository — no working tree to relativize against

    tracking_ref = f"{remote.name}/{branch}"
    try:
        rel_path = destination_abs.relative_to(
            Path(repo.working_tree_dir).resolve()
        ).as_posix()
    except ValueError:
        return None

    try:
        origin_blob = repo.git.rev_parse(f"{tracking_ref}:{rel_path}")
    except git.exc.GitCommandError:
        return None
    if _last_archived_blob(repo, rel_path) == origin_blob:
        return None

    return (
        f"destination already exists on {tracking_ref}: {rel_path} — another "
        "session may have already archived this file; fetch and reconcile before "
        "retrying"
    )


def _auto_commit(
    repo: git.Repo,
    source_abs: Path,
    kind: str,
    exc_class: type[Exception],
    *,
    stage_only: bool = False,
) -> str | None:
    """Stage and commit `source_abs` so the subsequent move never runs against an
    uncommitted file. Returns an error string on failure, or `None` on success.

    Runs the real `git add`/`git commit` commands (not GitPython's index API)
    so any configured pre-commit hooks still apply — this must not become a
    silent way to bypass them. The commit is limited to `source_abs` by pathspec:
    changes the caller had already staged for other paths stay staged and out of
    this commit. With `stage_only`, only `git add` runs: the file is left staged
    for the caller's next commit (hooks run then).
    """
    message = f"chore: auto-commit {kind} before archival move ({source_abs.name})"
    try:
        _run_with_lock_retry(lambda: repo.git.add(str(source_abs)))
        if not stage_only:
            _run_with_lock_retry(
                lambda: repo.git.commit("-m", message, "--", str(source_abs))
            )
    except exc_class as e:
        return f"auto-commit failed: {e}"
    return None


def move_to_done(
    source: Path, *, kind: str = "workitem", stage_only: bool = False
) -> MoveResult:
    """Move `source` into its sibling `done/` directory as a Git rename.

    Refuses (returns a failure `MoveResult`, performs no move) when the source is
    missing, the destination already exists, the destination's `done/` directory
    does not exist, the source is outside a Git repository, or the destination
    already exists on `origin`'s remote-tracking branch (see
    `_find_remote_conflict`).

    If `source` has uncommitted local changes (untracked, staged, or modified
    since its last commit), it is staged and committed automatically before the
    move proceeds — there is no bypass flag; auto-commit replaces the previous
    refuse-and-hint behavior entirely. `kind` (e.g. `"issue"`, `"plan"`,
    `"implementation procedure"`) only labels the auto-commit message; pass it
    from the calling subcommand for a clearer commit history. With `stage_only`,
    the uncommitted source is staged but not committed (see `_auto_commit`).
    """
    if not source.is_file():
        return MoveResult(success=False, error=f"source file not found: {source}")

    destination = source.parent / "done" / source.name
    if destination.exists():
        return MoveResult(
            success=False, error=f"destination already exists: {destination}"
        )
    if not destination.parent.is_dir():
        return MoveResult(
            success=False,
            error=f"archive directory does not exist: {destination.parent}",
        )

    try:
        import git  # lazy import keeps startup fast when gitpython is unused
        import git.exc
    except ImportError:
        return MoveResult(success=False, error="GitPython is not installed")

    source_abs = source.resolve()
    destination_abs = destination.resolve()

    try:
        repo = git.Repo(source_abs.parent, search_parent_directories=True)
    except git.exc.InvalidGitRepositoryError:
        return MoveResult(success=False, error=f"not inside a git repository: {source}")

    try:
        status = _run_with_lock_retry(
            lambda: repo.git.status("--porcelain", str(source_abs))
        )
    except git.exc.GitCommandError as e:
        return MoveResult(success=False, error=f"git status failed: {e}")

    if status.strip():
        commit_error = _auto_commit(
            repo, source_abs, kind, git.exc.GitCommandError, stage_only=stage_only
        )
        if commit_error:
            return MoveResult(success=False, error=commit_error)

    conflict = _find_remote_conflict(repo, destination_abs)
    if conflict:
        return MoveResult(success=False, error=conflict)

    try:
        _run_with_lock_retry(lambda: repo.git.mv(str(source_abs), str(destination_abs)))
    except git.exc.GitCommandError as e:
        return MoveResult(success=False, error=f"git mv failed: {e}")

    return MoveResult(success=True, destination=destination)


def move_from_done(source: Path) -> MoveResult:
    """Move an archived Plan from `plans/done/` back to `plans/` as a Git rename.

    The inverse of `move_to_done()` for the one case the workflow needs it: a Plan that
    must be amended (`tools/amend_plan.py` refuses an archived Plan). Refuses when the
    source is missing or is not directly under a `done/` directory, when the destination
    already exists, or when the source is outside a Git repository. Nothing is committed;
    the rename is staged, and `close-plan` archives the Plan again when the work is done.
    """
    if not source.is_file():
        return MoveResult(success=False, error=f"source file not found: {source}")
    if source.resolve().parent.name != "done":
        return MoveResult(
            success=False, error=f"not an archived file (no done/ parent): {source}"
        )

    destination = source.resolve().parent.parent / source.name
    if destination.exists():
        return MoveResult(
            success=False, error=f"destination already exists: {destination}"
        )

    try:
        import git
        import git.exc
    except ImportError:
        return MoveResult(success=False, error="GitPython is not installed")

    try:
        repo = git.Repo(source.resolve().parent, search_parent_directories=True)
    except git.exc.InvalidGitRepositoryError:
        return MoveResult(success=False, error=f"not inside a git repository: {source}")

    try:
        _run_with_lock_retry(
            lambda: repo.git.mv(str(source.resolve()), str(destination))
        )
    except git.exc.GitCommandError as e:
        return MoveResult(success=False, error=f"git mv failed: {e}")

    return MoveResult(success=True, destination=destination)


def _find_implementation_dir(path: Path) -> Path:
    """Return the implementations/ directory containing `path`."""
    resolved = path.resolve()
    for parent in resolved.parents:
        if parent.name == "implementations":
            return parent
    raise ValueError(f"no 'implementations' ancestor found for {resolved}")


def _find_plan_dir(path: Path) -> Path:
    """Return the plans/ directory containing `path`."""
    resolved = path.resolve()
    for parent in resolved.parents:
        if parent.name == "plans":
            return parent
    raise ValueError(f"no 'plans' ancestor found for {resolved}")


def _report_move_result(
    source: Path, result: MoveResult, extra_note: str | None = None
) -> int:
    """Print the ERROR/OK message for a `move_to_done()` result and return the
    process exit code. Shared by all three `close-*` subcommands."""
    if not result.success:
        print(f"ERROR: {result.error}", file=sys.stderr)
        return 1
    message = f"OK: moved {source} -> {result.destination}"
    if extra_note:
        message += f" ({extra_note})"
    print(message)
    return 0


def _find_unfrozen_plans(issue: Path) -> list[tuple[Path, str]]:
    """Return `(plan_path, freeze_status)` for each non-`Frozen` Plan of `issue`.

    Only `plans/*.md` (not `plans/done/`) is searched, for a Plan whose
    `- **Source issue**: {stage_dir}/{filename}` line names `issue`, matching the
    content-based lookup in `skills/issue-to-plan/workflow.md` Step 1b. A Plan whose
    Freeze status line is missing is reported as `"missing"`.
    """
    plans_dir = issue.resolve().parent.parent / "plans"
    if not plans_dir.is_dir():
        return []
    marker = f"- **Source issue**: {issue.resolve().parent.name}/{issue.name}"
    unfrozen: list[tuple[Path, str]] = []
    for plan in sorted(plans_dir.glob("*.md")):
        content = plan.read_text(encoding="utf-8")
        if marker not in content.splitlines():
            continue
        status = freeze_status(content) or "missing"
        if status != "Frozen":
            unfrozen.append((plan, status))
    return unfrozen


def cmd_close_issue(args: argparse.Namespace) -> int:
    """Move an `issues/*.md` file to `issues/done/`.

    Refuses when a Plan in `plans/` for this issue is not `Frozen`, unless both
    `--force` and `--reason` are supplied.
    """
    if args.force and not args.reason:
        print("ERROR: --force requires --reason", file=sys.stderr)
        return 1

    source = Path(args.issue_path)
    unfrozen = _find_unfrozen_plans(source) if source.is_file() else []
    if unfrozen and not args.force:
        described = "; ".join(f"{plan} (Freeze status: {st})" for plan, st in unfrozen)
        print(
            f"ERROR: blocked by non-Frozen Plan(s): {described}. "
            "Re-run issue-to-plan Step 8 until the Plan is Frozen.",
            file=sys.stderr,
        )
        return 1

    result = move_to_done(source, kind="issue", stage_only=not args.commit)
    extra_note = (
        f"forced past non-Frozen Plan; reason: {args.reason}" if unfrozen else None
    )
    return _report_move_result(source, result, extra_note)


def _unrecorded_procedures(plan: Path) -> list[Path]:
    """Procedures naming `plan` while its Work Items Created table holds only placeholders."""
    root = _find_plan_dir(plan).parent
    try:
        if not only_placeholder_rows(plan.read_text(encoding="utf-8")):
            return []
    except (OSError, WorkItemsError):
        return []
    return find_procedures(plan.resolve(), root, True)


def _unfinished_direct_rows(plan: Path) -> list[dict[str, str]]:
    """Execution Status rows of a `direct` route Plan that are not finished.

    A direct Plan has no procedure whose archiving would finish its rows, so the Plan's own
    table must hold only terminal or `Superseded` statuses when it is archived.
    """
    try:
        text = plan.read_text(encoding="utf-8")
    except OSError:
        return []
    if not is_direct(text):
        return []
    finished = TERMINAL_STATUSES | {SUPERSEDED_STATUS}
    rows = parse_execution_status_rows(text) or []
    return [row for row in rows if row.get("Status", "").strip() not in finished]


def cmd_close_plan(args: argparse.Namespace) -> int:
    """Move a `plans/*.md` file to `plans/done/`.

    Refuses when the Plan's Work Items Created table holds only the placeholder row
    while a procedure names the Plan, or when a `direct` route Plan has an unfinished
    Execution Status row, unless both `--force` and `--reason` are supplied.
    """
    if args.force and not args.reason:
        print("ERROR: --force requires --reason", file=sys.stderr)
        return 1

    source = Path(args.plan_path)
    unrecorded = _unrecorded_procedures(source) if source.is_file() else []
    unfinished = _unfinished_direct_rows(source)
    if unfinished and not args.force:
        print(
            f"ERROR: direct route Plan has unfinished rows: {describe_rows(unfinished)}",
            file=sys.stderr,
        )
        return 1
    if unrecorded and not args.force:
        described = ", ".join(p.name for p in unrecorded)
        print(
            f"ERROR: blocked by unrecorded procedures: {described}. "
            "Run tools/append_plan_work_items.py first.",
            file=sys.stderr,
        )
        return 1

    result = move_to_done(source, kind="plan", stage_only=not args.commit)
    extra_note = (
        f"forced past unrecorded procedures; reason: {args.reason}"
        if unrecorded
        else None
    )
    return _report_move_result(source, result, extra_note)


def cmd_reopen_plan(args: argparse.Namespace) -> int:
    """Move a `plans/done/*.md` file back to `plans/` so it can be amended."""
    source = Path(args.plan_path)
    result = move_from_done(source)
    if not result.success:
        print(f"ERROR: {result.error}", file=sys.stderr)
        return 1
    print(
        f"OK: reopened {source} -> {result.destination} (staged, not committed); "
        "amend it with tools/amend_plan.py, then archive it again with close-plan"
    )
    return 0


def cmd_close_implementation(args: argparse.Namespace) -> int:
    """Move an `implementations/*.md` file to `implementations/done/`.

    Refuses when the file's Execution Status table has any `Pending` row, unless both
    `--force` and `--reason` are supplied. `--superseded --reason` first marks every
    unfinished row `Superseded` (the procedure will not be implemented), then archives.
    """
    if args.force and not args.reason:
        print("ERROR: --force requires --reason", file=sys.stderr)
        return 1

    source = Path(args.implementation_path)
    if not source.is_file():
        print(f"ERROR: source file not found: {source}", file=sys.stderr)
        return 1

    if args.superseded and not supersede_procedure(source, args.reason):
        return 1

    rows = parse_execution_status_rows(source.read_text(encoding="utf-8"))
    if rows is None:
        print(
            f"ERROR: '{EXECUTION_STATUS_HEADING}' table missing or malformed "
            f"(no 'Status' column) in {source}",
            file=sys.stderr,
        )
        return 1

    unfinished = unfinished_rows(rows)
    overridden = bool(args.force and args.reason)
    if unfinished and not overridden:
        print(
            "ERROR: blocked by unfinished (Pending, In Progress, or Blocked) "
            f"Execution Status row(s): {describe_rows(unfinished)}",
            file=sys.stderr,
        )
        return 1

    result = move_to_done(
        source, kind="implementation procedure", stage_only=not args.commit
    )
    extra_note = (
        f"forced past unfinished row(s); reason: {args.reason}" if unfinished else None
    )
    return _report_move_result(source, result, extra_note)


def _update_rows(
    args: argparse.Namespace,
    label: str,
    steps: tuple[str, ...] | None = None,
    description: str | None = None,
) -> int:
    """Apply one Execution Status update to a work item through the shared engine."""
    source = Path(args.path)
    if not source.is_file():
        print(f"ERROR: source file not found: {source}", file=sys.stderr)
        return 1
    completed = args.completed
    if completed is None and args.status == COMPLETED_STATUS:
        completed = args.date
    try:
        update_status_table(
            source,
            status=args.status,
            steps=steps,
            description=description,
            started=args.started,
            started_if_empty=args.date,
            completed=completed,
            notes_append=args.notes,
            notes_set=dict(args.note) or None,
            dry_run=args.dry_run,
        )
    except StatusUpdateError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.dry_run:
        return 0
    extras = [
        f"{name} set: '{value}'"
        for name, value in (("Started", args.started), ("Completed", completed))
        if value is not None
    ]
    if args.notes is not None:
        extras.append(f"Notes appended: '{args.notes}'")
    if args.note:
        extras.append("Notes set for step(s) " + ",".join(str(n) for n, _ in args.note))
    sep = "; " if steps is not None or description is not None else " "
    print(
        f"OK: updated {label} to '{args.status}' in {source}"
        + "".join(sep + x for x in extras)
    )
    return 0


def cmd_set_status(args):
    """Set the same status on all rows of the Execution Status table."""
    return _update_rows(args, "all rows")


def cmd_set_step_status(args):
    """Update the rows that a step list or a description selects."""
    if args.step is None and args.description is None:
        print("ERROR: --step or --description is required", file=sys.stderr)
        return 1
    if args.step is not None and args.description is not None:
        print("ERROR: --step and --description are mutually exclusive", file=sys.stderr)
        return 1
    if args.step is not None:
        label = "Step=" + ",".join(str(n) for n in args.step)
    else:
        label = f"'{args.description}'"
    return _update_rows(args, label, args.step, args.description)


def _get_workitem_files(kind):
    """Get list of workitem files for the given kind (excluding done/)."""
    if kind == "implementation-procedure":
        base = Path("implementations")
    else:
        base = Path("plans")
    if not base.exists():
        return []
    return sorted(base.glob("*.md"))


def _get_status_from_file(path):
    """Extract status from Execution Status table of a workitem file."""
    return status_summary(path.read_text(encoding="utf-8"))


def cmd_detect_stale(args):
    """Detect stale in-progress or pending workitems."""
    days = args.days
    threshold = __import__("datetime").datetime.now() - __import__(
        "datetime"
    ).timedelta(days=days)
    stale_items = []

    for kind in ["implementation-procedure", "plan"]:
        for fpath in _get_workitem_files(kind):
            mtime = __import__("os").stat(str(fpath)).st_mtime
            if __import__("datetime").datetime.fromtimestamp(mtime) < threshold:
                status = _get_status_from_file(fpath)
                if status and ("In Progress" in status or "Pending" in status):
                    stale_items.append((fpath, status, kind))

    if not stale_items:
        print(f"No stale items found (threshold: {days} days)")
        return 0

    print(f"Found {len(stale_items)} stale item(s) (threshold: {days} days):")
    for fpath, status, kind in stale_items:
        print(f"  [{kind}] {fpath}: {status}")
    return 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.subcommand == "close-issue":
        return cmd_close_issue(args)
    elif args.subcommand == "close-plan":
        return cmd_close_plan(args)
    elif args.subcommand == "reopen-plan":
        return cmd_reopen_plan(args)
    elif args.subcommand == "close-implementation":
        return cmd_close_implementation(args)
    elif args.subcommand == "set-status":
        return cmd_set_status(args)
    elif args.subcommand == "set-step-status":
        return cmd_set_step_status(args)
    elif args.subcommand == "detect-stale":
        return cmd_detect_stale(args)
    elif args.subcommand == "detect-unexecuted-archive":
        return cmd_detect_unexecuted_archive(args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
