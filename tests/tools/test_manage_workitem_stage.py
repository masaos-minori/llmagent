"""tests/tools/test_manage_workitem_stage.py
Tests for tools/manage_workitem_stage.py.
"""

from __future__ import annotations

import argparse
import os
import subprocess
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path

import git
import git.exc
import pytest

from tools._workitem_status_table import parse_execution_status_table
from tools.manage_workitem_stage import _find_remote_conflict as find_remote_conflict
from tools.manage_workitem_stage import _run_with_lock_retry as run_with_lock_retry
from tools.manage_workitem_stage import (
    build_parser,
    cmd_close_implementation,
    cmd_close_issue,
    cmd_close_plan,
    cmd_reopen_plan,
    cmd_set_status,
    cmd_set_step_status,
    move_from_done,
    move_to_done,
    parse_execution_status_rows,
)
from tools.manage_workitem_stage import main as manage_main

# Well-formed `### Execution Status` table matching
# `templates/execution-status.md`'s column structure, with one `Pending` row.
EXECUTION_STATUS_PENDING = """# Fixture implementation procedure

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Do the thing | Pending | — | — | |
"""

# Same table structure, all rows `Completed` — no block expected.
EXECUTION_STATUS_COMPLETED = """# Fixture implementation procedure

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Do the thing | Completed | 20260101-000000 | 20260101-000100 | |
"""

# Same heading and row structure, but the `Status` column has been renamed —
# a template drift that must not silently disable the Pending-row block.
EXECUTION_STATUS_RENAMED_STATUS_COLUMN = """# Fixture implementation procedure

## Execution Status

### Execution Status
| Step | Description | State | Started | Completed | Notes |
|------|-------------|-------|---------|-----------|-------|
| 1 | Do the thing | Pending | — | — | |
"""

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def temp_git_repo(tmp_path: Path) -> Path:
    """Build a temporary `git init`'d repository with workflow-stage trees.

    Pre-creates `issues/done/`, `plans/done/`, and `implementations/done/` on
    disk (mirroring the real repository's layout) — `git mv` refuses to move a
    file into a destination directory that does not already exist on disk, so
    a fixture without these would make every success-path move fail.
    """
    for stage in ("issues", "plans", "implementations"):
        (tmp_path / stage / "done").mkdir(parents=True)

    repo = git.Repo.init(tmp_path)
    with repo.config_writer() as writer:
        writer.set_value("user", "name", "Test User")
        writer.set_value("user", "email", "test@example.com")

    keep = tmp_path / ".gitkeep"
    keep.write_text("", encoding="utf-8")
    repo.index.add([str(keep)])
    repo.index.commit("initial commit")
    return tmp_path


def _commit_file(repo: git.Repo, path: Path, content: str) -> None:
    """Write `content` to `path` and commit it, so it starts with no local diff.

    Used by the success-path fixtures below; see the "uncommitted changes"
    tests further down for the refusal paths this deliberately avoids here.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    repo.index.add([str(path)])
    repo.index.commit(f"add {path.name}")


def _recent_archive_date() -> str:
    """A committer date inside the default 7-day window (now - 1 day).

    Uses a fixed non-UTC offset so ``git`` emits ``%cI`` as ``+HH:MM`` rather
    than ``Z``; the detector keys on that textual form.
    """
    nine = timezone(timedelta(hours=9))
    return (datetime.now(nine) - timedelta(days=1)).replace(microsecond=0).isoformat()


def _old_archive_date() -> str:
    """A committer date outside any reasonable window (now - 30 days)."""
    nine = timezone(timedelta(hours=9))
    return (datetime.now(nine) - timedelta(days=30)).replace(microsecond=0).isoformat()


def _place_done_file(
    repo: git.Repo,
    rel_path: str,
    content: str,
    commit_date_str: str,
) -> None:
    """Write `content` under `rel_path` (e.g. ``implementations/<name>.md``),
    commit it under ``implementations/``, then ``git mv`` it into
    ``implementations/done/`` and commit the rename with a controlled committer
    date.

    The detector keys on the first commit that adds a file at its
    ``implementations/done/`` path, so the archive date is driven by the
    ``GIT_COMMITTER_DATE`` of that final commit, not the filesystem mtime.
    ``git mv`` only stages the move; the subsequent ``git commit`` records it.
    """
    root = Path(repo.git.rev_parse("--show-toplevel"))
    impl_path = root / rel_path
    impl_path.parent.mkdir(parents=True, exist_ok=True)
    impl_path.write_text(content, encoding="utf-8")
    repo.index.add([str(impl_path)])
    repo.index.commit(f"add {rel_path}")

    done_path = root / "implementations" / "done" / Path(rel_path).name
    dated_env = {
        **os.environ,
        "GIT_AUTHOR_DATE": commit_date_str,
        "GIT_COMMITTER_DATE": commit_date_str,
    }
    subprocess.run(
        ["git", "mv", str(impl_path), str(done_path)],
        cwd=str(root),
        check=True,
    )
    subprocess.run(
        ["git", "commit", "-m", f"archive {rel_path}"],
        cwd=str(root),
        check=True,
        env=dated_env,
    )


SIMPLE_MOVE_CASES: list[tuple[str, str, Callable[[argparse.Namespace], int]]] = [
    ("close-issue", "issues", cmd_close_issue),
    ("close-plan", "plans", cmd_close_plan),
]
SIMPLE_MOVE_IDS = [case[0] for case in SIMPLE_MOVE_CASES]

# `move_to_done()`'s `kind` label for each subcommand's auto-commit message.
SUBCOMMAND_TO_KIND = {"close-issue": "issue", "close-plan": "plan"}


# ---------------------------------------------------------------------------
# close-issue / close-plan: success path (REQ-001, REQ-002, REQ-005,
# REQ-006; AC-1)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("subcommand", "stage_dir", "cmd_func"), SIMPLE_MOVE_CASES, ids=SIMPLE_MOVE_IDS
)
def test_simple_move_success(
    temp_git_repo: Path,
    capsys: pytest.CaptureFixture[str],
    subcommand: str,
    stage_dir: str,
    cmd_func: Callable[[argparse.Namespace], int],
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / stage_dir / "20260101_fixture.md"
    content = "# Fixture\n\nSome content.\n"
    _commit_file(repo, source, content)
    content_before = source.read_bytes()

    args = build_parser().parse_args([subcommand, str(source)])
    exit_code = cmd_func(args)

    destination = temp_git_repo / stage_dir / "done" / "20260101_fixture.md"
    assert exit_code == 0
    assert not source.exists()
    assert destination.exists()
    # REQ-005: the tool must not rewrite file content during the move.
    assert destination.read_bytes() == content_before

    # AC-1: git records the move as a rename, not a delete+add.
    status = repo.git.status("--porcelain")
    assert "R  " in status
    assert source.relative_to(temp_git_repo).as_posix() in status
    assert destination.relative_to(temp_git_repo).as_posix() in status

    # REQ-006: the printed result includes the resulting path.
    captured = capsys.readouterr()
    assert str(destination) in captured.out


# ---------------------------------------------------------------------------
# close-issue / close-plan: refusal paths (REQ-001, REQ-002)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("subcommand", "stage_dir", "cmd_func"), SIMPLE_MOVE_CASES, ids=SIMPLE_MOVE_IDS
)
def test_simple_move_missing_source_refuses(
    temp_git_repo: Path,
    capsys: pytest.CaptureFixture[str],
    subcommand: str,
    stage_dir: str,
    cmd_func: Callable[[argparse.Namespace], int],
) -> None:
    source = temp_git_repo / stage_dir / "does_not_exist.md"

    args = build_parser().parse_args([subcommand, str(source)])
    exit_code = cmd_func(args)

    assert exit_code == 1
    assert not (temp_git_repo / stage_dir / "done" / "does_not_exist.md").exists()

    # REQ-006: the printed result reflects the failure exit code.
    captured = capsys.readouterr()
    assert "ERROR" in captured.err
    assert str(source) in captured.err


@pytest.mark.parametrize(
    ("subcommand", "stage_dir", "cmd_func"), SIMPLE_MOVE_CASES, ids=SIMPLE_MOVE_IDS
)
def test_simple_move_existing_destination_refuses(
    temp_git_repo: Path,
    subcommand: str,
    stage_dir: str,
    cmd_func: Callable[[argparse.Namespace], int],
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / stage_dir / "20260102_dup.md"
    _commit_file(repo, source, "content\n")

    destination = temp_git_repo / stage_dir / "done" / "20260102_dup.md"
    destination.write_text("already there\n", encoding="utf-8")

    args = build_parser().parse_args([subcommand, str(source)])
    exit_code = cmd_func(args)

    assert exit_code == 1
    assert source.exists()
    assert destination.read_text(encoding="utf-8") == "already there\n"


# ---------------------------------------------------------------------------
# close-issue / close-plan: uncommitted-changes handling (stage by default, --commit)
# ---------------------------------------------------------------------------


def _dirty_untracked(repo: git.Repo, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("untracked content\n", encoding="utf-8")


def _dirty_staged(repo: git.Repo, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("staged content\n", encoding="utf-8")
    repo.index.add([str(path)])


def _dirty_modified_after_commit(repo: git.Repo, path: Path) -> None:
    _commit_file(repo, path, "original content\n")
    path.write_text("modified content\n", encoding="utf-8")


UNCOMMITTED_CASES: list[tuple[str, Callable[[git.Repo, Path], None]]] = [
    ("untracked", _dirty_untracked),
    ("staged", _dirty_staged),
    ("modified-after-commit", _dirty_modified_after_commit),
]
UNCOMMITTED_IDS = [case[0] for case in UNCOMMITTED_CASES]


@pytest.mark.parametrize(
    ("subcommand", "stage_dir", "cmd_func"), SIMPLE_MOVE_CASES, ids=SIMPLE_MOVE_IDS
)
@pytest.mark.parametrize(
    ("change_kind", "make_dirty"), UNCOMMITTED_CASES, ids=UNCOMMITTED_IDS
)
def test_simple_move_autocommits_uncommitted_source(
    temp_git_repo: Path,
    capsys: pytest.CaptureFixture[str],
    change_kind: str,
    make_dirty: Callable[[git.Repo, Path], None],
    subcommand: str,
    stage_dir: str,
    cmd_func: Callable[[argparse.Namespace], int],
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / stage_dir / "20260107_dirty.md"
    make_dirty(repo, source)

    args = build_parser().parse_args([subcommand, str(source), "--commit"])
    exit_code = cmd_func(args)

    destination = temp_git_repo / stage_dir / "done" / "20260107_dirty.md"
    assert exit_code == 0
    assert not source.exists()
    assert destination.exists()

    # The uncommitted change was auto-committed (with the kind-labeled message)
    # before the move — the rename itself lands staged-but-uncommitted, same as
    # test_simple_move_success's already-clean case.
    kind = SUBCOMMAND_TO_KIND[subcommand]
    auto_commit_subject = repo.git.log("-1", "--format=%s")
    assert auto_commit_subject == (
        f"chore: auto-commit {kind} before archival move (20260107_dirty.md)"
    )
    status = repo.git.status("--porcelain")
    assert "R  " in status

    captured = capsys.readouterr()
    assert str(destination) in captured.out


@pytest.mark.parametrize(
    ("subcommand", "stage_dir", "cmd_func"), SIMPLE_MOVE_CASES, ids=SIMPLE_MOVE_IDS
)
@pytest.mark.parametrize(
    ("change_kind", "make_dirty"), UNCOMMITTED_CASES, ids=UNCOMMITTED_IDS
)
def test_stage_only_moves_without_creating_a_commit(
    temp_git_repo: Path,
    change_kind: str,
    make_dirty: Callable[[git.Repo, Path], None],
    subcommand: str,
    stage_dir: str,
    cmd_func: Callable[[argparse.Namespace], int],
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / stage_dir / "20260107_dirty.md"
    make_dirty(repo, source)
    head_before = repo.head.commit.hexsha

    args = build_parser().parse_args([subcommand, str(source), "--stage-only"])
    exit_code = cmd_func(args)

    destination = temp_git_repo / stage_dir / "done" / "20260107_dirty.md"
    assert exit_code == 0
    assert not source.exists()
    assert destination.exists()
    assert repo.head.commit.hexsha == head_before
    assert destination.read_text(encoding="utf-8").endswith("content\n")
    assert str(destination.relative_to(temp_git_repo)) in repo.git.diff(
        "--cached", "--name-only"
    )


@pytest.mark.parametrize(
    ("subcommand", "stage_dir", "cmd_func"), SIMPLE_MOVE_CASES, ids=SIMPLE_MOVE_IDS
)
def test_simple_move_ignores_unrelated_uncommitted_file(
    temp_git_repo: Path,
    subcommand: str,
    stage_dir: str,
    cmd_func: Callable[[argparse.Namespace], int],
) -> None:
    """An uncommitted change to a *different* file must not block the move —
    the uncommitted-changes check is scoped to the source path alone."""
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / stage_dir / "20260108_clean.md"
    _commit_file(repo, source, "clean content\n")

    unrelated = temp_git_repo / stage_dir / "20260108_unrelated.md"
    _commit_file(repo, unrelated, "will be dirtied\n")
    unrelated.write_text("dirtied\n", encoding="utf-8")

    args = build_parser().parse_args([subcommand, str(source)])
    exit_code = cmd_func(args)

    destination = temp_git_repo / stage_dir / "done" / "20260108_clean.md"
    assert exit_code == 0
    assert not source.exists()
    assert destination.exists()


@pytest.mark.parametrize(
    ("subcommand", "stage_dir", "cmd_func"), SIMPLE_MOVE_CASES, ids=SIMPLE_MOVE_IDS
)
def test_commit_does_not_sweep_other_staged_changes(
    temp_git_repo: Path,
    subcommand: str,
    stage_dir: str,
    cmd_func: Callable[[argparse.Namespace], int],
) -> None:
    """The auto-commit that precedes an archival move must contain only the source file.

    `move_to_done()` stages the source with `git add <path>`, but a plain
    `git commit -m` commits whatever the caller had *already* staged too. That swept
    five unrelated `issues/done/` deletions into one `chore:` auto-commit during the
    MCP-006 run. The commit is now pathspec-limited to the source, so pre-staged
    unrelated work stays staged and out of the auto-commit.
    """
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / stage_dir / "20260110_dirty.md"
    _dirty_staged(repo, source)

    unrelated = temp_git_repo / stage_dir / "20260110_unrelated.md"
    unrelated.parent.mkdir(parents=True, exist_ok=True)
    unrelated.write_text("staged unrelated work\n", encoding="utf-8")
    repo.index.add([str(unrelated)])

    args = build_parser().parse_args([subcommand, str(source), "--commit"])
    exit_code = cmd_func(args)

    destination = temp_git_repo / stage_dir / "done" / "20260110_dirty.md"
    assert exit_code == 0
    assert not source.exists()
    assert destination.exists()

    committed = repo.git.show("--name-only", "--format=", "HEAD").splitlines()
    assert committed == [f"{stage_dir}/20260110_dirty.md"]
    staged_after = repo.git.diff("--cached", "--name-only").splitlines()
    assert f"{stage_dir}/20260110_unrelated.md" in staged_after


# ---------------------------------------------------------------------------
# move_to_done: missing archive directory
# ---------------------------------------------------------------------------


def test_move_to_done_missing_archive_directory_refuses(tmp_path: Path) -> None:
    repo = git.Repo.init(tmp_path)
    with repo.config_writer() as writer:
        writer.set_value("user", "name", "Test User")
        writer.set_value("user", "email", "test@example.com")

    source = tmp_path / "plans" / "20260109_no_done_dir.md"
    source.parent.mkdir(parents=True)
    source.write_text("content\n", encoding="utf-8")
    repo.index.add([str(source)])
    repo.index.commit("add plan without a done/ directory")
    # plans/done/ is deliberately not created.

    result = move_to_done(source)

    assert result.success is False
    assert result.error is not None
    assert "archive directory does not exist" in result.error
    assert source.exists()


# ---------------------------------------------------------------------------
# _run_with_lock_retry: git index-lock contention
# ---------------------------------------------------------------------------


def _lock_contention_error() -> git.exc.GitCommandError:
    return git.exc.GitCommandError(
        ["git", "mv", "a", "b"],
        128,
        stderr="fatal: Unable to create '/repo/.git/index.lock': File exists.",
    )


def _unrelated_git_error() -> git.exc.GitCommandError:
    return git.exc.GitCommandError(
        ["git", "mv", "a", "b"], 128, stderr="fatal: bad object HEAD"
    )


@pytest.fixture(autouse=True)
def _no_retry_delay(monkeypatch: pytest.MonkeyPatch) -> None:
    """Zero out the retry delay for every test in this file — none of them
    depend on real elapsed time, and this keeps the suite fast."""
    import tools.manage_workitem_stage as workitem_stage_module

    monkeypatch.setattr(workitem_stage_module, "_LOCK_RETRY_DELAY_SECONDS", 0)


def test_run_with_lock_retry_succeeds_after_transient_contention() -> None:
    calls = {"n": 0}

    def flaky() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise _lock_contention_error()
        return "ok"

    assert run_with_lock_retry(flaky) == "ok"
    assert calls["n"] == 3


def test_run_with_lock_retry_exhausts_attempts_and_raises() -> None:
    import tools.manage_workitem_stage as workitem_stage_module

    calls = {"n": 0}

    def always_locked() -> str:
        calls["n"] += 1
        raise _lock_contention_error()

    with pytest.raises(git.exc.GitCommandError):
        run_with_lock_retry(always_locked)
    assert calls["n"] == workitem_stage_module._LOCK_RETRY_ATTEMPTS


def test_run_with_lock_retry_does_not_retry_unrelated_error() -> None:
    calls = {"n": 0}

    def unrelated_failure() -> str:
        calls["n"] += 1
        raise _unrelated_git_error()

    with pytest.raises(git.exc.GitCommandError):
        run_with_lock_retry(unrelated_failure)
    assert calls["n"] == 1


# ---------------------------------------------------------------------------
# _find_remote_conflict: no remote configured
# ---------------------------------------------------------------------------


def test_find_remote_conflict_no_remote_returns_none(temp_git_repo: Path) -> None:
    repo = git.Repo(temp_git_repo)
    destination = temp_git_repo / "plans" / "done" / "whatever.md"
    assert find_remote_conflict(repo, destination) is None


# ---------------------------------------------------------------------------
# _find_remote_conflict / close-plan: remote already has the destination
# (two sessions sharing one remote, no real network involved)
# ---------------------------------------------------------------------------


@pytest.fixture
def remote_conflict_repos(tmp_path: Path) -> tuple[Path, Path]:
    """A bare `origin` plus two clones (`session_a`, `session_b`) that both start
    from an identical initial commit containing the workflow-stage `done/`
    directories and one already-committed, already-pushed plan file.

    Simulates two concurrent sessions sharing one remote, to exercise
    `_find_remote_conflict`'s detection with no real network access (the
    "remote" is a local bare repository).
    """
    bare_path = tmp_path / "origin.git"
    git.Repo.init(str(bare_path), bare=True)

    seed_path = tmp_path / "seed"
    gitkeep_paths = []
    for stage in ("issues", "plans", "implementations"):
        done_dir = seed_path / stage / "done"
        done_dir.mkdir(parents=True)
        gitkeep = done_dir / ".gitkeep"
        gitkeep.write_text("", encoding="utf-8")
        gitkeep_paths.append(str(gitkeep))
    seed_repo = git.Repo.init(seed_path)
    with seed_repo.config_writer() as writer:
        writer.set_value("user", "name", "Test User")
        writer.set_value("user", "email", "test@example.com")
    # Git does not track empty directories — each done/.gitkeep must be
    # committed so `git clone` below actually recreates the done/ directory.
    seed_repo.index.add(gitkeep_paths)
    seed_repo.index.commit("initial commit")

    plan_path = seed_path / "plans" / "20260110_shared.md"
    plan_path.write_text("shared plan content\n", encoding="utf-8")
    seed_repo.index.add([str(plan_path)])
    seed_repo.index.commit("add shared plan")

    branch = seed_repo.active_branch.name
    seed_repo.create_remote("origin", str(bare_path))
    seed_repo.remote("origin").push(f"{branch}:{branch}")

    def _clone(name: str) -> Path:
        dest = tmp_path / name
        cloned = git.Repo.clone_from(str(bare_path), str(dest))
        with cloned.config_writer() as writer:
            writer.set_value("user", "name", "Test User")
            writer.set_value("user", "email", "test@example.com")
        return dest

    return _clone("session_a"), _clone("session_b")


def test_close_plan_detects_conflict_already_archived_on_remote(
    remote_conflict_repos: tuple[Path, Path],
) -> None:
    session_a, session_b = remote_conflict_repos
    plan_name = "20260110_shared.md"

    # session_b archives the shared plan and pushes first.
    session_b_repo = git.Repo(session_b)
    branch = session_b_repo.active_branch.name
    result_b = move_to_done(session_b / "plans" / plan_name)
    assert result_b.success
    session_b_repo.index.commit("archive shared plan (session_b)")
    session_b_repo.remote("origin").push(f"{branch}:{branch}")

    # session_a never fetched since cloning: its local plans/done/ does not
    # yet have the file, but origin now does.
    source_a = session_a / "plans" / plan_name
    destination_a = session_a / "plans" / "done" / plan_name
    assert source_a.exists()
    assert not destination_a.exists()

    result_a = move_to_done(source_a)

    assert result_a.success is False
    assert result_a.error is not None
    assert "already exists on origin/" in result_a.error
    assert source_a.exists()
    assert not destination_a.exists()


def test_close_plan_with_remote_configured_but_no_conflict_succeeds(
    remote_conflict_repos: tuple[Path, Path],
) -> None:
    session_a, _session_b = remote_conflict_repos
    plan_name = "20260110_shared.md"

    # No concurrent archival happened on the remote for this file — fetching
    # and checking must not false-positive block a normal move.
    result = move_to_done(session_a / "plans" / plan_name)

    assert result.success is True
    assert not (session_a / "plans" / plan_name).exists()
    assert (session_a / "plans" / "done" / plan_name).exists()


# ---------------------------------------------------------------------------
# close-implementation: success path with no Pending rows (third
# subcommand's success case, per the Plan's Goal)
# ---------------------------------------------------------------------------


def test_close_implementation_success_without_pending_rows(
    temp_git_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / "implementations" / "20260103_completed.md"
    _commit_file(repo, source, EXECUTION_STATUS_COMPLETED)
    content_before = source.read_bytes()

    args = build_parser().parse_args(["close-implementation", str(source)])
    exit_code = cmd_close_implementation(args)

    destination = temp_git_repo / "implementations" / "done" / "20260103_completed.md"
    assert exit_code == 0
    assert not source.exists()
    assert destination.exists()
    assert destination.read_bytes() == content_before

    status = repo.git.status("--porcelain")
    assert "R  " in status

    captured = capsys.readouterr()
    assert str(destination) in captured.out


# ---------------------------------------------------------------------------
# close-implementation: blocked-Pending case (REQ-003; AC-2)
# ---------------------------------------------------------------------------


def test_close_implementation_pending_row_blocks_move(temp_git_repo: Path) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / "implementations" / "20260104_pending.md"
    _commit_file(repo, source, EXECUTION_STATUS_PENDING)
    content_before = source.read_bytes()

    args = build_parser().parse_args(["close-implementation", str(source)])
    exit_code = cmd_close_implementation(args)

    assert exit_code == 1
    assert source.exists()
    # File was not moved, and its content is untouched.
    assert source.read_bytes() == content_before
    destination = temp_git_repo / "implementations" / "done" / "20260104_pending.md"
    assert not destination.exists()


def test_close_implementation_pending_row_error_names_step(
    temp_git_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / "implementations" / "20260105_pending.md"
    _commit_file(repo, source, EXECUTION_STATUS_PENDING)

    args = build_parser().parse_args(["close-implementation", str(source)])
    exit_code = cmd_close_implementation(args)

    assert exit_code == 1
    captured = capsys.readouterr()
    # The blocking row's Step/Description are named in the result.
    assert "Step 1" in captured.err
    assert "Do the thing" in captured.err


# ---------------------------------------------------------------------------
# close-implementation: forced override (REQ-004, REQ-005, REQ-006; AC-3)
# ---------------------------------------------------------------------------


def test_close_implementation_force_and_reason_overrides_pending_block(
    temp_git_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / "implementations" / "20260106_forced.md"
    _commit_file(repo, source, EXECUTION_STATUS_PENDING)
    content_before = source.read_bytes()

    args = build_parser().parse_args(
        [
            "close-implementation",
            str(source),
            "--force",
            "--reason",
            "test override",
        ]
    )
    exit_code = cmd_close_implementation(args)

    destination = temp_git_repo / "implementations" / "done" / "20260106_forced.md"
    assert exit_code == 0
    assert not source.exists()
    assert destination.exists()
    # REQ-005: content is byte-for-byte identical after the forced move.
    assert destination.read_bytes() == content_before

    # AC-3 / REQ-006: printed result includes both the resulting path and
    # the supplied reason string.
    captured = capsys.readouterr()
    assert str(destination) in captured.out
    assert "test override" in captured.out


# ---------------------------------------------------------------------------
# close-implementation: renamed/missing `Status` column must error, not
# silently skip the Pending-row block
# ---------------------------------------------------------------------------


def test_close_implementation_renamed_status_column_errors_instead_of_silently_passing(
    temp_git_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / "implementations" / "20260111_renamed_column.md"
    _commit_file(repo, source, EXECUTION_STATUS_RENAMED_STATUS_COLUMN)

    args = build_parser().parse_args(["close-implementation", str(source)])
    exit_code = cmd_close_implementation(args)

    assert exit_code == 1
    assert source.exists()
    destination = (
        temp_git_repo / "implementations" / "done" / "20260111_renamed_column.md"
    )
    assert not destination.exists()

    captured = capsys.readouterr()
    assert "Status" in captured.err
    assert "missing or malformed" in captured.err


# ---------------------------------------------------------------------------
# set-status / set-step-status: Execution Status table mutation.
#
# test_set_step_status_preserves_header_row is a regression test for a bug
# found while adding --started/--completed: update_execution_status()'s
# table-rebuild loop classified the header row itself as a data row (same
# cell count as the header) before the separator row had been seen, so it was
# silently dropped from the rewritten file on every set-status/set-step-status
# call.
# ---------------------------------------------------------------------------

EXECUTION_STATUS_TWO_ROWS = """# Fixture implementation procedure

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | First step | Pending | — | — | |
| 2 | Second step | Pending | — | — | |
"""


def test_set_step_status_preserves_header_row(tmp_path: Path) -> None:
    source = tmp_path / "impl.md"
    source.write_text(EXECUTION_STATUS_TWO_ROWS, encoding="utf-8")

    args = build_parser().parse_args(
        [
            "set-step-status",
            "implementation-procedure",
            str(source),
            "--step",
            "1",
            "In Progress",
        ]
    )
    exit_code = cmd_set_step_status(args)

    assert exit_code == 0
    _, header, rows = parse_execution_status_table(source.read_text(encoding="utf-8"))
    assert header == ["Step", "Description", "Status", "Started", "Completed", "Notes"]
    assert rows is not None and len(rows) == 2
    assert rows[0][2] == "In Progress"
    assert rows[1][2] == "Pending"  # untouched row unaffected


def test_set_step_status_sets_started_and_completed(tmp_path: Path) -> None:
    source = tmp_path / "impl.md"
    source.write_text(EXECUTION_STATUS_TWO_ROWS, encoding="utf-8")

    args = build_parser().parse_args(
        [
            "set-step-status",
            "implementation-procedure",
            str(source),
            "--step",
            "1",
            "Completed",
            "--started",
            "20260913-090000",
            "--completed",
            "20260913-091500",
        ]
    )
    exit_code = cmd_set_step_status(args)

    assert exit_code == 0
    _, header, rows = parse_execution_status_table(source.read_text(encoding="utf-8"))
    assert header is not None and rows is not None
    row = rows[0]
    assert row[header.index("Started")] == "20260913-090000"
    assert row[header.index("Completed")] == "20260913-091500"
    # the untouched row keeps its original placeholder value
    assert rows[1][header.index("Started")] == "—"


def test_set_step_status_by_description_match(tmp_path: Path) -> None:
    source = tmp_path / "impl.md"
    source.write_text(EXECUTION_STATUS_TWO_ROWS, encoding="utf-8")

    args = build_parser().parse_args(
        [
            "set-step-status",
            "implementation-procedure",
            str(source),
            "--description",
            "Second",
            "Blocked",
            "--notes",
            "waiting on review",
        ]
    )
    exit_code = cmd_set_step_status(args)

    assert exit_code == 0
    _, header, rows = parse_execution_status_table(source.read_text(encoding="utf-8"))
    assert header is not None and rows is not None
    assert rows[0][header.index("Status")] == "Pending"  # first row untouched
    assert rows[1][header.index("Status")] == "Blocked"
    assert rows[1][header.index("Notes")] == "waiting on review"


def test_set_status_updates_all_rows_and_preserves_header(tmp_path: Path) -> None:
    source = tmp_path / "impl.md"
    source.write_text(EXECUTION_STATUS_TWO_ROWS, encoding="utf-8")

    args = build_parser().parse_args(
        [
            "set-status",
            "implementation-procedure",
            str(source),
            "Completed",
            "--completed",
            "20260913-100000",
        ]
    )
    exit_code = cmd_set_status(args)

    assert exit_code == 0
    _, header, rows = parse_execution_status_table(source.read_text(encoding="utf-8"))
    assert header == ["Step", "Description", "Status", "Started", "Completed", "Notes"]
    assert rows is not None and len(rows) == 2
    assert all(row[header.index("Status")] == "Completed" for row in rows)
    assert all(row[header.index("Completed")] == "20260913-100000" for row in rows)


def test_set_step_status_missing_step_errors(tmp_path: Path) -> None:
    source = tmp_path / "impl.md"
    source.write_text(EXECUTION_STATUS_TWO_ROWS, encoding="utf-8")

    args = build_parser().parse_args(
        [
            "set-step-status",
            "implementation-procedure",
            str(source),
            "--step",
            "99",
            "Completed",
        ]
    )
    exit_code = cmd_set_step_status(args)

    assert exit_code == 1


# Regression test for a bug found while updating
# implementations/*_scripts_eventbus_app_py.md's Execution Status table:
# update_execution_status()'s table-rebuild loop appended the rebuilt data
# rows unconditionally after the *entire file's* line loop finished, instead
# of at the point where the original data rows ended. EXECUTION_STATUS_TWO_ROWS
# above has nothing after the table, so it never exercised this path — the
# bug only shows up when a later section (e.g. "### Blocker Log") follows the
# Execution Status table, which every real implementation-procedure/plan
# document has.
EXECUTION_STATUS_WITH_TRAILING_SECTION = """# Fixture implementation procedure

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | First step | Pending | — | — | |
| 2 | Second step | Pending | — | — | |
| 3 | Third step | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |
"""


def test_set_step_status_keeps_rows_inside_table_with_trailing_section(
    tmp_path: Path,
) -> None:
    source = tmp_path / "impl.md"
    source.write_text(EXECUTION_STATUS_WITH_TRAILING_SECTION, encoding="utf-8")

    args = build_parser().parse_args(
        [
            "set-step-status",
            "implementation-procedure",
            str(source),
            "--step",
            "1",
            "Completed",
        ]
    )
    exit_code = cmd_set_step_status(args)

    assert exit_code == 0
    written = source.read_text(encoding="utf-8")
    _, header, rows = parse_execution_status_table(written)
    assert header is not None
    assert rows is not None and len(rows) == 3
    assert rows[0][header.index("Status")] == "Completed"
    # The Blocker Log table must still be present and untouched, and the
    # rebuilt Execution Status rows must sit *before* it, not after.
    assert "### Blocker Log" in written
    execution_pos = written.index("### Execution Status")
    blocker_pos = written.index("### Blocker Log")
    row3_pos = written.index("Third step")
    assert execution_pos < row3_pos < blocker_pos

    # A subsequent update to a later step must still find its row — this is
    # what failed before the fix (Step 2/3 rows were pushed past EOF).
    args2 = build_parser().parse_args(
        [
            "set-step-status",
            "implementation-procedure",
            str(source),
            "--step",
            "2",
            "Completed",
        ]
    )
    assert cmd_set_step_status(args2) == 0


# ---------------------------------------------------------------------------
# close-issue: non-Frozen Plan block
# ---------------------------------------------------------------------------

_ISSUE_NAME = "20260101_gate.md"


def _plan_text(freeze: str | None, source: str = f"issues/{_ISSUE_NAME}") -> str:
    freeze_line = f"**Freeze status**: {freeze}\n" if freeze else ""
    return f"# Plan\n\n## Traceability\n- **Source issue**: {source}\n\n{freeze_line}"


def _setup_issue_with_plan(
    root: Path,
    freeze: str | None,
    *,
    plan_dir: str = "plans",
    source: str | None = None,
) -> Path:
    repo = git.Repo(root)
    issue = root / "issues" / _ISSUE_NAME
    _commit_file(repo, issue, "# Issue\n")
    text = _plan_text(freeze) if source is None else _plan_text(freeze, source)
    _commit_file(repo, root / plan_dir / "20260101_plan.md", text)
    return issue


@pytest.mark.parametrize("freeze", ["Draft", "Draft (was blocked)", None])
def test_close_issue_blocked_by_non_frozen_plan(
    temp_git_repo: Path, capsys: pytest.CaptureFixture[str], freeze: str | None
) -> None:
    issue = _setup_issue_with_plan(temp_git_repo, freeze)

    args = build_parser().parse_args(["close-issue", str(issue)])
    assert cmd_close_issue(args) == 1

    assert issue.exists()
    assert not (temp_git_repo / "issues" / "done" / _ISSUE_NAME).exists()
    assert "non-Frozen" in capsys.readouterr().err


def test_close_issue_allowed_when_plan_frozen(temp_git_repo: Path) -> None:
    issue = _setup_issue_with_plan(temp_git_repo, "Frozen (verified)")

    args = build_parser().parse_args(["close-issue", str(issue)])
    assert cmd_close_issue(args) == 0
    assert (temp_git_repo / "issues" / "done" / _ISSUE_NAME).exists()


def test_close_issue_ignores_draft_plan_in_plans_done(temp_git_repo: Path) -> None:
    issue = _setup_issue_with_plan(temp_git_repo, "Draft", plan_dir="plans/done")

    args = build_parser().parse_args(["close-issue", str(issue)])
    assert cmd_close_issue(args) == 0


def test_close_issue_ignores_plan_for_other_issue(temp_git_repo: Path) -> None:
    issue = _setup_issue_with_plan(
        temp_git_repo, "Draft", source="issues/20260101_other.md"
    )

    args = build_parser().parse_args(["close-issue", str(issue)])
    assert cmd_close_issue(args) == 0


def test_close_issue_force_with_reason_overrides_block(
    temp_git_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    issue = _setup_issue_with_plan(temp_git_repo, "Draft")

    args = build_parser().parse_args(
        ["close-issue", str(issue), "--force", "--reason", "plan abandoned"]
    )
    assert cmd_close_issue(args) == 0
    assert (temp_git_repo / "issues" / "done" / _ISSUE_NAME).exists()
    assert "plan abandoned" in capsys.readouterr().out


def test_close_issue_force_without_reason_errors(temp_git_repo: Path) -> None:
    issue = _setup_issue_with_plan(temp_git_repo, "Draft")

    args = build_parser().parse_args(["close-issue", str(issue), "--force"])
    assert cmd_close_issue(args) == 1
    assert issue.exists()


# ---------------------------------------------------------------------------
# detect-unexecuted-archive: detector tests over a temporary repository
# (REQ-002). Archive dates are simulated via GIT_COMMITTER_DATE on the commit
# that places a procedure into implementations/done/, because the detector keys
# on the first add-commit at that path (not the filesystem mtime). Every test
# chdirs into the temp repo so the detector scans it relative to the CWD.
# ---------------------------------------------------------------------------


def test_detect_unexecuted_archive_reports_recent_stale_archive(
    monkeypatch: pytest.MonkeyPatch,
    temp_git_repo: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = git.Repo(temp_git_repo)
    monkeypatch.chdir(temp_git_repo)
    name = "20260101_recent_stale.md"
    _place_done_file(
        repo,
        f"implementations/{name}",
        EXECUTION_STATUS_PENDING,
        _recent_archive_date(),
    )

    assert manage_main(["detect-unexecuted-archive"]) == 0
    out = capsys.readouterr().out
    assert name in out
    assert "no unexecuted archives found" not in out.lower()


def test_detect_unexecuted_archive_skips_recent_completed_archive(
    monkeypatch: pytest.MonkeyPatch,
    temp_git_repo: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = git.Repo(temp_git_repo)
    monkeypatch.chdir(temp_git_repo)
    name = "20260101_recent_completed.md"
    _place_done_file(
        repo,
        f"implementations/{name}",
        EXECUTION_STATUS_COMPLETED,
        _recent_archive_date(),
    )

    assert manage_main(["detect-unexecuted-archive"]) == 0
    out = capsys.readouterr().out
    assert name not in out
    assert "no unexecuted archives found" in out.lower()


def test_detect_unexecuted_archive_skips_old_stale_archive(
    monkeypatch: pytest.MonkeyPatch,
    temp_git_repo: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = git.Repo(temp_git_repo)
    monkeypatch.chdir(temp_git_repo)
    name = "20260101_old_stale.md"
    _place_done_file(
        repo,
        f"implementations/{name}",
        EXECUTION_STATUS_PENDING,
        _old_archive_date(),
    )

    assert manage_main(["detect-unexecuted-archive"]) == 0
    out = capsys.readouterr().out
    assert name not in out


def test_detect_unexecuted_archive_is_read_only(
    monkeypatch: pytest.MonkeyPatch,
    temp_git_repo: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = git.Repo(temp_git_repo)
    monkeypatch.chdir(temp_git_repo)
    name = "20260101_readonly.md"
    _place_done_file(
        repo,
        f"implementations/{name}",
        EXECUTION_STATUS_PENDING,
        _recent_archive_date(),
    )
    commits_before = len(list(repo.iter_commits()))
    head_before = repo.head.commit.hexsha

    assert manage_main(["detect-unexecuted-archive"]) == 0

    # Read-only contract: no new commit, no working-tree change, file stays
    # at its implementations/done/ path.
    assert len(list(repo.iter_commits())) == commits_before
    assert repo.head.commit.hexsha == head_before
    assert repo.git.status("--porcelain") == ""
    assert (temp_git_repo / "implementations" / "done" / name).exists()


@pytest.mark.parametrize("subcommand", ["close-issue", "close-plan"])
def test_default_stages_without_creating_a_commit(
    temp_git_repo: Path, subcommand: str
) -> None:
    """Without `--commit`, a dirty source is staged and moved but never committed."""
    stage_dir = {
        "close-issue": "issues",
        "close-plan": "plans",
    }[subcommand]
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / stage_dir / "20260107_dirty.md"
    _dirty_untracked(repo, source)
    head_before = repo.head.commit.hexsha

    args = build_parser().parse_args([subcommand, str(source)])
    assert args.commit is False
    exit_code = {
        "close-issue": cmd_close_issue,
        "close-plan": cmd_close_plan,
    }[subcommand](args)

    assert exit_code == 0
    assert (temp_git_repo / stage_dir / "done" / "20260107_dirty.md").exists()
    assert repo.head.commit.hexsha == head_before


@pytest.mark.parametrize(
    "subcommand", ["close-issue", "close-plan", "close-implementation"]
)
def test_commit_and_stage_only_are_mutually_exclusive(subcommand: str) -> None:
    with pytest.raises(SystemExit) as excinfo:
        build_parser().parse_args([subcommand, "x.md", "--commit", "--stage-only"])
    assert excinfo.value.code == 2


# ---------------------------------------------------------------------------
# close-implementation --superseded: archive a procedure that will not be implemented
# ---------------------------------------------------------------------------

EXECUTION_STATUS_MIXED = """# Fixture implementation procedure

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Done step | Completed | 20260101-000000 | 20260101-000100 | kept |
| 2 | Open step | Pending | — | — | |
| 3 | Started step | In Progress | 20260101-000200 | — | |
| 4 | Blocked step | Blocked | 20260101-000300 | — | waiting |
"""

EXECUTION_STATUS_SUPERSEDED = """# Fixture implementation procedure

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Open step | Superseded | — | — | Superseded: replaced |
"""

SUPERSEDE_ARGS = ["--superseded", "--reason", "replaced by another change"]


def _archived_rows(root: Path, name: str) -> list[dict[str, str]]:
    rows = parse_execution_status_rows(
        (root / "implementations" / "done" / name).read_text(encoding="utf-8")
    )
    assert rows is not None
    return rows


def test_close_implementation_superseded_marks_unfinished_rows_and_archives(
    temp_git_repo: Path,
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / "implementations" / "20260110_mixed.md"
    _commit_file(repo, source, EXECUTION_STATUS_MIXED)

    args = build_parser().parse_args(
        ["close-implementation", str(source), *SUPERSEDE_ARGS]
    )
    exit_code = cmd_close_implementation(args)

    assert exit_code == 0
    assert not source.exists()
    rows = _archived_rows(temp_git_repo, "20260110_mixed.md")
    assert [row["Status"] for row in rows] == [
        "Completed",
        "Superseded",
        "Superseded",
        "Superseded",
    ]
    # The finished row is untouched; every superseded row says why; an existing note stays.
    assert rows[0]["Notes"] == "kept"
    assert rows[0]["Completed"] == "20260101-000100"
    assert all(
        "Superseded: replaced by another change" in row["Notes"] for row in rows[1:]
    )
    assert rows[3]["Notes"].startswith("waiting ")


def test_close_implementation_superseded_requires_a_reason(
    temp_git_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / "implementations" / "20260111_noreason.md"
    _commit_file(repo, source, EXECUTION_STATUS_MIXED)
    content_before = source.read_bytes()

    args = build_parser().parse_args(
        ["close-implementation", str(source), "--superseded"]
    )
    exit_code = cmd_close_implementation(args)

    assert exit_code == 1
    assert source.read_bytes() == content_before
    assert "--superseded requires --reason" in capsys.readouterr().err


def test_close_implementation_superseded_rejects_an_all_completed_procedure(
    temp_git_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / "implementations" / "20260112_done.md"
    _commit_file(repo, source, EXECUTION_STATUS_COMPLETED)

    args = build_parser().parse_args(
        ["close-implementation", str(source), *SUPERSEDE_ARGS]
    )
    exit_code = cmd_close_implementation(args)

    assert exit_code == 1
    assert source.exists()
    assert "nothing to supersede" in capsys.readouterr().err


def test_close_implementation_superseded_accepts_an_already_marked_procedure(
    temp_git_repo: Path,
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / "implementations" / "20260113_marked.md"
    _commit_file(repo, source, EXECUTION_STATUS_SUPERSEDED)

    args = build_parser().parse_args(
        ["close-implementation", str(source), *SUPERSEDE_ARGS]
    )

    assert cmd_close_implementation(args) == 0
    assert (temp_git_repo / "implementations" / "done" / "20260113_marked.md").exists()


def test_close_implementation_superseded_and_force_are_exclusive() -> None:
    with pytest.raises(SystemExit) as excinfo:
        build_parser().parse_args(
            ["close-implementation", "x.md", "--force", *SUPERSEDE_ARGS]
        )
    assert excinfo.value.code == 2


def test_close_implementation_without_superseded_still_blocks_pending(
    temp_git_repo: Path,
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / "implementations" / "20260114_pending.md"
    _commit_file(repo, source, EXECUTION_STATUS_MIXED)

    args = build_parser().parse_args(["close-implementation", str(source)])

    assert cmd_close_implementation(args) == 1
    assert source.exists()


# ── close-plan: unrecorded procedures gate ──────────────────────────────────

_WORK_ITEMS_HEAD = (
    "### Work Items Created\n"
    "| Item ID | Related Step | Type | Status | Owner | Due Date |\n"
    "|---------|--------------|------|--------|-------|----------|\n"
)
_PLACEHOLDER_ROW = "| — | — | — | — | — | — |\n"
_RECORDED_ROW = (
    "| implementations/20260101_01_x.md | 1 | Procedure | Pending | — | — |\n"
)


def _write_plan_with_procedure(
    root: Path, work_items_row: str, *, with_procedure: bool = True
) -> Path:
    repo = git.Repo(root)
    plan = root / "plans" / "20260101_plan.md"
    _commit_file(repo, plan, f"## Plan\n\n{_WORK_ITEMS_HEAD}{work_items_row}")
    if with_procedure:
        procedure = root / "implementations" / "20260101_01_x.md"
        _commit_file(
            repo,
            procedure,
            "## Traceability\n- **Source plan**: plans/20260101_plan.md\n",
        )
    return plan


def test_close_plan_refused_with_placeholder_row_and_procedure(
    temp_git_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _write_plan_with_procedure(temp_git_repo, _PLACEHOLDER_ROW)

    args = build_parser().parse_args(["close-plan", str(plan)])
    assert cmd_close_plan(args) == 1

    assert plan.exists()
    assert not (temp_git_repo / "plans" / "done" / plan.name).exists()
    assert "append_plan_work_items.py" in capsys.readouterr().err


def test_close_plan_allowed_with_recorded_rows(temp_git_repo: Path) -> None:
    plan = _write_plan_with_procedure(temp_git_repo, _RECORDED_ROW)

    args = build_parser().parse_args(["close-plan", str(plan)])
    assert cmd_close_plan(args) == 0
    assert (temp_git_repo / "plans" / "done" / plan.name).exists()


def test_close_plan_allowed_without_procedures(temp_git_repo: Path) -> None:
    plan = _write_plan_with_procedure(
        temp_git_repo, _PLACEHOLDER_ROW, with_procedure=False
    )

    args = build_parser().parse_args(["close-plan", str(plan)])
    assert cmd_close_plan(args) == 0
    assert (temp_git_repo / "plans" / "done" / plan.name).exists()


def test_close_plan_force_with_reason_overrides(
    temp_git_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _write_plan_with_procedure(temp_git_repo, _PLACEHOLDER_ROW)

    args = build_parser().parse_args(
        ["close-plan", str(plan), "--force", "--reason", "recorded elsewhere"]
    )
    assert cmd_close_plan(args) == 0
    assert (temp_git_repo / "plans" / "done" / plan.name).exists()
    assert "recorded elsewhere" in capsys.readouterr().out


def test_close_plan_force_requires_reason(
    temp_git_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = _write_plan_with_procedure(temp_git_repo, _PLACEHOLDER_ROW)

    args = build_parser().parse_args(["close-plan", str(plan), "--force"])
    assert cmd_close_plan(args) == 1
    assert plan.exists()
    assert "--force requires --reason" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# reopen-plan: the inverse move, and closing a reopened plan again
# ---------------------------------------------------------------------------


def _archived_plan(repo_path: Path, name: str = "20260110_reopen.md") -> Path:
    path = repo_path / "plans" / "done" / name
    _commit_file(git.Repo(repo_path), path, "archived plan\n")
    return path


def test_move_from_done_reopens_the_plan_as_a_staged_rename(
    temp_git_repo: Path,
) -> None:
    archived = _archived_plan(temp_git_repo)

    result = move_from_done(archived)

    assert result.success is True
    reopened = temp_git_repo / "plans" / archived.name
    assert result.destination == reopened.resolve()
    assert reopened.read_text(encoding="utf-8") == "archived plan\n"
    assert not archived.exists()
    status = git.Repo(temp_git_repo).git.status("--porcelain")
    assert status.startswith("R") and archived.name in status


def test_move_from_done_refuses_a_file_that_is_not_archived(
    temp_git_repo: Path,
) -> None:
    open_plan = temp_git_repo / "plans" / "20260110_open.md"
    _commit_file(git.Repo(temp_git_repo), open_plan, "open plan\n")

    result = move_from_done(open_plan)

    assert result.success is False
    assert "not an archived file" in (result.error or "")
    assert open_plan.exists()


def test_move_from_done_refuses_a_missing_source(temp_git_repo: Path) -> None:
    result = move_from_done(temp_git_repo / "plans" / "done" / "absent.md")

    assert result.success is False
    assert "source file not found" in (result.error or "")


def test_move_from_done_refuses_when_the_open_copy_exists(temp_git_repo: Path) -> None:
    archived = _archived_plan(temp_git_repo)
    (temp_git_repo / "plans" / archived.name).write_text("other\n", encoding="utf-8")

    result = move_from_done(archived)

    assert result.success is False
    assert "destination already exists" in (result.error or "")
    assert archived.exists()


def test_reopen_plan_command_reports_and_exits_zero(
    temp_git_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    archived = _archived_plan(temp_git_repo)

    code = cmd_reopen_plan(build_parser().parse_args(["reopen-plan", str(archived)]))

    assert code == 0
    assert "reopened" in capsys.readouterr().out


def test_reopen_plan_command_reports_a_refusal_and_exits_one(
    temp_git_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = temp_git_repo / "plans" / "done" / "absent.md"

    code = cmd_reopen_plan(build_parser().parse_args(["reopen-plan", str(missing)]))

    assert code == 1
    assert "source file not found" in capsys.readouterr().err


def _archive_and_push(session: Path, name: str) -> git.Repo:
    repo = git.Repo(session)
    branch = repo.active_branch.name
    assert move_to_done(session / "plans" / name).success
    repo.index.commit("archive the plan")
    repo.remote("origin").push(f"{branch}:{branch}")
    return repo


def test_a_reopened_plan_closes_again_when_origin_holds_its_own_archive(
    remote_conflict_repos: tuple[Path, Path],
) -> None:
    session_a, _session_b = remote_conflict_repos
    name = "20260110_shared.md"
    _archive_and_push(session_a, name)

    assert move_from_done(session_a / "plans" / "done" / name).success
    (session_a / "plans" / name).write_text("amended plan\n", encoding="utf-8")
    result = move_to_done(session_a / "plans" / name, stage_only=True)

    assert result.success is True, result.error
    assert (session_a / "plans" / "done" / name).read_text(encoding="utf-8") == (
        "amended plan\n"
    )


def test_a_reopened_plan_closes_again_after_the_reopening_was_committed(
    remote_conflict_repos: tuple[Path, Path],
) -> None:
    session_a, _session_b = remote_conflict_repos
    name = "20260110_shared.md"
    repo = _archive_and_push(session_a, name)

    assert move_from_done(session_a / "plans" / "done" / name).success
    repo.index.commit("reopen the plan")
    assert not (session_a / "plans" / "done" / name).exists()

    result = move_to_done(session_a / "plans" / name, stage_only=True)

    assert result.success is True, result.error


def test_close_plan_still_conflicts_when_another_session_changed_the_archive(
    remote_conflict_repos: tuple[Path, Path],
) -> None:
    session_a, session_b = remote_conflict_repos
    name = "20260110_shared.md"
    _archive_and_push(session_a, name)

    # session_b takes the archive, reopens the plan, and has not closed it yet.
    repo_b = git.Repo(session_b)
    repo_b.remote("origin").pull()
    assert move_from_done(session_b / "plans" / "done" / name).success

    # session_a reopens, amends, closes, and pushes: the archive on origin now differs.
    repo_a = git.Repo(session_a)
    branch = repo_a.active_branch.name
    assert move_from_done(session_a / "plans" / "done" / name).success
    (session_a / "plans" / name).write_text("amended by session a\n", encoding="utf-8")
    assert move_to_done(session_a / "plans" / name).success
    repo_a.index.commit("archive the amended plan")
    repo_a.remote("origin").push(f"{branch}:{branch}")

    result = move_to_done(session_b / "plans" / name, stage_only=True)

    assert result.success is False
    assert "already exists on origin/" in (result.error or "")


# ---------------------------------------------------------------------------
# --note: a body that is prose is not a step label
# ---------------------------------------------------------------------------


def test_note_with_a_prose_head_is_refused_with_the_notes_hint(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as raised:
        build_parser().parse_args(
            [
                "set-step-status",
                "implementation-procedure",
                "x.md",
                "Completed",
                "--note",
                "Full suite at unit end - passed: all",
            ]
        )

    assert raised.value.code == 2
    assert "--notes TEXT" in capsys.readouterr().err


def test_note_with_a_step_label_is_still_accepted() -> None:
    args = build_parser().parse_args(
        [
            "set-step-status",
            "implementation-procedure",
            "x.md",
            "Completed",
            "--note",
            "2a:done",
        ]
    )

    assert args.note == [("2a", "done")]


# ---------------------------------------------------------------------------
# close-plan: a direct route Plan with an unfinished Execution Status row (wfflow001 REQ-003)
# ---------------------------------------------------------------------------


def _route_plan(route_line: str, status: str) -> str:
    return (
        "# Fixture plan\n\n## Implementation Target Files\n"
        f"**Freeze status**: Frozen\n{route_line}\n\n## Execution Status\n\n"
        "### Execution Status\n"
        "| Step | Description | Status | Started | Completed | Notes |\n"
        "|------|-------------|--------|---------|-----------|-------|\n"
        f"| 1 | Do the thing | {status} | — | — | |\n"
    )


@pytest.mark.parametrize("status", ["Pending", "In Progress", "Blocked"])
def test_close_plan_refuses_a_direct_plan_with_an_unfinished_row(
    temp_git_repo: Path, capsys: pytest.CaptureFixture[str], status: str
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / "plans" / "20260101_direct.md"
    _commit_file(repo, source, _route_plan("**Implementation route**: direct", status))

    args = build_parser().parse_args(["close-plan", str(source)])

    assert cmd_close_plan(args) == 1
    assert source.exists()
    assert "unfinished rows" in capsys.readouterr().err


@pytest.mark.parametrize("status", ["Completed", "Superseded", "N/A"])
def test_close_plan_accepts_a_direct_plan_with_every_row_finished(
    temp_git_repo: Path, status: str
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / "plans" / "20260101_direct.md"
    _commit_file(repo, source, _route_plan("**Implementation route**: direct", status))

    args = build_parser().parse_args(["close-plan", str(source)])

    assert cmd_close_plan(args) == 0
    assert (temp_git_repo / "plans" / "done" / source.name).exists()


@pytest.mark.parametrize(
    "route_line",
    ["", "**Implementation route**: procedure"],
    ids=["absent", "procedure"],
)
def test_close_plan_does_not_gate_a_procedure_route_plan(
    temp_git_repo: Path, route_line: str
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / "plans" / "20260101_procedure.md"
    _commit_file(repo, source, _route_plan(route_line, "Pending"))

    args = build_parser().parse_args(["close-plan", str(source)])

    assert cmd_close_plan(args) == 0


def test_close_plan_force_with_reason_passes_an_unfinished_direct_plan(
    temp_git_repo: Path,
) -> None:
    repo = git.Repo(temp_git_repo)
    source = temp_git_repo / "plans" / "20260101_direct.md"
    _commit_file(
        repo, source, _route_plan("**Implementation route**: direct", "Pending")
    )

    args = build_parser().parse_args(
        ["close-plan", str(source), "--force", "--reason", "abandoned"]
    )

    assert cmd_close_plan(args) == 0


@pytest.mark.parametrize("status", ["Pending", "In Progress", "Blocked"])
def test_unfinished_statuses_are_selected_for_the_close_gate(status: str) -> None:
    from tools._workitem_status_table import unfinished_rows

    rows = [{"Step": "1", "Status": status}, {"Step": "2", "Status": "Completed"}]

    assert unfinished_rows(rows) == rows[:1]
