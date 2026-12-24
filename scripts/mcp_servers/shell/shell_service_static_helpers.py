#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_service_static_helpers.py

Static helper functions for ShellService, extracted to reduce service.py size.

These helpers have no instance state — they operate purely on their arguments.
validate_shell_security() is a pure function of its arguments for the same reason.
"""

from __future__ import annotations

import logging
import os
import pwd
import resource
import shutil
from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Final

from shared.security.result_dto import (
    REASON_ALLOWLIST_EMPTY,
    REASON_CAPABILITY_UNAVAILABLE,
    REASON_CONFIG_INVALID,
    REASON_CONTRACT_ENTRY_MISSING,
    REASON_CONTRACT_VERSION_UNSUPPORTED,
    REASON_CWD_NOT_VALIDATED,
    REASON_DUPLICATE_BASENAME,
    REASON_IDENTITY_NOT_APPLIED,
    REASON_NOT_APPLICABLE,
    REASON_OK,
    REASON_PATH_OUT_OF_BOUNDARY,
    REASON_SANDBOX_BACKEND_MISSING,
    REASON_SANDBOX_BACKEND_UNSUPPORTED,
    REASON_SANDBOX_OPTION_UNSUPPORTED,
    REASON_SANDBOX_VERSION_BELOW_POLICY,
    REASON_SYMLINK_ESCAPE,
    SecurityCheckResult,
    SecurityCheckStatus,
)

from mcp_servers.shell.shell_models import EffectiveLimits, ShellAuthorizationError
from mcp_servers.shell.shell_sandbox_contract import (
    COMPILE_TIME_SUPPORT,
    CONTRACT_ARGS,
    MIN_SUPPORTED_VERSION,
    REQUIRED_ISOLATION_ELEMENTS,
    REQUIRED_OPTIONS,
)

logger = logging.getLogger(__name__)

# RLIMIT_CPU: CPU time ceiling in seconds, computed as timeout_sec * multiplier,
# floored at a minimum so short timeouts still get a workable CPU budget.
_CPU_LIMIT_SAFETY_MULTIPLIER = 2
_MIN_CPU_LIMIT_SEC = 60
_BYTES_PER_MB = 1024 * 1024
# RLIMIT_NOFILE: max open file descriptors.
_MAX_OPEN_FILE_DESCRIPTORS = 256
# RLIMIT_NPROC: max subprocess/thread count (prevents fork bombs).
_MAX_SUBPROCESS_COUNT = 64
# RLIMIT_FSIZE: max size of any file written by the child, in megabytes.
_MAX_WRITTEN_FILE_MB = 256


# Environment a sandboxed command may inherit from the server process. Everything else,
# in particular the MCP Bearer tokens and GITHUB_TOKEN the Agent hands to this process, is
# withheld so model-chosen commands cannot read credentials.
_BASE_ENV_KEYS = frozenset(
    {"HOME", "USER", "LOGNAME", "SHELL", "LANG", "TMPDIR", "TMP", "TEMP"}
)
_BASE_ENV_PREFIXES = ("LC_",)
# Matched on `_`-delimited segments so TOKENIZERS_PARALLELISM is kept.
_SECRET_ENV_SEGMENTS = frozenset(
    {"TOKEN", "SECRET", "PASSWORD", "PASSWD", "CREDENTIAL", "CREDENTIALS", "APIKEY"}
)
# Loader and interpreter injection variables (REQ-006). They are removed whatever their source
# is — the base environment, the request environment, or a server-set value — because they
# decide which code the resolved executable loads, so a name-based denylist cannot be the guard.
_LOADER_ENV_KEYS: Final[frozenset[str]] = frozenset(
    {
        "LD_PRELOAD",
        "LD_LIBRARY_PATH",
        "LD_AUDIT",
        "PYTHONPATH",
        "PYTHONSTARTUP",
        "DYLD_PRELOAD",
        "DYLD_LIBRARY_PATH",
    }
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


def _resource_limits_error() -> str | None:
    """Return the name of a non-positive resource-limit constant, or None when all are positive.

    The constants are read at call time so the check reflects exactly the limits
    set_resource_limits() is about to apply.
    """
    limits = {
        "_CPU_LIMIT_SAFETY_MULTIPLIER": _CPU_LIMIT_SAFETY_MULTIPLIER,
        "_MIN_CPU_LIMIT_SEC": _MIN_CPU_LIMIT_SEC,
        "_MAX_OPEN_FILE_DESCRIPTORS": _MAX_OPEN_FILE_DESCRIPTORS,
        "_MAX_SUBPROCESS_COUNT": _MAX_SUBPROCESS_COUNT,
        "_MAX_WRITTEN_FILE_MB": _MAX_WRITTEN_FILE_MB,
    }
    for name, value in limits.items():
        if value <= 0:
            return name
    return None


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


def is_loader_env_key(key: str) -> bool:
    """Return True when an environment variable name is a loader or interpreter injection key.

    The match is by name, not by source, so the removal does not depend on whether the value
    came from the base environment, the request environment, or the server (REQ-006).
    """
    return key.upper() in _LOADER_ENV_KEYS


def resolve_executable(token: str, shell_path: str) -> str:
    """Return the validated absolute path for one argv token inside the server search path.

    The rules the canonical contract states (owner decision for the plan's `UNK-04`): the token is
    a bare base name, only the directories declared by `shell_path` are searched, the candidate
    must be a regular executable file, a symlinked candidate is refused because its target can
    leave the search path, and a basename found in more than one search directory is refused as
    ambiguous. Resolution happens once here, so the authorized binary is the spawned binary (REQ-005).

    Raises:
        ShellAuthorizationError: with the reason code of the violated rule. The message names the
            rule, never the token or the resolved file, so the denial stays reportable.
    """
    if not shell_path:
        raise ShellAuthorizationError(
            "no server search path is configured", code=REASON_PATH_OUT_OF_BOUNDARY
        )
    if "/" in token:
        raise ShellAuthorizationError(
            "executable operand must be a base name, not a path",
            code=REASON_PATH_OUT_OF_BOUNDARY,
        )
    matches = []
    for directory in (entry for entry in shell_path.split(":") if entry):
        candidate = os.path.join(directory, token)
        if os.path.islink(candidate):
            raise ShellAuthorizationError(
                "executable candidate is a symlink", code=REASON_SYMLINK_ESCAPE
            )
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            matches.append(candidate)
    if not matches:
        raise ShellAuthorizationError(
            "executable is outside the server search path",
            code=REASON_PATH_OUT_OF_BOUNDARY,
        )
    if len(matches) > 1:
        raise ShellAuthorizationError(
            "executable basename is not unique in the server search path",
            code=REASON_DUPLICATE_BASENAME,
        )
    return os.path.abspath(matches[0])


def validate_execution_identity(
    execution_user: str,
) -> tuple[int | None, int | None, tuple[int, ...]]:
    """Return the (uid, gid, supplementary groups) the child runs under, or raise.

    An empty `execution_user` means the server identity is inherited, which is a valid state. A
    configured identity that cannot be applied is a denial, and root is prohibited (REQ-008).
    Supplementary groups are the server's groups only for an inherited identity: a switched
    identity starts with no groups, because membership cannot be derived from a user name here.

    Raises:
        ShellAuthorizationError: `REASON_IDENTITY_NOT_APPLIED`. The message names the rule, never
            the configured user name.
    """
    if not execution_user:
        return None, None, tuple(os.getgroups())
    if execution_user == "root":
        raise ShellAuthorizationError(
            "execution identity cannot be root", code=REASON_IDENTITY_NOT_APPLIED
        )
    try:
        entry = pwd.getpwnam(execution_user)
    except KeyError:
        raise ShellAuthorizationError(
            "execution identity does not resolve to a user",
            code=REASON_IDENTITY_NOT_APPLIED,
        ) from None
    if entry.pw_uid == 0:
        raise ShellAuthorizationError(
            "execution identity resolves to uid 0", code=REASON_IDENTITY_NOT_APPLIED
        )
    return entry.pw_uid, entry.pw_gid, ()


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


def compute_effective_limits(
    max_memory_mb: int, timeout_sec: int, max_output_kb: int = 0
) -> EffectiveLimits:
    """Return the effective resource values, without applying them (REQ-003, AC-1).

    The same numbers `set_resource_limits()` applies, decided in one place so the preview can
    report them without calling `setrlimit` (REQ-005). `timeout_sec` and `max_output_kb` are the
    values the caller has already clamped; this function does not clamp them, because the clamp
    rule is the plan builder's (plan row 1). Enforceability is not claimed here: the parent
    observes only the exit result (plan UNK-01).
    """
    return EffectiveLimits(
        timeout_sec=timeout_sec,
        max_output_kb=max_output_kb,
        cpu_sec=max(timeout_sec * _CPU_LIMIT_SAFETY_MULTIPLIER, _MIN_CPU_LIMIT_SEC),
        memory_bytes=max_memory_mb * _BYTES_PER_MB,
        nofile=_MAX_OPEN_FILE_DESCRIPTORS,
        nproc=_MAX_SUBPROCESS_COUNT,
        fsize_bytes=_MAX_WRITTEN_FILE_MB * _BYTES_PER_MB,
    )


def set_resource_limits(max_memory_mb: int, timeout_sec: int) -> None:
    """Set resource limits in the child process via preexec_fn.

    The values are the ones `compute_effective_limits()` decides, so the computation has one
    implementation and this remains the only `resource.setrlimit` call site; the preview path
    never reaches it (REQ-005, AC-3). The signature is unchanged because the pins read it.

    Limits set: RLIMIT_CPU, RLIMIT_AS, RLIMIT_NOFILE, RLIMIT_NPROC, RLIMIT_FSIZE.
    """
    limits = compute_effective_limits(max_memory_mb, timeout_sec)
    resource.setrlimit(resource.RLIMIT_CPU, (limits.cpu_sec, limits.cpu_sec))
    resource.setrlimit(resource.RLIMIT_AS, (limits.memory_bytes, limits.memory_bytes))
    resource.setrlimit(resource.RLIMIT_NOFILE, (limits.nofile, limits.nofile))
    resource.setrlimit(resource.RLIMIT_NPROC, (limits.nproc, limits.nproc))
    resource.setrlimit(resource.RLIMIT_FSIZE, (limits.fsize_bytes, limits.fsize_bytes))


def make_preexec(
    max_memory_mb: int,
    timeout_sec: int,
    uid: int | None,
    gid: int | None,
    groups: Sequence[int] = (),
) -> Callable[[], None]:
    """Build preexec_fn for the child process.

    Identity is applied in the declared order: supplementary groups first, then GID, then UID
    (REQ-008). The order matters because group and user switching require privileges that are
    lost after `setuid`, so an application that ran after it could not be applied at all. An
    empty group sequence means no groups are applied, which is the state a switched identity
    starts from. Always applies resource limits. No logging here — called in forked child.
    """

    def _preexec() -> None:
        """Apply groups, then group id, then user id, then resource limits."""
        if groups:
            os.setgroups(tuple(groups))
        if gid is not None:
            os.setgid(gid)
        if uid is not None:
            os.setuid(uid)
        set_resource_limits(max_memory_mb, timeout_sec)

    return _preexec


def is_secret_env_key(key: str) -> bool:
    """Return True when an environment variable name looks like a credential.

    Matches MCP_* names and names with a TOKEN, SECRET, PASSWORD, PASSWD, CREDENTIAL(S) or
    API_KEY word segment; the name is split on underscores so harmless names that merely
    contain such letters (TOKENIZERS_PARALLELISM) are kept.
    """
    segments = key.upper().split("_")
    if segments[0] == "MCP":
        return True
    if any(segment in _SECRET_ENV_SEGMENTS for segment in segments):
        return True
    return any(
        first == "API" and second == "KEY"
        for first, second in zip(segments, segments[1:], strict=False)
    )


def identity_child_vars(execution_user: str) -> dict[str, str]:
    """The child variables that must match the final execution identity (REQ-008).

    An inherited identity keeps the base values, so an empty mapping is returned: the recorded
    identity and the environment are then the same identity. A switched identity takes `HOME`,
    `USER`, `LOGNAME`, and `SHELL` from the passwd entry, so the environment cannot report a
    different identity from the one `make_preexec` applies. A name that cannot be resolved is
    reported by `validate_execution_identity`, not here.

    Raises:
        ShellAuthorizationError: `REASON_IDENTITY_NOT_APPLIED` for a name the passwd database
            does not have.
    """
    if not execution_user:
        return {}
    try:
        pw = pwd.getpwnam(execution_user)
    except KeyError as exc:
        raise ShellAuthorizationError(
            "configured execution identity cannot be applied",
            code=REASON_IDENTITY_NOT_APPLIED,
        ) from exc
    return {
        "HOME": pw.pw_dir,
        "USER": pw.pw_name,
        "LOGNAME": pw.pw_name,
        "SHELL": pw.pw_shell,
    }


def _compose_command_env(
    base_env: Mapping[str, str],
    path: str,
    req_env: Mapping[str, str],
    identity_vars: Mapping[str, str] = {},
) -> dict[str, str]:
    """Decide which environment variables the sandboxed command gets (REQ-006, REQ-008).

    Copies only the base keys from `base_env`, merges the already filtered caller `req_env`, then
    applies the identity variables, then the server `PATH` last, so a request cannot change which
    binary the resolver searches or which identity the child reports. Drops every secret-shaped key
    and every loader or interpreter injection key, whatever source the key came from. `LC_*` base
    keys are still copied, and `LD_*` loader keys are refused by name regardless of source, so the
    child variables are decided at this boundary rather than inherited from whatever the caller
    passed. This is the single decision; both consumers read it.
    """
    env = {
        key: value
        for key, value in base_env.items()
        if key in _BASE_ENV_KEYS or key.startswith(_BASE_ENV_PREFIXES)
    }
    env.update(req_env)
    env.update(identity_vars)
    env["PATH"] = path
    return {
        key: value
        for key, value in env.items()
        if not is_secret_env_key(key) and not is_loader_env_key(key)
    }


def build_command_env(
    base_env: Mapping[str, str],
    path: str,
    req_env: Mapping[str, str],
    identity_vars: Mapping[str, str] = {},
) -> dict[str, str]:
    """Build the environment of a sandboxed command from an explicit allowlist.

    The applied-path view of `_compose_command_env()`, with the signature the existing pins read.
    """
    return _compose_command_env(base_env, path, req_env, identity_vars)


def command_env_key_names(
    base_env: Mapping[str, str],
    path: str,
    req_env: Mapping[str, str],
    identity_vars: Mapping[str, str] = {},
) -> tuple[str, ...]:
    """Return the sorted names of the environment variables the command gets, without values.

    The display view the plan record carries (REQ-009, AC-6): the names are the ones that survive
    the same decision `build_command_env()` makes, so the reported names cannot disagree with the
    names the applied path uses. Key names are not secrets (plan UNK-03); the values, which the
    masker protects, are never returned here.
    """
    return tuple(sorted(_compose_command_env(base_env, path, req_env, identity_vars)))
