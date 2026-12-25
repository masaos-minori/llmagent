#!/usr/bin/env python3
"""scripts/mcp_servers/git/remote_write.py — Network writes for git-mcp.

Remote authorization, the bounded `git` subprocess, and pull/push.

Dependency direction: mcp_servers.git.remote_write → mcp_servers.git.write_reconciliation
Import from here:  from mcp_servers.git.remote_write import format_pull, format_push, remote_identity
"""

from __future__ import annotations

import contextlib
import os
import signal
import subprocess  # nosec B404 — the write path runs the git CLI in its own process group
from urllib.parse import urlsplit

from shared.write_outcome import OUTCOME_UNKNOWN

from mcp_servers.git.errors import (
    EXITED_AFTER_KILL,
    EXITED_AFTER_TERM,
    STOP_UNCONFIRMED,
    GitPolicyError,
    GitServiceError,
    GitWriteTimeout,
    TerminationResult,
    WriteOutcomeError,
)
from mcp_servers.git.git_models import GitConfig, GitPullRequest, GitPushRequest
from mcp_servers.git.repository_state import RepositoryState
from mcp_servers.git.write_reconciliation import (
    _redact_remote_url,
    _resolve_remote_url,
    reconcile_write,
)

# The remote forms authorization accepts (the Plan's UNK-01 decision, recorded in
# `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`): anything else, including `file://`
# and a local path, is refused at authorization, so a new form needs an owner decision.
_ACCEPTED_REMOTE_SCHEMES: frozenset[str] = frozenset({"https", "ssh"})
_REMOTE_DEFAULT_PORTS: dict[str, int] = {"https": 443, "ssh": 22}


def _terminate_group(
    proc: subprocess.Popen[str], grace: float, final_wait: float
) -> TerminationResult:
    """Stop the process group with the bounded sequence and record the confirming step (REQ-003).

    The child is the group leader (`start_new_session=True`), so its pid is the group id. Every
    wait here has a bound: the grace window after SIGTERM, then SIGKILL escalation, then the
    bounded final wait. The recorded value names which step confirmed the stop; the signal
    forms the plan names are returncode -15 for the term step and -9 for the kill step.
    """
    # A group that is already gone cannot be terminated, so the recorded value comes
    # from what the waits can confirm.
    with contextlib.suppress(OSError):
        os.killpg(proc.pid, signal.SIGTERM)
    try:
        proc.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        pass
    else:
        return EXITED_AFTER_TERM
    with contextlib.suppress(OSError):
        os.killpg(proc.pid, signal.SIGKILL)
    try:
        proc.wait(timeout=final_wait)
    except subprocess.TimeoutExpired:
        return STOP_UNCONFIRMED
    else:
        return EXITED_AFTER_KILL


def remote_identity(url: str) -> str | None:
    """Return the canonical identity of a remote URL, or None when the form is not accepted.

    Pure policy: no I/O, no state, and the raw input is never returned, so authorization and
    redaction read the same canonical form. Scheme and host are lowercased, a default port is
    dropped, a trailing `/.git` and trailing slashes are removed, user information is dropped so
    no credential enters the comparison, and the SCP-like `user@host:path` form is read as an
    `ssh://` URL.
    """
    raw = url.strip()
    if not raw:
        return None

    if "://" in raw:
        parts = urlsplit(raw)
        scheme = parts.scheme.lower()
        host = (parts.hostname or "").lower()
        path = parts.path
        try:
            port = parts.port
        except ValueError:
            return None
    else:
        # SCP-like form, `[user@]host:path`. A schemeless value with no path is a local path,
        # which is not an accepted form. The user part is dropped, as elsewhere.
        host_part, sep, path_part = raw.partition(":")
        if not sep or not path_part:
            return None
        scheme, host, path, port = (
            "ssh",
            host_part.rsplit("@", 1)[-1].lower(),
            path_part,
            None,
        )

    if scheme not in _ACCEPTED_REMOTE_SCHEMES:
        return None
    host = host.rstrip(".")
    if not host:
        return None

    port_part = (
        "" if port is None or port == _REMOTE_DEFAULT_PORTS[scheme] else f":{port}"
    )
    path = path.rstrip("/")
    if path.endswith(".git"):
        path = path[: -len(".git")]
    if path and not path.startswith("/"):
        path = f"/{path}"
    return f"{scheme}://{host}{port_part}{path}"


def _authorize_remote(state: RepositoryState, remote_name: str, cfg: GitConfig) -> None:
    """reject a remote whose current identity is not an identity in
    ``cfg.allowed_remote_urls`` — must run before any mutating GitPython call.
    Raises GitServiceError with the redacted (never raw) resolved URL."""
    assert state._repo is not None
    url = _resolve_remote_url(state._repo, remote_name)
    redacted = _redact_remote_url(url) if url is not None else "(unknown remote)"
    if url is None:
        raise GitPolicyError(
            "remote_not_allowed",
            f"remote {remote_name!r} ({redacted}) resolves to no URL",
        )
    identity = remote_identity(url)
    if identity is None:
        raise GitPolicyError(
            "remote_not_allowed",
            f"remote {remote_name!r} ({redacted}) is not an accepted remote form",
        )
    if not any(remote_identity(entry) == identity for entry in cfg.allowed_remote_urls):
        raise GitPolicyError(
            "remote_not_allowed",
            f"remote {remote_name!r} ({redacted}) is not an authorized remote",
        )


def _run_git_write(
    state: RepositoryState,
    tool: str,
    argv: list[str],
    timeout: float | None,
    cfg: GitConfig,
) -> str:
    """Run one mutating `git` CLI call in its own process group and return stdout.

    The deadline is applied here, inside Stage 6's op, rather than at the async
    boundary: a synchronous GitPython call has no cancellation point, so stopping a
    network write at the deadline means terminating the process group. `Popen` +
    `communicate()` is used rather than `subprocess.run` because `run()` kills only
    the child on timeout, not the group.

    The deadline raises `GitWriteTimeout`, the `subprocess.TimeoutExpired` form that carries
    which bounded step confirmed the stop, so the pipeline reconciles the write without
    re-deriving the result; the formatter does not encode an outcome in its result text,
    because message text is not a contract.
    """
    # `git` is resolved from PATH and argv is a fixed list built from the validated
    # remote and branch names; shell=False, so no shell interpretation of the arguments
    # happens.
    proc = subprocess.Popen(  # nosec B603, B607 — fixed argv list, shell=False, no untrusted input
        ["git", *argv],
        cwd=state.path,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        shell=False,
        start_new_session=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        raise GitWriteTimeout(
            " ".join(argv),
            timeout if timeout is not None else 0.0,
            _terminate_group(
                proc, cfg.termination_grace_seconds, cfg.final_wait_seconds
            ),
        ) from None
    if proc.returncode != 0:
        raise GitServiceError(f"{tool} failed: {(stderr or '').strip()}")
    return stdout


def _fast_forward_ancestor(state: RepositoryState, remote: str, branch: str) -> bool:
    """Return True when HEAD is an ancestor of `remote/branch`.

    The answer is the exit status: `git merge-base --is-ancestor` exits 0 when the
    ancestry holds and 1 when it does not, so a nonzero status is the expected result of
    this read and must not be turned into `GitServiceError` the way `_run_git_write`
    treats it. The check is a local read with no remote access, so it carries no deadline
    while the fetch and the apply keep the caller's. The same fixed-argv, shell=False,
    own-process-group shape as the write path is used, so no new subprocess surface is
    opened.
    """
    # `git` is resolved from PATH and argv is a fixed list built from the validated
    # remote and branch names; shell=False, so no shell interpretation of the arguments
    # happens.
    proc = subprocess.Popen(  # nosec B603, B607 — fixed argv list, shell=False, no untrusted input
        ["git", "merge-base", "--is-ancestor", "HEAD", f"{remote}/{branch}"],
        cwd=state.path,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        shell=False,
        start_new_session=True,
    )
    return proc.wait() == 0


def format_pull(
    state: RepositoryState,
    req: GitPullRequest,
    cfg: GitConfig,
    timeout: float | None = None,
) -> str:
    """Format output for fetching remote changes and fast-forwarding the branch.

    ``timeout`` (seconds) is the deadline applied inside this call: the write runs as
    a `git` CLI subprocess in its own process group, so a timeout terminates the
    process group instead of leaving a worker thread running past the deadline.
    ``None`` (the default) means no deadline.
    """
    _authorize_remote(state, req.remote, cfg)
    # The pull strategy is never read from ambient configuration: `pull.rebase` and
    # `pull.ff` are stated on the command line for every call, because
    # `branch.<name>.rebase` overrides `pull.rebase` ahead of any `-c` value and
    # `git pull` would still consult both. The only shape this path can apply is the
    # explicit fast-forward below.
    bypass = ["-c", "pull.rebase=false", "-c", "pull.ff=only"]
    _run_git_write(state, "fetch", bypass + ["fetch", req.remote], timeout, cfg)
    if not _fast_forward_ancestor(state, req.remote, req.branch):
        raise GitPolicyError("non_fast_forward", "pull is not fast-forward")
    output = _run_git_write(
        state,
        "pull",
        bypass + ["merge", "--ff-only", f"{req.remote}/{req.branch}"],
        timeout,
        cfg,
    )
    # Re-snapshot the state for the postcondition: the subprocess changed the
    # repository, so the pre-operation snapshot cannot show what the write did. The
    # verdict is the reconciliation component's decision, so this function holds no copy of
    # the rule, and the call ran to completion, so this is not the interrupted case.
    with RepositoryState.snapshot(state.path) as post:
        verdict = reconcile_write(state, post, "git_pull")
        if not verdict.ok:
            raise WriteOutcomeError(
                verdict.message,
                verdict.outcome if verdict.outcome is not None else OUTCOME_UNKNOWN,
                verdict.condition,
            )
    return output or "Already up to date."


def format_push(
    state: RepositoryState,
    req: GitPushRequest,
    cfg: GitConfig,
    timeout: float | None = None,
) -> str:
    """Format output for pushing local commits to a remote.

    ``timeout`` (seconds) is the deadline applied inside this call: the write runs as
    a `git` CLI subprocess in its own process group, so a timeout terminates the
    process group instead of leaving a worker thread running past the deadline.
    ``None`` (the default) means no deadline.
    """
    _authorize_remote(state, req.remote, cfg)
    branch = req.branch
    if req.dry_run:
        return f"[DRY RUN] Would push branch '{branch}' to '{req.remote}'"
    output = _run_git_write(
        state, "push", ["push", req.remote, "--", branch], timeout, cfg
    )
    # The verdict is the reconciliation component's decision for the requested
    # (remote, branch, expected SHA) tuple; the expected SHA is the local HEAD captured at
    # the pre-operation snapshot, and the query is bounded by the configured windows.
    with RepositoryState.snapshot(state.path) as post:
        verdict = reconcile_write(
            state,
            post,
            "git_push",
            remote_name=req.remote,
            branch=branch,
            expected_sha=state.head_commit_hexsha,
            query_timeout=cfg.query_window(timeout),
        )
        if not verdict.ok:
            raise WriteOutcomeError(
                verdict.message,
                verdict.outcome if verdict.outcome is not None else OUTCOME_UNKNOWN,
                verdict.condition,
            )
    return output or f"Pushed '{branch}' to '{req.remote}'"
