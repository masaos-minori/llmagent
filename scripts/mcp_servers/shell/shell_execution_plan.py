#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_execution_plan.py — Single derivation point for a shell_run decision.

One call computes every value a `shell_run` request resolves to: the normalized vector, the
argument-shape decision, the resolved executable, the effective CWD, the environment key names, the
effective clamped limits, the sandbox backend, and the execution identity, in the REQ-003 order, so
preview and applied execution read the same record instead of deriving the values separately
(REQ-001, REQ-002, REQ-003). The plan record is `NormalizedExecutionPlan`, declared in
`shell_models.py`; the refusal record is `PlanDenial`, declared here. The argument decision is
`check_argument_shape()`, reached through `_validate_arg_shape()`, the entry point
`shell_service.py` calls, so the service call site holds no argument rule of its own (REQ-003).

Policy only: no configuration read, no process creation, no `setrlimit`, no audit append, and no
dedup acquisition (REQ-001, REQ-005). The only reads are the ones the policy rules already perform
(the search-path check and the CWD access check), and the injected policy, base environment, and
resolved identity are consumed as decided, not re-decided here.

Dependency direction: shell_execution_plan -> shell_models, shell_error_codes,
shell_env, shell_resource_limits, shared. It is imported by `shell_service.py`, which is the reporter;
the reverse edge is not allowed.

Import from here:  from mcp_servers.shell.shell_execution_plan import PlanDenial, build_execution_plan
"""

from __future__ import annotations

import dataclasses
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Literal

from shared.error_codes import derive_audit_outcome
from shared.protocols.shell import ShellPolicy
from shared.security.result_dto import (
    REASON_CONTRACT_ENTRY_MISSING,
    REASON_CWD_NOT_VALIDATED,
    REASON_SYMLINK_ESCAPE,
)
from shared.write_outcome import CONFIRMED_NOT_APPLIED, WriteOutcome

from mcp_servers.shell.shell_env import (
    build_command_env,
    command_env_key_names,
    resolve_executable,
)
from mcp_servers.shell.shell_error_codes import code_for_exception
from mcp_servers.shell.shell_models import (
    _COMMAND_ARG_CONTRACT,
    NormalizedExecutionPlan,
    ShellAuthorizationError,
    ShellRunRequest,
    ShellValidationError,
    _ArgShapeContract,
    normalize_vector,
)
from mcp_servers.shell.shell_resource_limits import compute_effective_limits

# The stage the request reached when the record was produced. The names are the REQ-003 order, so a
# denial names the stage that refused rather than the input that triggered it.
PlanStage = Literal[
    "normalization",
    "argument_contract",
    "executable_resolution",
    "cwd_validation",
    "environment_key_policy",
    "limit_clamping",
    "sandbox_backend",
    "identity",
]


@dataclasses.dataclass(frozen=True)
class PlanDenial:
    """The record one refused stage produces, with no plan fields (REQ-004, AC-2).

    `code` is the registry code the shell mapping produces for the exception the stage recorded;
    `audit_outcome` is the value the shared rule derives from that code, and a pre-spawn refusal is
    `rejected` because nothing ran. `error` is the domain exception the stage raised, so the reporter
    reports the same class and the same rule text on both paths, and the reason code the pins read is
    the exception's, not a copy.
    """

    stage: PlanStage
    code: str
    write_outcome: WriteOutcome
    audit_outcome: str
    error: ShellAuthorizationError | ShellValidationError


def _check_positional_count(base: str, contract: _ArgShapeContract, count: int) -> None:
    """Refuse a positional-argument count outside the contract."""
    if count < contract.positional_min:
        raise ShellAuthorizationError(
            f"Command '{base}' requires at least {contract.positional_min} "
            f"positional argument(s); got {count}"
        )
    if contract.positional_max is not None and count > contract.positional_max:
        raise ShellAuthorizationError(
            f"Command '{base}' allows at most {contract.positional_max} "
            f"positional argument(s); got {count}"
        )
    if contract.positional_exact is not None and count != contract.positional_exact:
        raise ShellAuthorizationError(
            f"Command '{base}' requires exactly {contract.positional_exact} "
            f"positional argument(s); got {count}"
        )


def _check_subcommand(
    base: str, contract: _ArgShapeContract, leading: str, flags: set[str]
) -> None:
    """Refuse a subcommand, or a flag combination for it, that the contract denies."""
    if contract.allowed_subcommands and leading not in contract.allowed_subcommands:
        raise ShellAuthorizationError(
            f"Subcommand '{leading}' is not permitted for command '{base}'"
        )
    missing = contract.required_flags.get(leading, frozenset()) - flags
    if missing:
        raise ShellAuthorizationError(
            f"Command '{base}' subcommand '{leading}' requires flag(s): "
            f"{sorted(missing)}"
        )
    bad = flags & contract.forbidden_flags.get(leading, frozenset())
    if bad:
        raise ShellAuthorizationError(
            f"Command '{base}' subcommand '{leading}' may not use flag(s): "
            f"{sorted(bad)}"
        )


def check_argument_shape(policy: ShellPolicy, argv: tuple[str, ...]) -> str:
    """Return the allowlisted executable basename for the normalized vector, or raise.

    The one implementation of the argument decision (REQ-003): the vector is the normalized one, so
    nothing is tokenized here. `base` is compared against the allowlist as a base name, so a
    full-path allowlist entry matches the same command the contract entry names.

    Raises:
        ShellAuthorizationError: `REASON_CONTRACT_ENTRY_MISSING` when `base` has no contract entry,
            and a policy denial with no recorded reason code when `base` is not allowlisted or the
            shape does not match the entry it has. A missing entry is a denial, not a pass-through
            (REQ-003).
    """
    base = os.path.basename(argv[0])
    if base not in {os.path.basename(entry) for entry in policy.allowed_commands}:
        raise ShellAuthorizationError(f"Command not in allowlist: {base!r}")

    contract = _COMMAND_ARG_CONTRACT.get(base)
    if contract is None:
        raise ShellAuthorizationError(
            f"Command '{base}' has no argument-shape contract entry",
            code=REASON_CONTRACT_ENTRY_MISSING,
        )

    if contract.deny_all:
        raise ShellAuthorizationError(
            f"Command '{base}' rejects all argument shapes in the shipped contract"
        )

    # Contract describes argv[1:] (everything after the executable basename).
    operands = argv[1:]
    flags = [token for token in operands if token.startswith("-")]
    positionals = [token for token in operands if not token.startswith("-")]

    for flag in flags:
        if flag not in contract.allowed_flags:
            raise ShellAuthorizationError(
                f"Disallowed flag '{flag}' for command '{base}'"
            )
    _check_positional_count(base, contract, len(positionals))
    if positionals:
        _check_subcommand(base, contract, positionals[0], set(flags))

    return base


def _validate_arg_shape(policy: ShellPolicy, argv: tuple[str, ...]) -> None:
    """Validate the normalized vector against the allowlist and its contract entry, or raise.

    The stage entry point both paths call: `ShellService._check_command()` and
    `build_execution_plan()` reach the decision through this function, which decides nothing itself
    and delegates to `check_argument_shape()`, so the argument decision has exactly one
    implementation (REQ-003).

    Raises:
        ShellAuthorizationError: `REASON_CONTRACT_ENTRY_MISSING` when the executable basename has no
            contract entry, and a policy denial with no recorded reason code when it is not
            allowlisted or the shape does not match the entry it has. A missing entry is a denial, not
            a pass-through (REQ-003).

    Returns:
        None. Every non-match raises, so the caller has no decision left to make.
    """
    check_argument_shape(policy, argv)


def resolve_plan_cwd(policy: ShellPolicy, raw_cwd: str | None) -> str:
    """Return the effective working directory the child runs in, or raise.

    Inheritance from the server process cwd is not a fallback (REQ-007): a request CWD or a
    validated `default_cwd` is required, so the reported CWD is a resolved value, never a
    placeholder (AC-8). Existence, type, canonical path, the symlink rule, read and traverse
    permission, and containment in an authorized root are checked here once, so the preview reports
    the same value the applied path uses (REQ-003). The message names the rule, never the path.

    Raises:
        ShellAuthorizationError: `REASON_CWD_NOT_VALIDATED` when no directory can be validated or
            the validated one is outside the authorized roots, and `REASON_SYMLINK_ESCAPE` when the
            declared CWD is a symlink.
    """
    if raw_cwd is None:
        if not policy.default_cwd:
            raise ShellAuthorizationError(
                "no working directory can be validated",
                code=REASON_CWD_NOT_VALIDATED,
            )
        raw_cwd = policy.default_cwd
    candidate = Path(raw_cwd)
    if candidate.is_symlink():
        raise ShellAuthorizationError(
            "working directory is a symlink",
            code=REASON_SYMLINK_ESCAPE,
        )
    try:
        resolved = candidate.resolve()
    except OSError as exc:
        raise ShellAuthorizationError(
            "working directory cannot be canonicalized",
            code=REASON_CWD_NOT_VALIDATED,
        ) from exc
    if not resolved.is_dir():
        raise ShellAuthorizationError(
            "working directory is not a directory",
            code=REASON_CWD_NOT_VALIDATED,
        )
    if not os.access(resolved, os.R_OK | os.X_OK):
        raise ShellAuthorizationError(
            "working directory is not readable and traversable",
            code=REASON_CWD_NOT_VALIDATED,
        )
    for allowed in (Path(entry).resolve() for entry in policy.cwd_allowed_dirs):
        try:
            resolved.relative_to(allowed)
            return str(resolved)
        except ValueError:
            continue
    raise ShellAuthorizationError(
        "cwd is outside allowed directories",
        code=REASON_CWD_NOT_VALIDATED,
    )


def _denial(
    stage: PlanStage, error: ShellAuthorizationError | ShellValidationError
) -> PlanDenial:
    """Build the refusal record from the exception the stage raised (REQ-004).

    The code is read from the mapping the frozen shellmcp002 Plan defines, and the audit outcome from
    the shared rule, so this module decides neither the vocabulary nor the outcome rule.
    """
    code = code_for_exception(error)
    return PlanDenial(
        stage=stage,
        code=code,
        write_outcome=CONFIRMED_NOT_APPLIED,
        audit_outcome=derive_audit_outcome(code),
        error=error,
    )


def build_execution_plan(
    request: ShellRunRequest,
    policy: ShellPolicy,
    base_env: Mapping[str, str],
    filtered_env: Mapping[str, str],
    identity: tuple[int | None, int | None, tuple[int, ...]],
    identity_vars: Mapping[str, str],
    sandbox_backend: str,
) -> NormalizedExecutionPlan | PlanDenial:
    """Run the stages in the REQ-003 order and return the plan record or the refusal record.

    The injected policy, base environment, filtered environment, identity, and sandbox backend are
    consumed as decided: the caller-side environment filter, the identity lookup, and the sandbox
    availability check are not re-decided here, so the caller's view and the plan cannot disagree.
    `filtered_env` is the mapping the caller's filter produced; this function decides only which of
    those keys reach the command, and reports their names without values (REQ-009, AC-6).

    Returns:
        NormalizedExecutionPlan when every stage passes, or PlanDenial for the first stage that
        refuses. No exception is raised here, so the reporter decides what to report per path.
    """
    stage: PlanStage = "normalization"
    try:
        argv = normalize_vector(request.argv)

        stage = "argument_contract"
        _validate_arg_shape(policy, argv)

        stage = "executable_resolution"
        executable = resolve_executable(argv[0], policy.shell_path)

        stage = "cwd_validation"
        cwd = resolve_plan_cwd(policy, request.cwd)

        stage = "environment_key_policy"
        env = build_command_env(
            base_env, policy.shell_path, filtered_env, identity_vars
        )
        env_key_names = command_env_key_names(
            base_env, policy.shell_path, filtered_env, identity_vars
        )

        stage = "limit_clamping"
        # The clamp rule is decided once here, so the reported limits are the effective ones and the
        # applied path does not clamp a second time (REQ-002).
        limits = compute_effective_limits(
            policy.max_memory_mb,
            min(request.timeout_sec, policy.timeout_sec),
            min(request.max_output_kb, policy.max_output_kb),
        )
        # `sandbox_backend` and `identity` are the last two stages of the REQ-003 order, and both are
        # injected: the availability check and the pwd lookup already happened at service init, so no
        # rule is evaluated here and no denial can name either stage.
    except (ShellAuthorizationError, ShellValidationError) as exc:
        return _denial(stage, exc)

    uid, gid, groups = identity
    return NormalizedExecutionPlan(
        argv=argv,
        executable=executable,
        cwd=cwd,
        env=env,
        uid=uid,
        gid=gid,
        groups=groups,
        env_key_names=env_key_names,
        effective_limits=limits,
        sandbox_backend=sandbox_backend,
    )
