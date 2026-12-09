#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_service.py

ShellService business logic and lazy singleton proxy for shell-mcp.

Dependency direction: shell_mcp_models -> shell_mcp_service -> shell_mcp_server

Split layout:
  service_static_helpers.py — Pure static helpers (sandbox, resource limits, preexec)
  shell_execution_plan.py   — The one plan builder: every stage decision in the REQ-003 order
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
from collections.abc import Awaitable, Callable

from shared.json_utils import dumps as _json_dumps
from shared.protocols.shell import ShellPolicy

from mcp_servers.dispatch import HandlerExecutionResult, HandlerResult
from mcp_servers.server import ToolArgs
from mcp_servers.shell.shell_execution_plan import (
    PlanDenial,
    _validate_arg_shape,
    build_execution_plan,
    resolve_plan_cwd,
)
from mcp_servers.shell.shell_models import (
    NormalizedExecutionPlan,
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
    identity_child_vars,
    init_sandbox,
    validate_execution_identity,
)
from .subprocess_runner import SubprocessRunner

# Standard library logger; log path is owned by shell_mcp_server.py
logger = logging.getLogger(__name__)


class ShellService:
    """Encapsulates sandboxed shell command execution with allowlist and resource limits."""

    def __init__(self, policy: ShellPolicy) -> None:
        """Initialize with shell policy including commands, paths, and resource limits."""
        self._policy = policy
        self._max_timeout_sec = policy.timeout_sec
        self._max_memory_mb = policy.max_memory_mb
        # Validate firejail availability once at init; falls back to "none" if absent
        self._sandbox_backend = init_sandbox(policy.sandbox_backend)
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
        checks is the vector every later stage consumes (REQ-001). The allowlist and the contract
        decision are `_validate_arg_shape()`'s, which delegates to `check_argument_shape()`, so this
        call site holds no argument rule of its own (REQ-003). Raises domain exceptions if the
        executable is not allowed or the shape does not match its contract.
        """
        argv = normalize_vector(req.argv)
        _validate_arg_shape(self._policy, argv)
        return argv

    def _build_execution_plan(self, req: ShellRunRequest) -> NormalizedExecutionPlan:
        """Run the plan builder and report its result as the exception this path reports (REQ-001).

        The values are the plan builder's decisions, so this call site decides nothing: it supplies
        the already-filtered environment, the identity resolved at init, and the sandbox backend
        resolved at init, and reads the record back (REQ-001, REQ-005, REQ-007). A refusal is the
        record the builder returned, re-raised as the domain exception it carries, so the class and
        the reason code the pins read are the stage's, not a copy, and the denial reaches the
        approval gate through the exception path (REQ-004, AC-2, AC-7).

        Raises:
            ShellAuthorizationError: the executable is not allowed, its shape does not match a
                contract entry, the resolved binary is outside the server search path, no CWD can
                be validated, or the configured identity cannot be applied.
            ShellValidationError: the vector is not a plain normalized vector.
        """
        result = build_execution_plan(
            req,
            self._policy,
            os.environ,
            self._filter_env(req.env),
            (self._exec_uid, self._exec_gid, self._exec_groups),
            self._identity_vars,
            self._sandbox_backend,
        )
        if isinstance(result, PlanDenial):
            raise result.error
        return result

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

        The rule is `resolve_plan_cwd()`'s, which the plan builder runs, so this call site holds no
        CWD rule of its own and the record it reads and the record this method returns are the same
        decision for the same request (REQ-002, REQ-007). Inheritance from the server process cwd is
        not a fallback: a request CWD or a validated `default_cwd` is required. The message names the
        rule, never the path.

        Raises:
            ShellAuthorizationError: `REASON_CWD_NOT_VALIDATED` when no directory can be validated or
                the validated one is outside the authorized roots, and `REASON_SYMLINK_ESCAPE` when
                the declared CWD is a symlink.
        """
        return resolve_plan_cwd(self._policy, raw_cwd)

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
          1. Decide once: the plan builder runs normalization, the argument contract, executable
             resolution, CWD validation, environment key policy, limit clamping, sandbox backend, and
             identity, and this path consumes the record it returns
          2. Read the effective limits from the record; this call site clamps nothing
          3. Launch the validated absolute path with resource limits via preexec_fn
          4. Wait with asyncio timeout; the runner's policy-aware path records how the process ended
          5. Read the bounded partial output the runner recorded, including the flag the cap produced
          6. Return the result the mapping decided for the recorded evidence; the audit record is
             the call boundary's single emission, so this path appends none (REQ-007, AC-6)
        """
        plan = self._build_execution_plan(req)
        # The sandbox wrapper is prepended to the validated vector, so the spawned binary is the
        # path the resolver returned (REQ-005), and no stage re-derives the vector.
        argv = self._subprocess_runner.build_argv([plan.executable, *plan.argv[1:]])

        # The limits are the plan's effective values, so this call site clamps nothing (REQ-002).
        timeout_sec = plan.effective_limits.timeout_sec
        max_output_bytes = plan.effective_limits.max_output_kb * 1024

        start = time.monotonic()
        record = await self._run_subprocess(
            argv, plan.cwd, dict(plan.env), timeout_sec, max_output_bytes
        )
        elapsed = time.monotonic() - start

        # The mapping is the only place the terminal state is decided, so this call site forwards
        # what it decided instead of classifying the run itself (REQ-006). The call boundary owns the
        # single audit record, so the execution path appends nothing here (REQ-007, AC-6).
        mapped = map_process_result(record)

        # Decode bytes to strings; replace undecodable bytes to avoid decode errors
        stdout = record.stdout.decode("utf-8", errors="replace")
        stderr = record.stderr.decode("utf-8", errors="replace")

        return self._build_run_response(record, mapped, stdout, stderr, elapsed)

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
            # cannot be previewed (REQ-001, AC-1). The refusal raises here, so the approval gate
            # blocks on the error result the exception produces (AC-7). Nothing was spawned, so the
            # result reports no outcome and no execution evidence (REQ-008), and the limit applier is
            # not reached (REQ-005, AC-3).
            plan = self._build_execution_plan(req)
            return HandlerExecutionResult(
                text=_json_dumps(
                    {"preview": self._format_plan_preview(plan), "dry_run": True}
                )
            )
        result = await self.run_command(req)
        return HandlerExecutionResult(
            text=self._format_run_result(result),
            outcome=result.write_outcome,
            code=result.code,
            side_effect_applied=result.side_effect_applied,
        )

    @staticmethod
    def _format_plan_preview(plan: NormalizedExecutionPlan) -> str:
        """Render the plan record in field order as the preview text (REQ-010).

        The values are the record's, so the same request produces the same text on both paths apart
        from what preview skips. Environment keys are shown as names only, never values (REQ-009,
        AC-6), and the limits shown are the effective clamped values; no text here states that a
        limit is enforceable (UNK-01).
        """
        limits = plan.effective_limits
        return (
            f"Would execute: {' '.join(plan.argv)} (cwd: {plan.cwd})"
            f" | env keys: {', '.join(plan.env_key_names)}"
            f" | limits: {limits.timeout_sec}s/{limits.max_output_kb}KB"
            f" | sandbox: {plan.sandbox_backend}"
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
