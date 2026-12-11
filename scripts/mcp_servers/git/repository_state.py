#!/usr/bin/env python3
"""scripts/mcp_servers/git/repository_state.py

Frozen RepositoryState dataclass + the guard helper functions it uses.

Unifies scattered git.Repo queries across write-protection guards into a single
snapshot per request, preventing double-opening and ensuring immutable state capture.
The 9-stage pipeline that runs these checks lives in write_protection_pipeline.py.

This module owns the package's single path form, `normalize_path()` (REQ-002), and calls the
single branch form that `git_ref_validation.py` owns (REQ-006). Rejections carry the registered
condition code as data and the message stays redacted detail (REQ-005).
It also owns the package's one write-reconciliation component, `reconcile_write()` (REQ-001),
which the formatter, the Stage 7 branches, and the Stage 6 timeout branch all call.
"""

from __future__ import annotations

import os
import re
import subprocess  # nosec B404 — the reconciliation component queries one authorized remote through the git CLI
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import git
from pydantic import GetCoreSchemaHandler
from pydantic_core.core_schema import is_instance_schema
from shared.write_outcome import (
    CONFIRMED_NOT_APPLIED,
    OUTCOME_UNKNOWN,
    WriteOutcome,
)

from mcp_servers.git.errors import OK_REJECTION, Rejection
from mcp_servers.git.git_ref_validation import normalize_branch_name

# ── Data model ────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class RepositoryState:
    """Immutable snapshot of repository state captured from a single git.Repo query.

    Fields are frozen to prevent accidental mutation between pipeline stages.
    _repo holds a strong reference only while the pipeline is executing; after
    the pipeline returns the repo will be garbage-collected unless the caller
    retains it explicitly.

    Resource lifecycle: the git.Repo held by ``_repo`` must be closed after use
    to release file descriptors and locks. Use the context manager pattern
    (``with RepositoryState.snapshot(...) as state:``) or call ``close()``
    explicitly when done.
    """

    path: str
    is_dirty: bool
    head_type: Literal["detached", "branch"]
    active_branch: str | None
    untracked_file_count: int
    protected_branch: bool
    ref_valid: bool
    # HEAD commit captured at snapshot time. Reading HEAD through ``_repo`` later
    # would return the live repository state, so a Stage 7 comparison against the
    # pre-operation snapshot needs the value frozen here.
    head_commit_hexsha: str | None = None
    # Stage 7 attribution facts, captured once at snapshot time (REQ-003): reading
    # them through ``_repo`` after the write would return the live repository, so
    # every postcondition branch reads these fields instead. A None value is the gap
    # marker and yields the unverifiable condition.
    head_commit_author: str | None = None
    staged_entry_count: int | None = None
    unmerged_entry_count: int | None = None
    # Merge and rebase facts captured at snapshot time (REQ-005): a timed-out pull can
    # leave a merge or a rebase in progress, and that is the evidence the reconciliation
    # component reads. `False` is the captured "not in progress" value; `None` is the
    # unreadable marker the other captured facts use.
    merge_in_progress: bool | None = False
    rebase_in_progress: bool | None = False
    _repo: git.Repo | None = field(default=None, repr=False, compare=False)

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: GetCoreSchemaHandler
    ) -> Any:
        """Tell Pydantic to treat RepositoryState as an opaque type.

        RepositoryState contains a git.Repo field which cannot be serialized by
        pydantic-core. This method returns an 'is-instance' schema so Pydantic
        skips validation of the type during schema generation.
        """
        return is_instance_schema(cls)

    @classmethod
    def snapshot(
        cls,
        repo_path: str | os.PathLike[str],
        protected_branches: list[str] | None = None,
        active_ref: str = "",
    ) -> RepositoryState:
        """Capture full state from a single git.Repo query."""
        path_str = normalize_path(repo_path)
        repo = git.Repo(path_str, search_parent_directories=False)
        # Bare repos do not support untracked_files/is_dirty; fall back to defaults.
        dirty = _query_or_default(lambda: repo.is_dirty(untracked_files=True), False)
        untracked = _query_or_default(lambda: len(repo.untracked_files), 0)
        # One HEAD read decides both head_type and active_branch, so the two
        # fields can never disagree about the same snapshot.
        detached = _head_is_detached(repo)
        branch_name = (
            None
            if detached
            else _query_or_default(lambda: repo.active_branch.name, None)
        )
        # One commit read fills both HEAD fields, so the hexsha and the author can
        # never disagree about the same snapshot.
        head_commit = _query_or_default(lambda: repo.head.commit, None)
        return cls(
            path=path_str,
            is_dirty=dirty,
            head_type="detached" if detached else "branch",
            active_branch=branch_name,
            untracked_file_count=untracked,
            protected_branch=_is_protected_branch(repo, protected_branches),
            ref_valid=_validate_ref(active_ref, branch_name),
            head_commit_hexsha=(
                head_commit.hexsha if head_commit is not None else None
            ),
            head_commit_author=(
                _query_or_default(lambda: head_commit.author.name, None)
                if head_commit is not None
                else None
            ),
            staged_entry_count=_query_or_default(
                lambda: len(repo.index.diff("HEAD")), None
            ),
            unmerged_entry_count=_query_or_default(
                lambda: len(repo.index.unmerged_blobs()), None
            ),
            merge_in_progress=_capture_merge_in_progress(repo),
            rebase_in_progress=_capture_rebase_in_progress(repo),
            _repo=repo,
        )

    @property
    def is_detached_head(self) -> bool:
        """Return True when HEAD is in detached state."""
        return self.head_type == "detached"

    @property
    def repo(self) -> git.Repo:
        """Return the underlying git.Repo instance.

        Raises RuntimeError if the snapshot was created without holding a repo
        reference (e.g. via a future lazy-load path).
        """
        if self._repo is None:
            raise RuntimeError("RepositoryState has no attached git.Repo")
        return self._repo

    def close(self) -> None:
        """Close the underlying git.Repo to release file descriptors and locks.

        Safe to call multiple times; subsequent calls are no-ops.
        """
        if self._repo is not None:
            self._repo.close()
            object.__setattr__(self, "_repo", None)

    def __enter__(self) -> RepositoryState:
        """Enter the context manager — return self for ``with`` usage."""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Exit the context manager — close the underlying git.Repo."""
        self.close()

    # ── Pipeline helpers ────────────────────────────────────────────────────

    def verify_authorization(
        self,
        tool_name: str,
        requested_branch: str | None = None,
        protected_branches: list[str] | None = None,
    ) -> tuple[bool, Rejection]:
        """Stage 3: authorization check against the operation destination.

        The protected-branch decision is evaluated against the branch the
        operation actually changes (the destination), not always the current
        HEAD: commit/add change the current HEAD; pull/push/checkout change the
        requested branch. This is (destination-based) and
        (checkout away from a protected branch is allowed).

        Returns (ok, rejection); the rejection carries the condition code and the redacted detail.
        """
        # Destination = the branch the operation actually changes.
        if tool_name in ("git_add", "git_commit"):
            destination = self.active_branch  # current HEAD
        else:
            destination = requested_branch  # pull/push/checkout target
        # Ref-option injection guard (unchanged semantics).
        if not self.ref_valid:
            return False, Rejection(
                "refspec_not_allowed", f"Ref {destination!r} looks like a CLI option"
            )
        # Protected check against the destination (normalized, case-insensitive).
        if not destination:
            return True, OK_REJECTION
        if _matches_protected(_normalize_branch_name(destination), protected_branches):
            return False, Rejection(
                "protected_branch_denied", f"{destination!r} is a protected branch"
            )
        return True, OK_REJECTION

    def verify_preconditions(
        self,
        dry_run: bool = False,
        allow_detached_head: bool = False,
    ) -> tuple[bool, Rejection]:
        """Stage 5: precondition checks shared by every write command.

        Returns (ok, rejection); the rejection carries the condition code and the redacted detail.

        dirty-worktree and detached-HEAD guards apply only when dry_run is False.
        When dry_run is False, the detached-HEAD guard is skipped only when
        allow_detached_head is True; the dirty-worktree guard remains unconditional.
        """
        if dry_run:
            return True, OK_REJECTION
        if self.is_dirty:
            return False, Rejection(
                "dirty_worktree_denied",
                "worktree has uncommitted changes (dirty worktree)",
            )
        if self.is_detached_head and not allow_detached_head:
            return False, Rejection(
                "detached_head_denied", "repository is in a detached HEAD state"
            )
        return True, OK_REJECTION

    def verify_postcondition(
        self,
        post_state: RepositoryState,
        tool_name: str,
        requested_branch: str = "",
        requested_remote: str = "",
        query_timeout: float | None = None,
    ) -> PostconditionResult:
        """Stage 7: Postcondition verification — operation-specific checks.

        *post_state* is the fresh snapshot captured after the mutating Git call,
        so every branch compares the pre-operation snapshot (``self``) with the
        post-operation one. Request-model fields (message, path list) are not
        available here, so each branch verifies the state effect only.

        Every branch reads the fields captured at snapshot time
        (``head_commit_hexsha``, ``head_commit_author``, ``staged_entry_count``,
        ``unmerged_entry_count``, ``merge_in_progress``, ``rebase_in_progress``,
        ``active_branch``) and never the ``_repo`` handle, so a closed or absent handle
        cannot change a verdict. A missing or unreadable captured fact is an evidence gap:
        it fails closed with the unverifiable condition and the unknown outcome, because no
        fact proves non-application. A captured fact that contradicts the expectation is
        a mismatch, and the outcome is the one that same evidence supports: the
        unchanged-HEAD and nothing-staged rules prove the write did not land, while
        a contradiction whose own evidence shows a change (a wrong-author commit, a
        conflicted pull, a moved HEAD) reports an outcome that automatic replay must
        not treat as safe.

        The pull and push branches delegate to `reconcile_write`, the package's one
        reconciliation decision, so no second copy of the rule exists here. The push branch
        is the only branch that can read the request, so ``requested_remote`` is the remote
        the caller was authorized for and `query_timeout` bounds the single remote query the
        component runs; a tracking ref captured under another remote is never evidence.

        The ``git_commit`` branch compares HEAD with ``self.head_commit_hexsha``,
        the value frozen at the pre-operation snapshot: reading HEAD through
        ``self._repo`` here would return the live post-operation repository and
        could never detect an unchanged HEAD.

        git_checkout is checked against ``requested_branch``, the branch the
        operation targeted; the exact branch-name match is also enforced inside
        ``format_checkout``, which holds the request. A detached post-state is not
        rejected here: ``allow_detached_head`` is not available at this stage, and a
        no-op checkout onto the branch already checked out is legitimate.
        """
        if tool_name in ("git_pull", "git_push"):
            return reconcile_write(
                self,
                post_state,
                tool_name,
                remote_name=requested_remote,
                branch=requested_branch,
                query_timeout=query_timeout,
            )

        if tool_name == "git_add":
            if post_state.staged_entry_count is None:
                return _evidence_gap(
                    "git_add postcondition failed: staged-entry count is unreadable"
                )
            if post_state.staged_entry_count == 0:
                return _evidence_contradiction(
                    "git_add postcondition failed: nothing was staged",
                    CONFIRMED_NOT_APPLIED,
                )
            return _postcondition_passed()

        if tool_name == "git_commit":
            post_commit_hexsha = post_state.head_commit_hexsha
            if post_commit_hexsha is None:
                return _evidence_gap(
                    "git_commit postcondition failed: HEAD commit is unreadable"
                )
            if self.head_commit_hexsha is not None and (
                post_commit_hexsha == self.head_commit_hexsha
            ):
                return _evidence_contradiction(
                    "git_commit postcondition failed: HEAD still points at the commit made before the call",
                    CONFIRMED_NOT_APPLIED,
                )
            post_author = post_state.head_commit_author
            if post_author is None:
                return _evidence_gap(
                    "git_commit postcondition failed: commit author is unreadable"
                )
            # The configured author is repository configuration, not post-operation
            # state, so it is read live; an unreadable or unset value cannot reject.
            configured = (
                _query_or_default(
                    lambda: str(
                        post_state.repo.config_reader().get_value("user", "name")
                    ),
                    None,
                )
                if post_state._repo is not None
                else None
            )
            if configured is not None and post_author != configured:
                return _evidence_contradiction(
                    f"git_commit postcondition failed: commit author {post_author!r} is not the configured author {configured!r}",
                    OUTCOME_UNKNOWN,
                )
            return _postcondition_passed()

        if tool_name == "git_checkout":
            if requested_branch:
                if post_state.active_branch is None:
                    return _evidence_gap(
                        "git_checkout postcondition failed: the post-operation branch is unreadable"
                    )
                target = _normalize_branch_name(requested_branch)
                actual = _normalize_branch_name(post_state.active_branch)
                if actual != target:
                    # The branch the pre-snapshot recorded decides which fact the
                    # contradiction shows: HEAD stayed where it was, so the checkout
                    # did not land, or HEAD moved to a branch nobody asked for, which
                    # is a change replay must not treat as safe.
                    stayed = (
                        self.active_branch is not None
                        and _normalize_branch_name(self.active_branch) == actual
                    )
                    return _evidence_contradiction(
                        f"git_checkout postcondition failed: HEAD is on {post_state.active_branch!r}, not {requested_branch!r}",
                        CONFIRMED_NOT_APPLIED if stayed else OUTCOME_UNKNOWN,
                    )
            return _postcondition_passed()

        return _postcondition_passed()

    def audit(self) -> dict[str, object]:
        """Stage 8: Audit record generation."""
        return {
            "path": self.path,
            "is_dirty": self.is_dirty,
            "head_type": self.head_type,
            "active_branch": self.active_branch,
            "untracked_file_count": self.untracked_file_count,
            "protected_branch": self.protected_branch,
            "ref_valid": self.ref_valid,
        }


@dataclass(frozen=True)
class PostconditionResult:
    """Stage 7 verdict: the decision, the condition it failed, and the attributed outcome.

    ``ok`` is the verdict. ``condition`` is the code the failure is attributed to —
    ``postcondition_unverifiable`` when a captured fact is missing or unreadable,
    ``postcondition_mismatch`` when a captured fact contradicts the expectation, and
    ``""`` when the postcondition passed. ``outcome`` is the write outcome the
    captured evidence supports, or None when the postcondition passed and there is
    nothing to attribute. Message text is detail for the operator, not a contract.

    ``rejection`` is the same verdict in the shared rejection shape (plan gitreview006
    REQ-005): the code plus the detail, so the caller that reports it reads the condition
    as data instead of parsing the message. It is derived from the two fields, so the
    fields stay the values the Stage 7 verdict writes.
    """

    ok: bool
    message: str = ""
    condition: str = ""
    outcome: WriteOutcome | None = None

    @property
    def rejection(self) -> Rejection:
        """The verdict as the shared (code, detail) pair."""
        return Rejection(self.condition, self.message)


__all__ = [
    "PostconditionResult",
    "RepositoryState",
    "normalize_path",
    "query_remote_ref_shas",
    "reconcile_write",
]

# ── Module-level helpers ────────────────────────────────────────────────────────


def normalize_path(path: str | os.PathLike[str]) -> str:
    """Return the canonical absolute form of a repository path (REQ-002).

    The package's single path form: config load, the startup posture, tool availability, and the
    request-time guard all read this value, so a root accepted at one stage cannot be rejected at
    another. It expands a leading `~`, resolves symlinks, and returns the absolute path. The
    resolve call reads the filesystem but holds no state, so the same input gives the same value
    for the same tree.
    """
    return str(Path(os.path.expanduser(str(path))).resolve())


def _postcondition_passed() -> PostconditionResult:
    """Build the pass verdict: no condition, nothing to attribute."""
    return PostconditionResult(ok=True)


def _evidence_gap(message: str) -> PostconditionResult:
    """Build the rejection for a missing or unreadable captured fact.

    No captured fact proves non-application, so the outcome is the unknown one and
    automatic replay must not treat the call as safe.
    """
    return PostconditionResult(
        ok=False,
        message=message,
        condition="postcondition_unverifiable",
        outcome=OUTCOME_UNKNOWN,
    )


def _evidence_contradiction(message: str, outcome: WriteOutcome) -> PostconditionResult:
    """Build the rejection for a captured fact that contradicts the expectation.

    *outcome* is the value the contradicting fact itself supports: the unchanged-HEAD
    and nothing-staged facts prove the write did not land, while a wrong-author
    commit, a conflicted pull, or a moved HEAD shows a change the replay rule must
    not mark safe.
    """
    return PostconditionResult(
        ok=False, message=message, condition="postcondition_mismatch", outcome=outcome
    )


def _capture_merge_in_progress(repo: git.Repo) -> bool | None:
    """Return True when MERGE_HEAD exists in *repo*, None when the fact is unreadable.

    The fact is read from the repository's own git directory, so it is a captured fact the
    reconciliation component can read after the write ended, not a live query.
    """
    return _query_or_default(lambda: (Path(repo.git_dir) / "MERGE_HEAD").exists(), None)


def _capture_rebase_in_progress(repo: git.Repo) -> bool | None:
    """Return True when a rebase directory exists in *repo*, None when unreadable.

    Both the patch (`rebase-apply`) and the merge (`rebase-merge`) form are the same fact
    for the reconciliation: a rebase a timeout left half-finished.
    """
    return _query_or_default(
        lambda: any(
            (Path(repo.git_dir) / stage).exists()
            for stage in ("rebase-apply", "rebase-merge")
        ),
        None,
    )


def query_remote_ref_shas(
    url: str, ref_pattern: str, timeout: float | None
) -> dict[str, str] | None:
    """Ask the remote for refs matching *ref_pattern*; None when the query fails (REQ-001).

    The package's only remote query: it runs against the already authorized remote, with a
    fixed argv list and `shell=False`, bounded by *timeout* so a remote that does not answer
    cannot hold the per-repository lock. An empty dict is the confirmed absence the component
    can decide from; None is the gap marker the captured facts use.
    """
    try:
        proc = subprocess.run(  # nosec B404, B603, B607 — the argv list is fixed
            ["git", "ls-remote", url, ref_pattern],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            shell=False,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    refs: dict[str, str] = {}
    for line in proc.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            refs[parts[1]] = parts[0]
    return refs


def reconcile_write(
    pre_state: RepositoryState,
    post_state: RepositoryState,
    tool_name: str,
    *,
    remote_name: str = "",
    branch: str = "",
    expected_sha: str | None = None,
    query_timeout: float | None = None,
    interrupted: bool = False,
) -> PostconditionResult:
    """The package's one write-reconciliation decision (REQ-001, REQ-002, REQ-005).

    The formatter, the pull and push branches of `verify_postcondition`, and the Stage 6
    timeout branch call this component, so no second copy of the rule exists. It reads only
    facts captured at snapshot time plus one bounded query against the requested remote, so a
    tracking ref captured under another remote is never evidence.

    *interrupted* is the value the timeout branch sets: a write stopped by the deadline that
    left HEAD where it was proves nothing landed, while a pull that ran to completion and found
    nothing to apply is a legitimate no-op, so the caller decides that case.
    """
    if tool_name == "git_pull":
        return _reconcile_pull(pre_state, post_state, interrupted=interrupted)
    if tool_name == "git_push":
        return _reconcile_push(
            post_state,
            remote_name=remote_name,
            branch=branch,
            expected_sha=expected_sha,
            query_timeout=query_timeout,
        )
    return _postcondition_passed()


def _reconcile_pull(
    pre_state: RepositoryState, post_state: RepositoryState, *, interrupted: bool
) -> PostconditionResult:
    """Return the pull verdict from the captured conflict, merge, and rebase facts."""
    if post_state.unmerged_entry_count is None:
        return _evidence_gap(
            "pull postcondition failed: merge-conflict state is unreadable"
        )
    if post_state.unmerged_entry_count > 0:
        return _evidence_contradiction(
            "pull postcondition failed: unresolved merge conflicts remain",
            OUTCOME_UNKNOWN,
        )
    if post_state.merge_in_progress is None or post_state.rebase_in_progress is None:
        return _evidence_gap("pull postcondition failed: merge state is unreadable")
    if post_state.merge_in_progress or post_state.rebase_in_progress:
        return _evidence_contradiction(
            "pull postcondition failed: a merge or rebase is still in progress",
            OUTCOME_UNKNOWN,
        )
    if interrupted:
        if (
            post_state.head_commit_hexsha is None
            or pre_state.head_commit_hexsha is None
        ):
            return _evidence_gap("pull postcondition failed: HEAD commit is unreadable")
        if post_state.head_commit_hexsha == pre_state.head_commit_hexsha:
            return _evidence_contradiction(
                "pull postcondition failed: HEAD still points at the commit made before the call",
                CONFIRMED_NOT_APPLIED,
            )
    return _postcondition_passed()


def _reconcile_push(
    post_state: RepositoryState,
    *,
    remote_name: str,
    branch: str,
    expected_sha: str | None,
    query_timeout: float | None,
) -> PostconditionResult:
    """Return the push verdict for the requested (remote, branch, expected SHA) tuple."""
    if not remote_name:
        return _evidence_gap(
            "push postcondition failed: the requested remote is missing"
        )
    target = _normalize_branch_name(branch or post_state.active_branch or "")
    if not target:
        return _evidence_gap(
            "push postcondition failed: the pushed branch is unreadable"
        )
    expected = (
        expected_sha if expected_sha is not None else post_state.head_commit_hexsha
    )
    if expected is None:
        return _evidence_gap("push postcondition failed: HEAD commit is unreadable")
    if post_state._repo is None:
        return _evidence_gap(
            "push postcondition failed: the requested remote configuration is unreadable"
        )
    # The remote URL is repository configuration, read live the way the git_commit branch reads
    # the configured author; the name is the one the caller was authorized for, so the query
    # cannot widen the authorized set. The canonical identity comparison lives in
    # `format_output.py`, above this module in the import layer, so the component reads the
    # configured name rather than re-checking the form.
    url = _resolve_remote_url(post_state.repo, remote_name)
    if url is None:
        return _evidence_gap(
            f"push postcondition failed: remote {remote_name!r} resolves to no URL"
        )
    remote_shas = query_remote_ref_shas(url, target, query_timeout)
    if remote_shas is None:
        return _evidence_gap(
            f"push postcondition failed: remote {remote_name!r} could not be queried"
        )
    remote_sha = remote_shas.get(target)
    if remote_sha is None:
        return _evidence_contradiction(
            f"push postcondition failed: remote {remote_name!r} has no ref for {target!r}",
            CONFIRMED_NOT_APPLIED,
        )
    if remote_sha == expected:
        return _postcondition_passed()
    return _evidence_contradiction(
        f"push postcondition failed: remote {remote_name!r} reports {remote_sha!r} for "
        f"{target!r}, not the expected {expected!r}",
        OUTCOME_UNKNOWN,
    )


def _normalize_branch_name(branch: str) -> str:
    """Normalize a branch name to refs/heads/<name> form for consistent comparison.

    A thin call to the package's single branch form in `git_ref_validation.py` (REQ-006), so the
    early guard and this authoritative check cannot disagree on a case-variant or
    `refs/heads/`-prefixed spelling.
    """
    return normalize_branch_name(branch)


def _query_or_default[T](query: Callable[[], T], default: T) -> T:
    """Run a git.Repo query, returning *default* when the API raises.

    git.Repo behaves differently for bare repositories and across GitPython
    versions, so every snapshot query fails closed to a default value.
    """
    try:
        return query()
    except Exception:  # noqa: BLE001 — broad catch for git.Repo API variance across versions
        return default


def _head_is_detached(repo: git.Repo) -> bool:
    """Return True when HEAD is detached, failing closed to True when unreadable.

    A HEAD reference that cannot be read is reported as detached: the write
    guards reject a detached HEAD, so an unreadable reference cannot pass for an
    ordinary branch.
    """
    return _query_or_default(lambda: repo.head.is_detached, True)


def _matches_protected(
    normalized_name: str, protected_branches: list[str] | None
) -> bool:
    """Return True when an already-normalized branch name matches a protected entry.

    *protected_branches* are normalized here; an unset list never matches (an
    empty list cannot come from a loaded config — `GitConfig.load()` rejects
    it). *normalized_name* must already be in `refs/heads/<name>` form (see
    `_normalize_branch_name`).
    """
    if protected_branches is None:
        return False
    return any(_normalize_branch_name(p) == normalized_name for p in protected_branches)


def _is_protected_branch(
    repo: git.Repo, protected_branches: list[str] | None = None
) -> bool:
    """Check if HEAD points to a protected branch.

    Compares the active branch (normalized to refs/heads/<name>) against
    the configured protected_branches list (also normalized). Returns True
    when any match is found. A detached HEAD, an unreadable branch, or a branch
    name that normalizes to empty never matches.
    """
    if protected_branches is None:
        return False
    if _head_is_detached(repo):
        return False
    head_branch = _query_or_default(lambda: repo.active_branch.name, None)
    normalized_head = _normalize_branch_name(head_branch or "")
    if not normalized_head:
        return False
    return _matches_protected(normalized_head, protected_branches)


def _validate_ref(ref: str, active_branch: str | None = None) -> bool:
    """Validate a ref according to tool semantics.

    Returns True when the ref is safe to operate on:
    - Empty ref: valid only when there is a current branch to resolve to (implicit target).
    - Option-like ref (starts with '-'): invalid — reject immediately.
    - Malformed/ref-like patterns: invalid per git conventions.
    - Valid branch name or fully-qualified ref: valid.

    When the ref cannot be determined (indeterminate), fail-closed by returning False.
    """
    stripped = ref.strip()
    if not stripped:
        # Empty ref: valid only when we can resolve to a current branch.
        # This handles operations like 'git pull' where no branch is specified
        # and the implicit target is the current branch.
        return active_branch is not None and bool(active_branch.strip())
    if stripped.startswith("-"):
        # Ref looks like a CLI option — reject immediately.
        return False
    # Check for malformed ref patterns (e.g., containing null bytes, control chars).
    if any(c in stripped for c in ("\x00", "\n", "\r")):
        return False
    # Valid branch name or fully-qualified ref — accept.
    return True


def _resolve_remote_url(repo: git.Repo, remote_name: str) -> str | None:
    """Resolve *remote_name* to its current configured URL, or None if unknown."""
    for remote in repo.remotes:
        if remote.name == remote_name:
            return str(remote.url)
    return None


def _redact_remote_url(url: str) -> str:
    """Strip an embedded credential (user[:token]@) from a remote URL before
    it appears in any log or audit field."""
    return re.sub(r"://[^@/]+@", "://***@", url)
