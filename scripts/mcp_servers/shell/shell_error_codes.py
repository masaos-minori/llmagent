#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_error_codes.py — Shell execution-code vocabulary and mapping.

Closed shell execution-code vocabulary (REQ-009) plus the class checks the shell exception
classes need, so a refusal is reported as a stable name instead of message text (REQ-004). The
codes are members of the shared vocabulary (`scripts/shared/error_codes.py`), which is the single
source and owns the reason-code table this module reads, so this module states only the shell
subset and the checks its own classes need.

Policy only: no I/O, no logging, and no transport status mapping. The execution codes are
mapped from the process result by `shell_outcome_mapping.py`, not here.

Dependency direction: shell_error_codes -> shell_models, shared
Import from here:  from mcp_servers.shell.shell_error_codes import SHELL_DOMAIN_ERROR_CODES, code_for_exception
"""

from __future__ import annotations

from shared.error_codes import (
    EXCEPTION_CODE_FIELD,
    REASON_CODE_TO_DOMAIN_CODE,
    UNEXPECTED_ERROR,
    code_for_reason_code,
)

from .shell_models import ShellAuthorizationError, ShellValidationError

__all__ = [
    "ARGUMENT_SHAPE_NOT_ALLOWED",
    "AUDIT_PERSIST_FAILED",
    "AUDIT_UNAVAILABLE",
    "COMMAND_NOT_ALLOWED",
    "CWD_NOT_ALLOWED",
    "DEDUP_STORE_ERROR",
    "ENVIRONMENT_NOT_ALLOWED",
    "EXECUTION_USER_UNAVAILABLE",
    "IDEMPOTENCY_KEY_REQUIRED",
    "MEMBER_ONLY_CODES",
    "NONZERO_EXIT",
    "RESOURCE_LIMIT_EXCEEDED",
    "SANDBOX_UNAVAILABLE",
    "SHELL_DOMAIN_ERROR_CODES",
    "SPAWN_FAILED",
    "TERMINATION_UNCONFIRMED",
    "TIMEOUT",
    "UNEXPECTED_ERROR",
    "code_for_exception",
]

COMMAND_NOT_ALLOWED = "command_not_allowed"
ARGUMENT_SHAPE_NOT_ALLOWED = "argument_shape_not_allowed"
CWD_NOT_ALLOWED = "cwd_not_allowed"
ENVIRONMENT_NOT_ALLOWED = "environment_not_allowed"
SANDBOX_UNAVAILABLE = "sandbox_unavailable"
EXECUTION_USER_UNAVAILABLE = "execution_user_unavailable"
IDEMPOTENCY_KEY_REQUIRED = "idempotency_key_required"
DEDUP_STORE_ERROR = "dedup_store_error"
TIMEOUT = "timeout"
TERMINATION_UNCONFIRMED = "termination_unconfirmed"
RESOURCE_LIMIT_EXCEEDED = "resource_limit_exceeded"
SPAWN_FAILED = "spawn_failed"
NONZERO_EXIT = "nonzero_exit"
AUDIT_PERSIST_FAILED = "audit_persist_failed"
AUDIT_UNAVAILABLE = "audit_unavailable"

# Closed lowercase-snake vocabulary (REQ-009): the seven refusal codes the caller can know
# before the process spawns, the five codes decided from the process result after it, the three
# codes the shell reuses from the shared vocabulary, and the audit-failure code the call boundary
# reports at the boundary instead of from the process result (`audit_unavailable`, plan shellmcp003
# row 1). Every member is already in the shared set, so the subset assertion holds against
# `scripts/shared/error_codes.py`.
SHELL_DOMAIN_ERROR_CODES: frozenset[str] = frozenset(
    {
        COMMAND_NOT_ALLOWED,
        ARGUMENT_SHAPE_NOT_ALLOWED,
        CWD_NOT_ALLOWED,
        ENVIRONMENT_NOT_ALLOWED,
        SANDBOX_UNAVAILABLE,
        EXECUTION_USER_UNAVAILABLE,
        IDEMPOTENCY_KEY_REQUIRED,
        TERMINATION_UNCONFIRMED,
        RESOURCE_LIMIT_EXCEEDED,
        SPAWN_FAILED,
        NONZERO_EXIT,
        AUDIT_PERSIST_FAILED,
        AUDIT_UNAVAILABLE,
        DEDUP_STORE_ERROR,
        TIMEOUT,
        UNEXPECTED_ERROR,
    }
)

# The reason-code table lives in `scripts/shared/error_codes.py`, the vocabulary source, so the
# transport boundary reads the mapping from `shared` instead of from a per-server module
# (`agent-mcp-config-models`, owner decision on 2026-12-08). Only a reason code that names exactly
# one shell condition is resolved there; `REASON_SYMLINK_ESCAPE` names two conditions, so the
# caller names that condition instead, and a `ShellValidationError` with no resolvable reason code
# is decided by the class check below.

# These members have no reason code to resolve from: `environment_not_allowed` has no entry in
# `SECURITY_REASON_CODES`, the sandbox codes are startup-posture values with no runtime raise,
# and `idempotency_key_required` is the control API's value. They are reported at the decision
# points, so the mapping exposes them as members only.
MEMBER_ONLY_CODES: frozenset[str] = frozenset(
    {ENVIRONMENT_NOT_ALLOWED, SANDBOX_UNAVAILABLE, IDEMPOTENCY_KEY_REQUIRED}
)


def code_for_exception(exc: BaseException, *, condition: str | None = None) -> str:
    """Return the closed-vocabulary code for a shell exception.

    `condition` is the condition the caller knows when the exception's reason code names more
    than one condition. `REASON_SYMLINK_ESCAPE` is the only shared one: the executable resolver
    (`scripts/mcp_servers/shell/shell_service_static_helpers.py:190`) and the CWD check
    (`scripts/mcp_servers/shell/shell_service.py:403`) both record it. A reason code that names
    exactly one condition is resolved from the shared table, so a caller that has one does not
    pass a condition. A condition outside the closed set raises `ValueError`, and a condition is
    accepted only for a policy denial.

    The returned code never carries message text or a path (AC-5). An exception outside the
    shell classes resolves to `unexpected_error`, and a `ShellValidationError` with no reason
    code recorded is an argument-shape violation.
    """
    if condition is not None:
        if condition not in SHELL_DOMAIN_ERROR_CODES:
            raise ValueError(f"condition is not a shell execution code: {condition!r}")
        if not isinstance(exc, ShellAuthorizationError):
            raise ValueError("a condition is recorded only by a policy denial")
        return condition

    code: str | None = getattr(exc, EXCEPTION_CODE_FIELD, None)
    if code is not None and code in REASON_CODE_TO_DOMAIN_CODE:
        return code_for_reason_code(code)

    if isinstance(exc, ShellValidationError):
        return ARGUMENT_SHAPE_NOT_ALLOWED
    return UNEXPECTED_ERROR
