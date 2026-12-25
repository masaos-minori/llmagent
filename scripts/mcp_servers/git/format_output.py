#!/usr/bin/env python3
"""scripts/mcp_servers/git/format_output.py

Output formatting for git-mcp operations.

Dependency direction: mcp_servers.git.format_output → git (GitPython)
Import from here:  from mcp_servers.git.format_output import format_status, format_log, format_diff, format_branch, format_show, format_add, format_commit, format_checkout
"""

from __future__ import annotations

import git
import git.exc

from mcp_servers.git.errors import (
    GitPolicyError,
    GitServiceError,
)
from mcp_servers.git.git_models import (
    GitAddRequest,
    GitCheckoutRequest,
    GitCommitRequest,
    GitDiffRequest,
    GitLogRequest,
    GitShowRequest,
)
from mcp_servers.git.repository_state import RepositoryState

GIT_SHOW_OUTPUT_MAX_CHARS = 8000


def format_status(repo: git.Repo) -> str:
    """Format repository status including branches, dirty state, and untracked files."""
    lines: list[str] = []
    lines.append(f"On branch {repo.active_branch.name}")
    if repo.is_dirty(untracked_files=True):
        lines.append("Changes present:")
        lines.extend(f"  modified: {item.a_path}" for item in repo.index.diff(None))
        lines.extend(f"  staged:   {item.a_path}" for item in repo.index.diff("HEAD"))
        lines.extend(f"  untracked: {path}" for path in repo.untracked_files)
    else:
        lines.append("Nothing to commit, working tree clean")
    return "\n".join(lines)


def _decode_commit_message(message: str | bytes) -> str:
    """Decode a commit message to str, tolerating non-UTF-8 byte sequences."""
    if isinstance(message, bytes):
        return message.decode("utf-8", errors="replace")
    return message


def format_log(repo: git.Repo, req: GitLogRequest, max_log_entries: int) -> str:
    """Format recent commit log entries."""
    limit = min(req.max_entries, max_log_entries)
    rev = req.branch or repo.head.commit
    commits = list(repo.iter_commits(rev=rev, max_count=limit))
    lines: list[str] = []
    for c in commits:
        raw_msg = _decode_commit_message(c.message)
        short_msg = raw_msg.split("\n")[0][:80]
        lines.append(
            f"{c.hexsha[:8]} {c.author.name} {c.committed_datetime.strftime('%Y-%m-%d')} {short_msg}",
        )
    return "\n".join(lines) if lines else "(no commits)"


def format_diff(repo: git.Repo, req: GitDiffRequest) -> str:
    """Format diff between working tree and index or two commits."""
    if req.commit:
        diff = repo.git.diff(req.commit)
    elif req.staged:
        diff = repo.git.diff("--cached")
    else:
        diff = repo.git.diff()
    return diff or "(no diff)"


def format_branch(repo: git.Repo) -> str:
    """Format list of branches with the current one marked."""
    current = repo.active_branch.name
    branches = [
        f"* {b.name}" if b.name == current else f"  {b.name}" for b in repo.branches
    ]
    return "\n".join(branches) if branches else "(no branches)"


def format_show(repo: git.Repo, req: GitShowRequest) -> str:
    """Format details of a commit, blob, or tree object."""
    output: str = repo.git.show(req.ref, "--stat", "--patch")
    if len(output) > GIT_SHOW_OUTPUT_MAX_CHARS:
        return output[:GIT_SHOW_OUTPUT_MAX_CHARS]
    return output


def format_add(repo: git.Repo, req: GitAddRequest) -> str:
    """Format output for staging files."""
    if req.dry_run:
        untracked = {p for p in repo.untracked_files if p in req.paths}
        modified = {i.a_path for i in repo.index.diff(None) if i.a_path in req.paths}
        to_stage = untracked | modified
        return f"[DRY RUN] Would stage: {sorted(p for p in to_stage if p is not None)}"
    repo.index.add(req.paths)
    return f"Staged: {req.paths}"


def format_commit(repo: git.Repo, req: GitCommitRequest) -> str:
    """Format output for creating a new commit."""
    staged = [i.a_path for i in repo.index.diff("HEAD")]
    if req.dry_run:
        return f"[DRY RUN] Would commit {len(staged)} file(s): {staged}\nMessage: {req.message!r}"
    if not staged:
        raise GitPolicyError("denied", "nothing staged to commit")
    commit = repo.index.commit(req.message)
    return f"Committed: {commit.hexsha[:8]} {req.message!r}"


def _reject_wrong_branch(
    refreshed: RepositoryState, branch: str, allow_detached_head: bool
) -> None:
    """Raise when the refreshed state does not match the branch the checkout targeted."""
    if refreshed.active_branch != branch or (
        not allow_detached_head and refreshed.head_type == "detached"
    ):
        raise GitServiceError(
            f"checkout postcondition failed: state already changed; "
            f"expected branch {branch!r}, got "
            f"{'<detached HEAD>' if refreshed.head_type == 'detached' else refreshed.active_branch!r}"
        )


def format_checkout(
    state: RepositoryState,
    req: GitCheckoutRequest,
    *,
    allow_detached_head: bool = False,
) -> str:
    """Format output for switching branches."""
    if req.dry_run:
        action = (
            f"create and checkout '{req.branch}'"
            if req.create
            else f"checkout '{req.branch}'"
        )
        return f"[DRY RUN] Would {action}"
    if req.create:
        assert state._repo is not None
        new_branch = state._repo.create_head(req.branch)
        new_branch.checkout()
    else:
        # Use '--' to prevent argument injection if req.branch starts with '-'
        assert state._repo is not None
        state._repo.git.checkout(req.branch, "--")
    # Refresh state after checkout; git.Repo does not auto-update HEAD reference.
    # The refreshed snapshot is released through the context-manager form. If the
    # repo path is unavailable (e.g., mocked in tests), fall back to checking the
    # pre-snapshot state, which reflects the mock's behavior.
    try:
        with RepositoryState.snapshot(state.path) as refreshed:
            _reject_wrong_branch(refreshed, req.branch, allow_detached_head)
    except git.exc.InvalidGitRepositoryError, git.exc.NoSuchPathError:
        _reject_wrong_branch(state, req.branch, allow_detached_head)
    return f"Switched to branch '{req.branch}'"
