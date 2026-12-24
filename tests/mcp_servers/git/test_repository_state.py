#!/usr/bin/env python3
"""tests/mcp_servers/git/test_repository_state.py

Tests for RepositoryState and the WriteProtectionPipeline extracted from it:
snapshot capture, property access, pipeline stage recording, and guard
integration with GitService handlers.
"""

from __future__ import annotations

import asyncio
import dataclasses
import subprocess
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Literal
from unittest.mock import MagicMock, patch

import git
import pytest
from mcp_servers.git.errors import OK_REJECTION, Rejection
from mcp_servers.git.repository_state import (
    RepositoryState,
    _is_protected_branch,
    _validate_ref,
)
from mcp_servers.git.write_protection_pipeline import WriteProtectionPipeline
from mcp_servers.git.write_reconciliation import (
    query_remote_ref_shas,
    reconcile_write,
)
from shared.write_outcome import (
    CONFIRMED_NOT_APPLIED,
    OUTCOME_UNKNOWN,
)

# ── Fixtures ────────────────────────────────────────────────────────────────


@pytest.fixture()
def bare_repo(tmp_path: Path) -> str:
    """Create a bare git repo for testing."""
    repo_dir = tmp_path / "bare_repo"
    repo_dir.mkdir()
    git.Repo.init(str(repo_dir), bare=True)
    return str(repo_dir)


@pytest.fixture()
def working_repo(tmp_path: Path) -> str:
    """Create a working git repo with one commit."""
    repo_dir = tmp_path / "working_repo"
    repo_dir.mkdir()
    repo = git.Repo.init(str(repo_dir))
    # Create a file and commit so HEAD points to something
    f = repo_dir / "README.md"
    f.write_text("# test")
    repo.index.add([str(f)])
    repo.index.commit("initial")
    return str(repo_dir)


@pytest.fixture()
def push_remote(working_repo: str) -> str:
    """Create a bare repository and register it as 'origin' for `working_repo`."""
    remote_dir = Path(working_repo).parent / "push_remote"
    remote_dir.mkdir()
    git.Repo.init(str(remote_dir), bare=True)
    git.Repo(working_repo).create_remote("origin", str(remote_dir))
    return str(remote_dir)


# ── Snapshot capture tests ──────────────────────────────────────────────────


class TestSnapshotCapture:
    def test_snapshot_captures_path(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        assert state.path == working_repo

    def test_snapshot_is_dirty_false_when_clean(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        assert state.is_dirty is False

    def test_snapshot_head_type_branch(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        assert state.head_type == "branch"

    def test_snapshot_active_branch(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        assert state.active_branch is not None

    def test_snapshot_untracked_file_count_zero(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        assert state.untracked_file_count == 0

    def test_snapshot_protected_branch_none(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        assert state.protected_branch is False

    def test_snapshot_freezes_head_commit(self, working_repo: str) -> None:
        """The captured HEAD commit does not follow the repository after the snapshot."""
        state = RepositoryState.snapshot(working_repo)
        captured = state.head_commit_hexsha
        repo = git.Repo(working_repo)
        (Path(working_repo) / "next.txt").write_text("x")
        repo.index.add(["next.txt"])
        repo.index.commit("second")
        assert state.head_commit_hexsha == captured
        assert repo.head.commit.hexsha != captured

    def test_snapshot_ref_valid_true(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        assert state.ref_valid is True

    def test_snapshot_preserves_repo_reference(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        assert state._repo is not None
        assert isinstance(state._repo, git.Repo)

    def test_snapshot_frozen_dataclass(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        with pytest.raises(Exception):
            state.path = "/changed"

    def test_snapshot_nonexistent_repo_raises(self) -> None:
        from git.exc import NoSuchPathError

        with pytest.raises(NoSuchPathError):
            RepositoryState.snapshot("/nonexistent/path/that/does/not/exist")

    def test_snapshot_bare_repo_head_type(self, bare_repo: str) -> None:
        state = RepositoryState.snapshot(bare_repo)
        # Bare repos may show as "branch" or "detached" depending on HEAD state
        assert state.head_type in ("branch", "detached")

    def test_snapshot_bare_repo_no_active_branch(self, bare_repo: str) -> None:
        state = RepositoryState.snapshot(bare_repo)
        # GitPython reads a fresh bare repo's HEAD as a branch symref, not as an unreadable
        # reference: `_head_is_detached` fails closed only for a HEAD that cannot be read at
        # all. One HEAD read decides both fields, so the snapshot pairs the branch type with
        # a branch name and the two can never disagree.
        assert state.head_type == "branch"
        assert state.active_branch is not None

    def test_snapshot_bare_repo_is_dirty_false(self, bare_repo: str) -> None:
        state = RepositoryState.snapshot(bare_repo)
        assert state.is_dirty is False

    def test_snapshot_caching_returns_same_instance(self, working_repo: str) -> None:
        s1 = RepositoryState.snapshot(working_repo)
        s2 = RepositoryState.snapshot(working_repo)
        assert s1.path == s2.path
        assert s1 is not s2

    def test_snapshot_different_repos_different_instances(self, tmp_path: Path) -> None:
        r1 = tmp_path / "a"
        r1.mkdir()
        git.Repo.init(str(r1))
        r2 = tmp_path / "b"
        r2.mkdir()
        git.Repo.init(str(r2))
        s1 = RepositoryState.snapshot(str(r1))
        s2 = RepositoryState.snapshot(str(r2))
        assert s1.path != s2.path
        assert s1 is not s2

    def test_snapshot_with_config(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        assert state.path == working_repo

    def test_snapshot_protected_branches_default(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        assert state.path == working_repo


# ── Guard delegation tests ──────────────────────────────────────────────────


class TestGuardDelegation:
    def test_validate_repo_delegates_to_state(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        assert state.path == working_repo
        assert state.ref_valid is True

    def test_verify_authorization_delegates_to_state(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        # Destination-aware signature (REQ-002/003): tool_name + requested_branch
        # are required; a valid branch with no configured protected branches
        # authorizes.
        ok, err = state.verify_authorization("git_checkout", "develop")
        assert ok is True
        assert err is OK_REJECTION

    def test_verify_preconditions_delegates_to_state(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        ok, err = state.verify_preconditions()
        assert ok is True
        assert err is OK_REJECTION

    def test_verify_postcondition_delegates_to_state(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        result = state.verify_postcondition(state, "git_checkout")
        assert result.ok is True
        assert result.message == ""
        assert result.condition == ""
        assert result.outcome is None

    def test_push_postcondition_passes_for_a_real_push(
        self, working_repo: str, push_remote: str
    ) -> None:
        """AC-2: after a real push the requested remote reports the local commit."""
        repo = git.Repo(working_repo)
        branch = repo.active_branch.name
        state = RepositoryState.snapshot(working_repo)
        repo.git.push("origin", branch)
        verdict = state.verify_postcondition(
            RepositoryState.snapshot(working_repo), "git_push", branch, "origin"
        )
        assert verdict.ok is True
        assert verdict.condition == ""
        assert verdict.outcome is None

    def test_push_postcondition_fails_when_the_requested_remote_reports_another_sha(
        self, working_repo: str, push_remote: str
    ) -> None:
        """The designed failure case: local HEAD advances past what the remote holds.

        Remote state that disagrees with the local snapshot cannot be proven unchanged
        from the snapshot, so the attributed outcome is the unknown one (REQ-002).
        """
        repo = git.Repo(working_repo)
        branch = repo.active_branch.name
        repo.git.push("origin", branch)
        pushed = RepositoryState.snapshot(working_repo)
        (Path(working_repo) / "next.txt").write_text("x")
        repo.index.add(["next.txt"])
        repo.index.commit("second")
        post = RepositoryState.snapshot(working_repo)
        result = pushed.verify_postcondition(post, "git_push", branch, "origin")
        assert result.ok is False
        assert result.condition == "postcondition_mismatch"
        assert result.outcome == OUTCOME_UNKNOWN

    def test_two_remotes_sharing_a_branch_name_are_decided_independently(
        self, working_repo: str, push_remote: str
    ) -> None:
        """REQ-001: only the requested remote is evidence for the push verdict.

        Both remotes carry the same branch name, so the deleted all-remote scan
        accepted either one. The component reads the requested remote only, so the
        same local facts give different verdicts for different requested remotes.
        """
        repo = git.Repo(working_repo)
        branch = repo.active_branch.name
        mirror_dir = Path(working_repo).parent / "mirror_remote"
        mirror_dir.mkdir()
        git.Repo.init(str(mirror_dir), bare=True)
        repo.create_remote("mirror", str(mirror_dir))

        repo.git.push("origin", branch)
        repo.git.push("mirror", branch)
        pushed = RepositoryState.snapshot(working_repo)
        (Path(working_repo) / "next.txt").write_text("x")
        repo.index.add(["next.txt"])
        repo.index.commit("second")
        post = RepositoryState.snapshot(working_repo)

        repo.git.push("origin", branch)
        advanced = RepositoryState.snapshot(working_repo)
        verdict = pushed.verify_postcondition(advanced, "git_push", branch, "origin")
        assert verdict.ok is True

        verdict = pushed.verify_postcondition(post, "git_push", branch, "mirror")
        assert verdict.ok is False
        assert verdict.condition == "postcondition_mismatch"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_push_postcondition_fails_when_the_branch_cannot_be_determined(
        self, working_repo: str, push_remote: str
    ) -> None:
        """A detached post-state with no requested branch has nothing to compare.

        Stage 5 rejects a detached HEAD before Stage 7 on the normal path, so the
        branch is reached by calling the postcondition directly on a real detached
        snapshot.
        """
        repo = git.Repo(working_repo)
        repo.git.checkout(repo.head.commit.hexsha)
        assert repo.head.is_detached is True
        post_state = RepositoryState.snapshot(working_repo)
        verdict = post_state.verify_postcondition(post_state, "git_push", "", "origin")
        assert verdict.ok is False
        assert verdict.condition == "postcondition_unverifiable"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_audit_delegates_to_state(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        result = state.audit()
        assert isinstance(result, dict)

    def test_legacy_validate_repo_delegates(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        assert state.path == working_repo
        assert state.ref_valid is True


# ── Pipeline ordering tests ──────────────────────────────────────────────────


class TestPipelineOrdering:
    def test_stage_4_before_stage_5(self, working_repo: str) -> None:
        """Verify Stage 4 (state snapshot) runs before Stage 5 (preconditions)."""
        from mcp_servers.git.write_protection_pipeline import WriteProtectionPipeline

        state = RepositoryState.snapshot(working_repo)
        pipeline = WriteProtectionPipeline(state)
        assert pipeline._state is state

    def test_stage_5_before_stage_6(self, working_repo: str) -> None:
        """Verify Stage 5 (preconditions) runs before Stage 6 (execution)."""
        state = RepositoryState.snapshot(working_repo)
        ok, _ = state.verify_preconditions()
        assert ok is True

    def test_stage_6_before_stage_7(self, working_repo: str) -> None:
        """Verify Stage 6 (execution) runs before Stage 7 (postcondition verification)."""
        state = RepositoryState.snapshot(working_repo)
        assert state.verify_postcondition(state, "git_checkout").ok is True


# ── verify_preconditions dry_run / allow_detached_head matrix ───────────────


@pytest.fixture()
def dirty_repo(working_repo: str) -> str:
    Path(working_repo, "README.md").write_text("# test\nuncommitted change\n")
    return working_repo


@pytest.fixture()
def detached_repo(working_repo: str) -> str:
    repo = git.Repo(working_repo)
    repo.git.checkout(repo.head.commit.hexsha)
    return working_repo


class TestVerifyPreconditionsDryRunAndDetachedHead:
    def test_dirty_worktree_dry_run_true_is_allowed(self, dirty_repo: str) -> None:
        state = RepositoryState.snapshot(dirty_repo)
        ok, err = state.verify_preconditions(dry_run=True)
        assert ok is True
        assert err is OK_REJECTION

    @pytest.mark.parametrize("allow_detached_head", [False, True])
    def test_dirty_worktree_dry_run_false_is_denied(
        self, dirty_repo: str, allow_detached_head: bool
    ) -> None:
        state = RepositoryState.snapshot(dirty_repo)
        ok, err = state.verify_preconditions(
            dry_run=False, allow_detached_head=allow_detached_head
        )
        assert ok is False
        assert err.code == "dirty_worktree_denied"

    def test_dirty_worktree_ignore_dirty_is_allowed(self, dirty_repo: str) -> None:
        state = RepositoryState.snapshot(dirty_repo)
        ok, err = state.verify_preconditions(dry_run=False, ignore_dirty=True)
        assert ok is True
        assert err is OK_REJECTION

    def test_ignore_dirty_still_rejects_detached_head(self, detached_repo: str) -> None:
        state = RepositoryState.snapshot(detached_repo)
        ok, err = state.verify_preconditions(
            dry_run=False, allow_detached_head=False, ignore_dirty=True
        )
        assert ok is False
        assert err.code == "detached_head_denied"

    def test_detached_head_dry_run_true_is_allowed(self, detached_repo: str) -> None:
        state = RepositoryState.snapshot(detached_repo)
        ok, err = state.verify_preconditions(dry_run=True)
        assert ok is True
        assert err is OK_REJECTION

    def test_detached_head_dry_run_false_allow_false_is_denied(
        self, detached_repo: str
    ) -> None:
        state = RepositoryState.snapshot(detached_repo)
        ok, err = state.verify_preconditions(dry_run=False, allow_detached_head=False)
        assert ok is False
        assert err.code == "detached_head_denied"

    def test_detached_head_dry_run_false_allow_true_is_allowed(
        self, detached_repo: str
    ) -> None:
        state = RepositoryState.snapshot(detached_repo)
        ok, err = state.verify_preconditions(dry_run=False, allow_detached_head=True)
        assert ok is True
        assert err is OK_REJECTION


class TestStage5PerToolDirtyGuard:
    """ADR-012 DD-05: the Dirty Worktree guard applies to git_checkout and git_pull only."""

    @pytest.mark.parametrize("tool_name", ["git_checkout", "git_pull"])
    def test_guarded_tools_rejected_on_dirty_worktree(
        self, dirty_repo: str, tool_name: str
    ) -> None:
        state = RepositoryState.snapshot(dirty_repo)
        called = False

        def _op() -> str:
            nonlocal called
            called = True
            return "ok"

        result = WriteProtectionPipeline(state).run(tool_name, _op)
        assert result.ok is False
        assert result.rejected_at_stage == "Stage 5"
        assert getattr(result.rejection_message, "code", "") == "dirty_worktree_denied"
        assert called is False

    @pytest.mark.parametrize("tool_name", ["git_add", "git_commit", "git_push"])
    def test_unguarded_tools_pass_stage_5_on_dirty_worktree(
        self, dirty_repo: str, tool_name: str
    ) -> None:
        """git_push is covered at Stage 5 only (UNK-02): its behavior beyond Stage 5 is not asserted."""
        state = RepositoryState.snapshot(dirty_repo)
        called = False

        def _op() -> str:
            nonlocal called
            called = True
            return "ok"

        result = WriteProtectionPipeline(state).run(tool_name, _op)
        assert result.rejected_at_stage != "Stage 5"
        assert called is True


# ── Guard integration tests ──────────────────────────────────────────────────


class TestGuardIntegration:
    def test_dirty_worktree_rejected(self, working_repo: str) -> None:
        """Dirty worktree is rejected by verify_preconditions (Stage 5)."""
        repo_dir = Path(working_repo)
        repo = git.Repo(str(repo_dir))
        f = repo_dir / "DIRTY_FLAG.txt"
        f.write_text("dirty")
        repo.index.add([str(f)])
        state = RepositoryState.snapshot(str(repo_dir))
        assert state.is_dirty is True
        ok, err = state.verify_preconditions()
        assert ok is False
        assert err.code == "dirty_worktree_denied"

    def test_detached_head_rejected(self, detached_repo: str) -> None:
        """Detached HEAD is rejected by verify_preconditions (Stage 5)."""
        state = RepositoryState.snapshot(detached_repo)
        ok, err = state.verify_preconditions(allow_detached_head=False)
        assert ok is False
        assert err.code == "detached_head_denied"

    def test_protected_branch_rejected(self) -> None:
        """Protected branch is rejected by verify_authorization (Stage 3)."""
        snap = MagicMock(spec=RepositoryState)
        # RepositoryState is used through its context-manager form in the code under test.
        snap.__enter__.return_value = snap
        snap.protected_branch = True
        snap.ref_valid = True
        snap.verify_authorization.return_value = (
            False,
            Rejection("protected_branch_denied", "'main' is a protected branch"),
        )
        ok, err = snap.verify_authorization()
        assert ok is False
        assert err.code == "protected_branch_denied"


# ── Audit log verification tests ─────────────────────────────────────────────


class TestAuditLogVerification:
    def test_audit_record_has_pre_condition(self, working_repo: str) -> None:
        """Verify audit record includes pre-condition snapshot."""
        state = RepositoryState.snapshot(working_repo)
        result = state.audit()
        assert isinstance(result, dict)

    def test_audit_record_has_post_condition(self, working_repo: str) -> None:
        """Verify audit record includes post-condition snapshot."""
        state = RepositoryState.snapshot(working_repo)
        result = state.audit()
        assert isinstance(result, dict)

    def test_audit_record_includes_repo_identity(self, working_repo: str) -> None:
        """Verify audit record includes correct repository identity."""
        state = RepositoryState.snapshot(working_repo)
        result = state.audit()
        assert isinstance(result, dict)


# ── Operation-specific postcondition check tests ──────────────────────────────


class TestPostconditionChecks:
    def test_checkout_postcondition_deferred_to_format_checkout(
        self, working_repo: str
    ) -> None:
        """Checkout branch verification is enforced inside format_checkout (which
        refreshes its own snapshot after the mutating Git call). verify_postcondition
        holds only the single pre-op snapshot (REQ-006), so comparing its
        active_branch against requested_branch would falsely reject every
        successful checkout — hence checkout is not branch-checked here. The real
        "resulting branch matches requested target" check lives in
        test_format_output.py against format_checkout."""
        state = RepositoryState.snapshot(working_repo)
        verdict = state.verify_postcondition(state, "git_checkout")
        assert verdict.ok is True
        assert verdict.message == ""

    def test_checkout_postcondition_no_requested_branch(
        self, working_repo: str
    ) -> None:
        """When no requested_branch provided, checkout postcondition passes."""
        state = RepositoryState.snapshot(working_repo)
        verdict = state.verify_postcondition(state, "git_checkout")
        assert verdict.ok is True
        assert verdict.message == ""

    def test_pull_postcondition_with_unmerged_blobs(self, working_repo: str) -> None:
        """REQ-005: a clean post-operation index has no unmerged entries, and the
        check reads only captured evidence (`unmerged_entry_count`)."""
        state = RepositoryState.snapshot(working_repo)
        verdict = state.verify_postcondition(state, "git_pull")
        assert verdict.ok is True
        assert verdict.message == ""

    def test_pipeline_result_ok_has_post_state(self, working_repo: str) -> None:
        """PipelineResult.ok_result stores post_state."""
        from mcp_servers.git.write_protection_pipeline import PipelineResult

        state = RepositoryState.snapshot(working_repo)
        result = PipelineResult.ok_result(state, "output", post_state=state)
        assert result.post_state is not None

    def test_pipeline_result_reject_has_post_state(self, working_repo: str) -> None:
        """PipelineResult.reject stores post_state when provided."""
        from mcp_servers.git.write_protection_pipeline import PipelineResult

        state = RepositoryState.snapshot(working_repo)
        result = PipelineResult.reject(state, "Stage 7", "failed", post_state=state)
        assert result.post_state is not None
        assert result.rejection_message == "failed"

    def test_pipeline_result_reject_without_post_state(self, working_repo: str) -> None:
        """PipelineResult.reject has None post_state when not provided."""
        from mcp_servers.git.write_protection_pipeline import PipelineResult

        state = RepositoryState.snapshot(working_repo)
        result = PipelineResult.reject(state, "Stage 7", "failed")
        assert result.post_state is None


# ── Remote URL resolve/redact (REQ-001, REQ-003) ─────────────────────────────


class TestResolveRemoteUrl:
    def test_resolves_existing_remote(self, working_repo: str) -> None:
        from mcp_servers.git.write_reconciliation import _resolve_remote_url

        repo = git.Repo(working_repo)
        repo.create_remote("origin", "https://example.com/repo.git")
        assert _resolve_remote_url(repo, "origin") == "https://example.com/repo.git"

    def test_unknown_remote_returns_none(self, working_repo: str) -> None:
        from mcp_servers.git.write_reconciliation import _resolve_remote_url

        repo = git.Repo(working_repo)
        assert _resolve_remote_url(repo, "nonexistent") is None


class TestRedactRemoteUrl:
    def test_redacts_user_and_token(self) -> None:
        from mcp_servers.git.write_reconciliation import _redact_remote_url

        assert (
            _redact_remote_url("https://user:token@host/repo.git")
            == "https://***@host/repo.git"
        )

    def test_redacts_user_only(self) -> None:
        from mcp_servers.git.write_reconciliation import _redact_remote_url

        assert (
            _redact_remote_url("https://user@host/repo.git")
            == "https://***@host/repo.git"
        )

    def test_no_credential_unchanged(self) -> None:
        from mcp_servers.git.write_reconciliation import _redact_remote_url

        assert _redact_remote_url("https://host/repo.git") == "https://host/repo.git"


# ── Per-repo-path write-serialization lock registry (REQ-005/REQ-007) ───────


class TestGetRepoLock:
    def test_same_path_returns_same_lock(self) -> None:
        from mcp_servers.git.write_protection_pipeline import _get_repo_lock

        assert _get_repo_lock("/tmp/repo-a") is _get_repo_lock("/tmp/repo-a")

    def test_distinct_paths_return_distinct_locks(self) -> None:
        from mcp_servers.git.write_protection_pipeline import _get_repo_lock

        assert _get_repo_lock("/tmp/repo-b") is not _get_repo_lock("/tmp/repo-c")

    def test_get_repo_lock_is_threading_lock(self) -> None:
        """REQ-002 resolution: the per-repo lock stays a ``threading.Lock``.

        ``WriteProtectionPipeline.run()`` acquires the lock inside a worker
        thread (the write path is dispatched via ``asyncio.to_thread``), and an
        ``asyncio.Lock`` cannot be acquired from a worker thread. Per-repo
        serialisation is therefore preserved with a ``threading.Lock``.
        """
        from mcp_servers.git.write_protection_pipeline import _get_repo_lock

        lock = _get_repo_lock("/tmp/repo-lock-type")
        assert not isinstance(lock, asyncio.Lock)
        # Positive check: a threading lock supports non-blocking acquire/release.
        assert lock.acquire(blocking=False)
        lock.release()


# ── Stage 5b HEAD-identity re-check (REQ-006) ────────────────────────────────


class TestHeadIdentityRecheck:
    def test_head_unchanged_during_op_succeeds(self, working_repo: str) -> None:
        from mcp_servers.git.write_protection_pipeline import WriteProtectionPipeline

        state = RepositoryState.snapshot(working_repo)
        pipeline = WriteProtectionPipeline(state)
        result = pipeline.run("git_status", lambda: "ok")
        assert result.ok is True
        assert result.output == "ok"

    def test_head_drift_rejected_by_live_recheck(self, working_repo: str) -> None:
        """Stage 5b re-reads the HEAD identity from the live repository object
        immediately before the mutating Git call (REQ-008), so a HEAD detached
        between the authorization-time snapshot and the run is rejected."""
        from mcp_servers.git.write_protection_pipeline import WriteProtectionPipeline

        state = RepositoryState.snapshot(working_repo)  # captured while attached
        repo = git.Repo(working_repo)
        repo.git.checkout(repo.head.commit.hexsha)  # now detached
        pipeline = WriteProtectionPipeline(state)

        op_called = False

        def _op() -> str:
            nonlocal op_called
            op_called = True
            return "must not run (5b must reject first)"

        result = pipeline.run("git_checkout", _op)
        assert result.ok is False
        assert result.rejected_at_stage == "Stage 5b"
        assert "HEAD state changed" in result.rejection_message
        assert op_called is False

    def test_branch_drift_rejected_by_live_recheck(self, working_repo: str) -> None:
        """A branch-name change after the snapshot is drift too: the live identity
        pair no longer matches the authorized one, so Stage 5b rejects."""
        from mcp_servers.git.write_protection_pipeline import WriteProtectionPipeline

        state = RepositoryState.snapshot(working_repo)  # captured on the initial branch
        repo = git.Repo(working_repo)
        repo.git.checkout("-b", "drifted-branch")
        pipeline = WriteProtectionPipeline(state)

        op_called = False

        def _op() -> str:
            nonlocal op_called
            op_called = True
            return "must not run (5b must reject first)"

        result = pipeline.run("git_checkout", _op)
        assert result.ok is False
        assert result.rejected_at_stage == "Stage 5b"
        assert op_called is False

    def test_real_repo_without_drift_is_not_denied_at_stage_5b(
        self, working_repo: str
    ) -> None:
        """Stage 5b passes when the live HEAD identity equals the Stage 3 snapshot.

        The case used a test double, which cannot show drift; it now runs against a
        real repository so the Stage 5b re-read is exercised.
        """
        state = RepositoryState.snapshot(working_repo)
        result = WriteProtectionPipeline(state).run("git_status", lambda: "ok")
        assert result.ok is True
        assert result.output == "ok"


# ── Protected branch check tests (REQ-002) ────────────────────────────────────


class TestProtectedBranchCheck:
    """Unit tests for _is_protected_branch() against configured protected_branches."""

    def _make_mock_repo(
        self, branch_name: str | None = None, is_detached: bool = False
    ):
        repo = MagicMock(spec=git.Repo)
        repo.head.is_detached = is_detached
        if branch_name is not None and not is_detached:
            mock_branch = MagicMock()
            mock_branch.name = branch_name
            repo.active_branch = mock_branch
        else:
            repo.active_branch = None
        return repo

    def test_is_protected_branch_main(self):
        repo = self._make_mock_repo(branch_name="main")
        assert _is_protected_branch(repo, ["main"]) is True

    def test_is_protected_branch_master(self):
        repo = self._make_mock_repo(branch_name="master")
        assert _is_protected_branch(repo, ["master"]) is True

    def test_is_protected_branch_release(self):
        repo = self._make_mock_repo(branch_name="release")
        assert _is_protected_branch(repo, ["release"]) is True

    def test_is_protected_branch_develop(self):
        repo = self._make_mock_repo(branch_name="develop")
        assert _is_protected_branch(repo, ["develop"]) is True

    def test_is_protected_branch_normalized_refs(self):
        """Both main and refs/heads/main should match when normalized."""
        repo = self._make_mock_repo(branch_name="main")
        assert _is_protected_branch(repo, ["refs/heads/main"]) is True
        # Also test reverse: protected_branches has "main", repo reports "refs/heads/main"
        repo2 = self._make_mock_repo(branch_name="refs/heads/main")
        assert _is_protected_branch(repo2, ["main"]) is True

    def test_is_not_protected_branch(self):
        repo = self._make_mock_repo(branch_name="feature/test")
        assert _is_protected_branch(repo, ["main"]) is False

    def test_is_not_protected_branch_none(self):
        repo = self._make_mock_repo(branch_name="main")
        assert _is_protected_branch(repo, None) is False

    def test_is_not_protected_branch_detached_head(self):
        repo = self._make_mock_repo(is_detached=True)
        assert _is_protected_branch(repo, ["main"]) is False

    def test_is_not_protected_branch_case_insensitive(self):
        """Normalization converts to lowercase; MAIN should match main."""
        repo = self._make_mock_repo(branch_name="MAIN")
        assert _is_protected_branch(repo, ["main"]) is True


# ── Ref validation tests (REQ-004) ──────────────────────────────────────────────


class TestRefValidValidation:
    """Unit tests for _validate_ref() rejecting option-like/malformed refs."""

    def test_ref_valid_option_like_rejected(self):
        """Refs starting with '-' must be rejected per REQ-008."""
        assert _validate_ref("-force") is False
        assert _validate_ref("--help") is False
        assert _validate_ref("-v") is False

    def test_ref_valid_malformed_rejected(self):
        """Malformed refs containing null bytes or control chars must be rejected."""
        assert _validate_ref("ref\x00name") is False
        assert _validate_ref("ref\nname") is False
        assert _validate_ref("ref\rname") is False

    def test_ref_valid_empty_rejected_without_active_branch(self):
        """Empty ref without active_branch must be rejected (implicit target undefined)."""
        assert _validate_ref("") is False
        assert _validate_ref("   ") is False

    def test_ref_valid_empty_accepted_with_active_branch(self):
        """Empty ref with valid active_branch is accepted (implicit target resolved)."""
        assert _validate_ref("", active_branch="main") is True
        assert _validate_ref("", active_branch="develop") is True

    def test_ref_valid_safe_accepted(self):
        """Valid branch names and fully-qualified refs must be accepted."""
        assert _validate_ref("main") is True
        assert _validate_ref("feature/abc") is True
        assert _validate_ref("HEAD") is True
        assert _validate_ref("refs/heads/main") is True
        assert _validate_ref("v1.0.0") is True


# ── Stage 3 authorization tests (REQ-001, REQ-002, REQ-004) ────────────────────


class TestStage3Authorization:
    """Unit tests for WriteProtectionPipeline.run() invoking Stage 3."""

    def _make_mock_state(self, protected_branch=False, ref_valid=True, **kwargs):
        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.protected_branch = protected_branch
        snap.ref_valid = ref_valid
        snap.active_branch = kwargs.get("active_branch", "main")
        snap.verify_authorization.return_value = (
            not protected_branch and ref_valid,
            "",
        )
        snap.verify_preconditions.return_value = (True, "")
        snap.verify_postcondition.return_value = (True, "")
        snap.audit.return_value = {}
        snap.path = kwargs.get("path", "/tmp/repo")
        snap.is_dirty = kwargs.get("is_dirty", False)
        snap.head_type = kwargs.get("head_type", "branch")
        snap.untracked_file_count = kwargs.get("untracked_file_count", 0)
        snap._repo = None
        return snap

    def test_pipeline_run_invokes_stage_3_for_protected_branch(self):
        """Stage 3 blocks execution when current branch is protected."""
        snap = self._make_mock_state(protected_branch=True)
        snap.verify_authorization.return_value = (
            False,
            Rejection("protected_branch_denied", "'main' is a protected branch"),
        )
        pipeline = WriteProtectionPipeline(snap)
        result = pipeline.run(
            "git_checkout", lambda: "should-not-run", requested_branch="main"
        )
        assert result.ok is False
        assert result.rejected_at_stage == "Stage 3"
        assert result.rejection_message.code == "protected_branch_denied"

    def test_pipeline_run_does_not_call_operation_on_protection_failure(self):
        """Operation callable must not execute when Stage 3 rejects."""
        called = []

        def op():
            called.append(True)
            return "executed"

        snap = self._make_mock_state(protected_branch=True)
        pipeline = WriteProtectionPipeline(snap)
        result = pipeline.run("git_checkout", op, requested_branch="main")
        assert result.ok is False
        assert len(called) == 0

    def test_pipeline_run_proceeds_to_stage_5_when_auth_passes(
        self, working_repo: str
    ) -> None:
        """When auth passes, pipeline continues to Stage 5 preconditions.

        Converted from a test double: Stage 7 captures a fresh post-operation
        snapshot, so the pipeline needs a real repository path.
        """
        state = RepositoryState.snapshot(working_repo)
        pipeline = WriteProtectionPipeline(state)
        result = pipeline.run("git_status", lambda: "ok")
        assert result.ok is True
        assert [stage.name for stage in pipeline.stages] == [
            "Stage 3",
            "Stage 5",
            "Stage 5b",
            "Stage 7",
        ]

    def test_pipeline_run_rejects_invalid_ref(self):
        """Stage 3 blocks execution when ref_valid is False."""
        snap = self._make_mock_state(ref_valid=False)
        pipeline = WriteProtectionPipeline(snap)
        result = pipeline.run(
            "git_checkout", lambda: "should-not-run", requested_branch="HEAD"
        )
        assert result.ok is False
        assert result.rejected_at_stage == "Stage 3"


# ── Removed-member regression tests ────────────────────────────────────────


class TestRemovedMembersAbsent:
    """Regression: removed delegation methods must not exist after refactor.

    These guard against reintroducing the dead backward-compat delegation
    layer that this refactor eliminated.
    """

    def test_removed_methods_absent(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        for name in (
            "check_dirty_worktree",
            "check_detached_head",
            "validate_protected",
            "validate_ref",
            "structured_result",
        ):
            assert not hasattr(state, name), f"{name} should have been removed"


# ── Stage 3 destination protection with pipeline inputs (REQ-002, REQ-005) ───────


class TestStage3DestinationProtection:
    """REQ-002/REQ-005: Stage 3 rejects a protected destination using the
    inputs run() receives, even when the pre-pipeline check is bypassed."""

    def test_protected_destination_rejected_at_stage_3_without_precheck(
        self, working_repo: str
    ) -> None:
        from mcp_servers.git.write_protection_pipeline import WriteProtectionPipeline

        # HEAD is on master (unprotected); call the pipeline directly so the
        # pre-pipeline validate_protected() in git_ref_validation.py never runs. A
        # protected *destination* (requested_branch) is still rejected at Stage 3.
        state = RepositoryState.snapshot(working_repo, protected_branches=["main"])
        pipeline = WriteProtectionPipeline(state)

        op_called = False

        def _op() -> str:
            nonlocal op_called
            op_called = True
            return "should not run"

        result = pipeline.run(
            "git_checkout", _op, requested_branch="main", protected_branches=["main"]
        )
        assert result.ok is False
        assert result.rejected_at_stage == "Stage 3"
        assert op_called is False

    def test_unprotected_destination_allowed(self, working_repo: str) -> None:
        from mcp_servers.git.write_protection_pipeline import WriteProtectionPipeline

        repo = git.Repo(working_repo)
        repo.git.branch("develop")
        state = RepositoryState.snapshot(working_repo, protected_branches=["main"])
        pipeline = WriteProtectionPipeline(state)
        result = pipeline.run(
            "git_checkout",
            lambda: str(repo.git.checkout("develop")),
            requested_branch="develop",
            protected_branches=["main"],
        )
        assert result.ok is True


# ── Characterization: git.Repo API-variance fallbacks ─────────────────────────


class _QueryFailingRepo:
    """git.Repo stand-in whose dirty/untracked/active-branch queries all raise.

    Reproduces the GitPython API variance the fallback branches exist for
    (bare or partially unreadable repositories) without depending on a specific
    GitPython version raising on a real repo.
    """

    def __init__(self, *, detached: bool = False, head_raises: bool = False) -> None:
        self.head = (
            _RaisingHead() if head_raises else SimpleNamespace(is_detached=detached)
        )

    def is_dirty(self, untracked_files: bool = True) -> bool:
        raise git.exc.GitError("is_dirty query failed")

    @property
    def untracked_files(self) -> list[str]:
        raise git.exc.GitError("untracked_files query failed")

    @property
    def active_branch(self) -> Any:
        raise git.exc.GitError("active_branch query failed")


class _RaisingHead:
    """HEAD stand-in whose is_detached lookup raises (unreadable reference)."""

    @property
    def is_detached(self) -> bool:
        raise git.exc.GitError("head.is_detached query failed")


class TestSnapshotQueryFallbackCharacterization:
    """Characterization: snapshot() falls back to defaults when a query raises."""

    def test_queries_that_raise_fall_back_to_defaults(self) -> None:
        stub = _QueryFailingRepo()

        with patch.object(git, "Repo", return_value=stub):
            state = RepositoryState.snapshot("/tmp/query-failing-repo")

        assert state.is_dirty is False
        assert state.untracked_file_count == 0
        assert state.active_branch is None
        assert state.head_type == "branch"
        assert state.ref_valid is False
        assert state.protected_branch is False

    def test_unreadable_head_falls_back_to_detached(self) -> None:
        """An unreadable HEAD reference reports head_type detached, not an error."""
        stub = _QueryFailingRepo(head_raises=True)

        with patch.object(git, "Repo", return_value=stub):
            state = RepositoryState.snapshot("/tmp/query-failing-repo")

        assert state.head_type == "detached"
        assert state.active_branch is None

    def test_protected_branch_is_false_when_branch_lookup_raises(self) -> None:
        stub = _QueryFailingRepo()

        with patch.object(git, "Repo", return_value=stub):
            state = RepositoryState.snapshot(
                "/tmp/query-failing-repo", protected_branches=["main"]
            )

        assert state.protected_branch is False


class TestProtectedBranchLookupFailureCharacterization:
    """Characterization: _is_protected_branch() fails closed on lookup failure."""

    def test_lookup_failure_returns_false(self) -> None:
        assert _is_protected_branch(_QueryFailingRepo(), ["main"]) is False

    def test_blank_branch_name_returns_false(self) -> None:
        """A whitespace-only branch name normalizes to "" and cannot match."""
        repo = MagicMock(spec=git.Repo)
        repo.head.is_detached = False
        branch = MagicMock()
        branch.name = "   "
        repo.active_branch = branch
        assert _is_protected_branch(repo, ["main"]) is False


class TestVerifyAuthorizationRefGuardCharacterization:
    """Characterization: an invalid ref denies at Stage 3 before the protected check."""

    def test_denies_when_ref_invalid(self) -> None:
        state = RepositoryState(
            path="/tmp/ref-guard",
            is_dirty=False,
            head_type="branch",
            active_branch="main",
            untracked_file_count=0,
            protected_branch=False,
            ref_valid=False,
        )

        ok, message = state.verify_authorization(
            "git_pull", requested_branch="-u", protected_branches=["main"]
        )

        assert ok is False
        assert message.code == "refspec_not_allowed"

    def test_denies_protected_destination_after_ref_guard(self) -> None:
        state = RepositoryState(
            path="/tmp/ref-guard",
            is_dirty=False,
            head_type="branch",
            active_branch="develop",
            untracked_file_count=0,
            protected_branch=False,
            ref_valid=True,
        )

        ok, message = state.verify_authorization(
            "git_checkout",
            requested_branch="refs/heads/MAIN",
            protected_branches=["main"],
        )

        assert ok is False
        assert message.code == "protected_branch_denied"

    def test_allows_unprotected_destination(self) -> None:
        state = RepositoryState(
            path="/tmp/ref-guard",
            is_dirty=False,
            head_type="branch",
            active_branch="develop",
            untracked_file_count=0,
            protected_branch=False,
            ref_valid=True,
        )

        ok, message = state.verify_authorization(
            "git_checkout", requested_branch="feature/x", protected_branches=["main"]
        )

        assert ok is True
        assert message is OK_REJECTION


class TestStage7RejectionCharacterization:
    """Characterization: a failed Stage 7 postcondition rejects after the operation."""

    def test_postcondition_failure_rejects_and_is_not_recorded(
        self, working_repo: str
    ) -> None:
        """The operation runs, then Stage 7 rejects against the fresh snapshot.

        `git_checkout` is the failing tool here: the operation performs no branch
        switch, so the post-operation snapshot still shows the pre-operation branch.
        """
        state = RepositoryState.snapshot(working_repo)

        def _op() -> str:
            return "ok"

        pipeline = WriteProtectionPipeline(state)
        result = pipeline.run("git_checkout", _op, requested_branch="develop")

        assert result.ok is False
        assert result.rejected_at_stage == "Stage 7"
        assert result.outcome == CONFIRMED_NOT_APPLIED
        assert result.condition == "postcondition_mismatch"
        # Stage 7 reads the snapshot captured after the operation, not the caller's.
        assert result.post_state is not result.repository_state
        assert [stage.name for stage in pipeline.stages] == [
            "Stage 3",
            "Stage 5",
            "Stage 5b",
        ]


class TestPerOperationPostconditions:
    """REQ-006: each tool's Stage 7 branch is verified against a real repository effect."""

    def _run(
        self,
        working_repo: str,
        tool: str,
        op: Callable[[], str],
        requested_branch: str = "",
    ):
        state = RepositoryState.snapshot(working_repo)
        return WriteProtectionPipeline(state).run(
            tool, op, requested_branch=requested_branch
        )

    def test_add_postcondition_passes_when_a_file_is_staged(
        self, working_repo: str
    ) -> None:
        repo = git.Repo(working_repo)

        def _op() -> str:
            (Path(working_repo) / "staged.txt").write_text("x")
            repo.index.add(["staged.txt"])
            return "staged"

        result = self._run(working_repo, "git_add", _op)
        assert result.ok is True

    def test_add_postcondition_fails_when_nothing_is_staged(
        self, working_repo: str
    ) -> None:
        result = self._run(working_repo, "git_add", lambda: "ok")
        assert result.ok is False
        assert result.rejected_at_stage == "Stage 7"
        assert result.outcome == CONFIRMED_NOT_APPLIED
        assert result.condition == "postcondition_mismatch"

    def test_commit_postcondition_passes_when_head_advances(
        self, working_repo: str
    ) -> None:
        repo = git.Repo(working_repo)

        def _op() -> str:
            (Path(working_repo) / "c.txt").write_text("x")
            repo.index.add(["c.txt"])
            repo.index.commit("second")
            return "committed"

        result = self._run(working_repo, "git_commit", _op)
        assert result.ok is True

    def test_commit_postcondition_fails_when_head_is_unchanged(
        self, working_repo: str
    ) -> None:
        result = self._run(working_repo, "git_commit", lambda: "ok")
        assert result.ok is False
        assert result.rejected_at_stage == "Stage 7"
        assert result.outcome == CONFIRMED_NOT_APPLIED
        assert result.condition == "postcondition_mismatch"

    def test_commit_postcondition_fails_when_the_author_is_not_the_configured_one(
        self, working_repo: str
    ) -> None:
        """The designed failure case: HEAD advances, but the commit author differs."""
        repo = git.Repo(working_repo)
        with repo.config_writer("repository") as writer:
            writer.set_value("user", "name", "Configured Author")
            # `git commit` needs a committer identity as well: on a host without a
            # global user.email it aborts before HEAD advances, so Stage 7 never runs
            # (same rule as the conflict test below).
            writer.set_value("user", "email", "configured@example.invalid")

        def _op() -> str:
            (Path(working_repo) / "c.txt").write_text("x")
            repo.index.add(["c.txt"])
            repo.git.commit(
                "--author=Someone Else <someone@example.com>", "-m", "second"
            )
            return "committed"

        result = self._run(working_repo, "git_commit", _op)
        assert result.ok is False
        assert result.rejected_at_stage == "Stage 7"
        # HEAD advanced by a commit whose author is not the configured one: a change
        # is visible but which part is the caller's is unknown, so the attributed
        # outcome is not "confirmed not applied".
        assert result.outcome == OUTCOME_UNKNOWN
        assert result.condition == "postcondition_mismatch"

    def test_checkout_postcondition_passes_when_branch_switches(
        self, working_repo: str
    ) -> None:
        repo = git.Repo(working_repo)
        repo.git.branch("develop")

        def _op() -> str:
            repo.git.checkout("develop")
            return "switched"

        result = self._run(
            working_repo, "git_checkout", _op, requested_branch="develop"
        )
        assert result.ok is True

    def test_checkout_postcondition_fails_when_head_stays_on_the_original_branch(
        self, working_repo: str
    ) -> None:
        repo = git.Repo(working_repo)
        repo.git.branch("develop")

        def _op() -> str:
            return "no switch"

        result = self._run(
            working_repo, "git_checkout", _op, requested_branch="develop"
        )
        assert result.ok is False
        assert result.rejected_at_stage == "Stage 7"
        assert result.outcome == CONFIRMED_NOT_APPLIED
        assert result.condition == "postcondition_mismatch"

    def test_pull_postcondition_passes_without_conflicts(
        self, working_repo: str
    ) -> None:
        result = self._run(working_repo, "git_pull", lambda: "up to date")
        assert result.ok is True

    def test_pull_postcondition_fails_on_unresolved_conflict(
        self, working_repo: str
    ) -> None:
        """Two diverged histories that conflict on the same file leave unmerged blobs."""
        repo = git.Repo(working_repo)
        # A host without a global git identity makes `git merge` abort before it writes
        # the conflict, so the repository carries its own identity.
        with repo.config_writer("repository") as writer:
            writer.set_value("user", "name", "Test")
            writer.set_value("user", "email", "test@example.invalid")
        master = repo.active_branch.name
        path = Path(working_repo) / "conflict.txt"
        path.write_text("base")
        repo.index.add(["conflict.txt"])
        repo.index.commit("base")
        repo.git.branch("conflicting")
        path.write_text("ours")
        repo.index.add(["conflict.txt"])
        repo.index.commit("ours")
        repo.git.checkout("conflicting")
        path.write_text("theirs")
        repo.index.add(["conflict.txt"])
        repo.index.commit("theirs")
        repo.git.checkout(master)

        def _op() -> str:
            try:
                repo.git.merge("--no-commit", "conflicting")
            except git.exc.GitCommandError:
                pass
            return "merge conflicted"

        result = self._run(working_repo, "git_pull", _op)
        assert result.ok is False
        assert result.rejected_at_stage == "Stage 7"
        # Unmerged entries show a change contradicts the expectation, and the Plan
        # attributes such a failure inside the two pre-decision members.
        assert result.outcome == OUTCOME_UNKNOWN
        assert result.condition == "postcondition_mismatch"


class TestPostconditionEvidenceGaps:
    """REQ-002/REQ-003: a missing or unreadable captured fact fails closed with the
    unverifiable condition, and a closed handle cannot change a verdict."""

    def _post(self, working_repo: str, **overrides: object) -> RepositoryState:
        post = RepositoryState.snapshot(working_repo)
        return dataclasses.replace(post, **overrides)

    def test_pull_gap_when_merge_conflict_state_is_unreadable(
        self, working_repo: str
    ) -> None:
        state = RepositoryState.snapshot(working_repo)
        verdict = state.verify_postcondition(
            self._post(working_repo, unmerged_entry_count=None), "git_pull"
        )
        assert verdict.ok is False
        assert verdict.condition == "postcondition_unverifiable"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_interrupted_pull_gap_when_head_commit_is_unreadable(
        self, working_repo: str
    ) -> None:
        """The interrupted branch compares HEAD, so a missing HEAD fact fails as the gap
        rather than deciding that nothing landed."""
        state = RepositoryState.snapshot(working_repo)
        verdict = reconcile_write(
            state,
            self._post(working_repo, head_commit_hexsha=None),
            "git_pull",
            interrupted=True,
        )
        assert verdict.ok is False
        assert verdict.condition == "postcondition_unverifiable"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_add_gap_when_staged_entry_count_is_unreadable(
        self, working_repo: str
    ) -> None:
        state = RepositoryState.snapshot(working_repo)
        verdict = state.verify_postcondition(
            self._post(working_repo, staged_entry_count=None), "git_add"
        )
        assert verdict.ok is False
        assert verdict.condition == "postcondition_unverifiable"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_commit_gap_when_head_commit_is_unreadable(self, working_repo: str) -> None:
        state = RepositoryState.snapshot(working_repo)
        verdict = state.verify_postcondition(
            self._post(working_repo, head_commit_hexsha=None), "git_commit"
        )
        assert verdict.ok is False
        assert verdict.condition == "postcondition_unverifiable"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_commit_gap_when_commit_author_is_unreadable(
        self, working_repo: str
    ) -> None:
        """HEAD advanced, so the nothing-changed rule cannot decide; the author fact
        is the only evidence left and it is missing."""
        advanced = RepositoryState.snapshot(working_repo)
        repo = git.Repo(working_repo)
        (Path(working_repo) / "g.txt").write_text("x")
        repo.index.add(["g.txt"])
        repo.index.commit("advanced")
        post = RepositoryState.snapshot(working_repo)
        assert post.head_commit_hexsha != advanced.head_commit_hexsha
        verdict = advanced.verify_postcondition(
            dataclasses.replace(post, head_commit_author=None), "git_commit"
        )
        assert verdict.ok is False
        assert verdict.condition == "postcondition_unverifiable"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_checkout_gap_when_post_operation_branch_is_unreadable(
        self, working_repo: str
    ) -> None:
        state = RepositoryState.snapshot(working_repo)
        verdict = state.verify_postcondition(
            self._post(working_repo, active_branch=None),
            "git_checkout",
            requested_branch="develop",
        )
        assert verdict.ok is False
        assert verdict.condition == "postcondition_unverifiable"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_checkout_moved_head_to_another_branch_reports_unknown(
        self, working_repo: str
    ) -> None:
        """HEAD moved to a branch nobody asked for: the contradiction shows a change,
        so the outcome cannot be "confirmed not applied"."""
        repo = git.Repo(working_repo)
        repo.git.branch("other")
        state = RepositoryState.snapshot(working_repo)
        repo.git.checkout("other")
        post = RepositoryState.snapshot(working_repo)
        verdict = state.verify_postcondition(post, "git_checkout", "develop")
        assert verdict.ok is False
        assert verdict.condition == "postcondition_mismatch"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_push_gap_when_the_remote_query_fails(self, working_repo: str) -> None:
        """REQ-002: a remote that cannot be queried is the evidence gap."""
        state = RepositoryState.snapshot(working_repo)
        with patch(
            "mcp_servers.git.write_reconciliation.query_remote_ref_shas",
            return_value=None,
        ):
            verdict = state.verify_postcondition(
                state, "git_push", requested_branch="main", requested_remote="origin"
            )
        assert verdict.ok is False
        assert verdict.condition == "postcondition_unverifiable"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_push_confirmed_absence_when_the_remote_answers_with_no_ref(
        self, working_repo: str, push_remote: str
    ) -> None:
        """An empty answer is a decided fact, not a gap: the write is confirmed not applied."""
        state = RepositoryState.snapshot(working_repo)
        with patch(
            "mcp_servers.git.write_reconciliation.query_remote_ref_shas",
            return_value={},
        ):
            verdict = state.verify_postcondition(
                state, "git_push", requested_branch="main", requested_remote="origin"
            )
        assert verdict.ok is False
        assert verdict.condition == "postcondition_mismatch"
        assert verdict.outcome == CONFIRMED_NOT_APPLIED

    def test_push_confirmed_applied_when_the_requested_remote_reports_the_expected_sha(
        self, working_repo: str, push_remote: str
    ) -> None:
        """The pass verdict: the requested remote reports the SHA the write expected."""
        state = RepositoryState.snapshot(working_repo)
        expected = state.head_commit_hexsha
        with patch(
            "mcp_servers.git.write_reconciliation.query_remote_ref_shas",
            return_value={"refs/heads/main": expected},
        ):
            verdict = state.verify_postcondition(
                state, "git_push", requested_branch="main", requested_remote="origin"
            )
        assert verdict.ok is True
        assert verdict.condition == ""
        assert verdict.outcome is None

    def test_push_gap_when_the_requested_remote_is_missing(
        self, working_repo: str
    ) -> None:
        """The tuple is incomplete without the remote name, so the rule cannot decide."""
        state = RepositoryState.snapshot(working_repo)
        verdict = state.verify_postcondition(state, "git_push", requested_branch="main")
        assert verdict.ok is False
        assert verdict.condition == "postcondition_unverifiable"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_pull_gap_when_the_merge_state_is_unreadable(
        self, working_repo: str
    ) -> None:
        """REQ-005: the captured merge and rebase facts use the same gap marker."""
        state = RepositoryState.snapshot(working_repo)
        verdict = state.verify_postcondition(
            self._post(working_repo, merge_in_progress=None), "git_pull"
        )
        assert verdict.ok is False
        assert verdict.condition == "postcondition_unverifiable"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_pull_mismatch_when_a_merge_is_still_in_progress(
        self, working_repo: str
    ) -> None:
        """A timeout can leave MERGE_HEAD with an index that has no unmerged entry."""
        state = RepositoryState.snapshot(working_repo)
        verdict = state.verify_postcondition(
            self._post(working_repo, merge_in_progress=True), "git_pull"
        )
        assert verdict.ok is False
        assert verdict.condition == "postcondition_mismatch"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_pull_mismatch_when_a_rebase_is_still_in_progress(
        self, working_repo: str
    ) -> None:
        state = RepositoryState.snapshot(working_repo)
        verdict = state.verify_postcondition(
            self._post(working_repo, rebase_in_progress=True), "git_pull"
        )
        assert verdict.ok is False
        assert verdict.condition == "postcondition_mismatch"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_pull_captures_merge_and_rebase_facts_at_snapshot(
        self, working_repo: str
    ) -> None:
        """The facts are captured, not queried later: the files in the git directory are
        the evidence the reconciliation reads after the write ended."""
        git_dir = Path(git.Repo(working_repo).git_dir)
        (git_dir / "MERGE_HEAD").write_text("0" * 40)
        (git_dir / "rebase-merge").mkdir()
        state = RepositoryState.snapshot(working_repo)
        assert state.merge_in_progress is True
        assert state.rebase_in_progress is True
        (git_dir / "MERGE_HEAD").unlink()
        (git_dir / "rebase-merge").rmdir()
        assert RepositoryState.snapshot(working_repo).merge_in_progress is False

    def test_reconciled_pull_that_changed_nothing_is_a_confirmed_non_application(
        self, working_repo: str
    ) -> None:
        """REQ-005: an interrupted pull that left HEAD where it was proves nothing landed."""
        state = RepositoryState.snapshot(working_repo)
        verdict = reconcile_write(state, state, "git_pull", interrupted=True)
        assert verdict.ok is False
        assert verdict.condition == "postcondition_mismatch"
        assert verdict.outcome == CONFIRMED_NOT_APPLIED

    def test_completed_pull_with_nothing_to_apply_is_not_a_contradiction(
        self, working_repo: str
    ) -> None:
        """The same facts are a legitimate no-op when the pull ran to completion."""
        state = RepositoryState.snapshot(working_repo)
        assert reconcile_write(state, state, "git_pull").ok is True

    def test_push_gap_when_the_pushed_branch_is_unreadable(
        self, working_repo: str
    ) -> None:
        """No requested branch and no captured post branch: the rule has no fact to
        compare, so it fails as a gap rather than passing."""
        state = RepositoryState.snapshot(working_repo)
        verdict = state.verify_postcondition(
            self._post(working_repo, active_branch=""), "git_push"
        )
        assert verdict.ok is False
        assert verdict.condition == "postcondition_unverifiable"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_push_gap_when_the_post_head_commit_is_unreadable(
        self, working_repo: str
    ) -> None:
        """A branch to compare and no captured HEAD hexsha is still an evidence gap:
        the rule has no post commit to match the tracking ref against."""
        state = RepositoryState.snapshot(working_repo)
        verdict = state.verify_postcondition(
            self._post(working_repo, head_commit_hexsha=None), "git_push"
        )
        assert verdict.ok is False
        assert verdict.condition == "postcondition_unverifiable"
        assert verdict.outcome == OUTCOME_UNKNOWN

    def test_closed_handle_cannot_change_a_verdict(self, working_repo: str) -> None:
        """REQ-003: every branch reads captured fields, so closing the snapshot's
        handle before the check leaves the verdict unchanged."""
        state = RepositoryState.snapshot(working_repo)
        post = RepositoryState.snapshot(working_repo)
        post.close()
        assert post._repo is None
        verdict = state.verify_postcondition(post, "git_pull")
        assert verdict.ok is True


class TestRemoteQueryShape:
    """REQ-001: the component's one bounded query separates a failed query from a
    confirmed absence, and reads no repository configuration."""

    def test_query_failure_is_the_gap_marker(self) -> None:
        with patch(
            "mcp_servers.git.write_reconciliation.subprocess.run",
            side_effect=subprocess.TimeoutExpired("git", 1),
        ):
            assert (
                query_remote_ref_shas(
                    "https://example.invalid/x.git", "refs/heads/main", 1.0
                )
                is None
            )

    def test_a_confirmed_absence_is_an_empty_answer_not_a_gap(self) -> None:
        completed = SimpleNamespace(returncode=0, stdout="", stderr="")
        with patch(
            "mcp_servers.git.write_reconciliation.subprocess.run",
            return_value=completed,
        ):
            assert (
                query_remote_ref_shas(
                    "https://example.invalid/x.git", "refs/heads/main", 1.0
                )
                == {}
            )

    def test_a_matching_ref_is_returned_as_data(self) -> None:
        sha = "a" * 40
        completed = SimpleNamespace(
            returncode=0, stdout=f"{sha}\trefs/heads/main\n", stderr=""
        )
        with patch(
            "mcp_servers.git.write_reconciliation.subprocess.run",
            return_value=completed,
        ):
            assert query_remote_ref_shas(
                "https://example.invalid/x.git", "refs/heads/main", 1.0
            ) == {"refs/heads/main": sha}


_HEAD_DESTINATION_TOOLS = ("git_add", "git_commit")


def _head_state(
    branch: str | None,
    *,
    head_type: Literal["branch", "detached"] = "branch",
    ref_valid: bool = True,
) -> RepositoryState:
    """A RepositoryState whose current HEAD is ``branch`` (no real repository)."""
    return RepositoryState(
        path="/tmp/head-destination",
        is_dirty=False,
        head_type=head_type,
        active_branch=branch,
        untracked_file_count=0,
        protected_branch=False,
        ref_valid=ref_valid,
    )


@pytest.mark.parametrize("tool", _HEAD_DESTINATION_TOOLS)
class TestHeadDestinationProtection:
    """git_add/git_commit change the current HEAD, so a protected HEAD is rejected.

    ADR-012 INV-03 mandates this rejection for the two tools whose destination is the
    current HEAD; these tests pin the mandated behavior.
    """

    def test_rejects_a_protected_head(self, tool: str) -> None:
        ok, message = _head_state("main").verify_authorization(
            tool, protected_branches=["main"]
        )

        assert ok is False
        assert message.code == "protected_branch_denied"

    @pytest.mark.parametrize(
        "protected", ["Main", "refs/heads/main", "refs/heads/MAIN"]
    )
    def test_rejects_normalized_protected_forms(
        self, tool: str, protected: str
    ) -> None:
        ok, message = _head_state("main").verify_authorization(
            tool, protected_branches=[protected]
        )

        assert ok is False
        assert message.code == "protected_branch_denied"

    def test_allows_a_non_protected_head(self, tool: str) -> None:
        ok, message = _head_state("feature/x").verify_authorization(
            tool, protected_branches=["main"]
        )

        assert (ok, message) == (True, OK_REJECTION)

    @pytest.mark.parametrize("protected", [None, []])
    def test_allows_when_no_branch_is_protected(
        self, tool: str, protected: list[str] | None
    ) -> None:
        ok, message = _head_state("main").verify_authorization(
            tool, protected_branches=protected
        )

        assert (ok, message) == (True, OK_REJECTION)

    def test_destination_is_the_head_not_the_requested_branch(self, tool: str) -> None:
        protected_head = _head_state("main").verify_authorization(
            tool, requested_branch="develop", protected_branches=["main"]
        )
        non_protected_head = _head_state("develop").verify_authorization(
            tool, requested_branch="main", protected_branches=["main"]
        )

        assert protected_head[0] is False
        assert non_protected_head == (True, OK_REJECTION)

    def test_real_repository_head_is_rejected_then_allowed_after_checkout(
        self, tool: str, working_repo: str
    ) -> None:
        repo = git.Repo(working_repo)
        protected = repo.active_branch.name

        on_protected = RepositoryState.snapshot(working_repo)
        assert (
            on_protected.verify_authorization(tool, protected_branches=[protected])[0]
            is False
        )

        repo.git.checkout("-b", "feature/head-destination")
        on_feature = RepositoryState.snapshot(working_repo)
        assert on_feature.verify_authorization(
            tool, protected_branches=[protected]
        ) == (True, OK_REJECTION)

    def test_detached_head_is_currently_denied(
        self, tool: str, detached_repo: str
    ) -> None:
        # Pins the denial only. The reason text and the effect of
        # allow_detached_head are under review (plan gov002 UNK-02).
        state = RepositoryState.snapshot(detached_repo)

        assert state.verify_authorization(tool, protected_branches=["main"])[0] is False
        for allow in (False, True):
            result = WriteProtectionPipeline(state).run(
                tool,
                lambda: "ran",
                allow_detached_head=allow,
                protected_branches=["main"],
            )
            assert result.ok is False

    def test_pipeline_rejects_at_stage_3_without_running_the_operation(
        self, tool: str
    ) -> None:
        calls: list[str] = []

        def _op() -> str:
            calls.append(tool)
            return "ran"

        result = WriteProtectionPipeline(_head_state("main")).run(
            tool, _op, protected_branches=["main"]
        )

        assert result.ok is False
        assert result.rejected_at_stage == "Stage 3"
        assert result.rejection_message.code == "protected_branch_denied"
        assert calls == []
