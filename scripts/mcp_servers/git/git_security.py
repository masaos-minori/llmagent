#!/usr/bin/env python3
"""scripts/mcp_servers/git/git_security.py

git-mcp security checks — repo-path containment and startup posture.

Each rejection is a `Rejection` (the registered condition code plus the redacted detail), so the
caller reads the code instead of parsing message text (REQ-005). Path normalization is not owned
here: this module calls the single form in `repository_state.py` (REQ-002), which it already
imports, so the startup posture and the request-time check read the same value.

validate_git_security() is the startup-time entry point: it reports Git's own Security Posture
from config values alone, so git-mcp validates its own configuration before HTTP bind instead of
being audited by the Agent.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path, PurePosixPath

from shared.security.result_dto import (
    REASON_ALLOWED_DIR_INVALID,
    REASON_ALLOWLIST_EMPTY,
    REASON_NOT_APPLICABLE,
    REASON_OK,
    SecurityCheckResult,
    SecurityCheckStatus,
)

from mcp_servers.git import repository_state
from mcp_servers.git.errors import OK_REJECTION, Rejection


def _resolve_repo_path(repo_path: str) -> tuple[bool, Rejection, str]:
    """Resolve the canonical (symlink-resolved) path for a repository.

    Returns (ok, rejection, resolved_path).
    When ok=True, resolved_path contains the canonical path and the rejection is the passed pair.
    When ok=False, resolved_path is empty string and the rejection carries the condition code.
    """
    if not repo_path:
        return False, Rejection("validation_error", "repo_path is empty"), ""
    try:
        resolved = str(Path(repo_path).resolve())
    except OSError:
        return (
            False,
            Rejection("path_not_allowed", f"cannot resolve path: {repo_path}"),
            "",
        )
    return True, OK_REJECTION, resolved


def is_within_allowed_paths(
    repo_path: str, allowed_repo_paths: list[str]
) -> tuple[bool, Rejection]:
    """Check whether repo_path is within one of the allowed repository roots.

    Uses PurePosixPath.relative_to() for component-aware containment,
    rejecting sibling paths like /allowed-repo-evil for an /allowed-repo root.
    Returns (ok, rejection); ok=True means the path is authorized.

    The roots are read as the canonical value stored by config load (REQ-001), so this function
    does not re-resolve them, and the caller path is put through the single normalization form
    the posture checks read (REQ-002).
    """
    # Fail-closed-empty-list convention: callers must enforce non-empty
    # allowed_repo_paths before calling this function.
    if not allowed_repo_paths:
        return False, Rejection("path_not_allowed", "allowed_repo_paths is empty")

    ok, rejection, resolved = _resolve_repo_path(repo_path)
    if not ok:
        return False, rejection

    normalized = repository_state.normalize_path(resolved)

    for allowed in allowed_repo_paths:
        try:
            PurePosixPath(normalized).relative_to(PurePosixPath(allowed))
            return True, OK_REJECTION
        except ValueError:
            continue

    return False, Rejection("path_not_allowed", "repo_path not in allowed paths")


def _check(
    check_id: str,
    status: SecurityCheckStatus,
    reason_code: str,
    message: str,
) -> SecurityCheckResult:
    """One posture check result carrying the shared default versions."""
    return SecurityCheckResult(
        check_id=check_id,
        status=status,
        reason_code=reason_code,
        message=message,
    )


def _unusable_roots(allowed_repo_paths: Sequence[str]) -> list[str]:
    """Return the configured roots that cannot serve as their own boundary.

    A root must resolve and must be contained in the allowlist it belongs to. Probing each
    root with is_within_allowed_paths() is what keeps the startup check and the runtime check
    from diverging: a root the runtime would deny is reported before HTTP bind.
    """
    paths = list(allowed_repo_paths)
    unusable: list[str] = []
    for root in paths:
        if not _resolve_repo_path(root)[0]:
            unusable.append(root)
            continue
        within, _ = is_within_allowed_paths(root, paths)
        if not within:
            unusable.append(root)
    return unusable


def validate_git_security(
    allowed_repo_paths: Sequence[str],
    read_only: bool,
) -> list[SecurityCheckResult]:
    """Git's own security checks, in the fixed order the posture contract expects.

    Pure function of config values: it runs before any repository state exists and before HTTP
    bind, and never raises for a policy violation. The four check ids are always present, with
    not_applicable used instead of omitting a check.

    The protected-branch check is always ok: GitConfig.load() rejects an empty
    protected_branches, and the rule itself runs per request, in require_branch_refs()
    (checkout, pull, push) and RepositoryState.verify_authorization() at pipeline Stage 3
    (every write tool).

    Messages report counts only: configured repository roots are sensitive paths.
    """
    allowlist_present = len(allowed_repo_paths) > 0
    unusable = _unusable_roots(allowed_repo_paths)

    if allowlist_present:
        allowlist_check = _check(
            "server.repo_allowlist",
            SecurityCheckStatus.OK,
            REASON_OK,
            "configured repository allowlist is non-empty",
        )
    else:
        allowlist_check = _check(
            "server.repo_allowlist",
            SecurityCheckStatus.FAILED,
            REASON_ALLOWLIST_EMPTY,
            "allowed_repo_paths is empty so every repository operation is denied",
        )

    if not allowlist_present:
        resolvable_check = _check(
            "server.repo_allowlist_resolvable",
            SecurityCheckStatus.NOT_APPLICABLE,
            REASON_NOT_APPLICABLE,
            "no configured repository root exists to resolve",
        )
    elif unusable:
        resolvable_check = _check(
            "server.repo_allowlist_resolvable",
            SecurityCheckStatus.FAILED,
            REASON_ALLOWED_DIR_INVALID,
            f"{len(unusable)} of {len(allowed_repo_paths)} configured roots are not usable",
        )
    else:
        resolvable_check = _check(
            "server.repo_allowlist_resolvable",
            SecurityCheckStatus.OK,
            REASON_OK,
            "every configured root resolves and is contained in the allowlist",
        )

    if read_only:
        read_only_check = _check(
            "server.read_only_mode",
            SecurityCheckStatus.NOT_APPLICABLE,
            REASON_NOT_APPLICABLE,
            "read_only=true disables write operations so the write guard is not evaluated",
        )
    else:
        read_only_check = _check(
            "server.read_only_mode",
            SecurityCheckStatus.OK,
            REASON_OK,
            "read_only=false so write operations are permitted and the write guard is evaluated",
        )

    protected_check = _check(
        "server.protected_branch_config",
        SecurityCheckStatus.OK,
        REASON_OK,
        "protected-branch rule is enforced per request by the write-protection pipeline",
    )

    return [allowlist_check, resolvable_check, read_only_check, protected_check]
