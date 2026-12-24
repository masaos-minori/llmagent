#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_security_checks.py

The shell-mcp security posture tree: the startup validation entry point
(`validate_shell_security`) with its frozen check order, the sandbox backend
proof, the sandbox contract checks, and the check-id vocabulary the posture
contract reads.

These helpers have no instance state — they operate purely on their arguments.
validate_shell_security() is a pure function of its arguments for the same reason.
"""

from __future__ import annotations

import shutil
from collections.abc import Collection, Sequence

from shared.security.result_dto import (
    REASON_ALLOWLIST_EMPTY,
    REASON_CAPABILITY_UNAVAILABLE,
    REASON_CONFIG_INVALID,
    REASON_CONTRACT_ENTRY_MISSING,
    REASON_CONTRACT_VERSION_UNSUPPORTED,
    REASON_CWD_NOT_VALIDATED,
    REASON_IDENTITY_NOT_APPLIED,
    REASON_NOT_APPLICABLE,
    REASON_OK,
    REASON_PATH_OUT_OF_BOUNDARY,
    REASON_SANDBOX_BACKEND_MISSING,
    REASON_SANDBOX_BACKEND_UNSUPPORTED,
    REASON_SANDBOX_OPTION_UNSUPPORTED,
    REASON_SANDBOX_VERSION_BELOW_POLICY,
    SecurityCheckResult,
    SecurityCheckStatus,
)

from mcp_servers.shell.shell_identity import validate_execution_identity
from mcp_servers.shell.shell_models import ShellAuthorizationError
from mcp_servers.shell.shell_resource_limits import _resource_limits_error
from mcp_servers.shell.shell_sandbox_contract import (
    COMPILE_TIME_SUPPORT,
    CONTRACT_ARGS,
    MIN_SUPPORTED_VERSION,
    REQUIRED_ISOLATION_ELEMENTS,
    REQUIRED_OPTIONS,
)

_SANDBOX_BACKEND = "firejail"

# Reason code -> failure text. The unsupported text gets the configured value appended by the
# caller; the missing-binary text already names it. Neither ever names a command-allowlist entry.
_SANDBOX_BACKEND_MESSAGES: dict[str, str] = {
    REASON_SANDBOX_BACKEND_UNSUPPORTED: "configured shell sandbox backend is not a sandboxing backend",
    REASON_SANDBOX_BACKEND_MISSING: (
        "shell_sandbox_backend=firejail is configured but firejail is not found in PATH"
    ),
}


def _sandbox_backend_error(backend: str) -> str | None:
    """Return the reason code for a backend Shell cannot prove safe, or None when it is safe.

    The reason code is the classification: callers never parse the message to decide
    which rule failed.
    """
    if backend != _SANDBOX_BACKEND:
        return REASON_SANDBOX_BACKEND_UNSUPPORTED
    if shutil.which(_SANDBOX_BACKEND) is None:
        return REASON_SANDBOX_BACKEND_MISSING
    return None


def _sandbox_backend_message(backend: str, reason_code: str) -> str:
    """Failure text naming the configured backend value only."""
    if reason_code == REASON_SANDBOX_BACKEND_MISSING:
        return _SANDBOX_BACKEND_MESSAGES[reason_code]
    return f"{_SANDBOX_BACKEND_MESSAGES[reason_code]} (backend={backend!r})"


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


# Check ids emitted by the startup flow. The same literals are declared in
# `scripts/shared/security/posture_contract.py`, so the posture and the validator read one contract.
CHECK_ID_PATH_COMPOSITION = "server.path_composition"
CHECK_ID_CWD_POLICY = "server.cwd_policy"
CHECK_ID_ALLOWLIST_CONTRACT = "server.allowlist_contract_coverage"
CHECK_ID_EXECUTION_IDENTITY = "server.execution_identity"
CHECK_ID_SANDBOX_CONTRACT = "server.sandbox_contract"
CHECK_ID_SANDBOX_OPTION_SUPPORT = "server.sandbox_option_support"
CHECK_ID_SANDBOX_VERSION_POLICY = "server.sandbox_version_policy"
CHECK_ID_SANDBOX_CAPABILITY_SUPPORT = "server.capability_support"


def init_sandbox(backend: str) -> str:
    """Return the backend name when it sandboxes and its binary is present.

    Raises:
        RuntimeError: the backend is "none", empty, unrecognized, or firejail whose binary
            is missing. No backend value is returned without being proven safe.
    """
    reason_code = _sandbox_backend_error(backend)
    if reason_code is not None:
        raise RuntimeError(_sandbox_backend_message(backend, reason_code))
    return backend


def validate_shell_security(
    backend: str,
    command_allowlist: Sequence[str],
    *,
    contract_entries: Collection[str] = (),
    cwd_allowed_dirs: Collection[str] = (),
    execution_user: str = "",
    shell_path: str = "",
    observed_options: Collection[str] | None = None,
    observed_support: Collection[str] | None = None,
    observed_version: str | None = None,
) -> list[SecurityCheckResult]:
    """Shell's own security checks, in the fixed order the posture contract expects.

    Never raises for a policy violation: every rule becomes a SecurityCheckResult so the
    failure is reportable in the posture instead of only in an exception message. Messages
    carry the backend name and allowlist length, never allowlist entries. The order is
    `server.sandbox_backend`, `server.sandbox_binary`, `server.command_allowlist`,
    `server.resource_limits`, then shellmcp001's checks, then this Plan's contract checks.
    The observed option, support, and version values are what the service observed at
    startup; `None` means unobserved and is reported as `not_applicable`, so no call site
    has to decide a policy here.
    """
    reason_code = _sandbox_backend_error(backend)
    backend_supported = reason_code != REASON_SANDBOX_BACKEND_UNSUPPORTED
    limits_error = _resource_limits_error()

    results: list[SecurityCheckResult] = [
        _check(
            "server.sandbox_backend",
            SecurityCheckStatus.OK if backend_supported else SecurityCheckStatus.FAILED,
            REASON_OK if backend_supported else REASON_SANDBOX_BACKEND_UNSUPPORTED,
            "sandbox backend is firejail"
            if backend_supported
            else _sandbox_backend_message(backend, REASON_SANDBOX_BACKEND_UNSUPPORTED),
        ),
        _sandbox_binary_check(backend, reason_code),
        _check(
            "server.command_allowlist",
            SecurityCheckStatus.OK if command_allowlist else SecurityCheckStatus.FAILED,
            REASON_OK if command_allowlist else REASON_ALLOWLIST_EMPTY,
            f"command allowlist has {len(command_allowlist)} entries"
            if command_allowlist
            else "command allowlist is empty",
        ),
        _check(
            "server.resource_limits",
            SecurityCheckStatus.OK
            if limits_error is None
            else SecurityCheckStatus.FAILED,
            REASON_OK if limits_error is None else REASON_CONFIG_INVALID,
            "resource limit constants are positive"
            if limits_error is None
            else f"resource limit constant is not positive: {limits_error}",
        ),
        _path_composition_check(shell_path),
        _cwd_policy_check(cwd_allowed_dirs),
        _contract_coverage_check(command_allowlist, contract_entries),
        _execution_identity_check(execution_user),
        *validate_sandbox_contract(
            backend,
            observed_options=observed_options,
            observed_support=observed_support,
            observed_version=observed_version,
        ),
    ]
    return results


def _path_composition_check(shell_path: str) -> SecurityCheckResult:
    """server.path_composition: the child `PATH` comes only from the server search path."""
    valid = bool(shell_path) and all(entry for entry in shell_path.split(":"))
    return _check(
        CHECK_ID_PATH_COMPOSITION,
        SecurityCheckStatus.OK if valid else SecurityCheckStatus.FAILED,
        REASON_OK if valid else REASON_PATH_OUT_OF_BOUNDARY,
        "PATH is composed from the server search path"
        if valid
        else "server search path is empty or has an empty entry",
    )


def _cwd_policy_check(cwd_allowed_dirs: Collection[str]) -> SecurityCheckResult:
    """server.cwd_policy: a validated CWD is required, so the policy must name one boundary."""
    valid = bool(cwd_allowed_dirs)
    return _check(
        CHECK_ID_CWD_POLICY,
        SecurityCheckStatus.OK if valid else SecurityCheckStatus.FAILED,
        REASON_OK if valid else REASON_CWD_NOT_VALIDATED,
        f"CWD policy has {len(cwd_allowed_dirs)} allowed directories"
        if valid
        else "CWD policy has no allowed directory, so no CWD can be validated",
    )


def _contract_coverage_check(
    command_allowlist: Sequence[str], contract_entries: Collection[str]
) -> SecurityCheckResult:
    """server.allowlist_contract_coverage: every allowlist entry has an argument contract.

    An entry with no contract entry is a denial, so startup reports the drift before bind
    instead of letting the command run (REQ-003, AC-8). The message counts the entries, never
    names one.
    """
    missing = [entry for entry in command_allowlist if entry not in contract_entries]
    return _check(
        CHECK_ID_ALLOWLIST_CONTRACT,
        SecurityCheckStatus.OK if not missing else SecurityCheckStatus.FAILED,
        REASON_OK if not missing else REASON_CONTRACT_ENTRY_MISSING,
        "command allowlist entries are covered by the argument contract"
        if not missing
        else f"{len(missing)} command allowlist entries have no contract entry",
    )


def _execution_identity_check(execution_user: str) -> SecurityCheckResult:
    """server.execution_identity: the configured identity can be applied, or startup fails."""
    try:
        validate_execution_identity(execution_user)
        valid = True
        reason_code = REASON_OK
        message = "execution identity is inherited from the server process"
        if execution_user:
            message = "execution identity resolves to a non-root user"
    except ShellAuthorizationError as error:
        valid = False
        reason_code = error.code or REASON_IDENTITY_NOT_APPLIED
        message = str(error)
    return _check(
        CHECK_ID_EXECUTION_IDENTITY,
        SecurityCheckStatus.OK if valid else SecurityCheckStatus.FAILED,
        reason_code,
        message,
    )


def _option_support_error(observed_options: Collection[str]) -> str | None:
    """Return the code for a required option the observed backend set does not provide.

    An observed set here is a real observation, not a missing one: the caller reports an
    unobserved set as `not_applicable` before calling this, so the code is emitted only for
    an option the backend was actually seen to lack.
    """
    return (
        REASON_SANDBOX_OPTION_UNSUPPORTED
        if any(option not in observed_options for option in REQUIRED_OPTIONS)
        else None
    )


def _version_policy_error(observed_version: str | None) -> str | None:
    """Return the code when the observed version is below the declared policy.

    `UNK-01` (confirmed outcome, NC-016): the maintainer confirmed no version policy applies,
    so the contract's declared value stays `None` for that confirmed reason, and no observed
    version can satisfy or violate a policy with no value. When both values exist, the
    comparison is on dotted numeric segments, so a version string is never compared as text.
    """
    if MIN_SUPPORTED_VERSION is None or observed_version is None:
        return None
    policy = [int(part) for part in MIN_SUPPORTED_VERSION.split(".")]
    observed = [int(part) for part in observed_version.split(".")]
    return REASON_SANDBOX_VERSION_BELOW_POLICY if observed < policy else None


def _contract_state_check(backend: str) -> SecurityCheckResult:
    """server.sandbox_contract: the declared contract is present and self-consistent.

    The predicate is the contract itself: the element and option sets are non-empty and the
    contract arguments implement the required options. A violation is the state
    `contract_version_unsupported`, the code plan row 1 names for this check.
    """
    valid = (
        bool(REQUIRED_ISOLATION_ELEMENTS)
        and bool(REQUIRED_OPTIONS)
        and all(option in CONTRACT_ARGS for option in REQUIRED_OPTIONS)
    )
    return _check(
        CHECK_ID_SANDBOX_CONTRACT,
        SecurityCheckStatus.OK if valid else SecurityCheckStatus.FAILED,
        REASON_OK if valid else REASON_CONTRACT_VERSION_UNSUPPORTED,
        f"sandbox contract is declared and self-consistent for backend '{backend}'"
        if valid
        else f"sandbox contract is not satisfied by the declared arguments for backend '{backend}'",
    )


def _state_check(
    check_id: str,
    backend: str,
    code: str | None,
    *,
    observed: bool,
    ok_message: str,
    violation_message: str,
    unobserved_message: str,
) -> SecurityCheckResult:
    """One contract check: proven, violated by observation, or not provable from a value.

    An unobserved value cannot prove the state, so it reports `not_applicable` and the
    derivation counts it neither proven nor degraded; an observed value that fails the
    contract reports the state code as a posture failure, which is what refuses the bind
    (AC-3).
    """
    if not observed:
        return _check(
            check_id,
            SecurityCheckStatus.NOT_APPLICABLE,
            REASON_NOT_APPLICABLE,
            f"{unobserved_message} for backend '{backend}'",
        )
    if code is not None:
        return _check(
            check_id,
            SecurityCheckStatus.FAILED,
            code,
            f"{violation_message} for backend '{backend}'",
        )
    return _check(check_id, SecurityCheckStatus.OK, REASON_OK, ok_message)


def validate_sandbox_contract(
    backend: str,
    *,
    observed_options: Collection[str] | None = None,
    observed_support: Collection[str] | None = None,
    observed_version: str | None = None,
) -> list[SecurityCheckResult]:
    """The four contract checks, in the order the posture contract lists them.

    Each check proves one state from the declared contract against the values the service
    observed (REQ-002). Messages carry the backend value and the state only, never a path,
    a user name, or a version value copied from the host (AC-5).
    """
    return [
        _contract_state_check(backend),
        _state_check(
            CHECK_ID_SANDBOX_OPTION_SUPPORT,
            backend,
            _option_support_error(observed_options)
            if observed_options is not None
            else None,
            observed=observed_options is not None,
            ok_message="required options are all provided by the backend",
            violation_message="a required option is not provided",
            unobserved_message="the option set was not observed",
        ),
        _state_check(
            CHECK_ID_SANDBOX_VERSION_POLICY,
            backend,
            _version_policy_error(observed_version),
            observed=observed_version is not None and MIN_SUPPORTED_VERSION is not None,
            ok_message="the observed version satisfies the declared policy",
            violation_message="the observed version is below the declared policy",
            unobserved_message="the version policy has no value (UNK-01) or no version was observed",
        ),
        _state_check(
            CHECK_ID_SANDBOX_CAPABILITY_SUPPORT,
            backend,
            REASON_CAPABILITY_UNAVAILABLE
            if observed_support is not None
            and any(element not in observed_support for element in COMPILE_TIME_SUPPORT)
            else None,
            observed=observed_support is not None,
            ok_message="the required compile-time support is present",
            violation_message="the required compile-time support is not provided",
            unobserved_message="the compile-time support set was not observed",
        ),
    ]


def _sandbox_binary_check(backend: str, reason_code: str | None) -> SecurityCheckResult:
    """server.sandbox_binary: the backend's binary is present, or not applicable."""
    if reason_code == REASON_SANDBOX_BACKEND_UNSUPPORTED:
        return _check(
            "server.sandbox_binary",
            SecurityCheckStatus.NOT_APPLICABLE,
            REASON_NOT_APPLICABLE,
            "no sandbox binary to check for an unsupported backend",
        )
    missing = reason_code == REASON_SANDBOX_BACKEND_MISSING
    return _check(
        "server.sandbox_binary",
        SecurityCheckStatus.FAILED if missing else SecurityCheckStatus.OK,
        REASON_SANDBOX_BACKEND_MISSING if missing else REASON_OK,
        _sandbox_backend_message(backend, REASON_SANDBOX_BACKEND_MISSING)
        if missing
        else "firejail binary is present",
    )
