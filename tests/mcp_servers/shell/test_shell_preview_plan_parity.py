"""
tests/mcp_servers/shell/test_shell_preview_plan_parity.py
Contract tests for the plan builder's two consumers: the preview path and the applied path.

Each allowed-request case runs the same request through `build_execution_plan()` and through the
applied path, and compares the record field by field, so a change to the preview rendering cannot
satisfy the parity while the record diverges (REQ-002). Each denial case asserts the same stage,
code, and audit outcome on both paths with no plan record (REQ-004).

Source issue: issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md.
"""

from __future__ import annotations

import dataclasses
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any, cast
from unittest.mock import patch

import pytest
from mcp_servers.shell.shell_error_codes import code_for_exception
from mcp_servers.shell.shell_execution_plan import (
    PlanDenial,
    build_execution_plan,
    check_argument_shape,
)
from mcp_servers.shell.shell_models import (
    NormalizedExecutionPlan,
    ShellAuthorizationError,
    ShellRunRequest,
    ShellValidationError,
)
from mcp_servers.shell.shell_service import ShellService
from shared.error_codes import code_for_reason_code
from shared.protocols.shell import ShellPolicy
from shared.security.result_dto import (
    REASON_CONTRACT_ENTRY_MISSING,
    REASON_CWD_NOT_VALIDATED,
    REASON_PATH_OUT_OF_BOUNDARY,
    REASON_VECTOR_INVALID,
)

from tests.mcp_servers.shell.test_shell_mcp_service import (
    _make_executable,
    _make_mock_proc,
    _make_policy,
)

pytestmark = pytest.mark.contract

# The record fields the applied path consumes, read at the two boundaries an applied call reaches:
# the subprocess-creation point and the limit and identity applier. The runner call is recorded so
# the effective limits the record carries are read as the consumer read them.
_PLAN_RECORD_FIELDS: frozenset[str] = frozenset(
    field.name for field in dataclasses.fields(NormalizedExecutionPlan)
)


@dataclasses.dataclass(frozen=True)
class AppliedRead:
    """What the applied path used for one request, captured at its boundaries."""

    spawn_argv: tuple[str, ...]
    cwd: str
    env: dict[str, str]
    timeout_sec: int
    max_output_bytes: int
    identity: tuple[int | None, int | None, tuple[int, ...]]


# The wrapper `SubprocessRunner.build_argv()` prepends for the firejail backend, so the record's
# backend is what separates the sandbox prefix from the tokens the record decided.
_SANDBOX_SEPARATOR = "--"


@pytest.fixture(autouse=True)
def _firejail_present() -> Iterator[None]:
    """Report the firejail binary as present, so no case here depends on the host."""
    with patch(
        "mcp_servers.shell.shell_security_checks.shutil.which",
        return_value="/usr/bin/firejail",
    ):
        yield


@pytest.fixture
def policy(tmp_path: Path) -> ShellPolicy:
    """The injected policy the plan builder reads, as the service's policy declares it."""
    return cast(ShellPolicy, _make_policy(tmp_path))


@pytest.fixture
def service(tmp_path: Path, policy: ShellPolicy) -> ShellService:
    """The service built on the injected policy; no real subprocess is created."""
    _make_executable(tmp_path, "git")
    return ShellService(policy)


@pytest.fixture
def read_applied() -> Iterator[Any]:
    """Return the reader that captures the values an applied call passes at its boundaries."""

    async def _read(svc: ShellService, req: ShellRunRequest) -> AppliedRead:
        runner = svc._subprocess_runner
        real_run = runner.run_subprocess
        captured: dict[str, Any] = {}

        async def _spy(*args: Any) -> Any:
            (
                argv,
                cwd,
                env,
                timeout_sec,
                kill_policy,
                kill_grace_sec,
                max_output_bytes,
            ) = args
            captured["cwd"] = cwd
            captured["env"] = dict(env)
            captured["timeout_sec"] = timeout_sec
            captured["max_output_bytes"] = max_output_bytes
            return await real_run(
                argv,
                cwd,
                env,
                timeout_sec,
                kill_policy,
                kill_grace_sec,
                max_output_bytes,
            )

        proc = _make_mock_proc(9001)
        with (
            patch.object(runner, "run_subprocess", side_effect=_spy),
            patch(
                "mcp_servers.shell.subprocess_runner.asyncio.create_subprocess_exec",
                return_value=proc,
            ) as spawned,
            patch(
                "mcp_servers.shell.subprocess_runner.make_preexec",
                return_value=lambda: None,
            ) as applier,
        ):
            await svc.run_command(req)

        applier_args = applier.call_args.args
        return AppliedRead(
            spawn_argv=tuple(spawned.call_args.args),
            cwd=captured["cwd"],
            env=captured["env"],
            timeout_sec=captured["timeout_sec"],
            max_output_bytes=captured["max_output_bytes"],
            identity=(applier_args[2], applier_args[3], tuple(applier_args[4])),
        )

    yield _read


def _inputs(svc: ShellService, req: ShellRunRequest) -> tuple[Any, ...]:
    """The injected values the plan builder reads from the service, so both paths see the same ones."""
    return (
        svc._policy,
        os.environ,
        svc._filter_env(req.env),
        (svc._exec_uid, svc._exec_gid, svc._exec_groups),
        svc._identity_vars,
        svc.sandbox_backend,
    )


def _record(svc: ShellService, req: ShellRunRequest) -> Any:
    """The record the plan builder returns for one request, read by whichever path uses it."""
    return build_execution_plan(req, *_inputs(svc, req))


def _spawn_tokens(
    plan: NormalizedExecutionPlan, applied: AppliedRead
) -> tuple[str, ...]:
    """The applied call's spawn tokens with the sandbox prefix the record's backend removed."""
    tokens = list(applied.spawn_argv)
    if plan.sandbox_backend == "firejail":
        tokens = tokens[tokens.index(_SANDBOX_SEPARATOR) + 1 :]
    return tuple(tokens)


class TestStageParity:
    """One allowed request per stage: the record equals what the applied path used (REQ-001, AC-1)."""

    @pytest.mark.asyncio
    async def test_normalization_stage_parity(
        self, service: ShellService, read_applied: Any
    ) -> None:
        """REQ-001, AC-1: the normalized vector is the vector the applied path spawns.

        One request object drives both consumers, so the applied tokens cannot be re-derived from
        request text.
        """
        req = ShellRunRequest(
            argv=("git", "log"), cwd=str(service._policy.cwd_allowed_dirs[0])
        )
        plan = _record(service, req)
        assert isinstance(plan, NormalizedExecutionPlan)
        applied = await read_applied(service, req)
        assert _spawn_tokens(plan, applied)[1:] == plan.argv[1:]
        assert Path(_spawn_tokens(plan, applied)[0]).name == plan.argv[0]

    @pytest.mark.asyncio
    async def test_argument_contract_stage_parity(
        self, service: ShellService, read_applied: Any
    ) -> None:
        """REQ-003: the contract decision names the same executable the applied path spawns."""
        req = ShellRunRequest(
            argv=("git", "log"), cwd=str(service._policy.cwd_allowed_dirs[0])
        )
        plan = _record(service, req)
        assert isinstance(plan, NormalizedExecutionPlan)
        applied = await read_applied(service, req)
        assert check_argument_shape(service._policy, plan.argv) == plan.argv[0]
        assert _spawn_tokens(plan, applied)[1:] == plan.argv[1:]

    @pytest.mark.asyncio
    async def test_executable_resolution_stage_parity(
        self, service: ShellService, read_applied: Any
    ) -> None:
        """REQ-005: the authorized binary the record reports is the binary the applied path spawns."""
        req = ShellRunRequest(
            argv=("git", "log"), cwd=str(service._policy.cwd_allowed_dirs[0])
        )
        plan = _record(service, req)
        assert isinstance(plan, NormalizedExecutionPlan)
        applied = await read_applied(service, req)
        assert _spawn_tokens(plan, applied)[0] == plan.executable

    @pytest.mark.asyncio
    async def test_cwd_validation_stage_parity(
        self, service: ShellService, read_applied: Any
    ) -> None:
        """REQ-002, REQ-007: the validated CWD the record reports is the CWD the applied path uses."""
        req = ShellRunRequest(
            argv=("git", "log"), cwd=str(service._policy.cwd_allowed_dirs[0])
        )
        plan = _record(service, req)
        assert isinstance(plan, NormalizedExecutionPlan)
        applied = await read_applied(service, req)
        assert applied.cwd == plan.cwd

    @pytest.mark.asyncio
    async def test_environment_key_policy_stage_parity(
        self, service: ShellService, read_applied: Any
    ) -> None:
        """REQ-009, AC-6: the record reports key names, and the applied path uses the same keys.

        The comparison is names only, so this file carries no value and cannot satisfy the parity by
        reading one.
        """
        req = ShellRunRequest(
            argv=("git", "log"),
            cwd=str(service._policy.cwd_allowed_dirs[0]),
            env={"HOME": "/home/agent"},
        )
        plan = _record(service, req)
        assert isinstance(plan, NormalizedExecutionPlan)
        applied = await read_applied(service, req)
        assert tuple(sorted(applied.env)) == plan.env_key_names

    @pytest.mark.asyncio
    async def test_limit_clamping_stage_parity(
        self, service: ShellService, read_applied: Any
    ) -> None:
        """REQ-002: the effective limits the record reports are the values the applied path applies.

        No assertion here claims enforceability: the parent observes only the exit result (UNK-01).
        """
        req = ShellRunRequest(
            argv=("git", "log"),
            cwd=str(service._policy.cwd_allowed_dirs[0]),
            timeout_sec=10,
            max_output_kb=64,
        )
        plan = _record(service, req)
        assert isinstance(plan, NormalizedExecutionPlan)
        applied = await read_applied(service, req)
        assert applied.timeout_sec == plan.effective_limits.timeout_sec
        assert applied.max_output_bytes == plan.effective_limits.max_output_kb * 1024

    @pytest.mark.asyncio
    async def test_sandbox_backend_stage_parity(
        self, service: ShellService, read_applied: Any
    ) -> None:
        """REQ-003: the backend the record reports is the backend the applied path wraps with.

        The rule that chooses between `firejail` and `none` belongs to the shellmcp005 Plan, so this
        case asserts the resolved value and needs no host binary.
        """
        req = ShellRunRequest(
            argv=("git", "log"), cwd=str(service._policy.cwd_allowed_dirs[0])
        )
        plan = _record(service, req)
        assert isinstance(plan, NormalizedExecutionPlan)
        applied = await read_applied(service, req)
        assert plan.sandbox_backend == service.sandbox_backend
        assert applied.spawn_argv[0] == plan.sandbox_backend
        assert _spawn_tokens(plan, applied) == (plan.executable, *plan.argv[1:])

    @pytest.mark.asyncio
    async def test_identity_stage_parity(
        self, service: ShellService, read_applied: Any
    ) -> None:
        """REQ-008: the identity the record reports is the identity the applied path applies."""
        req = ShellRunRequest(
            argv=("git", "log"), cwd=str(service._policy.cwd_allowed_dirs[0])
        )
        plan = _record(service, req)
        assert isinstance(plan, NormalizedExecutionPlan)
        applied = await read_applied(service, req)
        assert applied.identity == (plan.uid, plan.gid, tuple(plan.groups))


class TestDenialParity:
    """One refused request per stage: both paths report the same stage, code, and outcome (AC-2)."""

    def _assert_agreement(
        self, service: ShellService, req: ShellRunRequest, stage: str, reason: str
    ) -> None:
        """The refusal record and the reported exception agree on the stage, code, and outcome."""
        denial = _record(service, req)
        assert isinstance(denial, PlanDenial)
        # A denied request produces no plan, so the refusal record carries no plan field (AC-2).
        assert not (
            _PLAN_RECORD_FIELDS
            & {field.name for field in dataclasses.fields(PlanDenial)}
        )
        assert denial.stage == stage
        # The stage's reason code is what the registry maps to the reported code, so the record's code
        # and the code the reported exception resolves to are the same decision (REQ-004).
        assert denial.code == code_for_reason_code(reason)
        with pytest.raises((ShellAuthorizationError, ShellValidationError)) as exc:
            service._build_execution_plan(req)
        # The service reports the record's decision, so the message it reports is the message the
        # record carries: the service holds no decision of its own (REQ-003).
        assert str(exc.value) == str(denial.error)
        assert code_for_exception(exc.value) == denial.code
        assert denial.audit_outcome == "rejected"

    @pytest.mark.asyncio
    async def test_normalization_stage_denial_parity(
        self, service: ShellService
    ) -> None:
        """REQ-004, AC-2: an empty vector denies at the normalization stage on both paths."""
        self._assert_agreement(
            service, ShellRunRequest(argv=()), "normalization", REASON_VECTOR_INVALID
        )

    @pytest.mark.asyncio
    async def test_argument_contract_stage_denial_parity(
        self, service: ShellService
    ) -> None:
        """REQ-003, REQ-004, AC-2: an allowlisted command with no contract entry denies at that stage."""
        uncontracted = ShellService(
            dataclasses.replace(service._policy, allowed_commands=frozenset(["jq"]))
        )
        req = ShellRunRequest(
            argv=("jq", "."), cwd=str(uncontracted._policy.cwd_allowed_dirs[0])
        )
        self._assert_agreement(
            uncontracted, req, "argument_contract", REASON_CONTRACT_ENTRY_MISSING
        )

    @pytest.mark.asyncio
    async def test_executable_resolution_stage_denial_parity(
        self, service: ShellService
    ) -> None:
        """REQ-005, AC-2: a path operand outside the server search path denies at that stage."""
        self._assert_agreement(
            service,
            ShellRunRequest(
                argv=("/bin/git", "log"), cwd=str(service._policy.cwd_allowed_dirs[0])
            ),
            "executable_resolution",
            REASON_PATH_OUT_OF_BOUNDARY,
        )

    @pytest.mark.asyncio
    async def test_cwd_validation_stage_denial_parity(
        self, service: ShellService
    ) -> None:
        """REQ-007, AC-2: a CWD outside the authorized roots denies at the CWD stage on both paths."""
        self._assert_agreement(
            service,
            ShellRunRequest(argv=("git", "log"), cwd="/etc"),
            "cwd_validation",
            REASON_CWD_NOT_VALIDATED,
        )
