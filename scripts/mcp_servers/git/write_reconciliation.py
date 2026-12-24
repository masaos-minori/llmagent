#!/usr/bin/env python3
"""scripts/mcp_servers/git/write_reconciliation.py — the package's one write-reconciliation component (REQ-001).

Stage 7 verdict shape, the evidence helpers that build it, and the bounded remote
query they run. Leaf module, split out of `repository_state.py` for the size gate
(REQ-004). Its consumers, `repository_state.py`, `format_output.py`, and
`write_protection_pipeline.py`, import from here, and this module imports none of
them at runtime: `RepositoryState` is read only under `if TYPE_CHECKING:`, so every
import inside `mcp_servers.git` points one way (REQ-003). The query runs against the
already authorized remote with a fixed argv and `shell=False`, and the bound comes as
an argument from `GitConfig.query_window()` at the callers; the component reads no
configuration itself.
"""

from __future__ import annotations

import re
import subprocess  # nosec B404 — this component queries one authorized remote through the git CLI
from dataclasses import dataclass
from typing import TYPE_CHECKING

import git
from shared.write_outcome import CONFIRMED_NOT_APPLIED, OUTCOME_UNKNOWN, WriteOutcome

from mcp_servers.git.errors import Rejection
from mcp_servers.git.git_ref_validation import normalize_branch_name

if TYPE_CHECKING:
    from mcp_servers.git.repository_state import RepositoryState


# A `git ls-remote` line holds an object id and a ref name
_LS_REMOTE_FIELDS = 2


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


__all__ = ["PostconditionResult", "query_remote_ref_shas", "reconcile_write"]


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
    except OSError, subprocess.TimeoutExpired:
        return None
    if proc.returncode != 0:
        return None
    refs: dict[str, str] = {}
    for line in proc.stdout.splitlines():
        parts = line.split()
        if len(parts) >= _LS_REMOTE_FIELDS:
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
    target = normalize_branch_name(branch or post_state.active_branch or "")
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
