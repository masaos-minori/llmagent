#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_service.py

ShellService business logic and lazy singleton proxy for shell-mcp.

Dependency direction: shell_mcp_models -> shell_mcp_service -> shell_mcp_server

Split layout:
  service_static_helpers.py — Pure static helpers (sandbox, resource limits, preexec)
  shell_service.py          — ShellService class + dispatch table factory + build_service

ADR-014: MCP Server owns the technical safety of external operations (allowlist
enforcement, cwd/path validation, sandboxed execution, resource limits) — this
is not duplicated or re-implemented in Orchestrator/ToolExecutor layers.
"""

# ADR-014: MCP Server owns technical safety of shell execution
from __future__ import annotations

import fnmatch
import logging
import os
import time
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Final

from audit_store.client import AuditUnavailableError
from shared.json_utils import dumps as _json_dumps
from shared.protocols.shell import ShellPolicy
from shared.security.result_dto import (
    REASON_CONTRACT_ENTRY_MISSING,
    REASON_CWD_NOT_VALIDATED,
    REASON_SYMLINK_ESCAPE,
)

from mcp_servers.audit import (
    append_event,
    build_event,
    count_and_report,
    path_identifier,
)
from mcp_servers.dispatch import (
    HandlerExecutionResult,
    HandlerResult,
    audit_client,
)
from mcp_servers.server import ToolArgs
from mcp_servers.shell.shell_error_codes import AUDIT_PERSIST_FAILED
from mcp_servers.shell.shell_models import (
    NormalizedExecutionPlan,
    ShellAuthorizationError,
    ShellProcessResult,
    ShellRunRequest,
    ShellRunResponse,
    normalize_vector,
)
from mcp_servers.shell.shell_outcome_mapping import (
    MappedProcessResult,
    map_process_result,
)

from .shell_service_static_helpers import (
    build_command_env,
    identity_child_vars,
    init_sandbox,
    resolve_executable,
    validate_execution_identity,
)
from .subprocess_runner import SubprocessRunner

# Standard library logger; log path is owned by shell_mcp_server.py
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Command argument-shape contracts
# ---------------------------------------------------------------------------
#
# Each allowlisted command has an immutable, deny-by-default contract describing
# the exact argv shape the harness will accept. Any argv that does not match
# raises ShellAuthorizationError. A basename with no contract entry is denied:
# the basename allowlist alone is not a permission to execute (REQ-003, AC-2).


@dataclass(frozen=True)
class _ArgShapeContract:
    """Immutable contract for one allowlisted command.

    Attributes:
        positional_min: Minimum positional arguments required.
        positional_max: Maximum positional arguments allowed (``None`` =
            unbounded).
        positional_exact: Exact positional count when known (``None`` = range
            only).
        allowed_flags: Flag tokens accepted anywhere in argv. Anything else
            fails closed.
        allowed_subcommands: Permitted leading positional token (subcommand).
            Empty means the command takes plain operands only (no subcommand
            gate); used to fail closed on unknown ``git`` subcommands.
        required_flags: Leading subcommand -> flags that MUST be present for
            that subcommand to be permitted (e.g. ``push`` requires
            ``--dry-run``).
        forbidden_flags: Leading subcommand -> flags that must NEVER appear for
            that subcommand (e.g. ``branch`` may not use ``-D``/``-F``).
        deny_all: When true the command rejects every invocation (shipped
            default for inherently code-executing tools such as ``pytest``).
    """

    positional_min: int
    positional_max: int | None
    positional_exact: int | None
    allowed_flags: frozenset[str]
    allowed_subcommands: frozenset[str]
    required_flags: Mapping[str, frozenset[str]]
    forbidden_flags: Mapping[str, frozenset[str]]
    deny_all: bool


_COMMAND_ARG_CONTRACT: Final[Mapping[str, _ArgShapeContract]] = {
    "git": _ArgShapeContract(
        positional_min=1,
        positional_max=None,
        positional_exact=None,
        allowed_flags=frozenset({"--no-pager", "--help", "--dry-run"}),
        allowed_subcommands=frozenset(
            {
                "log",
                "show",
                "status",
                "diff",
                "blame",
                "ls-files",
                "for-each-ref",
                "rev-parse",
                "cat-file",
                "tag",
                "branch",
                "push",
            }
        ),
        required_flags={"push": frozenset({"--dry-run"})},
        forbidden_flags={"branch": frozenset({"-D", "-F"})},
        deny_all=False,
    ),
    "ruff": _ArgShapeContract(
        positional_min=1,
        positional_max=None,
        positional_exact=None,
        allowed_flags=frozenset({"--help", "--fix", "-h"}),
        allowed_subcommands=frozenset(),
        required_flags={},
        forbidden_flags={},
        deny_all=False,
    ),
    "mypy": _ArgShapeContract(
        positional_min=1,
        positional_max=None,
        positional_exact=None,
        allowed_flags=frozenset({"--help", "--version", "-h"}),
        allowed_subcommands=frozenset(),
        required_flags={},
        forbidden_flags={},
        deny_all=False,
    ),
    "python": _ArgShapeContract(
        positional_min=0,
        positional_max=0,
        positional_exact=None,
        # Shipped default permits only non-executing forms (--version/--help).
        # -c/-m run free-form code / a module and are rejected (see Plan Design).
        allowed_flags=frozenset({"--version", "--help", "-h"}),
        allowed_subcommands=frozenset(),
        required_flags={},
        forbidden_flags={},
        deny_all=False,
    ),
    "python3": _ArgShapeContract(
        positional_min=0,
        positional_max=0,
        positional_exact=None,
        allowed_flags=frozenset({"--version", "--help", "-h"}),
        allowed_subcommands=frozenset(),
        required_flags={},
        forbidden_flags={},
        deny_all=False,
    ),
    "pytest": _ArgShapeContract(
        positional_min=1,
        positional_max=None,
        positional_exact=None,
        allowed_flags=frozenset(),
        allowed_subcommands=frozenset(),
        required_flags={},
        forbidden_flags={},
        # pytest imports and runs repository code; shipped default fails closed.
        deny_all=True,
    ),
}


def _validate_arg_shape(base: str, argv: Sequence[str]) -> None:
    """Validate ``argv`` against the contract for ``base``.

    Raises:
        ShellAuthorizationError: If ``base`` has no contract entry, or ``argv`` does not
            match the entry it has. A missing entry is a denial, not a pass-through (REQ-003).

    Returns:
        None. Every non-match raises, so the caller has no decision left to make.
    """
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
    positionals: list[str] = []
    flags: list[str] = []
    for token in operands:
        if token.startswith("-"):
            flags.append(token)
        else:
            positionals.append(token)

    for flag in flags:
        if flag not in contract.allowed_flags:
            raise ShellAuthorizationError(
                f"Disallowed flag '{flag}' for command '{base}'"
            )

    count = len(positionals)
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

    leading = positionals[0] if positionals else None

    if (
        contract.allowed_subcommands
        and leading is not None
        and leading not in contract.allowed_subcommands
    ):
        raise ShellAuthorizationError(
            f"Subcommand '{leading}' is not permitted for command '{base}'"
        )

    if leading is not None and leading in contract.required_flags:
        missing = contract.required_flags[leading] - set(flags)
        if missing:
            raise ShellAuthorizationError(
                f"Command '{base}' subcommand '{leading}' requires flag(s): "
                f"{sorted(missing)}"
            )

    if leading is not None and leading in contract.forbidden_flags:
        bad = set(flags) & contract.forbidden_flags[leading]
        if bad:
            raise ShellAuthorizationError(
                f"Command '{base}' subcommand '{leading}' may not use flag(s): "
                f"{sorted(bad)}"
            )


class ShellService:
    """Encapsulates sandboxed shell command execution with allowlist and resource limits."""

    def __init__(self, policy: ShellPolicy) -> None:
        """Initialize with shell policy including commands, paths, and resource limits."""
        self._policy = policy
        # Normalize allowlist to base names only for consistent comparison
        self._allowlist: set[str] = {
            os.path.basename(c) for c in policy.allowed_commands
        }
        self._cwd_allowed_dirs = [Path(d) for d in policy.cwd_allowed_dirs]
        self._path = policy.shell_path
        self._max_timeout_sec = policy.timeout_sec
        self._max_output_kb = policy.max_output_kb
        self._max_memory_mb = policy.max_memory_mb
        self._audit_log_path = policy.audit_log_path
        # Validate firejail availability once at init; falls back to "none" if absent
        self._sandbox_backend = init_sandbox(policy.sandbox_backend)
        self._default_cwd = policy.default_cwd
        self._env_allowlist: list[str] = list(policy.env_allowlist)
        self._env_denylist: list[str] = list(policy.env_denylist)
        # Resolve the execution identity once at init. An identity that cannot be applied is a
        # startup failure, not a warning, so no request can run under an identity the policy
        # cannot prove (REQ-008).
        self._exec_uid, self._exec_gid, self._exec_groups = validate_execution_identity(
            policy.execution_user
        )
        self._identity_vars = identity_child_vars(policy.execution_user)
        self._subprocess_runner = SubprocessRunner(
            sandbox_backend=self._sandbox_backend,
            max_memory_mb=self._max_memory_mb,
            timeout_sec=self._max_timeout_sec,
            exec_uid=self._exec_uid,
            exec_gid=self._exec_gid,
            groups=self._exec_groups,
        )

    @property
    def sandbox_backend(self) -> str:
        """Return the resolved sandbox backend ('firejail' or 'none')."""
        return self._sandbox_backend

    def _check_command(self, req: ShellRunRequest) -> tuple[str, ...]:
        """Verify the normalized vector's executable against the allowlist and its contract.

        `argv` is the only input form: nothing is tokenized here, so the vector this method
        checks is the vector every later stage consumes (REQ-001). Raises domain exceptions if
        the executable is not allowed or the shape does not match its contract.
        """
        argv = normalize_vector(req.argv)
        # Compare base name to handle full-path commands like /usr/bin/ls
        base = os.path.basename(argv[0])
        if base not in self._allowlist:
            raise ShellAuthorizationError(
                f"Command not in allowlist: {base!r}",
            )
        _validate_arg_shape(base, argv)
        return argv

    def _build_execution_plan(self, req: ShellRunRequest) -> NormalizedExecutionPlan:
        """Assemble the one decision result every stage reads (REQ-001).

        Resolution, CWD, environment, and identity are decided here once, so preview, approval,
        audit, and execution read the same values the authorization decided (REQ-005, REQ-007).

        Raises:
            ShellAuthorizationError: the executable is not allowed, its shape does not match a
                contract entry, the resolved binary is outside the server search path, no CWD can
                be validated, or the configured identity cannot be applied.
        """
        argv = self._check_command(req)
        return NormalizedExecutionPlan(
            argv=argv,
            executable=resolve_executable(argv[0], self._path),
            cwd=self._resolve_cwd(req.cwd),
            env=build_command_env(
                os.environ,
                self._path,
                self._filter_env(req.env),
                self._identity_vars,
            ),
            uid=self._exec_uid,
            gid=self._exec_gid,
            groups=self._exec_groups,
        )

    def _filter_env(self, req_env: dict[str, str]) -> dict[str, str]:
        """Filter caller-supplied environment variables.

        When env_allowlist is non-empty, only keys in the allowlist are kept.
        Otherwise, keys matching any env_denylist glob pattern are removed.
        """
        if self._env_allowlist:
            return {k: v for k, v in req_env.items() if k in self._env_allowlist}
        if self._env_denylist:
            return {
                k: v
                for k, v in req_env.items()
                if not any(fnmatch.fnmatch(k, p) for p in self._env_denylist)
            }
        return req_env

    def _resolve_cwd(self, raw_cwd: str | None) -> str:
        """Validate the working directory the child runs in; deny when none can be validated.

        Inheritance from the server process cwd is not a fallback (REQ-007): a request CWD or a
        validated `default_cwd` is required. The value is checked for existence, type, canonical
        path, the symlink rule the resolver applies, read and traverse permission, and containment
        in an authorized root. The message names the rule, never the path.

        Raises:
            ShellAuthorizationError: `REASON_CWD_NOT_VALIDATED` when no directory can be validated
                or the validated one is outside the authorized roots, and `REASON_SYMLINK_ESCAPE`
                when the declared CWD is a symlink.
        """
        if raw_cwd is None:
            if not self._default_cwd:
                raise ShellAuthorizationError(
                    "no working directory can be validated",
                    code=REASON_CWD_NOT_VALIDATED,
                )
            raw_cwd = self._default_cwd
        candidate = Path(raw_cwd)
        if candidate.is_symlink():
            raise ShellAuthorizationError(
                "working directory is a symlink",
                code=REASON_SYMLINK_ESCAPE,
            )
        try:
            resolved = candidate.resolve()
        except OSError:
            raise ShellAuthorizationError(
                "working directory cannot be canonicalized",
                code=REASON_CWD_NOT_VALIDATED,
            )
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
        for allowed in self._cwd_allowed_dirs:
            try:
                resolved.relative_to(allowed.resolve())
                return str(resolved)
            except ValueError:
                continue
        raise ShellAuthorizationError(
            "cwd is outside allowed directories",
            code=REASON_CWD_NOT_VALIDATED,
        )

    def _write_audit_log(
        self,
        plan: NormalizedExecutionPlan,
        record: ShellProcessResult,
        mapped: MappedProcessResult,
        elapsed: float,
        op: str = "run_command",
    ) -> MappedProcessResult:
        """Append one audit record through the client (Plan row 33, REQ-001).

        The key=value pairs this writer used to write as text are the contract fields and the
        allow-listed `details_json` keys: `op` is `tool_name`, the working directory the
        authorization decision used is `target_id`, and `cmd`, `argv`, `cwd`, `uid`, `exit`,
        `elapsed`, and `truncated` stay the keys a test asserts. The record is the
        post-execution (completion) record, and its `outcome` is the value the shared derivation
        rule gives for the code the mapping decided, not a fixed value (REQ-011).

        The normalized plan is the audit identity: `cmd` and `argv` carry the same normalized
        vector the authorization decided, not a rendering of the request text and not a pre-wrapper
        copy, and `uid` is the identity the child runs under rather than the server process identity
        (REQ-001, REQ-008). Only the recorded value changes; the event shape is `shellmcp003`'s.

        A refused append is the typed client failure state, reported through the shared
        best-effort counter and never propagated: an audit failure must not block the caller
        from receiving the command result, the policy this writer already had. There is no
        second destination (ADR-018 INV-06). The value the caller is told for that state is
        `audit_persist_failed`, which is read through the mapping rather than named here, so the
        return value is the mapping result the caller reports (REQ-009).
        """
        event = build_event(
            session_id="",
            request_id="",
            tool_name=op,
            target_id=path_identifier(
                plan.cwd, [str(d) for d in self._cwd_allowed_dirs]
            ),
            outcome=mapped.audit_outcome,
            error_code=mapped.code,
            details={
                "cmd": list(plan.argv),
                "argv": list(plan.argv),
                "cwd": plan.cwd,
                "uid": plan.uid if plan.uid is not None else os.getuid(),
                "exit": ShellService._resolve_exit_code(record),
                "elapsed": round(elapsed, 2),
                "truncated": record.truncated,
            },
        )
        try:
            append_event(audit_client(), event)
        except AuditUnavailableError as exc:
            count_and_report(str(exc), op)
            return map_process_result(replace(record, code=AUDIT_PERSIST_FAILED))
        return mapped

    async def _run_subprocess(
        self,
        argv: list[str],
        cwd: str,
        env: dict[str, str],
        timeout_sec: int,
        max_output_bytes: int,
    ) -> ShellProcessResult:
        """Launch the process and return the record the runner produced (REQ-001).

        The runner's policy-aware path is the only kill path, so this call site has no kill logic
        of its own (REQ-013); the policy and the grace period are passed unchanged, and the
        recorded output is already bounded by `max_output_bytes` (REQ-002).
        """
        return await self._subprocess_runner.run_subprocess(
            argv,
            cwd,
            env,
            timeout_sec,
            self._policy.kill_policy,
            self._policy.kill_grace_sec,
            max_output_bytes,
        )

    @staticmethod
    def _resolve_exit_code(record: ShellProcessResult) -> int:
        """Return the recorded exit evidence, or -1 when the process has no exit code yet."""
        return record.returncode if record.returncode is not None else -1

    @staticmethod
    def _build_run_response(
        record: ShellProcessResult,
        mapped: MappedProcessResult,
        stdout: str,
        stderr: str,
        elapsed: float,
    ) -> ShellRunResponse:
        """Build a ShellRunResponse from the recorded evidence and the mapping's values.

        `timed_out` and `truncated` are the runner's observations; the code, the outcome, and the
        applied flag are the mapping's decisions, forwarded unchanged (REQ-004, REQ-006).
        """
        return ShellRunResponse(
            stdout=stdout,
            stderr=stderr,
            exit_code=ShellService._resolve_exit_code(record),
            timed_out=record.termination_kind == "timeout",
            truncated=record.truncated,
            elapsed_sec=round(elapsed, 3),
            code=mapped.code,
            write_outcome=mapped.write_outcome,
            side_effect_applied=mapped.side_effect_applied,
        )

    async def run_command(self, req: ShellRunRequest) -> ShellRunResponse:
        """Execute the normalized plan in a sandboxed subprocess with resource limits.

        Steps:
          1. Decide once: normalize the vector, allowlist and contract, executable resolution,
             CWD, environment, and identity (the plan every later stage reads)
          2. Clamp timeout_sec and max_output_kb to server-configured maxima
          3. Launch the validated absolute path with resource limits via preexec_fn
          4. Wait with asyncio timeout; the runner's policy-aware path records how the process ended
          5. Read the bounded partial output the runner recorded, including the flag the cap produced
          6. Write the audit record with the normalized vector as its identity and the values the
             mapping decided for the recorded evidence
        """
        plan = self._build_execution_plan(req)
        # The sandbox wrapper is prepended to the validated vector, so the spawned binary is the
        # path the resolver returned (REQ-005), and no stage re-derives the vector.
        argv = self._subprocess_runner.build_argv([plan.executable, *plan.argv[1:]])

        # Clamp caller-supplied limits to server-configured maxima
        timeout_sec = min(req.timeout_sec, self._max_timeout_sec)
        max_output_bytes = min(req.max_output_kb, self._max_output_kb) * 1024

        start = time.monotonic()
        record = await self._run_subprocess(
            argv, plan.cwd, dict(plan.env), timeout_sec, max_output_bytes
        )
        elapsed = time.monotonic() - start

        # The mapping is the only place the terminal state is decided, so this call site forwards
        # what it decided instead of classifying the run itself (REQ-006).
        mapped = map_process_result(record)
        reported = self._write_audit_log(
            plan, record, mapped, elapsed, op="run_command"
        )

        # Decode bytes to strings; replace undecodable bytes to avoid decode errors
        stdout = record.stdout.decode("utf-8", errors="replace")
        stderr = record.stderr.decode("utf-8", errors="replace")

        return self._build_run_response(record, reported, stdout, stderr, elapsed)

    # ── Dispatch handlers: format service results as the typed handler result for the LLM ──

    async def fmt_run_command(self, args: ToolArgs) -> HandlerExecutionResult:
        """Execute a shell command and return the typed handler result (REQ-004).

        The display text keeps the shape the tests pin; the outcome, the code, and the execution
        evidence are the values the mapping decided, so the handler adds no decision of its own
        (REQ-006, REQ-008).
        """
        req = ShellRunRequest(
            argv=tuple(args["argv"]),
            timeout_sec=args.get("timeout_sec", 30),
            cwd=args.get("cwd"),
            env=args.get("env", {}),
            max_output_kb=args.get("max_output_kb", 512),
            dry_run=args.get("dry_run", False),
        )
        if req.dry_run:
            # The plan is built before the preview text, so a call an applied run would refuse
            # cannot be previewed (REQ-001, AC-1). Nothing was spawned, so the result reports no
            # outcome and no execution evidence (REQ-008).
            plan = self._build_execution_plan(req)
            preview = f"Would execute: {' '.join(plan.argv)} (cwd: {plan.cwd})"
            return HandlerExecutionResult(
                text=_json_dumps({"preview": preview, "dry_run": True})
            )
        result = await self.run_command(req)
        return HandlerExecutionResult(
            text=self._format_run_result(result),
            outcome=result.write_outcome,
            code=result.code,
            side_effect_applied=result.side_effect_applied,
        )

    @staticmethod
    def _format_run_result(
        result: ShellRunResponse,
    ) -> str:
        """Format a ShellRunResponse as plain text for the LLM."""
        parts: list[str] = []
        if result.timed_out:
            parts.append("[TIMED OUT]")
        parts.append(f"exit_code={result.exit_code} elapsed={result.elapsed_sec}s")
        if result.truncated:
            parts.append("[OUTPUT TRUNCATED]")
        if result.stdout:
            parts.append(f"--- stdout ---\n{result.stdout}")
        if result.stderr:
            parts.append(f"--- stderr ---\n{result.stderr}")
        return "\n".join(parts)

    def get_dispatch_table(
        self,
    ) -> dict[str, Callable[[ToolArgs], Awaitable[HandlerResult]]]:
        """Build and return the MCP tool dispatch table keyed by tool name."""
        return {
            "shell_run": self.fmt_run_command,
        }


def build_service(policy: ShellPolicy) -> ShellService:
    """Construct a ShellService from a ShellPolicy object.

    An empty allowlist or an empty set of allowed roots cannot reach this factory: the policy
    contract refuses them, so a warning is not an available state (REQ-009).
    """
    return ShellService(policy)
