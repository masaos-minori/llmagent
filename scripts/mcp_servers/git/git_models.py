#!/usr/bin/env python3
"""scripts/mcp_servers/git/git_models.py

Config loading and Pydantic request models for git-mcp.
"""

from __future__ import annotations

import dataclasses
import logging
import os
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from shared.config_field_types import (
    RULE_NON_EMPTY,
    ConfigFieldTypeError,
    FieldRule,
    reject_removed_keys,
)
from shared.config_loader import ConfigLoader
from shared.config_utils import get_str, get_typed

from mcp_servers.git.repository_state import RepositoryState, normalize_path

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Typed config object
# ──────────────────────────────────────────────────────────────────────────────


# Load-time rules for one `allowed_repo_paths` entry. The type rule (`str_list`) is the
# shared one; these are the content rules the config inventory document states.
RULE_CANONICAL_ROOT = FieldRule(
    name="canonical_root", type_label="canonical absolute path"
)
RULE_DUPLICATE_ROOT = FieldRule(
    name="duplicate_root", type_label="a root not repeated earlier"
)
RULE_EXISTING_ROOT = FieldRule(
    name="existing_root", type_label="a path that exists at config load"
)


def _canonical_roots(allowed: list[str]) -> list[str]:
    """Canonicalize and validate ``allowed_repo_paths`` at config load (REQ-001).

    Config load is the single validation boundary (`rules/coding.md`), so the canonical
    form stored here is what posture, availability, and request time read. Path
    normalization is owned by `mcp_servers.git.repository_state.normalize_path` (another row
    of the Plan), which expands a leading ``~`` and returns the canonical absolute path.
    A relative or non-canonical entry, a duplicate of an earlier entry, and a nonexistent
    path are refused at load; the empty list keeps the fail-closed deny-all convention. The
    raised error names the field path and the rule, never the configured value.
    """
    roots: list[str] = []
    seen: set[str] = set()
    for index, raw in enumerate(allowed):
        field_path = f"allowed_repo_paths[{index}]"
        entry = normalize_path(raw)
        if not entry:
            raise ConfigFieldTypeError(
                field_path,
                RULE_NON_EMPTY.name,
                f"config key {field_path!r} must not be empty",
            )
        # A `~` entry is canonicalized at load; every other entry must already be canonical,
        # so a relative or non-canonical spelling is refused here rather than resolved.
        if entry != raw and not raw.startswith("~"):
            raise ConfigFieldTypeError(
                field_path,
                RULE_CANONICAL_ROOT.name,
                f"config key {field_path!r} must be {RULE_CANONICAL_ROOT.type_label}",
            )
        if entry in seen:
            raise ConfigFieldTypeError(
                field_path,
                RULE_DUPLICATE_ROOT.name,
                f"config key {field_path!r} must be {RULE_DUPLICATE_ROOT.type_label}",
            )
        if not os.path.exists(entry):
            raise ConfigFieldTypeError(
                field_path,
                RULE_EXISTING_ROOT.name,
                f"config key {field_path!r} must be {RULE_EXISTING_ROOT.type_label}",
            )
        seen.add(entry)
        roots.append(entry)
    return roots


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

        Each ``allowed_repo_paths`` entry is canonicalized at load (REQ-001): a leading
        ``~`` is expanded, the entry must already be absolute and canonical, duplicates
        and nonexistent roots are refused, and the canonical form is stored so posture,
        availability, and request time read the same value. The empty list stays the
        fail-closed deny-all convention.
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
            allowed_repo_paths=_canonical_roots(allowed),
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
    """Mixin providing the common repo_path field.

    `extra="forbid"` (REQ-004) makes an undeclared argument a typed argument-validation
    rejection instead of a silently defaulted field, so the published schema and the
    handler enforce the same set.
    """

    model_config = ConfigDict(extra="forbid")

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
