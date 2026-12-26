"""tests/mcp_servers/git/test_format_output.py

Characterization tests for scripts/mcp_servers/git/format_output.py.

These tests lock the exact visible-output strings produced by each
``format_*`` function against mocked ``git.Repo`` objects, so a later
refactor of this module can be verified not to change behavior.
"""

from __future__ import annotations

import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Literal, cast
from unittest.mock import MagicMock, patch

import pytest
from mcp_servers.git.errors import (
    EXITED_AFTER_KILL,
    EXITED_AFTER_TERM,
    STOP_UNCONFIRMED,
    GitPolicyError,
    GitServiceError,
    GitWriteTimeout,
    WriteOutcomeError,
)
from mcp_servers.git.format_output import (
    GIT_SHOW_OUTPUT_MAX_CHARS,
    format_add,
    format_branch,
    format_checkout,
    format_commit,
    format_diff,
    format_log,
    format_show,
    format_status,
)
from mcp_servers.git.git_models import (
    GitAddRequest,
    GitCheckoutRequest,
    GitCommitRequest,
    GitConfig,
    GitDiffRequest,
    GitLogRequest,
    GitPullRequest,
    GitPushRequest,
    GitShowRequest,
)
from mcp_servers.git.remote_write import (
    format_pull,
    format_push,
    remote_identity,
)
from mcp_servers.git.repository_state import RepositoryState
from shared.write_outcome import CONFIRMED_NOT_APPLIED, OUTCOME_UNKNOWN

REPO_PATH = "/tmp/repo"
REMOTE_URL = "https://example.com/repo.git"
_HEAD_SHA = "a" * 40


def _authorized_cfg(*urls: str) -> GitConfig:
    """A GitConfig authorizing exactly the given remote URLs (REQ-004)."""
    return GitConfig(allowed_remote_urls=list(urls) or [REMOTE_URL])


def _mock_remote(mock_repo: MagicMock, name: str, url: str = REMOTE_URL) -> None:
    """Configure mock_repo.remotes so _resolve_remote_url(mock_repo, name) finds url."""
    remote = MagicMock()
    remote.name = name
    remote.url = url
    mock_repo.remotes = [remote]


def _mock_remote_ref(mock_repo: MagicMock, name: str, branch: str, hexsha: str) -> None:
    """Configure mock_repo so the push postcondition sees `branch` at `hexsha`."""
    remote = MagicMock()
    remote.name = name
    remote.url = REMOTE_URL
    ref = MagicMock()
    ref.name = f"{name}/{branch}"
    ref.commit.hexsha = hexsha
    remote.refs = [ref]
    mock_repo.remotes = [remote]
    mock_repo.head.commit.hexsha = hexsha


def _fake_process(stdout: str = "", stderr: str = "", returncode: int = 0) -> MagicMock:
    """A stand-in for the process object `subprocess.Popen` returns.

    `wait()` reports the same status the process exited with, so a pin that reads the
    ancestry status gets the same answer as a pin that reads `returncode`.
    """
    proc = MagicMock()
    proc.communicate.return_value = (stdout, stderr)
    proc.returncode = returncode
    proc.wait.return_value = returncode
    return proc


def _snapshot_returns(state: RepositoryState):
    """Patch the post-operation snapshot so it hands back `state`."""
    return patch.object(RepositoryState, "snapshot", return_value=state)


def _query_returns(answer: dict[str, str] | None):
    """Patch the bounded remote query so it answers with `answer`; None is the query failure."""
    return patch(
        "mcp_servers.git.write_reconciliation.query_remote_ref_shas",
        return_value=answer,
    )


def _windows_cfg(grace: float, final: float) -> GitConfig:
    """A GitConfig carrying the two bounded termination windows the sequence reads (REQ-003)."""
    return GitConfig(
        allowed_remote_urls=[REMOTE_URL],
        termination_grace_seconds=grace,
        final_wait_seconds=final,
    )


def _make_state(
    active_branch: str | None = "main",
    head_type: str = "branch",
    is_dirty: bool = False,
    protected_branch: bool = False,
    untracked_file_count: int = 0,
    ref_valid: bool = True,
    path: str = REPO_PATH,
    _repo: MagicMock | None = None,
    head_commit_hexsha: str | None = _HEAD_SHA,
    head_commit_author: str | None = "Test Author",
    staged_entry_count: int | None = 0,
    unmerged_entry_count: int | None = 0,
    merge_in_progress: bool | None = False,
    rebase_in_progress: bool | None = False,
) -> RepositoryState:
    """Build a state that carries the captured Stage 7 facts.

    The defaults state facts a write landed cleanly (nothing unmerged, no half-finished
    merge); a case that needs a different verdict overrides the fact it cares about, so no
    guard passes because a double defaulted to success. A `None` fact is the unreadable
    marker, not a default pass.
    """
    if _repo is None:
        _repo = MagicMock()
        _repo.active_branch.name = active_branch or "main"
        _repo.head.is_detached = head_type == "detached"
        _mock_remote(_repo, "origin")
    return RepositoryState(
        path=path,
        is_dirty=is_dirty,
        head_type=cast("Literal['detached', 'branch']", head_type),
        active_branch=active_branch,
        untracked_file_count=untracked_file_count,
        protected_branch=protected_branch,
        ref_valid=ref_valid,
        head_commit_hexsha=head_commit_hexsha,
        head_commit_author=head_commit_author,
        staged_entry_count=staged_entry_count,
        unmerged_entry_count=unmerged_entry_count,
        merge_in_progress=merge_in_progress,
        rebase_in_progress=rebase_in_progress,
        _repo=_repo,
    )


# ── format_status ──────────────────────────────────────────────────────────


class TestFormatStatus:
    def test_clean_working_tree(self) -> None:
        repo = MagicMock()
        repo.active_branch.name = "main"
        repo.is_dirty.return_value = False
        result = format_status(repo)
        assert result == "On branch main\nNothing to commit, working tree clean"

    def test_dirty_with_modified_staged_and_untracked(self) -> None:
        repo = MagicMock()
        repo.active_branch.name = "feature/x"
        repo.is_dirty.return_value = True
        modified_item = MagicMock()
        modified_item.a_path = "modified.py"
        staged_item = MagicMock()
        staged_item.a_path = "staged.py"
        repo.untracked_files = ["new.py"]

        def diff_side_effect(target):
            if target is None:
                return [modified_item]
            return [staged_item]

        repo.index.diff.side_effect = diff_side_effect
        result = format_status(repo)
        assert result == (
            "On branch feature/x\n"
            "Changes present:\n"
            "  modified: modified.py\n"
            "  staged:   staged.py\n"
            "  untracked: new.py"
        )
        repo.is_dirty.assert_called_once_with(untracked_files=True)


# ── format_log ──────────────────────────────────────────────────────────────


class TestFormatLog:
    def _commit(
        self, sha: str, author: str, date_str: str, message: object
    ) -> MagicMock:
        commit = MagicMock()
        commit.hexsha = sha
        commit.author.name = author
        commit.committed_datetime.strftime.return_value = date_str
        commit.message = message
        return commit

    def test_no_commits_returns_placeholder(self) -> None:
        repo = MagicMock()
        repo.head.commit = "HEAD_SHA"
        repo.iter_commits.return_value = []
        req = GitLogRequest(repo_path=REPO_PATH, max_entries=20, branch="")
        result = format_log(repo, req, max_log_entries=50)
        assert result == "(no commits)"

    def test_str_message_formatted_and_truncated(self) -> None:
        repo = MagicMock()
        repo.head.commit = "HEAD_SHA"
        long_first_line = "x" * 100
        commit = self._commit(
            "abcdef1234567890", "Alice", "2026-01-02", f"{long_first_line}\nbody line"
        )
        repo.iter_commits.return_value = [commit]
        req = GitLogRequest(repo_path=REPO_PATH, max_entries=20, branch="")
        result = format_log(repo, req, max_log_entries=50)
        expected_short = long_first_line[:80]
        assert result == f"abcdef12 Alice 2026-01-02 {expected_short}"

    def test_bytes_message_decoded(self) -> None:
        repo = MagicMock()
        repo.head.commit = "HEAD_SHA"
        commit = self._commit("1111222233334444", "Bob", "2026-03-04", b"byte message")
        repo.iter_commits.return_value = [commit]
        req = GitLogRequest(repo_path=REPO_PATH, max_entries=20, branch="")
        result = format_log(repo, req, max_log_entries=50)
        assert result == "11112222 Bob 2026-03-04 byte message"

    def test_branch_selects_rev_and_limit_is_min_of_request_and_max(self) -> None:
        repo = MagicMock()
        repo.iter_commits.return_value = []
        req = GitLogRequest(repo_path=REPO_PATH, max_entries=100, branch="develop")
        format_log(repo, req, max_log_entries=5)
        repo.iter_commits.assert_called_once_with(rev="develop", max_count=5)

    def test_multiple_commits_joined_by_newline(self) -> None:
        repo = MagicMock()
        repo.head.commit = "HEAD_SHA"
        c1 = self._commit("aaaa1111aaaa1111", "A", "2026-01-01", "first")
        c2 = self._commit("bbbb2222bbbb2222", "B", "2026-01-02", "second")
        repo.iter_commits.return_value = [c1, c2]
        req = GitLogRequest(repo_path=REPO_PATH, max_entries=20, branch="")
        result = format_log(repo, req, max_log_entries=50)
        assert result == ("aaaa1111 A 2026-01-01 first\nbbbb2222 B 2026-01-02 second")


# ── format_diff ───────────────────────────────────────────────────────────────


class TestFormatDiff:
    def test_no_diff_returns_placeholder(self) -> None:
        repo = MagicMock()
        repo.git.diff.return_value = ""
        req = GitDiffRequest(repo_path=REPO_PATH, staged=False, commit="")
        result = format_diff(repo, req)
        assert result == "(no diff)"
        repo.git.diff.assert_called_once_with()

    def test_commit_ref_takes_priority(self) -> None:
        repo = MagicMock()
        repo.git.diff.return_value = "some diff text"
        req = GitDiffRequest(repo_path=REPO_PATH, staged=True, commit="HEAD~1")
        result = format_diff(repo, req)
        assert result == "some diff text"
        repo.git.diff.assert_called_once_with("HEAD~1")

    def test_staged_uses_cached_flag(self) -> None:
        repo = MagicMock()
        repo.git.diff.return_value = "staged diff"
        req = GitDiffRequest(repo_path=REPO_PATH, staged=True, commit="")
        result = format_diff(repo, req)
        assert result == "staged diff"
        repo.git.diff.assert_called_once_with("--cached")


# ── format_branch ─────────────────────────────────────────────────────────────


class TestFormatBranch:
    def test_no_branches_returns_placeholder(self) -> None:
        repo = MagicMock()
        repo.active_branch.name = "main"
        repo.branches = []
        result = format_branch(repo)
        assert result == "(no branches)"

    def test_current_branch_marked_with_asterisk(self) -> None:
        repo = MagicMock()
        repo.active_branch.name = "main"
        b1 = MagicMock()
        b1.name = "main"
        b2 = MagicMock()
        b2.name = "feature/x"
        repo.branches = [b1, b2]
        result = format_branch(repo)
        assert result == "* main\n  feature/x"


# ── format_show ────────────────────────────────────────────────────────────────


class TestFormatShow:
    def test_short_output_returned_as_is(self) -> None:
        repo = MagicMock()
        repo.git.show.return_value = "short output"
        req = GitShowRequest(repo_path=REPO_PATH, ref="HEAD")
        result = format_show(repo, req)
        assert result == "short output"
        repo.git.show.assert_called_once_with("HEAD", "--stat", "--patch")

    def test_long_output_truncated_at_max_chars(self) -> None:
        repo = MagicMock()
        long_output = "a" * (GIT_SHOW_OUTPUT_MAX_CHARS + 500)
        repo.git.show.return_value = long_output
        req = GitShowRequest(repo_path=REPO_PATH, ref="abc123")
        result = format_show(repo, req)
        assert result == long_output[:GIT_SHOW_OUTPUT_MAX_CHARS]
        assert len(result) == GIT_SHOW_OUTPUT_MAX_CHARS


# ── format_add ─────────────────────────────────────────────────────────────────


class TestFormatAdd:
    def test_dry_run_shows_untracked_and_modified(self) -> None:
        repo = MagicMock()
        repo.untracked_files = ["new.py", "other.txt"]
        modified_item = MagicMock()
        modified_item.a_path = "mod.py"
        repo.index.diff.return_value = [modified_item]
        req = GitAddRequest(
            repo_path=REPO_PATH, paths=["new.py", "mod.py"], dry_run=True
        )
        result = format_add(repo, req)
        assert result == "[DRY RUN] Would stage: ['mod.py', 'new.py']"

    def test_real_stage_calls_index_add_and_reports_paths(self) -> None:
        repo = MagicMock()
        req = GitAddRequest(repo_path=REPO_PATH, paths=["a.py", "b.py"], dry_run=False)
        result = format_add(repo, req)
        repo.index.add.assert_called_once_with(["a.py", "b.py"])
        assert result == "Staged: ['a.py', 'b.py']"


# ── format_commit ──────────────────────────────────────────────────────────────


class TestFormatCommit:
    def test_dry_run_reports_staged_files_and_message(self) -> None:
        repo = MagicMock()
        staged_item = MagicMock()
        staged_item.a_path = "file.py"
        repo.index.diff.return_value = [staged_item]
        req = GitCommitRequest(repo_path=REPO_PATH, message="feat: x", dry_run=True)
        result = format_commit(repo, req)
        assert (
            result
            == "[DRY RUN] Would commit 1 file(s): ['file.py']\nMessage: 'feat: x'"
        )

    def test_raises_when_nothing_staged(self) -> None:
        repo = MagicMock()
        repo.index.diff.return_value = []
        req = GitCommitRequest(repo_path=REPO_PATH, message="msg", dry_run=False)
        with pytest.raises(GitServiceError, match="nothing staged to commit"):
            format_commit(repo, req)

    def test_commits_and_reports_hexsha_and_message(self) -> None:
        repo = MagicMock()
        staged_item = MagicMock()
        staged_item.a_path = "file.py"
        repo.index.diff.return_value = [staged_item]
        commit_result = MagicMock()
        commit_result.hexsha = "0123456789abcdef"
        repo.index.commit.return_value = commit_result
        req = GitCommitRequest(repo_path=REPO_PATH, message="feat: y", dry_run=False)
        result = format_commit(repo, req)
        repo.index.commit.assert_called_once_with("feat: y")
        assert result == "Committed: 01234567 'feat: y'"


# ── format_checkout ────────────────────────────────────────────────────────────


class TestFormatCheckout:
    def test_dry_run_checkout_existing_branch(self) -> None:
        state = _make_state(active_branch="feature/x")
        req = GitCheckoutRequest(
            repo_path=REPO_PATH, branch="feature/x", create=False, dry_run=True
        )
        result = format_checkout(state, req)
        assert result == "[DRY RUN] Would checkout 'feature/x'"

    def test_dry_run_create_branch(self) -> None:
        state = _make_state(active_branch="new-feat")
        req = GitCheckoutRequest(
            repo_path=REPO_PATH, branch="new-feat", create=True, dry_run=True
        )
        result = format_checkout(state, req)
        assert result == "[DRY RUN] Would create and checkout 'new-feat'"

    def test_create_branch_checks_out_new_head(self) -> None:
        mock_repo = MagicMock()
        mock_repo.active_branch.name = "new-feat"
        mock_repo.head.is_detached = False
        new_branch = MagicMock()
        mock_repo.create_head.return_value = new_branch
        state = _make_state(
            active_branch="new-feat", head_type="branch", _repo=mock_repo
        )
        req = GitCheckoutRequest(
            repo_path=REPO_PATH, branch="new-feat", create=True, dry_run=False
        )
        result = format_checkout(state, req)
        mock_repo.create_head.assert_called_once_with("new-feat")
        new_branch.checkout.assert_called_once_with()
        assert result == "Switched to branch 'new-feat'"

    def test_existing_branch_uses_git_checkout(self) -> None:
        mock_repo = MagicMock()
        mock_repo.active_branch.name = "main"
        mock_repo.head.is_detached = False
        state = _make_state(active_branch="main", head_type="branch", _repo=mock_repo)
        req = GitCheckoutRequest(
            repo_path=REPO_PATH, branch="main", create=False, dry_run=False
        )
        result = format_checkout(state, req)
        mock_repo.git.checkout.assert_called_once_with("main", "--")
        assert result == "Switched to branch 'main'"

    def test_detached_head_denied_by_default(self) -> None:
        mock_repo = MagicMock()
        mock_repo.active_branch.name = "<detached HEAD>"
        mock_repo.head.is_detached = True
        state = _make_state(
            active_branch="<detached HEAD>", head_type="detached", _repo=mock_repo
        )
        req = GitCheckoutRequest(
            repo_path=REPO_PATH, branch="develop", create=False, dry_run=False
        )
        with pytest.raises(GitServiceError, match="checkout postcondition failed"):
            format_checkout(state, req)

    def test_detached_head_allowed_when_flag_set(self) -> None:
        mock_repo = MagicMock()
        mock_repo.active_branch.name = "develop"
        mock_repo.head.is_detached = True
        state = _make_state(
            active_branch="develop", head_type="detached", _repo=mock_repo
        )
        req = GitCheckoutRequest(
            repo_path=REPO_PATH, branch="develop", create=False, dry_run=False
        )
        result = format_checkout(state, req, allow_detached_head=True)
        assert result == "Switched to branch 'develop'"


# ── format_pull ────────────────────────────────────────────────────────────────


class TestFormatPull:
    def test_pull_fetch_then_fast_forward_argv(self) -> None:
        """The pull is an explicit fetch, an ancestry read, then a fast-forward apply."""
        mock_repo = MagicMock()
        _mock_remote(mock_repo, "origin")
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        proc = _fake_process(stdout="Fast-forward")
        proc.wait.return_value = 0
        with (
            patch("subprocess.Popen", return_value=proc) as popen,
            _snapshot_returns(state),
        ):
            result = format_pull(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert [list(call.args[0]) for call in popen.call_args_list] == [
            [
                "git",
                "-c",
                "pull.rebase=false",
                "-c",
                "pull.ff=only",
                "fetch",
                "origin",
            ],
            ["git", "merge-base", "--is-ancestor", "HEAD", "origin/main"],
            [
                "git",
                "-c",
                "pull.rebase=false",
                "-c",
                "pull.ff=only",
                "merge",
                "--ff-only",
                "origin/main",
            ],
        ]
        for call in popen.call_args_list:
            assert call.kwargs["cwd"] == REPO_PATH
            assert call.kwargs["shell"] is False
        assert result == "Fast-forward"

    def test_pull_bypasses_ambient_branch_config(self) -> None:
        """Ambient `pull.rebase`/`pull.ff` values cannot select the strategy.

        `branch.<name>.rebase` wins over `pull.rebase` in plain git, so the pin is that the
        strategy is stated on the command line even while conflicting values are configured.
        """
        mock_repo = MagicMock()
        _mock_remote(mock_repo, "origin")
        mock_repo.config = {
            "pull.rebase": "true",
            "pull.ff": "other",
            "branch.main.rebase": "true",
        }
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        proc = _fake_process(stdout="Fast-forward")
        proc.wait.return_value = 0
        with (
            patch("subprocess.Popen", return_value=proc) as popen,
            _snapshot_returns(state),
        ):
            format_pull(state, req, cfg=_authorized_cfg(REMOTE_URL))
        calls = [list(call.args[0]) for call in popen.call_args_list]
        for argv in (calls[0], calls[2]):
            assert argv[1:5] == ["-c", "pull.rebase=false", "-c", "pull.ff=only"]
            # No configured value reached the argv.
            assert "true" not in argv and "other" not in argv
        assert calls[2][5:] == ["merge", "--ff-only", "origin/main"]

    def test_pull_non_fast_forward_rejection_code(self) -> None:
        """The ancestry read's expected nonzero status is the typed rejection."""
        mock_repo = MagicMock()
        _mock_remote(mock_repo, "origin")
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        fetch = _fake_process(stdout="fetch info")
        fetch.wait.return_value = 0
        ancestor = _fake_process(returncode=1)
        ancestor.wait.return_value = 1
        with (
            patch("subprocess.Popen", side_effect=[fetch, ancestor]) as popen,
            _snapshot_returns(state),
        ):
            with pytest.raises(GitPolicyError) as raised:
                format_pull(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert raised.value.code == "non_fast_forward"
        # Only the fetch and the ancestry read ran, so the apply never did.
        assert len(popen.call_args_list) == 2
        assert list(popen.call_args_list[1].args[0]) == [
            "git",
            "merge-base",
            "--is-ancestor",
            "HEAD",
            "origin/main",
        ]

    def test_empty_pull_result_reports_up_to_date(self) -> None:
        mock_repo = MagicMock()
        _mock_remote(mock_repo, "origin")
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        proc = _fake_process(stdout="")
        proc.wait.return_value = 0
        with patch("subprocess.Popen", return_value=proc), _snapshot_returns(state):
            result = format_pull(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert result == "Already up to date."

    def test_pull_timeout_terminates_the_process_group(self) -> None:
        """AC-3: the deadline kills the group, not only the child process."""
        mock_repo = MagicMock()
        mock_repo.index.unmerged_blobs.return_value = []
        _mock_remote(mock_repo, "origin")
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        proc = _fake_process()
        proc.communicate.side_effect = subprocess.TimeoutExpired(
            cmd="git pull", timeout=1
        )
        with (
            patch("subprocess.Popen", return_value=proc) as popen,
            patch("os.killpg") as killpg,
        ):
            with pytest.raises(GitWriteTimeout) as raised:
                format_pull(state, req, cfg=_windows_cfg(1.0, 1.0), timeout=1)
        assert popen.call_args.kwargs["start_new_session"] is True
        killpg.assert_called_once_with(proc.pid, signal.SIGTERM)
        # The wait inside the grace window confirmed the stop, so the term step is the
        # recorded value, not the kill step.
        assert raised.value.termination_result == EXITED_AFTER_TERM

    def test_pull_timeout_survives_a_failed_group_termination(self) -> None:
        """A group that is already gone must not hide the deadline: the error propagates."""
        mock_repo = MagicMock()
        mock_repo.index.unmerged_blobs.return_value = []
        _mock_remote(mock_repo, "origin")
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        proc = _fake_process()
        proc.communicate.side_effect = subprocess.TimeoutExpired(
            cmd="git pull", timeout=1
        )
        with (
            patch("subprocess.Popen", return_value=proc),
            patch("os.killpg", side_effect=OSError(3, "No such process")),
        ):
            with pytest.raises(GitWriteTimeout) as raised:
                format_pull(state, req, cfg=_windows_cfg(1.0, 1.0), timeout=1)
        # No signal reached the group, so the recorded value is what the wait confirmed.
        assert raised.value.termination_result == EXITED_AFTER_TERM

    def test_resistant_child_reaches_the_kill_step_within_the_windows(
        self, tmp_path: Path
    ) -> None:
        """REQ-003: a child that ignores SIGTERM is escalated, and each wait stays bounded."""
        mock_repo = MagicMock()
        mock_repo.index.unmerged_blobs.return_value = []
        _mock_remote(mock_repo, "origin")
        state = _make_state(path=str(tmp_path), _repo=mock_repo)
        req = GitPullRequest(repo_path=str(tmp_path), remote="origin", branch="main")
        grace, final_wait = 0.3, 0.5
        ignored_term = (
            "import signal, time; "
            "signal.signal(signal.SIGTERM, signal.SIG_IGN); "
            "time.sleep(30)"
        )
        real_popen = subprocess.Popen
        captured: list[subprocess.Popen[str]] = []

        def spawn(argv: list[str], **kwargs) -> subprocess.Popen[str]:
            proc = real_popen([sys.executable, "-c", ignored_term], **kwargs)
            captured.append(proc)
            return proc

        started = time.monotonic()
        with patch("subprocess.Popen", side_effect=spawn):
            with pytest.raises(GitWriteTimeout) as raised:
                format_pull(
                    state, req, cfg=_windows_cfg(grace, final_wait), timeout=0.2
                )
        elapsed = time.monotonic() - started

        assert raised.value.termination_result == EXITED_AFTER_KILL
        # The real child was stopped by the escalated signal, so the kill step is what
        # confirmed the stop rather than the term step.
        assert captured[0].returncode == -9
        # The sequence stayed inside the deadline plus the two configured windows; an
        # unbounded final wait would let the call run past that envelope.
        assert elapsed < 0.2 + grace + final_wait + 1.0

    def test_unconfirmed_final_wait_records_the_unconfirmed_step(self) -> None:
        """A final wait that cannot confirm the stop records the unconfirmed value."""
        mock_repo = MagicMock()
        mock_repo.index.unmerged_blobs.return_value = []
        _mock_remote(mock_repo, "origin")
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        proc = _fake_process()
        proc.communicate.side_effect = subprocess.TimeoutExpired(
            cmd="git pull", timeout=1
        )
        # The child survives both bounded windows, so no step can confirm the stop.
        proc.wait.side_effect = [
            subprocess.TimeoutExpired(cmd="git pull", timeout=0.3),
            subprocess.TimeoutExpired(cmd="git pull", timeout=0.5),
        ]
        with (
            patch("subprocess.Popen", return_value=proc),
            patch("os.killpg") as killpg,
        ):
            with pytest.raises(GitWriteTimeout) as raised:
                format_pull(state, req, cfg=_windows_cfg(0.3, 0.5), timeout=1)
        assert raised.value.termination_result == STOP_UNCONFIRMED
        assert killpg.call_args_list == [
            ((proc.pid, signal.SIGTERM), {}),
            ((proc.pid, signal.SIGKILL), {}),
        ]


class TestFormatPostconditionFailures:
    def test_checkout_postcondition_failure_wrong_branch(self) -> None:
        mock_repo = MagicMock()
        mock_repo.active_branch.name = "other-branch"
        mock_repo.head.is_detached = False
        state = _make_state(
            active_branch="other-branch", head_type="branch", _repo=mock_repo
        )
        req = GitCheckoutRequest(
            repo_path=REPO_PATH, branch="main", create=False, dry_run=False
        )
        with pytest.raises(
            GitServiceError,
            match=r"checkout postcondition failed.*expected branch 'main'.*got 'other-branch'",
        ):
            format_checkout(state, req)

    def test_checkout_postcondition_failure_detached_head(self) -> None:
        mock_repo = MagicMock()
        mock_repo.active_branch.name = "main"
        mock_repo.head.is_detached = True
        state = _make_state(active_branch="main", head_type="detached", _repo=mock_repo)
        req = GitCheckoutRequest(
            repo_path=REPO_PATH, branch="main", create=False, dry_run=False
        )
        with pytest.raises(
            GitServiceError,
            match=r"checkout postcondition failed.*expected branch 'main'.*detached HEAD",
        ):
            format_checkout(state, req)

    def test_pull_postcondition_failure_unresolved_conflicts(self) -> None:
        """Captured unmerged entries are the fact: the pull partially applied."""
        mock_repo = MagicMock()
        _mock_remote(mock_repo, "origin")
        state = _make_state(_repo=mock_repo, unmerged_entry_count=1)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        proc = _fake_process(stdout="pull output")
        with patch("subprocess.Popen", return_value=proc), _snapshot_returns(state):
            with pytest.raises(
                WriteOutcomeError,
                match=r"pull postcondition failed: unresolved merge conflicts remain",
            ) as raised:
                format_pull(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert raised.value.outcome == OUTCOME_UNKNOWN
        assert raised.value.condition == "postcondition_mismatch"

    def test_pull_postcondition_gap_when_conflict_state_is_unreadable(self) -> None:
        """A post-state whose captured conflict count is None fails closed: no fact
        proves the pull landed cleanly."""
        mock_repo = MagicMock()
        _mock_remote(mock_repo, "origin")
        state = _make_state(_repo=mock_repo, unmerged_entry_count=None)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        proc = _fake_process(stdout="pull output")
        with patch("subprocess.Popen", return_value=proc), _snapshot_returns(state):
            with pytest.raises(WriteOutcomeError) as raised:
                format_pull(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert raised.value.outcome == OUTCOME_UNKNOWN
        assert raised.value.condition == "postcondition_unverifiable"

    def test_push_postcondition_failure_when_the_remote_is_missing(self) -> None:
        """A post-state that no longer resolves the requested remote name has no fact to
        query, so the guard fails closed instead of passing."""
        mock_repo = MagicMock()
        mock_repo.remotes = []
        post_state = _make_state(_repo=mock_repo)
        pre_state = _make_state()
        req = GitPushRequest(
            repo_path=REPO_PATH, remote="origin", branch="main", dry_run=False
        )
        proc = _fake_process(stdout="push output")
        with (
            patch("subprocess.Popen", return_value=proc),
            _snapshot_returns(post_state),
        ):
            with pytest.raises(WriteOutcomeError) as raised:
                format_push(pre_state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert raised.value.outcome == OUTCOME_UNKNOWN
        assert raised.value.condition == "postcondition_unverifiable"

    def test_push_postcondition_failure_when_head_is_unreadable(self) -> None:
        """An unreadable captured HEAD is an evidence gap, not a pass: the component has
        no expected SHA to compare the query answer against."""
        pre_state = _make_state(head_commit_hexsha=None)
        post_state = _make_state(head_commit_hexsha=None)
        req = GitPushRequest(
            repo_path=REPO_PATH, remote="origin", branch="main", dry_run=False
        )
        proc = _fake_process(stdout="push output")
        with (
            patch("subprocess.Popen", return_value=proc),
            _snapshot_returns(post_state),
            _query_returns({"refs/heads/main": _HEAD_SHA}),
        ):
            with pytest.raises(
                WriteOutcomeError, match=r"push postcondition failed"
            ) as raised:
                format_push(pre_state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert raised.value.outcome == OUTCOME_UNKNOWN
        assert raised.value.condition == "postcondition_unverifiable"

    def test_push_postcondition_failure_when_no_ref_matches_the_branch(self) -> None:
        """A query answer without the pushed branch is the confirmed absence the component
        decides from: the push did not land."""
        pre_state = _make_state()
        post_state = _make_state(head_commit_hexsha="b" * 40)
        req = GitPushRequest(
            repo_path=REPO_PATH, remote="origin", branch="main", dry_run=False
        )
        proc = _fake_process(stdout="push output")
        with (
            patch("subprocess.Popen", return_value=proc),
            _snapshot_returns(post_state),
            _query_returns({"refs/heads/other": "b" * 40}),
        ):
            with pytest.raises(
                WriteOutcomeError, match=r"push postcondition failed"
            ) as raised:
                format_push(pre_state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert raised.value.outcome == CONFIRMED_NOT_APPLIED
        assert raised.value.condition == "postcondition_mismatch"

    def test_push_queries_only_the_requested_remote(self) -> None:
        """REQ-001: a ref on another remote sharing the branch name is not evidence; the
        query runs against the requested remote's URL only."""
        mock_repo = MagicMock()
        requested = MagicMock()
        requested.name = "origin"
        requested.url = REMOTE_URL
        other = MagicMock()
        other.name = "upstream"
        other.url = "https://example.com/other.git"
        mock_repo.remotes = [requested, other]
        post_state = _make_state(_repo=mock_repo)
        pre_state = _make_state()
        req = GitPushRequest(
            repo_path=REPO_PATH, remote="origin", branch="main", dry_run=False
        )
        proc = _fake_process(stdout="push output")
        with (
            patch("subprocess.Popen", return_value=proc),
            _snapshot_returns(post_state),
            patch(
                "mcp_servers.git.write_reconciliation.query_remote_ref_shas",
                return_value={"refs/heads/main": _HEAD_SHA},
            ) as query,
        ):
            result = format_push(pre_state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert result == "push output"
        assert query.call_args.args[0] == REMOTE_URL

    def test_push_postcondition_gap_when_the_remote_query_fails(self) -> None:
        """REQ-002: a successful push followed by a query failure reports the unverifiable
        condition, because no fact proves the push landed."""
        pre_state = _make_state()
        post_state = _make_state()
        req = GitPushRequest(
            repo_path=REPO_PATH, remote="origin", branch="main", dry_run=False
        )
        proc = _fake_process(stdout="push output")
        with (
            patch("subprocess.Popen", return_value=proc),
            _snapshot_returns(post_state),
            _query_returns(None),
        ):
            with pytest.raises(WriteOutcomeError) as raised:
                format_push(pre_state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert raised.value.condition == "postcondition_unverifiable"
        assert raised.value.outcome == OUTCOME_UNKNOWN

    def test_push_postcondition_fails_when_the_post_state_has_no_handle(self) -> None:
        """REQ-002: a closed snapshot handle has no captured facts, so the guard
        fails closed with the unverifiable condition instead of passing."""
        pre_state = _make_state()
        post_state = RepositoryState(
            path=REPO_PATH,
            is_dirty=False,
            head_type="branch",
            active_branch="main",
            untracked_file_count=0,
            protected_branch=False,
            ref_valid=True,
            _repo=None,
        )
        req = GitPushRequest(
            repo_path=REPO_PATH, remote="origin", branch="main", dry_run=False
        )
        proc = _fake_process(stdout="push output")
        with (
            patch("subprocess.Popen", return_value=proc),
            _snapshot_returns(post_state),
        ):
            with pytest.raises(WriteOutcomeError) as raised:
                format_push(pre_state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert raised.value.outcome == OUTCOME_UNKNOWN
        assert raised.value.condition == "postcondition_unverifiable"


# ── format_push ────────────────────────────────────────────────────────────────


class TestFormatPush:
    def test_dry_run_uses_explicit_branch(self) -> None:
        state = _make_state(active_branch="feature/x")
        req = GitPushRequest(
            repo_path=REPO_PATH, remote="origin", branch="feature/x", dry_run=True
        )
        result = format_push(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert result == "[DRY RUN] Would push branch 'feature/x' to 'origin'"

    def test_real_push_with_result(self) -> None:
        mock_repo = MagicMock()
        _mock_remote_ref(mock_repo, "origin", "main", "abc123")
        state = _make_state(_repo=mock_repo)
        req = GitPushRequest(
            repo_path=REPO_PATH, remote="origin", branch="main", dry_run=False
        )
        proc = _fake_process(stdout="push output")
        with (
            patch("subprocess.Popen", return_value=proc) as popen,
            _snapshot_returns(state),
            _query_returns({"refs/heads/main": _HEAD_SHA}),
        ):
            result = format_push(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert list(popen.call_args.args[0]) == ["git", "push", "origin", "--", "main"]
        assert result == "push output"

    def test_empty_push_result_reports_default_message(self) -> None:
        mock_repo = MagicMock()
        _mock_remote_ref(mock_repo, "origin", "main", "abc123")
        state = _make_state(active_branch="main", _repo=mock_repo)
        req = GitPushRequest(
            repo_path=REPO_PATH, remote="origin", branch="main", dry_run=False
        )
        proc = _fake_process(stdout="")
        with (
            patch("subprocess.Popen", return_value=proc),
            _snapshot_returns(state),
            _query_returns({"refs/heads/main": _HEAD_SHA}),
        ):
            result = format_push(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert result == "Pushed 'main' to 'origin'"

    def test_push_nonzero_exit_raises_service_error(self) -> None:
        """A rejected push exits non-zero; the stderr text becomes the rejection message."""
        mock_repo = MagicMock()
        _mock_remote_ref(mock_repo, "origin", "main", "abc123")
        state = _make_state(_repo=mock_repo)
        req = GitPushRequest(
            repo_path=REPO_PATH, remote="origin", branch="main", dry_run=False
        )
        proc = _fake_process(
            stderr="remote: ![rejected] 'main' -> 'main' (non-fast-forward)",
            returncode=1,
        )
        with patch("subprocess.Popen", return_value=proc), _snapshot_returns(state):
            with pytest.raises(GitServiceError, match="non-fast-forward"):
                format_push(state, req, cfg=_authorized_cfg(REMOTE_URL))

    def test_push_postcondition_rejects_when_remote_ref_differs(self) -> None:
        """AC-2: a successful exit is not enough; the queried remote ref must equal
        the captured HEAD."""
        state = _make_state(head_commit_hexsha="c" * 40)
        req = GitPushRequest(
            repo_path=REPO_PATH, remote="origin", branch="main", dry_run=False
        )
        proc = _fake_process(stdout="push output")
        with (
            patch("subprocess.Popen", return_value=proc),
            _snapshot_returns(state),
            _query_returns({"refs/heads/main": "d" * 40}),
        ):
            with pytest.raises(
                WriteOutcomeError,
                match=r"push postcondition failed",
            ) as raised:
                format_push(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert raised.value.outcome == OUTCOME_UNKNOWN
        assert raised.value.condition == "postcondition_mismatch"

    def test_push_runs_the_query_inside_the_write_window_plus_both_windows(
        self,
    ) -> None:
        """REQ-003: the formatter bounds the reconciliation query by the write window plus the
        two configured windows, so a silent remote cannot hold the lock past the envelope."""
        cfg = _windows_cfg(2.0, 4.0)
        req = GitPushRequest(
            repo_path=REPO_PATH, remote="origin", branch="main", dry_run=False
        )
        proc = _fake_process(stdout="push output")
        answer = {"refs/heads/main": _HEAD_SHA}
        # The snapshot handle is closed when the reconciliation block ends, so each call needs
        # its own state.
        with (
            patch("subprocess.Popen", return_value=proc),
            _snapshot_returns(_make_state()),
            _query_returns(answer) as query,
        ):
            format_push(_make_state(), req, cfg=cfg, timeout=10.0)
        assert query.call_args.args[2] == 16.0
        # A write with no configured deadline has no timeout path to reconcile, so the query
        # is left unbounded.
        with (
            patch("subprocess.Popen", return_value=proc),
            _snapshot_returns(_make_state()),
            _query_returns(answer) as query,
        ):
            format_push(_make_state(), req, cfg=cfg)
        assert query.call_args.args[2] is None


# ── Regression tests with real git.Repo ────────────────────────────────────────


class TestRealRepoRegression:
    def test_checkout_switches_branch_in_real_repo(self, tmp_path: Path) -> None:
        """REQ-004: verify checkout actually switches branch in a real repo."""
        import git

        repo_dir = tmp_path / "regression_repo"
        repo_dir.mkdir()
        repo = git.Repo.init(str(repo_dir))
        f = repo_dir / "README.md"
        f.write_text("# test")
        repo.index.add([str(f)])
        repo.index.commit("initial")

        # Create a new branch
        repo.create_head("feature")

        state = RepositoryState.snapshot(repo_dir)
        req = GitCheckoutRequest(
            repo_path=str(repo_dir), branch="feature", create=False, dry_run=False
        )
        result = format_checkout(state, req)
        assert result == "Switched to branch 'feature'"
        # Re-snapshot after checkout because RepositoryState is frozen (immutable)
        state_after = RepositoryState.snapshot(repo_dir)
        assert state_after.active_branch == "feature"


# ── Remote authorization (REQ-004/REQ-008) ───────────────────────────────────


class TestRemoteAuthorization:
    def test_pull_rejects_unauthorized_remote(self) -> None:
        """The authorization check runs before any subprocess call, not after a remote access."""
        mock_repo = MagicMock()
        _mock_remote(mock_repo, "origin", "https://evil.example.com/repo.git")
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        with patch("subprocess.Popen") as popen:
            with pytest.raises(GitPolicyError) as exc_info:
                format_pull(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert exc_info.value.code == "remote_not_allowed"
        popen.assert_not_called()

    def test_pull_rejects_unknown_remote_name(self) -> None:
        mock_repo = MagicMock()
        _mock_remote(mock_repo, "origin", REMOTE_URL)
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="nonexistent", branch="main")
        with patch("subprocess.Popen") as popen:
            with pytest.raises(GitPolicyError) as exc_info:
                format_pull(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert exc_info.value.code == "remote_not_allowed"
        popen.assert_not_called()

    def test_pull_refuses_before_the_fetch_can_reach_the_remote(self) -> None:
        """REQ-004: the refusal is the authorization step, so no remote access happens at all."""
        mock_repo = MagicMock()
        _mock_remote(mock_repo, "origin", "https://evil.example.com/repo.git")
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        with patch("subprocess.Popen") as popen:
            with pytest.raises(GitPolicyError, match="remote_not_allowed") as exc_info:
                format_pull(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert exc_info.value.code == "remote_not_allowed"
        popen.assert_not_called()

    def test_push_rejects_unauthorized_remote(self) -> None:
        mock_repo = MagicMock()
        _mock_remote(mock_repo, "origin", "https://evil.example.com/repo.git")
        state = _make_state(_repo=mock_repo)
        req = GitPushRequest(
            repo_path=REPO_PATH, remote="origin", branch="main", dry_run=False
        )
        with pytest.raises(GitPolicyError) as exc_info:
            format_push(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert exc_info.value.code == "remote_not_allowed"
        mock_repo.git.push.assert_not_called()

    def test_push_dry_run_also_rejects_unauthorized_remote(self) -> None:
        mock_repo = MagicMock()
        _mock_remote(mock_repo, "origin", "https://evil.example.com/repo.git")
        state = _make_state(_repo=mock_repo)
        req = GitPushRequest(
            repo_path=REPO_PATH, remote="origin", branch="main", dry_run=True
        )
        with pytest.raises(GitPolicyError) as exc_info:
            format_push(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert exc_info.value.code == "remote_not_allowed"

    def test_rejection_message_redacts_credentials(self) -> None:
        """REQ-003: the raw credential must never appear in the rejection message."""
        mock_repo = MagicMock()
        _mock_remote(
            mock_repo, "origin", "https://user:supersecret@evil.example.com/repo.git"
        )
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        with pytest.raises(GitServiceError) as exc_info:
            format_pull(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert "supersecret" not in str(exc_info.value)
        assert "***@evil.example.com" in str(exc_info.value)

    def test_authorized_remote_proceeds(self) -> None:
        mock_repo = MagicMock()
        mock_repo.index.unmerged_blobs.return_value = []
        _mock_remote(mock_repo, "origin")
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        proc = _fake_process(stdout="pull output")
        with patch("subprocess.Popen", return_value=proc), _snapshot_returns(state):
            result = format_pull(state, req, cfg=_authorized_cfg(REMOTE_URL))
        assert result == "pull output"

    def test_equivalent_config_spelling_authorizes_the_same_remote(self) -> None:
        """REQ-003: an operator list written with a different spelling authorizes consistently."""
        mock_repo = MagicMock()
        mock_repo.index.unmerged_blobs.return_value = []
        _mock_remote(mock_repo, "origin", "https://Example.com:443/repo.git")
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        proc = _fake_process(stdout="pull output")
        with patch("subprocess.Popen", return_value=proc), _snapshot_returns(state):
            result = format_pull(
                state, req, cfg=_authorized_cfg("https://user@example.com/repo")
            )
        assert result == "pull output"

    def test_scp_like_config_entry_authorizes_the_same_remote(self) -> None:
        mock_repo = MagicMock()
        mock_repo.index.unmerged_blobs.return_value = []
        _mock_remote(mock_repo, "origin", "ssh://git@example.com/repo.git")
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        proc = _fake_process(stdout="pull output")
        with patch("subprocess.Popen", return_value=proc), _snapshot_returns(state):
            result = format_pull(
                state, req, cfg=_authorized_cfg("git@example.com:repo")
            )
        assert result == "pull output"

    def test_file_url_is_refused_even_when_it_is_listed(self) -> None:
        """A `file://` entry could point outside allowed_repo_paths, so it is refused."""
        mock_repo = MagicMock()
        _mock_remote(mock_repo, "origin", "file:///tmp/repo")
        state = _make_state(_repo=mock_repo)
        req = GitPullRequest(repo_path=REPO_PATH, remote="origin", branch="main")
        with pytest.raises(GitPolicyError) as exc_info:
            format_pull(state, req, cfg=_authorized_cfg("file:///tmp/repo"))
        assert exc_info.value.code == "remote_not_allowed"
        mock_repo.git.pull.assert_not_called()


class TestRemoteIdentity:
    """REQ-003: authorization compares the canonical identity, never the raw string."""

    def test_equivalent_spellings_share_one_identity(self) -> None:
        for spelling in (
            "https://Example.com/repo.git",
            "https://example.com:443/repo",
            "https://user@example.com/repo/",
            "https://example.com/repo",
        ):
            assert remote_identity(spelling) == "https://example.com/repo"

    def test_scp_like_form_shares_the_ssh_identity(self) -> None:
        assert remote_identity("git@example.com:repo.git") == "ssh://example.com/repo"
        assert (
            remote_identity("ssh://git@example.com/repo.git")
            == "ssh://example.com/repo"
        )

    def test_non_default_port_stays_part_of_the_identity(self) -> None:
        assert remote_identity("https://example.com:8443/repo") == (
            "https://example.com:8443/repo"
        )

    def test_unsupported_forms_return_none(self) -> None:
        for url in ("file:///tmp/repo", "/tmp/repo", "git://example.com/repo", ""):
            assert remote_identity(url) is None


class TestAuthorizationPrecedesAnyGitProcess:
    """A refused remote starts no `git` process, and the checks run in a fixed order.

    The write runs through `subprocess.Popen`, so this is the call that must not happen.
    """

    @pytest.mark.parametrize(
        ("remote_url", "allowed", "reason"),
        [
            (None, "https://other.example.com/repo.git", "resolves to no URL"),
            (
                "file:///tmp/repo",
                "https://other.example.com/repo.git",
                "is not an accepted remote form",
            ),
            (
                REMOTE_URL,
                "https://other.example.com/repo.git",
                "is not an authorized remote",
            ),
        ],
    )
    @pytest.mark.parametrize(
        ("write", "request_type", "dry_run"),
        [
            (format_pull, GitPullRequest, False),
            (format_push, GitPushRequest, False),
            (format_push, GitPushRequest, True),
        ],
    )
    def test_refused_remote_starts_no_process(
        self,
        write,
        request_type,
        dry_run: bool,
        remote_url: str | None,
        allowed: str,
        reason: str,
    ) -> None:
        mock_repo = MagicMock()
        if remote_url is None:
            mock_repo.remotes = []
        else:
            _mock_remote(mock_repo, "origin", remote_url)
        fields: dict[str, object] = {
            "repo_path": REPO_PATH,
            "remote": "origin",
            "branch": "main",
        }
        if request_type is GitPushRequest:
            fields["dry_run"] = dry_run
        req = request_type(**fields)
        with patch("subprocess.Popen") as popen:
            with pytest.raises(GitPolicyError, match=reason) as raised:
                write(_make_state(_repo=mock_repo), req, cfg=_authorized_cfg(allowed))
        assert raised.value.code == "remote_not_allowed"
        popen.assert_not_called()
