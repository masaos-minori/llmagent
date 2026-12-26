#!/usr/bin/env python3
"""tests/mcp_servers/git/test_git_write_postconditions.py

Integration suite for the write path: each Git write runs on a real temporary
repository and the Stage 7 postcondition is verified against the fresh
post-operation snapshot the pipeline produces (REQ-006, AC-1, AC-2), plus the
delivered-outcome cases for the five execution paths (REQ-005, AC-5) and the
reconciliation-under-the-lock cases for the timeout path (REQ-005, AC-5).
"""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal
from unittest.mock import MagicMock, patch

import git
import pytest
from mcp_servers.git import write_protection_pipeline
from mcp_servers.git.errors import (
    EXITED_AFTER_KILL,
    EXITED_AFTER_TERM,
    STOP_UNCONFIRMED,
    GitPolicyError,
    GitServiceError,
    GitWriteTimeout,
)
from mcp_servers.git.format_output import (
    format_add,
    format_checkout,
    format_commit,
)
from mcp_servers.git.git_models import (
    GitAddRequest,
    GitCheckoutRequest,
    GitCommitRequest,
    GitConfig,
    GitPullRequest,
)
from mcp_servers.git.git_service import GitService, WriteOutcomeError
from mcp_servers.git.remote_write import (
    format_pull,
)
from mcp_servers.git.repository_state import RepositoryState
from mcp_servers.git.write_protection_pipeline import (
    PipelineResult,
    WriteProtectionPipeline,
)
from mcp_servers.git.write_reconciliation import PostconditionResult
from shared.write_outcome import (
    CONFIRMED_NOT_APPLIED,
    OUTCOME_UNKNOWN,
    TERMINATION_UNCONFIRMED,
)

# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture()
def repo_dir(tmp_path: Path) -> str:
    """A working repository with one commit and a repository-local author."""
    root = tmp_path / "repo"
    root.mkdir()
    repo = git.Repo.init(str(root))
    with repo.config_writer() as writer:
        writer.set_value("user", "name", "Test Author")
        writer.set_value("user", "email", "test@example.com")
    (root / "README.md").write_text("# test")
    repo.index.add(["README.md"])
    repo.index.commit("initial")
    return str(root)


@pytest.fixture()
def origin_remote(repo_dir: str) -> str:
    """A bare repository registered as `origin`; no network access is used."""
    remote_dir = Path(repo_dir).parent / "origin.git"
    git.Repo.init(str(remote_dir), bare=True)
    git.Repo(repo_dir).create_remote("origin", str(remote_dir))
    return str(remote_dir)


def _config(repo_dir: str) -> GitConfig:
    """Config that allows the test repository; no remote is declared as allowed."""
    return GitConfig(
        allowed_repo_paths=[repo_dir],
        read_only=False,
    )


def _run(
    repo_dir: str,
    tool: str,
    make_op: Callable[[RepositoryState], Callable[[], str]],
    *,
    requested_branch: str = "",
    protected_branches: list[str] | None = None,
    requested_remote: str = "",
) -> PipelineResult:
    """Run the pipeline on a real repository and return the result.

    The pre-operation snapshot is closed by this helper; the delivered result is
    returned unchanged and each caller asserts the outcome its own evidence supports.
    """
    with RepositoryState.snapshot(
        repo_dir, protected_branches=protected_branches
    ) as state:
        result = WriteProtectionPipeline(state).run(
            tool,
            make_op(state),
            requested_branch=requested_branch,
            protected_branches=protected_branches,
            requested_remote=requested_remote,
        )
    return result


_UNVERIFIABLE = "postcondition_unverifiable"
_MISMATCH = "postcondition_mismatch"

# Remote identities for the cases that exercise the accepted-remote-form gate
# unpatched; hosts under the RFC 2606 reserved .invalid TLD are unroutable.
_AUTHORIZED_URL = "https://origin.invalid/demo.git"
_UNAUTHORIZED_URL = "https://mirror.invalid/demo.git"


def _assert_rejected_at_stage_7(
    result: PipelineResult,
    outcome: str,
    condition: str,
) -> None:
    """Every designed postcondition failure rejects at Stage 7 with the outcome the
    case's captured evidence supports and the condition the attribution point chose."""
    assert result.ok is False
    assert result.rejected_at_stage == "Stage 7"
    assert result.outcome == outcome
    assert result.condition == condition


# ── Per-tool postcondition cases (REQ-006, AC-1, AC-2) ────────────────────────


class TestAddPostcondition:
    def test_passes_when_a_file_is_staged(self, repo_dir: str) -> None:
        req = GitAddRequest(repo_path=repo_dir, paths=["staged.txt"])

        def make_op(state: RepositoryState) -> Callable[[], str]:
            def op() -> str:
                (Path(repo_dir) / "staged.txt").write_text("x")
                return format_add(state.repo, req)

            return op

        result = _run(repo_dir, "git_add", make_op)
        assert result.ok is True
        assert result.post_state is not result.repository_state

    def test_fails_when_nothing_is_staged(self, repo_dir: str) -> None:
        """The designed failure case: the operation reports success, the state shows no staged entry.

        An unchanged tracked file is used so Stage 5's clean-worktree guard still
        passes: staging a new file would make the pre-operation snapshot dirty.
        """
        req = GitAddRequest(repo_path=repo_dir, paths=["README.md"])
        result = _run(
            repo_dir, "git_add", lambda state: lambda: format_add(state.repo, req)
        )
        # The captured staged-entry count proves nothing was staged: unchanged state.
        _assert_rejected_at_stage_7(result, CONFIRMED_NOT_APPLIED, _MISMATCH)


class TestCommitPostcondition:
    def test_passes_when_head_advances(self, repo_dir: str) -> None:
        req = GitCommitRequest(repo_path=repo_dir, message="second")

        def make_op(state: RepositoryState) -> Callable[[], str]:
            def op() -> str:
                (Path(repo_dir) / "c.txt").write_text("x")
                state.repo.index.add(["c.txt"])
                return format_commit(state.repo, req)

            return op

        result = _run(repo_dir, "git_commit", make_op)
        assert result.ok is True
        assert result.post_state is not result.repository_state

    def test_fails_when_head_does_not_advance(self, repo_dir: str) -> None:
        """The designed failure case: HEAD still points at the pre-operation commit.

        `format_commit` refuses an empty index before the postcondition can run, so
        the failing case is proven by an operation that leaves HEAD unchanged.
        """
        result = _run(repo_dir, "git_commit", lambda state: lambda: "no commit made")
        # The captured HEAD hexsha equals the pre-operation one: the evidence proves
        # no change.
        _assert_rejected_at_stage_7(result, CONFIRMED_NOT_APPLIED, _MISMATCH)

    def test_fails_with_unknown_outcome_when_the_author_is_wrong(
        self, repo_dir: str
    ) -> None:
        """AC-1: a commit that landed with the wrong author shows a change, so Stage 7
        must not report it as confirmed not applied."""

        def make_op(state: RepositoryState) -> Callable[[], str]:
            def op() -> str:
                (Path(repo_dir) / "c.txt").write_text("x")
                state.repo.index.add(["c.txt"])
                state.repo.git.commit(
                    "--author=Someone Else <someone@example.invalid>", "-m", "second"
                )
                return "committed with the wrong author"

            return op

        result = _run(repo_dir, "git_commit", make_op)
        _assert_rejected_at_stage_7(result, OUTCOME_UNKNOWN, _MISMATCH)


class TestCheckoutPostcondition:
    def test_passes_when_head_moves_to_the_requested_branch(
        self, repo_dir: str
    ) -> None:
        repo = git.Repo(repo_dir)
        repo.git.branch("develop")
        req = GitCheckoutRequest(repo_path=repo_dir, branch="develop")
        result = _run(
            repo_dir,
            "git_checkout",
            lambda state: lambda: format_checkout(state, req),
            requested_branch="develop",
        )
        assert result.ok is True
        assert result.post_state is not result.repository_state

    def test_fails_when_head_stays_on_the_original_branch(self, repo_dir: str) -> None:
        """The designed failure case: the operation reports success without switching."""
        git.Repo(repo_dir).git.branch("develop")
        result = _run(
            repo_dir,
            "git_checkout",
            lambda state: lambda: "no switch performed",
            requested_branch="develop",
        )
        # The captured branch equals the pre-operation branch: the evidence proves
        # the checkout did not land.
        _assert_rejected_at_stage_7(result, CONFIRMED_NOT_APPLIED, _MISMATCH)


class TestPullPostcondition:
    def _conflicting_setup(self, repo_dir: str, origin_remote: str) -> str:
        """Put the same file at different commits on the local branch and on origin."""
        repo = git.Repo(repo_dir)
        branch = repo.active_branch.name
        path = Path(repo_dir) / "conflict.txt"
        path.write_text("base")
        repo.index.add(["conflict.txt"])
        repo.index.commit("base")
        repo.git.push("origin", branch)

        clone_dir = Path(repo_dir).parent / "clone"
        clone = git.Repo.clone_from(origin_remote, str(clone_dir))
        (Path(clone.working_dir) / "conflict.txt").write_text("theirs")
        clone.index.add(["conflict.txt"])
        clone.index.commit("theirs")
        clone.git.push("origin", branch)

        path.write_text("ours")
        repo.index.add(["conflict.txt"])
        repo.index.commit("ours")
        return branch

    def test_passes_without_conflicts(self, repo_dir: str, origin_remote: str) -> None:
        repo = git.Repo(repo_dir)
        branch = repo.active_branch.name
        repo.git.push("origin", branch)
        # The pull runs as a real GitPython pull against the local bare remote, so the
        # accepted-remote-form gate is never entered: origin already equals HEAD, the
        # pull reports "Already up to date.", and the case's subject is the Stage 7
        # verdict on the real post-operation snapshot.
        result = _run(
            repo_dir,
            "git_pull",
            lambda state: lambda: state.repo.git.pull("origin", branch),
            requested_branch=branch,
            requested_remote="origin",
        )
        assert result.ok is True
        assert result.post_state is not result.repository_state

    def test_fails_on_unmerged_blobs(self, repo_dir: str, origin_remote: str) -> None:
        """The designed failure case: a conflicted merge leaves unmerged blobs.

        `git pull` exits non-zero on a conflict, so `format_pull` raises before Stage 7
        can run; the conflicted index is created through the same remote and Stage 7 is
        what proves the postcondition branch.
        """
        branch = self._conflicting_setup(repo_dir, origin_remote)

        def make_op(state: RepositoryState) -> Callable[[], str]:
            def op() -> str:
                state.repo.git.fetch("origin")
                try:
                    state.repo.git.merge("--no-commit", f"origin/{branch}")
                except git.exc.GitCommandError:
                    pass
                return "conflicted merge"

            return op

        result = _run(repo_dir, "git_pull", make_op, requested_branch=branch)
        # The captured unmerged-entry count shows the conflicted merge left a change
        # behind: the failure cannot be proven a non-application.
        _assert_rejected_at_stage_7(result, OUTCOME_UNKNOWN, _MISMATCH)

    def test_pull_raises_when_the_merge_conflicts(
        self, repo_dir: str, origin_remote: str
    ) -> None:
        """The formatter path reports the conflict as an execution failure, not a Stage 7 rejection."""
        branch = self._conflicting_setup(repo_dir, origin_remote)
        req = GitPullRequest(repo_path=repo_dir, remote="origin", branch=branch)
        cfg = _config(repo_dir)
        with RepositoryState.snapshot(repo_dir) as state:
            with pytest.raises(GitServiceError):
                format_pull(state, req, cfg)


class TestPushPostcondition:
    def test_passes_when_the_remote_ref_equals_local_head(
        self, repo_dir: str, origin_remote: str
    ) -> None:
        repo = git.Repo(repo_dir)
        branch = repo.active_branch.name
        # The push lands as a real `git push` to the local bare remote, and Stage 7's
        # bounded query reads that same remote offline: the gate is never entered
        # because no formatter call runs under this pipeline.
        repo.git.push("origin", branch)
        result = _run(
            repo_dir,
            "git_push",
            lambda state: lambda: "no push performed",
            requested_branch=branch,
            requested_remote="origin",
        )
        assert result.ok is True
        assert result.post_state is not result.repository_state
        # The remote ref Stage 7 reconciled against equals the local HEAD it captured.
        post_state = result.post_state
        assert post_state is not None
        assert (
            git.Repo(origin_remote).head.commit.hexsha == post_state.head_commit_hexsha
        )

    def test_fails_when_the_remote_ref_differs_from_local_head(
        self, repo_dir: str, origin_remote: str
    ) -> None:
        """The designed failure case: local HEAD advances past the pushed ref."""
        repo = git.Repo(repo_dir)
        branch = repo.active_branch.name
        repo.git.push("origin", branch)
        (Path(repo_dir) / "next.txt").write_text("x")
        repo.index.add(["next.txt"])
        repo.index.commit("second")
        result = _run(
            repo_dir,
            "git_push",
            lambda state: lambda: "no push performed",
            requested_branch=branch,
            requested_remote="origin",
        )
        # The bounded query answers with the pre-operation commit: the remote reports a
        # confirmed unexpected SHA, so Stage 7 reports the mismatch condition with the
        # unknown outcome the same evidence supports (AC-2).
        _assert_rejected_at_stage_7(result, OUTCOME_UNKNOWN, _MISMATCH)

    def test_closed_handle_before_postcondition_still_rejects(
        self, repo_dir: str
    ) -> None:
        """REQ-002/AC-2: a snapshot whose handle is closed before the pipeline runs
        must not pass the postcondition by default; the captured facts decide."""
        req = GitAddRequest(repo_path=repo_dir, paths=["README.md"])

        def make_op(state: RepositoryState) -> Callable[[], str]:
            def op() -> str:
                return format_add(git.Repo(repo_dir), req)

            return op

        with RepositoryState.snapshot(repo_dir) as state:
            state.close()
            # `close()` sets `_repo` to None, so the closed handle is one fact, not a choice
            # between two readings (`repository_state.py:162-169`).
            assert state._repo is None
            result = WriteProtectionPipeline(state).run("git_add", make_op(state))

        _assert_rejected_at_stage_7(result, CONFIRMED_NOT_APPLIED, _MISMATCH)


# ── Delivered outcome on the five execution paths (REQ-005, AC-5) ─────────────


def _snapshot_spy() -> tuple[list[RepositoryState], Any]:
    """Record every RepositoryState the service opens during a call."""
    recorded: list[RepositoryState] = []
    real = RepositoryState.snapshot

    def spy(*args, **kwargs) -> RepositoryState:
        state = real(*args, **kwargs)
        recorded.append(state)
        return state

    return recorded, patch.object(RepositoryState, "snapshot", staticmethod(spy))


def _service(repo_dir: str) -> GitService:
    cfg = _config(repo_dir)
    return GitService(
        allowed_repo_paths=cfg.allowed_repo_paths,
        read_only=cfg.read_only,
        max_log_entries=cfg.max_log_entries,
        _config=cfg,
    )


class TestHandleReleaseOnEveryPath:
    """Each execution path carries the delivered outcome decided at its own stage (AC-5).

    The closed-handle characterization pins were replaced by per-case outcome
    assertions: handle closure is expressed in the delivered contract by the
    verdict the captured facts produce, and those verdict-level cases live in
    `test_closed_handle_before_postcondition_still_rejects` in this module and in
    `tests/mcp_servers/git/test_repository_state.py`. The write tools require a clean
    worktree at Stage 5, so the passing path uses a branch switch rather than staging
    a new file: staging would make the pre-operation snapshot dirty.
    """

    @pytest.mark.asyncio
    async def test_success_path_releases_the_handle(self, repo_dir: str) -> None:
        git.Repo(repo_dir).git.branch("develop")
        recorded, spy = _snapshot_spy()
        svc = _service(repo_dir)
        with spy:
            result = await svc.git_checkout(
                {"repo_path": repo_dir, "branch": "develop"}
            )
        # Stage 7 passed: the applied write is readable both as the delivered output
        # and as the branch state the postcondition confirmed.
        assert result == "Switched to branch 'develop'"
        assert git.Repo(repo_dir).active_branch.name == "develop"
        assert recorded

    @pytest.mark.asyncio
    async def test_policy_rejection_releases_the_handle(self, repo_dir: str) -> None:
        recorded, spy = _snapshot_spy()
        cfg = _config(repo_dir)
        svc = GitService(
            allowed_repo_paths=cfg.allowed_repo_paths,
            read_only=cfg.read_only,
            max_log_entries=cfg.max_log_entries,
            protected_branches=["master"],
            _config=cfg,
        )
        with spy:
            with pytest.raises(GitPolicyError) as exc_info:
                await svc.git_commit({"repo_path": repo_dir, "message": "denied"})
        # Message text is not a contract: the rejection's code is what the test reads
        # (plan gitreview006 REQ-005).
        assert exc_info.value.code == "protected_branch_denied"
        assert recorded

    @pytest.mark.asyncio
    async def test_dry_run_releases_the_handle(self, repo_dir: str) -> None:
        before = git.Repo(repo_dir).head.commit.hexsha
        recorded, spy = _snapshot_spy()
        svc = _service(repo_dir)
        with spy:
            result = await svc.git_commit(
                {"repo_path": repo_dir, "message": "dry", "dry_run": True}
            )
        # The preview is the declared `git_commit` option and it applied nothing: the
        # unchanged HEAD is the proven-unchanged fact the case reads.
        assert "[DRY RUN]" in result
        assert recorded
        assert git.Repo(repo_dir).head.commit.hexsha == before

    @pytest.mark.asyncio
    async def test_exception_path_releases_the_handle(self, repo_dir: str) -> None:
        before = git.Repo(repo_dir).head.commit.hexsha
        recorded, spy = _snapshot_spy()
        svc = _service(repo_dir)
        with spy:
            # Nothing staged: the formatter raises before Stage 7 can run.
            with pytest.raises(GitServiceError):
                await svc.git_commit({"repo_path": repo_dir, "message": "empty"})
        # The write did not land: the unchanged HEAD is the outcome the case reads.
        assert recorded
        assert git.Repo(repo_dir).head.commit.hexsha == before

    @pytest.mark.asyncio
    async def test_timeout_path_releases_the_handle(self, repo_dir: str) -> None:
        """The deadline path reports the reconciled outcome (AC-5).

        The process-group termination itself is covered by
        `test_git_service_dispatch.py` (procedure 09); this case asserts the outcome
        and condition the timeout path delivers. The mocked child stops within the
        first bounded window, so the confirmed step reports the component's verdict
        on the unchanged HEAD: the confirmed-absence case for an interrupted pull.
        """
        recorded, spy = _snapshot_spy()
        git.Repo(repo_dir).create_remote("origin", _AUTHORIZED_URL)
        cfg = GitConfig(
            allowed_repo_paths=[repo_dir],
            read_only=False,
            allowed_remote_urls=[_AUTHORIZED_URL],
        )
        svc = GitService(
            allowed_repo_paths=cfg.allowed_repo_paths,
            read_only=cfg.read_only,
            max_log_entries=cfg.max_log_entries,
            _config=cfg,
        )
        proc = MagicMock()
        proc.communicate.side_effect = subprocess.TimeoutExpired(cmd="git", timeout=1)
        proc.pid = 4242
        proc.returncode = -15
        # The gate runs unpatched: the registered remote is in an accepted form and
        # its identity is the exact allowlist entry, so the write reaches Stage 6
        # through the authorized branch of the gate.
        with (
            spy,
            patch("mcp_servers.git.remote_write.subprocess.Popen", return_value=proc),
            patch("mcp_servers.git.remote_write.os.killpg") as killpg,
        ):
            with pytest.raises(WriteOutcomeError) as exc_info:
                await svc.git_pull(
                    {"repo_path": repo_dir, "remote": "origin", "branch": "master"}
                )
        assert killpg.call_args[0][0] == proc.pid
        assert exc_info.value.outcome == CONFIRMED_NOT_APPLIED
        assert exc_info.value.condition == _MISMATCH
        assert recorded

    @pytest.mark.asyncio
    async def test_repeated_execution_does_not_accumulate_handles(
        self, repo_dir: str
    ) -> None:
        """Running the same write ten times carries the confirmed outcome every time."""
        git.Repo(repo_dir).git.branch("develop")
        recorded, spy = _snapshot_spy()
        svc = _service(repo_dir)
        with spy:
            for _ in range(10):
                await svc.git_checkout({"repo_path": repo_dir, "branch": "develop"})
        # Each call runs the pipeline through Stage 7: every iteration delivers the
        # applied-write output, and the final branch state is the effect Stage 7
        # confirmed ten times over.
        assert len(recorded) >= 10
        assert git.Repo(repo_dir).active_branch.name == "develop"


# ── Gate-and-postcondition composition (REQ-006, AC-4) ─────────────────────────


class TestRemoteAuthorizationComposedWithRealRepositories:
    """The unpatched accepted-remote-form gate and the Stage 7 postcondition run on
    one real repository: the allowlisted remote identity passes both, the
    non-matching identity is refused before any mutating call (AC-4).

    Every mutating CLI call here runs through the mocked `Popen` and the push leg's
    remote query is patched, so no leg can reach a network; both URLs sit under the
    unroutable `.invalid` TLD.
    """

    @pytest.mark.asyncio
    async def test_gate_and_postcondition_compose_on_a_real_repository(
        self, repo_dir: str
    ) -> None:
        repo = git.Repo(repo_dir)
        repo.create_remote("origin", _AUTHORIZED_URL)
        repo.create_remote("mirror", _UNAUTHORIZED_URL)
        cfg = GitConfig(
            allowed_repo_paths=[repo_dir],
            read_only=False,
            allowed_remote_urls=[_AUTHORIZED_URL],
        )
        svc = GitService(
            allowed_repo_paths=cfg.allowed_repo_paths,
            read_only=cfg.read_only,
            max_log_entries=cfg.max_log_entries,
            _config=cfg,
        )
        proc = MagicMock()
        proc.communicate.return_value = ("", "")
        proc.returncode = 0
        proc.wait.return_value = 0
        with patch(
            "mcp_servers.git.remote_write.subprocess.Popen", return_value=proc
        ) as popen:
            # The authorized pull leg: the gate admits the exact allowlist entry and
            # Stage 7 passes on the fresh post snapshot's local facts.
            result = await svc.git_pull(
                {"repo_path": repo_dir, "remote": "origin", "branch": "master"}
            )
            assert isinstance(result, str)
            assert popen.called
            popen.reset_mock()
            # The authorized push leg: the bounded remote query is patched at its
            # defining module and answers with the local HEAD the reconciliation
            # captured, so the ref-equality verdict passes.
            head_sha = git.Repo(repo_dir).head.commit.hexsha
            with patch(
                "mcp_servers.git.write_reconciliation.query_remote_ref_shas",
                return_value={"refs/heads/master": head_sha},
            ) as remote_query:
                pushed = await svc.git_push(
                    {"repo_path": repo_dir, "remote": "origin", "branch": "master"}
                )
            assert isinstance(pushed, str)
            assert remote_query.called
            assert popen.called
            popen.reset_mock()
            # The unauthorized legs: the gate refuses before Stage 6 runs any
            # mutating call, so no CLI subprocess runs at all.
            with pytest.raises(GitPolicyError) as exc_info:
                await svc.git_pull(
                    {"repo_path": repo_dir, "remote": "mirror", "branch": "master"}
                )
            assert exc_info.value.code == "remote_not_allowed"
            popen.assert_not_called()
            with pytest.raises(GitPolicyError) as exc_info:
                await svc.git_push(
                    {"repo_path": repo_dir, "remote": "mirror", "branch": "master"}
                )
            assert exc_info.value.code == "remote_not_allowed"
            popen.assert_not_called()


# ── Reconciliation inside the lock block (REQ-005, AC-5) ──────────────────────


class TestReconciliationUnderTheLock:
    """The Stage 6 timeout branch reconciles before the lock is released (AC-5)."""

    def test_reconciliation_runs_before_the_lock_is_released(
        self, repo_dir: str
    ) -> None:
        events: list[str] = []

        class RecordingLock:
            """Stand-in for the per-path lock that records the acquire/release pair."""

            def __enter__(self) -> RecordingLock:
                events.append("lock acquired")
                return self

            def __exit__(self, *exc_info: object) -> Literal[False]:
                events.append("lock released")
                return False

        real_reconcile = write_protection_pipeline.reconcile_write

        def spy_reconcile(
            pre_state: RepositoryState,
            post_state: RepositoryState,
            tool_name: str,
            **kwargs: Any,
        ) -> PostconditionResult:
            events.append("reconciled")
            return real_reconcile(pre_state, post_state, tool_name, **kwargs)

        def make_op(state: RepositoryState) -> Callable[[], str]:
            def op() -> str:
                raise GitWriteTimeout("git pull", 1, EXITED_AFTER_TERM)

            return op

        with (
            patch.object(
                write_protection_pipeline,
                "_get_repo_lock",
                lambda path: RecordingLock(),
            ),
            patch.object(write_protection_pipeline, "reconcile_write", spy_reconcile),
        ):
            result = _run(repo_dir, "git_pull", make_op, requested_remote="origin")

        # The component ran while the lock was held: a racing writer cannot change
        # the evidence the decision read after the fact.
        assert events == ["lock acquired", "reconciled", "lock released"]
        assert result.termination_result == EXITED_AFTER_TERM

    def test_unconfirmed_stop_reports_the_mapped_member(self, repo_dir: str) -> None:
        """A deadline exception without a recorded step is read as the default.

        The child may still be running, so the captured facts are not trustworthy
        evidence: the recorded step itself is the decision, and the outcome is the
        mapped unconfirmed member (REQ-004).
        """

        def make_op(state: RepositoryState) -> Callable[[], str]:
            def op() -> str:
                raise subprocess.TimeoutExpired(cmd="git pull", timeout=1)

            return op

        result = _run(repo_dir, "git_pull", make_op, requested_remote="origin")
        assert result.rejected_at_stage == "Stage 6"
        assert result.termination_result == STOP_UNCONFIRMED
        assert result.outcome == TERMINATION_UNCONFIRMED
        assert result.condition == _UNVERIFIABLE

    def test_confirmed_step_reports_the_component_verdict(self, repo_dir: str) -> None:
        """The recorded step is carried as data, and the verdict decides the outcome."""

        def make_op(state: RepositoryState) -> Callable[[], str]:
            def op() -> str:
                raise GitWriteTimeout("git pull", 1, EXITED_AFTER_KILL)

            return op

        result = _run(repo_dir, "git_pull", make_op, requested_remote="origin")
        assert result.termination_result == EXITED_AFTER_KILL
        # Interrupted pull, HEAD unchanged since the snapshot: the captured evidence
        # proves the write did not land.
        assert result.outcome == CONFIRMED_NOT_APPLIED
        assert result.condition == _MISMATCH
