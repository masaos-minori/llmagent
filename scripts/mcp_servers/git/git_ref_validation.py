#!/usr/bin/env python3
"""scripts/mcp_servers/git/git_ref_validation.py — ref, remote, and protected-branch argument guards for the git MCP tools.

Moved verbatim out of git_service.py. The guards are pure: each caller passes the
configuration the guard needs, the same way git_service.py passes allowed_repo_paths
to git_security.is_within_allowed_paths. Repo-path containment and the read_only
write guard stay in git_service.py and git_security.py.

A rejected guard result carries the condition code as a `Rejection` (REQ-005), and
`require_ok()` turns it into the `GitPolicyError` the dispatch boundary reads.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from mcp_servers.git.errors import OK_REJECTION, GitPolicyError, Rejection

# Structural tokens and forms the write-ref allowlist rejects: force-push syntax,
# refspec and revision ranges, and full ref names. Models `git check-ref-format
# --branch` for the values handed to GitPython by the write pipeline.
_REF_FORBIDDEN_TOKENS: tuple[str, ...] = (
    "+",
    ":",
    "^",
    "~",
    "?",
    "*",
    "[",
    "\\",
    "..",
    "@{",
)


# Code points below this one are ASCII control characters
_FIRST_PRINTABLE = 32


def _has_forbidden_char(ref: str) -> bool:
    """Return True when *ref* carries whitespace or a control character."""
    return any(ch.isspace() or ord(ch) < _FIRST_PRINTABLE for ch in ref)


def _is_simple_ref_name(ref: str) -> bool:
    """Return True when *ref* is a simple branch name.

    Rejects structural tokens (`+ : ^ ~ ? * [`), the `..` and `@{` range forms,
    whitespace and control characters, `refs/` prefixes, and `HEAD`. An empty ref
    is simple here; the empty-branch case is denied by the protected-branch guard.
    """
    if any(tok in ref for tok in _REF_FORBIDDEN_TOKENS):
        return False
    if _has_forbidden_char(ref):
        return False
    return not ref.startswith("refs/") and ref != "HEAD"


def normalize_branch_name(branch: str) -> str:
    """Return the canonical `refs/heads/<name>` lower form for a branch name.

    This is the package's single branch form (REQ-006): `repository_state.py` calls it instead
    of holding its own, so the early guard and the authoritative check cannot disagree on a
    case-variant or `refs/heads/`-prefixed spelling.
    """
    stripped = branch.strip()
    if not stripped:
        return ""
    if stripped.startswith("refs/heads/"):
        return stripped.lower()
    return f"refs/heads/{stripped}".lower()


def validate_ref(ref: str) -> tuple[bool, Rejection]:
    """Check if a ref is safe (not an option)."""
    if not ref:
        return True, OK_REJECTION
    if ref.startswith("-"):
        return False, Rejection(
            "refspec_not_allowed", f"ref {ref!r} looks like a CLI option"
        )
    return True, OK_REJECTION


def validate_ref_allowlist(ref: str) -> tuple[bool, Rejection]:
    """Check if a write branch/remote ref is an allowed simple name.

    The form rules live in `_is_simple_ref_name`. An empty ref passes here and
    is caught by `validate_protected` (branch must not be empty), preserving
    the prior `validate_ref("")` -> pass behavior.
    """
    if _is_simple_ref_name(ref):
        return True, OK_REJECTION
    return False, Rejection(
        "refspec_not_allowed", f"ref {ref!r} is not a valid simple branch name"
    )


def validate_remote(remote: str) -> tuple[bool, Rejection]:
    """Check if a remote name is a safe simple name (no CLI-option injection).

    A remote-name form violation is an argument-validation rejection, so it keeps
    `validation_error`; the remote-URL allowlist rejection is `remote_not_allowed` in the
    formatter row.
    """
    if remote.startswith("-"):
        return False, Rejection(
            "validation_error", f"remote {remote!r} looks like a CLI option"
        )
    if re.fullmatch(r"[A-Za-z0-9._-]+", remote):
        return True, OK_REJECTION
    return False, Rejection(
        "validation_error", f"remote {remote!r} is not a valid remote name"
    )


def validate_protected(
    branch: str, protected_branches: Sequence[str]
) -> tuple[bool, Rejection]:
    """Check if a branch is protected.

    The match reads the single branch form, so a case-variant or `refs/heads/`-prefixed
    spelling of a protected entry is denied here exactly as the authoritative check denies it
    (REQ-006). The empty-branch case keeps its own code so the two rejection kinds stay
    distinguishable.
    """
    if not branch:
        return False, Rejection("validation_error", "branch must not be empty")
    normalized = normalize_branch_name(branch)
    if any(normalize_branch_name(entry) == normalized for entry in protected_branches):
        return False, Rejection(
            "protected_branch_denied", f"{branch!r} is a protected branch"
        )
    return True, OK_REJECTION


def require_ok(result: tuple[bool, Rejection]) -> None:
    """Turn a rejected validation result into the code-carrying rejection the boundary reads.

    Every git_* handler reports a validation or policy rejection this way, so a denial never
    reaches the caller as a successful result string, and the code is what the response, the
    audit record, and the tests read.
    """
    ok, reason = result
    if not ok:
        raise GitPolicyError(reason.code, reason.detail)


def require_branch_refs(branch: str, protected_branches: Sequence[str]) -> None:
    """Write-tool branch guards, in the established order: form, then protected."""
    require_ok(validate_ref_allowlist(branch))
    require_ok(validate_protected(branch, protected_branches))
