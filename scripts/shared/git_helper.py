#!/usr/bin/env python3
"""scripts/shared/git_helper.py

Local git repository metadata utilities using GitPython.
Returns branch and last commit info for display in /context output.
"""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass
from enum import StrEnum
from urllib.parse import urlsplit

logger = logging.getLogger(__name__)


class FailureReason(StrEnum):
    """Reason why git repository inspection failed."""

    GITPYTHON_NOT_INSTALLED = "gitpython_not_installed"
    NOT_A_GIT_REPO = "not_a_git_repo"
    PERMISSION_DENIED = "permission_denied"
    GIT_ERROR = "git_error"
    OTHER_ERROR = "other_error"


@dataclass(frozen=True)
class RepoInfoResult:
    """Result of git repository inspection containing success flag and optional data."""

    success: bool
    data: dict[str, str] | None = None
    failure_reason: FailureReason | None = None


def get_repo_info(path: str = ".") -> RepoInfoResult:
    """Return current branch and last commit info, or a RepoInfoResult with failure_reason on error."""
    try:
        import git  # lazy import keeps startup fast when gitpython is unused
        import git.exc
    except ImportError:
        logger.debug("get_repo_info: GitPython not installed")
        return _failure(FailureReason.GITPYTHON_NOT_INSTALLED)
    try:
        repo = git.Repo(path, search_parent_directories=True)
        head = repo.head
        branch = head.ref.name if not head.is_detached else "HEAD (detached)"
        return RepoInfoResult(
            success=True,
            data={
                "branch": branch,
                "commit": head.commit.hexsha[:8],
                "message": str(head.commit.message).strip().splitlines()[0],
                "author": str(head.commit.author),
            },
        )
    except git.exc.InvalidGitRepositoryError:
        logger.debug("get_repo_info: not a git repo at %s", path)
        return _failure(FailureReason.NOT_A_GIT_REPO)
    except PermissionError as e:
        logger.debug("get_repo_info: permission error: %s", e)
        return _failure(FailureReason.PERMISSION_DENIED)
    except git.exc.GitError as e:
        logger.debug("get_repo_info: git error: %s", e)
        return _failure(FailureReason.GIT_ERROR)
    except (OSError, AttributeError, ValueError) as e:
        logger.debug("get_repo_info: %s: %s", type(e).__name__, e)
        return _failure(FailureReason.OTHER_ERROR)


# Ports that do not distinguish one remote from another.
_DEFAULT_PORTS = {"ssh": 22, "https": 443, "http": 80, "git": 9418}

# The scp-like form `[user@]host:path`, which has no scheme.
_SCP_REMOTE = re.compile(r"^(?:[^@/]+@)?([^/:@]{2,}):(.*)$")


def _normalize_remote(url: str, base: str) -> str:
    """Return the identity of a remote URL, without credentials and a `.git` suffix.

    A local-path remote, relative to `base`, becomes its real path.
    """
    if "://" in url:
        parts = urlsplit(url)
        if parts.scheme == "file":
            return os.path.realpath(parts.path)
        host = (parts.hostname or "").lower()
        if parts.port and parts.port != _DEFAULT_PORTS.get(parts.scheme):
            host = f"{host}:{parts.port}"
        path = parts.path
    elif match := _SCP_REMOTE.match(url):
        host, path = match[1].lower(), match[2]
    else:
        return os.path.realpath(os.path.join(base, url))
    return f"{host}/{path.strip('/').removesuffix('.git')}"


def resolve_repository_identity(path: str = ".") -> tuple[str, ...]:
    """Return the identities of the repository that holds `path`, the primary one first.

    `remote:<host>/<path>` from the `origin` URL, followed by `path:<main checkout>`;
    only the path identity without an `origin`; `path:<working directory>` outside Git or
    on any Git error. HEAD is not read, so a repository without commits has an identity.
    """
    fallback = (f"path:{os.path.realpath(path)}",)
    try:
        import git  # lazy import keeps startup fast when gitpython is unused
        import git.exc
    except ImportError:
        logger.debug("resolve_repository_identity: GitPython not installed")
        return fallback
    try:
        repo = git.Repo(path, search_parent_directories=True)
        # A linked worktree shares the common directory of the main checkout.
        common = os.path.realpath(repo.common_dir)
        root = os.path.dirname(common) if os.path.basename(common) == ".git" else common
        urls = [remote.url for remote in repo.remotes if remote.name == "origin"]
        if not urls:
            return (f"path:{root}",)
        return (f"remote:{_normalize_remote(urls[0], root)}", f"path:{root}")
    except (git.exc.GitError, OSError, AttributeError, ValueError) as e:
        logger.debug("resolve_repository_identity: %s: %s", type(e).__name__, e)
        return fallback


def _failure(reason: FailureReason) -> RepoInfoResult:
    """Return a failure RepoInfoResult for the given reason."""
    return RepoInfoResult(success=False, failure_reason=reason)
