#!/usr/bin/env python3
"""scripts/mcp_servers/git/git_models.py

Config loading and Pydantic request models for git-mcp.
"""

from __future__ import annotations

import dataclasses
import logging
import os
from typing import Any

from pydantic import BaseModel, Field
from shared.config_field_types import reject_removed_keys
from shared.config_loader import ConfigLoader
from shared.config_utils import get_str, get_typed

from mcp_servers.git.repository_state import RepositoryState

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Typed config object
# ──────────────────────────────────────────────────────────────────────────────


def _optional_real(d: dict[str, Any], key: str) -> float | None:
    """Return ``d[key]`` as ``float``, or ``None`` when absent.

    Accepts both int and float (TOML distinguishes them); rejects ``bool`` and
    other types. Kept local so ``shared.config_utils.get_typed`` (whose
    ``expected_type`` parameter is typed as a single ``type``) is left
    untouched.
    """
    value = d.get(key)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(
            f"'{key}' must be a number, got {type(value).__name__}: {value!r}"
        )
    return float(value)


@dataclasses.dataclass
class GitConfig:
    """Typed configuration for the Git MCP server."""

    allowed_repo_paths: list[str] = dataclasses.field(default_factory=list)
    read_only: bool = True
    auth_token: str = ""
    max_log_entries: int = 50
    protected_branches: list[str] = dataclasses.field(default_factory=list)
    allow_detached_head: bool = False
    allowed_remote_urls: list[str] = dataclasses.field(default_factory=list)
    # Per-operation network timeouts (seconds) for the blocking pull/push
    # writes. Enforced at the async boundary in GitService (_run_tool) via
    # asyncio.wait_for; None disables enforcement. See Plan
    # plans/20261008-160546_plan.md.
    push_timeout: float | None = None
    pull_timeout: float | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> GitConfig:
        """Construct from a raw config dict (e.g. loaded from TOML).

        A leading ``~`` in an ``allowed_repo_paths`` entry is expanded to the
        home directory of the user running the server.
        """
        reject_removed_keys(d, ("audit_log_path",), section="git_mcp_server.toml")
        allowed = get_typed(d, "allowed_repo_paths", list, "a list", default=[])
        read_only = get_typed(d, "read_only", bool, "a boolean", default=True)
        max_log = get_typed(d, "max_log_entries", int, "an integer", default=50)
        auth_token = get_str(d, "auth_token")
        protected_branches = get_typed(
            d, "protected_branches", list, "a list", default=[]
        )
        allow_detached_head = get_typed(
            d, "allow_detached_head", bool, "a boolean", default=False
        )
        allowed_remote_urls = get_typed(
            d, "allowed_remote_urls", list, "a list", default=[]
        )
        push_timeout = _optional_real(d, "push_timeout")
        pull_timeout = _optional_real(d, "pull_timeout")
        return cls(
            allowed_repo_paths=[os.path.expanduser(str(p)) for p in allowed],
            read_only=read_only,
            auth_token=auth_token,
            max_log_entries=max_log,
            protected_branches=list(protected_branches),
            allow_detached_head=allow_detached_head,
            allowed_remote_urls=list(allowed_remote_urls),
            push_timeout=push_timeout,
            pull_timeout=pull_timeout,
        )

    @classmethod
    def load(cls) -> GitConfig:
        """Load from git_mcp_server.toml; raises on failure (fail-fast).

        An empty or absent ``protected_branches`` is a load error: the git
        server must not start with the protected-branch guard silently
        disabled (ADR-004 fail-closed). Direct construction and from_dict()
        with an empty list remain valid for unit tests.
        """
        cfg = cls.from_dict(ConfigLoader().load("git_mcp_server.toml"))
        if not cfg.protected_branches:
            raise ValueError(
                "git_mcp_server.toml: protected_branches must not be empty"
            )
        return cfg


# ──────────────────────────────────────────────────────────────────────────────
# Pydantic schema definitions
# ──────────────────────────────────────────────────────────────────────────────

_REPO_PATH_DESC = "Absolute path to the git repository"


class RepoPathMixin(BaseModel):
    """Mixin providing the common repo_path field."""

    repo_path: str = Field(..., description=_REPO_PATH_DESC)


class RepositoryStateMixin(BaseModel):
    """Mixin providing the common repository_state field."""

    repository_state: RepositoryState | None = Field(
        default=None, description="Repository state snapshot for write operations"
    )


# ── Read-only tool request models ────────────────────────────────────────────


class GitStatusRequest(RepoPathMixin):
    """Request model for git_status — read-only status of a repository."""


class GitLogRequest(RepoPathMixin):
    """Request model for git_log — recent commit log entries."""

    max_entries: int = Field(
        default=20,
        ge=1,
        le=200,
        description="Max commits to return",
    )
    branch: str = Field(default="", description="Branch name; empty = current HEAD")


class GitDiffRequest(RepoPathMixin):
    """Request model for git_diff — diff between working tree and index or two commits."""

    staged: bool = Field(
        default=False,
        description="When True, show staged diff (git diff --cached)",
    )
    commit: str = Field(
        default="",
        description="Commit ref to diff against; empty = working tree",
    )


class GitBranchRequest(RepoPathMixin):
    """Request model for git_branch — list branches in a repository."""


class GitShowRequest(RepoPathMixin):
    """Request model for git_show — show details of a commit, blob, or tree object."""

    ref: str = Field(default="HEAD", description="Commit ref or tag to show")


# ── Write tool request models ─────────────────────────────────────────────────


class GitAddRequest(RepoPathMixin):
    """Request model for git_add — stage files for commit."""

    paths: list[str] = Field(
        ...,
        min_length=1,
        description="File paths to stage (relative to repo root)",
    )
    dry_run: bool = Field(
        default=False,
        description="When True, preview only without staging",
    )


class GitCommitRequest(RepoPathMixin):
    """Request model for git_commit — create a new commit from staged changes."""

    message: str = Field(..., min_length=1, description="Commit message")
    dry_run: bool = Field(
        default=False,
        description="When True, preview staged files without committing",
    )


class GitCheckoutRequest(RepoPathMixin):
    """Request model for git_checkout — switch branches or restore working tree files."""

    branch: str = Field(..., description="Branch name to checkout or create")
    create: bool = Field(default=False, description="When True, create new branch (-b)")
    dry_run: bool = Field(
        default=False,
        description="When True, preview only without switching",
    )


class GitPullRequest(RepoPathMixin):
    """Request model for git_pull — fetch and merge changes from a remote repository."""

    remote: str = Field(default="origin", description="Remote name")
    branch: str = Field(description="Branch name to pull (required)")
    dry_run: bool = Field(
        default=False,
        description="When True, perform fetch --dry-run only",
    )


class GitPushRequest(RepoPathMixin):
    """Request model for git_push — push local commits to a remote repository."""

    remote: str = Field(default="origin", description="Remote name")
    branch: str = Field(description="Branch name to push (required)")
    dry_run: bool = Field(
        default=False,
        description="When True, preview only without pushing",
    )
