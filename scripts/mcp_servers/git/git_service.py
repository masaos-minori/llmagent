#!/usr/bin/env python3
"""scripts/mcp_servers/git/git_service.py

GitService: local git operations via GitPython with repo-path allowlist and read_only guard.

Dependency direction: git_models -> git_security -> service
Split layout:
  git_security.py — repo-path containment and startup posture checks
  git_ref_validation.py — ref/remote/protected-branch argument guards
  service.py      — GitService class + dispatch table factory + build_service
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

import git
import git.exc
from shared.tool_constants import GIT_READ_TOOLS

from mcp_servers.git.errors import (
    OK_REJECTION,
    GitPolicyError,
    GitServiceError,
    Rejection,
    WriteOutcomeError,
)
from mcp_servers.git.git_models import (
    GitAddRequest,
    GitBranchRequest,
    GitCheckoutRequest,
    GitCommitRequest,
    GitConfig,
    GitDiffRequest,
    GitLogRequest,
    GitPullRequest,
    GitPushRequest,
    GitShowRequest,
    GitStatusRequest,
)
from mcp_servers.git.git_ref_validation import (
    require_branch_refs,
    require_ok,
    validate_ref,
    validate_remote,
)
from mcp_servers.git.git_security import is_within_allowed_paths
from mcp_servers.git.repository_state import RepositoryState
from mcp_servers.git.write_protection_pipeline import WriteProtectionPipeline
from mcp_servers.models import ToolArgs

from .format_output import (
    format_add,
    format_branch,
    format_checkout,
    format_commit,
    format_diff,
    format_log,
    format_show,
    format_status,
)
from .remote_write import format_pull, format_push

# All git tool handlers catch this union; git.exc.GitError is the base for all
# GitPython exceptions; OSError covers filesystem errors; ValueError covers
# bad argument formats (e.g. invalid ref names).
_GIT_ERRORS = (git.exc.GitError, OSError, ValueError)

logger = logging.getLogger(__name__)

_WRITE_TOOLS: frozenset[str] = frozenset(
    {"git_add", "git_commit", "git_checkout", "git_pull", "git_push"},
)


class GitService:
    """Executes local git operations against an allowlisted set of repositories."""

    def __init__(
        self,
        allowed_repo_paths: list[str],
        read_only: bool = True,
        max_log_entries: int = 50,
        protected_branches: list[str] | None = None,
        allow_detached_head: bool = False,
        _config: GitConfig | None = None,
    ) -> None:
        """Initialize with security guards and configuration parameters."""
        self._allowed_repo_paths = allowed_repo_paths
        self._read_only = read_only
        self._protected_branches = protected_branches or []
        self._allow_detached_head = allow_detached_head
        self._max_log_entries = max_log_entries
        self._config = _config

    async def _validate_repo(
        self, req_repo_path: str, tool_name: str
    ) -> tuple[bool, Rejection]:
        """Check repo_path and write guard; return (ok, rejection) (OK on success)."""
        ok, err = self._is_within_allowed_paths(req_repo_path)
        if not ok:
            return False, err
        if tool_name in _WRITE_TOOLS and self._read_only:
            return False, Rejection(
                "read_only_denied",
                "git-mcp is configured with read_only=true",
            )
        return True, OK_REJECTION

    # ── Shared execution helpers ──────────────────────────────────────────────

    def _is_within_allowed_paths(self, repo_path: str) -> tuple[bool, Rejection]:
        """Check whether repo_path is within one of the allowed repository roots.

        Delegates to `git_security.is_within_allowed_paths`, the single
        implementation of the component-aware containment rule that the posture
        checks and `git_server.py` also use.
        """
        return is_within_allowed_paths(repo_path, self._allowed_repo_paths)

    def _wrap_git_op(self, tool_name: str, func: Callable[[], str]) -> str:
        """Execute a git operation with error wrapping."""
        try:
            return func()
        except _GIT_ERRORS as e:
            logger.error("%s error: %s", tool_name, e)
            raise GitServiceError(f"{tool_name} failed: {e}") from e

    async def _run_tool(
        self,
        tool_name: str,
        repo_path: str,
        op: Callable[[git.Repo, RepositoryState], str],
        active_ref: str = "",
        dry_run: bool = False,
        requested_branch: str | None = None,
        protected_branches: list[str] | None = None,
        requested_remote: str = "",
        query_timeout: float | None = None,
    ) -> str:
        """Validate repo/write guards, open the repo, and run op with error wrapping.

        Shared by every git_* handler below: build the request model, then
        delegate validation + repo opening + error wrapping to this helper.
        The handler's validated remote and the HEAD captured by the snapshot are
        forwarded to the pipeline as the reconciliation context, so the write
        decision has the tuple it needs without re-deriving it here.
        Raises GitPolicyError for a guard rejection that carries a code, so the response
        and the audit record report `<code>: <detail>`, and ValueError for a plain-string
        rejection (read by dispatch_tool() to set is_error=True). Neither is returned as
        a plain string, which dispatch_tool() cannot distinguish from a successful
        result. When the pipeline classified a write outcome, raises
        WriteOutcomeError instead so the outcome, the condition, and the recorded
        termination result reach the audit record as data. Message text is detail.
        The snapshot is held through the context-manager form, so the handle is
        released on the read path, the write path, a policy rejection, and a timeout.
        """
        ok, err = await self._validate_repo(repo_path, tool_name)
        if not ok:
            raise GitPolicyError(err.code, err.detail)
        with RepositoryState.snapshot(
            repo_path,
            protected_branches=self._protected_branches,
            active_ref=active_ref,
        ) as state:
            if tool_name in GIT_READ_TOOLS:
                return self._wrap_git_op(tool_name, lambda: op(state.repo, state))
            pipeline = WriteProtectionPipeline(state)
            # run the write pipeline on a worker thread so the blocking
            # GitPython call (and the per-repo lock it acquires) never blocks the
            # event loop; /health and read tools stay responsive during a push/pull.
            # The per-operation deadline is enforced inside the subprocess call Stage 6
            # runs (see format_pull/format_push), not at this async boundary: the call
            # is synchronous, so a wait_for timeout here would leave the worker thread
            # continuing the operation past the deadline, while the subprocess path
            # terminates the process group.
            pipeline_result = await asyncio.to_thread(
                pipeline.run,
                tool_name,
                lambda: op(state.repo, state),
                dry_run,
                self._allow_detached_head,
                requested_branch=requested_branch,
                protected_branches=self._protected_branches,
                requested_remote=requested_remote,
                expected_sha=state.head_commit_hexsha,
                query_timeout=query_timeout,
            )
            if pipeline_result.ok:
                return pipeline_result.output
            if pipeline_result.outcome is not None:
                raise WriteOutcomeError(
                    pipeline_result.rejection_message,
                    pipeline_result.outcome,
                    pipeline_result.condition,
                    pipeline_result.termination_result,
                )
            message = pipeline_result.rejection_message
            if isinstance(message, Rejection):
                raise GitPolicyError(message.code, message.detail)
            raise ValueError(message)

    def _require_config(self, tool_name: str) -> GitConfig:
        """Return the server config a network-write tool needs, or raise.

        `format_pull` and `format_push` read the timeout and remote settings from the
        config, so a service built without one cannot run them. An `assert` would
        disappear under `python -O`, which is why the check is explicit.
        """
        if self._config is None:
            raise GitServiceError(f"{tool_name} requires the git MCP server config")
        return self._config

    def _write_timeout(self, tool_name: str) -> float | None:
        """Return the network-write timeout (seconds) for a tool, or None.

        only network writes (pull/push) carry a configured deadline;
        local writes (add/commit/checkout) run without one.
        """
        if self._config is None:
            return None
        if tool_name == "git_pull":
            return self._config.pull_timeout
        if tool_name == "git_push":
            return self._config.push_timeout
        return None

    # ── Read-only tools ───────────────────────────────────────────────────────

    async def git_status(self, args: ToolArgs) -> str:
        """Return the current status of files in the repository."""
        req = GitStatusRequest(repo_path=args["repo_path"])
        return await self._run_tool(
            "git_status", req.repo_path, lambda repo, _state: format_status(repo)
        )

    async def git_log(self, args: ToolArgs) -> str:
        """Return recent commit log entries for the repository."""
        req = GitLogRequest(
            repo_path=args["repo_path"],
            max_entries=args.get("max_entries", 20),
            branch=args.get("branch", ""),
        )
        require_ok(validate_ref(req.branch))
        return await self._run_tool(
            "git_log",
            req.repo_path,
            lambda repo, _state: format_log(repo, req, self._max_log_entries),
        )

    async def git_diff(self, args: ToolArgs) -> str:
        """Return the diff between working tree and index or two commits."""
        req = GitDiffRequest(
            repo_path=args["repo_path"],
            staged=args.get("staged", False),
            commit=args.get("commit", ""),
        )
        require_ok(validate_ref(req.commit))
        return await self._run_tool(
            "git_diff", req.repo_path, lambda repo, _state: format_diff(repo, req)
        )

    async def git_branch(self, args: ToolArgs) -> str:
        """List branches in the repository."""
        req = GitBranchRequest(repo_path=args["repo_path"])
        return await self._run_tool(
            "git_branch", req.repo_path, lambda repo, _state: format_branch(repo)
        )

    async def git_show(self, args: ToolArgs) -> str:
        """Show details of a commit, blob, or tree object."""
        req = GitShowRequest(
            repo_path=args["repo_path"],
            ref=args.get("ref", "HEAD"),
        )
        require_ok(validate_ref(req.ref))
        return await self._run_tool(
            "git_show", req.repo_path, lambda repo, _state: format_show(repo, req)
        )

    # ── Write tools ───────────────────────────────────────────────────────────

    async def git_add(self, args: ToolArgs) -> str:
        """Stage files for commit."""
        req = GitAddRequest(
            repo_path=args["repo_path"],
            paths=args["paths"],
            dry_run=args.get("dry_run", False),
        )
        return await self._run_tool(
            "git_add",
            req.repo_path,
            lambda repo, _state: format_add(repo, req),
            dry_run=req.dry_run,
        )

    async def git_commit(self, args: ToolArgs) -> str:
        """Create a new commit from staged changes."""
        req = GitCommitRequest(
            repo_path=args["repo_path"],
            message=args["message"],
            dry_run=args.get("dry_run", False),
        )
        return await self._run_tool(
            "git_commit",
            req.repo_path,
            lambda repo, _state: format_commit(repo, req),
            dry_run=req.dry_run,
        )

    async def git_checkout(self, args: ToolArgs) -> str:
        """Switch branches or restore working tree files."""
        req = GitCheckoutRequest(
            repo_path=args["repo_path"],
            branch=args["branch"],
            create=args.get("create", False),
            dry_run=args.get("dry_run", False),
        )
        require_branch_refs(req.branch, self._protected_branches)

        def _checkout_op(repo: git.Repo, state: RepositoryState) -> str:
            return format_checkout(
                state, req, allow_detached_head=self._allow_detached_head
            )

        return await self._run_tool(
            "git_checkout",
            req.repo_path,
            _checkout_op,
            active_ref=req.branch,
            dry_run=req.dry_run,
            requested_branch=req.branch,
        )

    async def git_pull(self, args: ToolArgs) -> str:
        """Fetch and merge changes from a remote repository."""
        req = GitPullRequest(
            repo_path=args["repo_path"],
            remote=args.get("remote", "origin"),
            branch=args.get("branch", ""),
        )
        require_branch_refs(req.branch, self._protected_branches)
        require_ok(validate_remote(req.remote))

        def _pull_op(repo: git.Repo, state: RepositoryState) -> str:
            return format_pull(
                state,
                req,
                self._require_config("git_pull"),
                timeout=self._write_timeout("git_pull"),
            )

        cfg = self._config
        timeout = self._write_timeout("git_pull")
        return await self._run_tool(
            "git_pull",
            req.repo_path,
            _pull_op,
            active_ref=req.branch,
            requested_branch=req.branch,
            requested_remote=req.remote,
            # The bound the reconciliation query runs under. A service without a config
            # cannot run this tool at all, so the window stays None there and the
            # config check inside the operation still reports the missing config.
            query_timeout=cfg.query_window(timeout) if cfg is not None else None,
        )

    async def git_push(self, args: ToolArgs) -> str:
        """Push local commits to a remote repository."""
        req = GitPushRequest(
            repo_path=args["repo_path"],
            remote=args.get("remote", "origin"),
            branch=args.get("branch", ""),
            dry_run=args.get("dry_run", False),
        )
        require_branch_refs(req.branch, self._protected_branches)
        require_ok(validate_remote(req.remote))

        def _push_op(repo: git.Repo, state: RepositoryState) -> str:
            return format_push(
                state,
                req,
                self._require_config("git_push"),
                timeout=self._write_timeout("git_push"),
            )

        cfg = self._config
        timeout = self._write_timeout("git_push")
        return await self._run_tool(
            "git_push",
            req.repo_path,
            _push_op,
            active_ref=req.branch,
            dry_run=req.dry_run,
            requested_branch=req.branch,
            requested_remote=req.remote,
            # Same bound as the pull path: the reconciliation query is bounded by the
            # write window plus the two configured termination windows (REQ-003).
            query_timeout=cfg.query_window(timeout) if cfg is not None else None,
        )

    # ── Dispatch table ────────────────────────────────────────────────────────
    def get_dispatch_table(
        self,
    ) -> dict[str, Callable[[ToolArgs], Awaitable[str]]]:
        """Return the dispatch table mapping tool names to handler methods."""
        return {
            "git_status": self.git_status,
            "git_log": self.git_log,
            "git_diff": self.git_diff,
            "git_branch": self.git_branch,
            "git_show": self.git_show,
            "git_add": self.git_add,
            "git_commit": self.git_commit,
            "git_checkout": self.git_checkout,
            "git_pull": self.git_pull,
            "git_push": self.git_push,
        }


def build_service(cfg: GitConfig) -> GitService:
    """Construct GitService from a typed GitConfig (injected by server.py)."""
    allowed = list(cfg.allowed_repo_paths)
    read_only = bool(cfg.read_only)
    max_log = int(cfg.max_log_entries)
    protected_branches = list(cfg.protected_branches)
    allow_detached_head = bool(cfg.allow_detached_head)
    if read_only:
        logger.info("git-mcp: read_only=true — write tools are disabled")
    if not allowed:
        logger.warning("git-mcp: allowed_repo_paths is empty — all repo access denied")
    return GitService(
        allowed_repo_paths=allowed,
        read_only=read_only,
        max_log_entries=max_log,
        protected_branches=protected_branches,
        allow_detached_head=allow_detached_head,
        _config=cfg,
    )
