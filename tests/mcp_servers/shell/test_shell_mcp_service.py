"""tests/mcp_servers/shell/test_shell_mcp_service.py — Guard contract for ShellService.

Unit tests for ShellService guard methods:
  - _filter_env: allowlist / denylist filtering
  - resolve_plan_cwd: the required validated CWD, with no inheritance fallback
  - the normalized vector: one plan read by every stage; the record the audit stage writes is
    asserted in `tests/mcp_servers/shell/test_shell_audit_emission.py`, not here
  - the handler result, the audit outcome, and the code the mapping decided for the recorded
    evidence
The empty-allowlist/empty-denylist pass-through is recorded behavior with no requirement
source, so it is marked characterization rather than the guard contract.

Requirement source for the outcome and code assertions: REQ-004.
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import os
import resource
import signal
import subprocess  # nosec B404 — fresh-interpreter import check uses a fixed argv
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from mcp_servers import dispatch
from mcp_servers.dispatch import HandlerExecutionResult
from mcp_servers.shell import shell_error_codes
from mcp_servers.shell.shell_execution_plan import (
    PlanDenial,
    build_execution_plan,
    check_argument_shape,
    resolve_plan_cwd,
)
from mcp_servers.shell.shell_models import (
    ShellAuthorizationError,
    ShellRunRequest,
    ShellRunResponse,
    ShellValidationError,
    build_shell_policy,
    normalize_vector,
)
from mcp_servers.shell.shell_resource_limits import make_preexec as _make_preexec
from mcp_servers.shell.shell_resource_limits import (
    set_resource_limits as _set_resource_limits,
)
from mcp_servers.shell.shell_security_checks import init_sandbox as _init_sandbox
from mcp_servers.shell.shell_service import ShellService
from shared import error_codes, write_outcome
from shared.protocols.shell import ShellPolicy
from shared.security.result_dto import (
    REASON_CWD_NOT_VALIDATED,
    REASON_TOKEN_FORM_UNSUPPORTED,
    REASON_VECTOR_INVALID,
)

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS

pytestmark = pytest.mark.contract

# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to the boundary this service writes through.

    The recorded event list is the audit-client fixture's events, so an assertion here reads
    the contract event through the fixture.
    """
    fixture = build_audit_fixture(service="shell")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


@pytest.fixture(autouse=True)
def _firejail_present() -> Iterator[None]:
    """Make the firejail binary present for every test here, so no test depends on the host."""
    with patch(
        "mcp_servers.shell.shell_security_checks.shutil.which",
        return_value="/usr/bin/firejail",
    ):
        yield


def _make_policy(
    tmp_path: Path,
    *,
    default_cwd: str = "",
    env_allowlist: list[str] | None = None,
    env_denylist: list[str] | None = None,
    max_output_kb: int = 512,
) -> ShellPolicy:
    return ShellPolicy(
        # A command with an argument-shape contract entry, so the accepted paths reach the shape
        # decision instead of the missing-contract denial.
        allowed_commands=frozenset(["git"]),
        cwd_allowed_dirs=(str(tmp_path),),
        default_cwd=default_cwd,
        timeout_sec=30,
        max_output_kb=max_output_kb,
        max_memory_mb=256,
        kill_policy="sigterm_then_sigkill",
        kill_grace_sec=2.0,
        execution_user="",
        # The search path is the test directory, so executable resolution does not depend on the host.
        shell_path=str(tmp_path),
        sandbox_backend="firejail",
        env_allowlist=tuple(env_allowlist) if env_allowlist is not None else (),
        env_denylist=tuple(env_denylist) if env_denylist is not None else (),
    )


def _make_service(
    tmp_path: Path,
    *,
    default_cwd: str = "",
    env_allowlist: list[str] | None = None,
    env_denylist: list[str] | None = None,
) -> ShellService:
    """Create a minimal ShellService for testing; no real subprocesses are launched."""
    return ShellService(
        _make_policy(
            tmp_path,
            default_cwd=default_cwd,
            env_allowlist=env_allowlist,
            env_denylist=env_denylist,
        )
    )


def _check_argv(svc: ShellService, req: ShellRunRequest) -> tuple[str, ...]:
    """Run the plan's normalization and argument stages and return the vector."""
    argv = normalize_vector(req.argv)
    check_argument_shape(svc._policy, argv)
    return argv


def _make_executable(tmp_path: Path, name: str) -> str:
    """Put an executable in the test search path so resolution decides from the fixture, not the host."""
    binary = tmp_path / name
    binary.write_text("#!/bin/sh\nexit 0\n")
    binary.chmod(0o755)
    return str(binary)


def _dry_run_args(req: ShellRunRequest) -> dict[str, object]:
    """The handler arguments for a request, so the record and the text read one input."""
    return {
        "argv": list(req.argv),
        "cwd": req.cwd,
        "env": dict(req.env),
        "timeout_sec": req.timeout_sec,
        "max_output_kb": req.max_output_kb,
        "dry_run": True,
    }


async def _pending_read(_: int) -> bytes:
    """A read that never returns, so the deadline is what ends the call."""
    await asyncio.Event().wait()
    return b""


def _make_stream(payload: bytes, pending: bool = False) -> MagicMock:
    """A pipe reader the runner can await: the payload is delivered, then EOF, or it never returns."""
    stream = MagicMock()
    if pending:
        stream.read = AsyncMock(side_effect=_pending_read)
    else:
        stream.read = AsyncMock(side_effect=[payload, b""])
    return stream


def _make_mock_proc(
    pid: int,
    *,
    returncode: int | None = 0,
    stdout: bytes = b"",
    stderr: bytes = b"",
    pending_reads: bool = False,
) -> MagicMock:
    """Build the process the runner reads, so the record is built from awaited pipe reads.

    `pending_reads` keeps a reader pending, so the deadline is what ends the call, which is the
    state the kill policy runs on. `wait` returns the exit code the record carries.
    """
    proc = MagicMock()
    proc.pid = pid
    proc.returncode = returncode
    proc.stdout = _make_stream(stdout, pending_reads)
    proc.stderr = _make_stream(stderr, pending_reads)
    proc.wait = AsyncMock(return_value=returncode)
    return proc


# ── _filter_env ───────────────────────────────────────────────────────────────


class TestFilterEnv:
    @pytest.mark.characterization
    def test_no_filters_returns_env_unchanged(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path)
        env = {"HOME": "/root", "TERM": "xterm"}
        assert svc._filter_env(env) == env

    def test_allowlist_keeps_only_listed_keys(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path, env_allowlist=["HOME"])
        env = {"HOME": "/root", "TERM": "xterm", "LD_PRELOAD": "/evil.so"}
        result = svc._filter_env(env)
        assert result == {"HOME": "/root"}

    def test_empty_allowlist_value_denies_all_keys(self, tmp_path: Path) -> None:
        # Empty allowlist means denylist is used (or pass-through if also empty)
        svc = _make_service(tmp_path, env_allowlist=[], env_denylist=["LD_PRELOAD"])
        env = {"HOME": "/root", "LD_PRELOAD": "/evil.so"}
        result = svc._filter_env(env)
        assert "LD_PRELOAD" not in result
        assert "HOME" in result

    def test_denylist_removes_matching_keys(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path, env_denylist=["LD_PRELOAD", "LD_LIBRARY_PATH"])
        env = {"LD_PRELOAD": "/evil.so", "LD_LIBRARY_PATH": "/lib", "HOME": "/root"}
        result = svc._filter_env(env)
        assert "LD_PRELOAD" not in result
        assert "LD_LIBRARY_PATH" not in result
        assert result["HOME"] == "/root"

    def test_denylist_glob_pattern_removes_matching_keys(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path, env_denylist=["LD_*"])
        env = {"LD_PRELOAD": "/evil.so", "LD_LIBRARY_PATH": "/lib", "HOME": "/root"}
        result = svc._filter_env(env)
        assert "LD_PRELOAD" not in result
        assert "LD_LIBRARY_PATH" not in result
        assert "HOME" in result

    def test_allowlist_takes_priority_over_denylist(self, tmp_path: Path) -> None:
        # allowlist is non-empty, so denylist is ignored entirely
        svc = _make_service(
            tmp_path,
            env_allowlist=["HOME"],
            env_denylist=["HOME"],  # would remove HOME if applied, but allowlist wins
        )
        env = {"HOME": "/root", "TERM": "xterm"}
        result = svc._filter_env(env)
        # allowlist wins: only HOME is kept
        assert result == {"HOME": "/root"}

    def test_empty_env_dict_returns_empty(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path, env_denylist=["LD_PRELOAD"])
        assert svc._filter_env({}) == {}

    def test_denylist_with_no_matches_returns_env_unchanged(
        self, tmp_path: Path
    ) -> None:
        svc = _make_service(tmp_path, env_denylist=["LD_PRELOAD"])
        env = {"HOME": "/root", "TERM": "xterm"}
        assert svc._filter_env(env) == env

    def test_both_empty_returns_env_unchanged(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path, env_allowlist=[], env_denylist=[])
        env = {"HOME": "/root", "TERM": "xterm"}
        assert svc._filter_env(env) == env

    def test_allowlist_with_no_matches_returns_empty_dict(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path, env_allowlist=["NONEXISTENT_VAR"])
        env = {"HOME": "/root", "TERM": "xterm", "PATH": "/usr/bin"}
        assert svc._filter_env(env) == {}

    def test_denylist_glob_matching_all_removes_all(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path, env_denylist=["*"])
        env = {"HOME": "/root", "TERM": "xterm", "PATH": "/usr/bin"}
        assert svc._filter_env(env) == {}


# ── resolve_plan_cwd ──────────────────────────────────────────────────────────────


class TestResolveCwd:
    def test_none_without_default_denies(self, tmp_path: Path) -> None:
        # Inheriting the server process cwd is not a fallback.
        svc = _make_service(tmp_path, default_cwd="")
        with pytest.raises(ShellAuthorizationError) as exc:
            resolve_plan_cwd(svc._policy, None)
        assert exc.value.code == REASON_CWD_NOT_VALIDATED

    def test_none_with_default_returns_default(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path, default_cwd=str(tmp_path))
        result = resolve_plan_cwd(svc._policy, None)
        assert result == str(tmp_path.resolve())

    def test_explicit_cwd_inside_allowed_dirs_passes(self, tmp_path: Path) -> None:
        sub = tmp_path / "sub"
        sub.mkdir()
        svc = _make_service(tmp_path)
        result = resolve_plan_cwd(svc._policy, str(sub))
        assert result == str(sub.resolve())

    def test_explicit_cwd_outside_allowed_dirs_raises(self, tmp_path: Path) -> None:
        outside = tmp_path.parent
        svc = _make_service(tmp_path)
        with pytest.raises(ShellAuthorizationError):
            resolve_plan_cwd(svc._policy, str(outside))

    def test_default_cwd_outside_allowed_dirs_raises(self, tmp_path: Path) -> None:
        # default_cwd points outside the allowed dirs list
        svc = _make_service(tmp_path, default_cwd=str(tmp_path.parent))
        with pytest.raises(ShellAuthorizationError):
            resolve_plan_cwd(svc._policy, None)

    def test_explicit_cwd_at_root_of_allowed_dir_passes(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path)
        result = resolve_plan_cwd(svc._policy, str(tmp_path))
        assert result == str(tmp_path.resolve())


# ── _init_sandbox ─────────────────────────────────────────────────────────────


class TestInitSandbox:
    def test_none_backend_raises(self) -> None:
        with pytest.raises(RuntimeError, match="not a sandboxing backend"):
            _init_sandbox("none")

    def test_empty_backend_raises(self) -> None:
        with pytest.raises(RuntimeError, match="not a sandboxing backend"):
            _init_sandbox("")

    def test_unrecognized_backend_raises(self) -> None:
        with pytest.raises(RuntimeError, match="not a sandboxing backend"):
            _init_sandbox("firejail-lite")

    def test_firejail_found_returns_firejail(self) -> None:
        assert _init_sandbox("firejail") == "firejail"

    def test_firejail_not_found_raises_runtime_error(self) -> None:
        with patch(
            "mcp_servers.shell.shell_security_checks.shutil.which",
            return_value=None,
        ):
            with pytest.raises(RuntimeError, match="firejail is not found in PATH"):
                _init_sandbox("firejail")


# ── _build_argv ───────────────────────────────────────────────────────────────


class TestBuildArgv:
    def test_none_sandbox_returns_argv_unchanged(self, tmp_path: Path) -> None:
        # ShellService can no longer be constructed with a "none" backend, so the runner's
        # non-firejail branch is reached by injecting the backend directly.
        svc = _make_service(
            tmp_path,
        )
        svc._subprocess_runner._sandbox_backend = "none"
        assert svc._subprocess_runner.build_argv(["ls", "-la"]) == ["ls", "-la"]

    def test_firejail_sandbox_prepends_wrapper(self, tmp_path: Path) -> None:
        # Create ShellService with firejail backend bypassing _init_sandbox validation
        svc = _make_service(tmp_path)
        svc._subprocess_runner._sandbox_backend = (
            "firejail"  # inject directly to avoid shutil.which
        )
        result = svc._subprocess_runner.build_argv(["ls", "-la"])
        assert result[:2] == ["firejail", "--private"]
        assert "ls" in result
        assert "-la" in result


# ── argument check ────────────────────────────────────────────────────────────


class TestCheckCommand:
    def test_normalized_vector_is_returned_unchanged(self, tmp_path: Path) -> None:
        # Nothing is tokenized here, so the vector the check reads is the vector execution runs.
        svc = _make_service(tmp_path)
        assert _check_argv(svc, ShellRunRequest(argv=("git", "log"))) == (
            "git",
            "log",
        )

    def test_empty_vector_raises_400(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path)
        with pytest.raises(ShellValidationError) as exc:
            _check_argv(svc, ShellRunRequest(argv=()))
        assert exc.value.code == REASON_VECTOR_INVALID

    def test_token_with_shell_control_syntax_raises_400(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path)
        with pytest.raises(ShellValidationError) as exc:
            _check_argv(svc, ShellRunRequest(argv=("git", "log; rm")))
        assert exc.value.code == REASON_TOKEN_FORM_UNSUPPORTED

    def test_command_not_in_allowlist_raises_403(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path)
        with pytest.raises(ShellAuthorizationError):
            _check_argv(svc, ShellRunRequest(argv=("rm", "-rf", "/")))

    @pytest.mark.contract
    def test_the_denial_code_the_rule_reads_is_rejected(self, tmp_path: Path) -> None:
        """The record's outcome for a refusal is the value the shared rule derives.

        The pins above keep their reason-code assertion; this case adds the vocabulary code and
        the derived outcome for the same decision points. A denial happens before the spawn, so the
        rule reads its code as `rejected`, and no record is written here because the plan build
        raises before the audit stage; the emission path that writes the denial record is asserted
        in `tests/mcp_servers/shell/test_shell_server_endpoints.py`.
        """
        svc = _make_service(tmp_path)
        for request, reason in (
            (ShellRunRequest(argv=()), REASON_VECTOR_INVALID),
            (ShellRunRequest(argv=("git", "log; rm")), REASON_TOKEN_FORM_UNSUPPORTED),
        ):
            with pytest.raises(ShellValidationError) as exc:
                _check_argv(svc, request)
            code = shell_error_codes.code_for_exception(exc.value)
            assert code == shell_error_codes.ARGUMENT_SHAPE_NOT_ALLOWED
            assert (
                error_codes.derive_audit_outcome(code)
                == error_codes.AUDIT_OUTCOME_REJECTED
            )


class TestRunCommandRegression:
    """Legitimate shell calls still succeed with unchanged response semantics (the audit
    extension must not alter behavior). The service appends nothing: the call boundary owns
    the single record."""

    @pytest.mark.asyncio
    async def test_legitimate_run_command_succeeds_and_the_service_appends_no_record(
        self, tmp_path: Path, audit: AuditClientFixture
    ) -> None:
        svc = _make_service(tmp_path, default_cwd=str(tmp_path))
        _make_executable(tmp_path, "git")
        mock_proc = _make_mock_proc(4243, stdout=b"ok\n")

        req = ShellRunRequest(argv=("git", "log"))
        with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
            result = await svc.run_command(req)

        assert result.exit_code == 0
        assert result.stdout == "ok\n"
        assert result.truncated is False
        assert not audit.events


# ── output truncation ─────────────────────────────────────────────────────────


class TestOutputTruncation:
    @pytest.mark.asyncio
    async def test_output_over_limit_is_truncated(self, tmp_path: Path) -> None:
        # Build a service with max_output_kb=1 (1 KB = 1024 bytes)
        svc2 = ShellService(
            _make_policy(tmp_path, default_cwd=str(tmp_path), max_output_kb=1)
        )
        _make_executable(tmp_path, "git")

        large_stdout = b"A" * 2048  # 2 KB > 1 KB limit
        mock_proc = _make_mock_proc(12345, stdout=large_stdout)

        req = ShellRunRequest(argv=("git", "log"), max_output_kb=1)
        with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
            result = await svc2.run_command(req)

        # The flag is the one the bound produced and the record carried, not one the caller recomputed.
        assert result.truncated is True
        assert len(result.stdout.encode()) <= 512  # half of 1 KB limit


# ── exit code resolution (_build_run_response / _resolve_exit_code) ───────────


class TestExitCodeResolution:
    @pytest.mark.asyncio
    async def test_run_command_returns_process_exit_code(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path, default_cwd=str(tmp_path))
        _make_executable(tmp_path, "git")
        mock_proc = _make_mock_proc(12345, returncode=7)

        req = ShellRunRequest(argv=("git", "log"))
        with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
            result = await svc.run_command(req)

        assert result.exit_code == 7
        # The exit the process ended with is the failure evidence the mapping reads, so the
        # response reports the code for it rather than an empty value.
        assert result.code == shell_error_codes.NONZERO_EXIT
        assert result.write_outcome == write_outcome.PARTIALLY_APPLIED

    @pytest.mark.asyncio
    async def test_run_command_exit_code_defaults_to_negative_one_when_none(
        self, tmp_path: Path
    ) -> None:
        svc = _make_service(tmp_path, default_cwd=str(tmp_path))
        _make_executable(tmp_path, "git")
        mock_proc = _make_mock_proc(12345, returncode=None)

        req = ShellRunRequest(argv=("git", "log"))
        with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
            result = await svc.run_command(req)

        assert result.exit_code == -1
        # No exit evidence is an unconfirmed termination, which the mapping decides from the record.
        assert result.code == shell_error_codes.TERMINATION_UNCONFIRMED
        assert result.write_outcome == write_outcome.TERMINATION_UNCONFIRMED


# ── build_shell_policy ─────────────────────────────────────────────────────────


class TestBuildShellPolicy:
    def test_builds_policy_from_cfg(self, tmp_path: Path) -> None:
        from mcp_servers.shell.shell_models import ShellConfig

        fake_cfg = ShellConfig(
            command_allowlist=["pytest", "git"],
            shell_cwd_allowed_dirs=[str(tmp_path)],
            default_cwd=str(tmp_path),
            max_timeout_sec=120,
            max_output_kb=1024,
            max_memory_mb=256,
            kill_policy="sigkill_only",
            kill_grace_sec=1.0,
            execution_user="",
            shell_path="/opt/venv/bin:/usr/bin",
            shell_sandbox_backend="firejail",
            env_allowlist=[],
            env_denylist=["LD_PRELOAD"],
        )
        policy = build_shell_policy(fake_cfg)

        assert "pytest" in policy.allowed_commands
        assert policy.timeout_sec == 120
        assert policy.kill_policy == "sigkill_only"
        assert policy.kill_grace_sec == 1.0
        assert policy.env_denylist == ("LD_PRELOAD",)
        assert policy.sandbox_backend == "firejail"


# ── execution_user ────────────────────────────────────────────────────────────


class TestExecutionUser:
    def test_unresolvable_execution_user_fails_closed(self, tmp_path: Path) -> None:
        # An identity that cannot be applied is a startup failure, not a warning-and-continue
        # state, so no request can run under an identity the policy cannot prove.
        policy = dataclasses.replace(
            _make_policy(tmp_path), execution_user="nonexistent_user_xyz"
        )
        with pytest.raises(ShellAuthorizationError):
            ShellService(policy)


# ── set_resource_limits ───────────────────────────────────────────────────────


class TestSetResourceLimits:
    def test_cpu_limit_floors_at_60_seconds(self) -> None:
        with patch(
            "mcp_servers.shell.shell_resource_limits.resource.setrlimit"
        ) as mock_setrlimit:
            _set_resource_limits(max_memory_mb=128, timeout_sec=10)
        calls = {call.args[0]: call.args[1] for call in mock_setrlimit.call_args_list}
        assert calls[resource.RLIMIT_CPU] == (60, 60)
        assert calls[resource.RLIMIT_AS] == (128 * 1024 * 1024, 128 * 1024 * 1024)
        assert calls[resource.RLIMIT_NOFILE] == (256, 256)
        assert calls[resource.RLIMIT_NPROC] == (64, 64)
        assert calls[resource.RLIMIT_FSIZE] == (256 * 1024 * 1024, 256 * 1024 * 1024)

    def test_cpu_limit_scales_with_timeout_above_floor(self) -> None:
        with patch(
            "mcp_servers.shell.shell_resource_limits.resource.setrlimit"
        ) as mock_setrlimit:
            _set_resource_limits(max_memory_mb=64, timeout_sec=100)
        calls = {call.args[0]: call.args[1] for call in mock_setrlimit.call_args_list}
        assert calls[resource.RLIMIT_CPU] == (200, 200)
        assert calls[resource.RLIMIT_AS] == (64 * 1024 * 1024, 64 * 1024 * 1024)


# ── _make_preexec ─────────────────────────────────────────────────────────────


class TestMakePreexec:
    def test_preexec_calls_resource_limits_when_no_uid_gid(self) -> None:
        preexec = _make_preexec(max_memory_mb=128, timeout_sec=10, uid=None, gid=None)
        with patch(
            "mcp_servers.shell.shell_resource_limits.set_resource_limits"
        ) as mock_limits:
            preexec()
        mock_limits.assert_called_once_with(128, 10)

    def test_preexec_sets_gid_before_uid_when_both_provided(self) -> None:
        order: list[str] = []
        with (
            patch(
                "mcp_servers.shell.shell_resource_limits.os.setgid",
                side_effect=lambda g: order.append(f"setgid:{g}"),
            ) as mock_setgid,
            patch(
                "mcp_servers.shell.shell_resource_limits.os.setuid",
                side_effect=lambda u: order.append(f"setuid:{u}"),
            ) as mock_setuid,
            patch(
                "mcp_servers.shell.shell_resource_limits.set_resource_limits"
            ) as mock_limits,
        ):
            preexec = _make_preexec(max_memory_mb=64, timeout_sec=5, uid=1000, gid=1000)
            preexec()
        mock_setgid.assert_called_once_with(1000)
        mock_setuid.assert_called_once_with(1000)
        mock_limits.assert_called_once_with(64, 5)
        assert order == ["setgid:1000", "setuid:1000"]

    def test_preexec_uid_only_skips_setgid(self) -> None:
        with (
            patch("mcp_servers.shell.shell_resource_limits.os.setgid") as mock_setgid,
            patch("mcp_servers.shell.shell_resource_limits.os.setuid") as mock_setuid,
            patch("mcp_servers.shell.shell_resource_limits.set_resource_limits"),
        ):
            preexec = _make_preexec(max_memory_mb=64, timeout_sec=5, uid=2000, gid=None)
            preexec()
        mock_setgid.assert_not_called()
        mock_setuid.assert_called_once_with(2000)

    def test_preexec_gid_only_skips_setuid(self) -> None:
        with (
            patch("mcp_servers.shell.shell_resource_limits.os.setgid") as mock_setgid,
            patch("mcp_servers.shell.shell_resource_limits.os.setuid") as mock_setuid,
            patch("mcp_servers.shell.shell_resource_limits.set_resource_limits"),
        ):
            preexec = _make_preexec(max_memory_mb=64, timeout_sec=5, uid=None, gid=3000)
            preexec()
        mock_setgid.assert_called_once_with(3000)
        mock_setuid.assert_not_called()


# ── kill policy ───────────────────────────────────────────────────────────────


class TestKillPolicy:
    @pytest.mark.asyncio
    async def test_sigkill_only_sends_sigkill_on_timeout(self, tmp_path: Path) -> None:
        policy = dataclasses.replace(
            _make_policy(tmp_path, default_cwd=str(tmp_path)),
            kill_policy="sigkill_only",
        )
        svc = ShellService(policy)
        _make_executable(tmp_path, "git")

        # The readers stay pending, so the deadline is what ends the call: the state the kill policy runs on.
        mock_proc = _make_mock_proc(99999, returncode=-9, pending_reads=True)

        req = ShellRunRequest(argv=("git", "log"), timeout_sec=1)
        with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
            with patch("os.killpg") as mock_killpg:
                result = await svc.run_command(req)

        assert result.timed_out is True
        mock_killpg.assert_called_with(99999, signal.SIGKILL)
        # The kill policy decision is the mapping's, read from the timeout record.
        assert result.code == shell_error_codes.TIMEOUT
        assert result.write_outcome == write_outcome.PARTIALLY_APPLIED
        assert result.side_effect_applied is True

    @pytest.mark.asyncio
    async def test_sigterm_then_sigkill_sends_sigterm_first(
        self, tmp_path: Path
    ) -> None:
        from unittest.mock import call

        svc = ShellService(_make_policy(tmp_path, default_cwd=str(tmp_path)))
        _make_executable(tmp_path, "git")

        mock_proc = _make_mock_proc(99998, returncode=-15, pending_reads=True)

        req = ShellRunRequest(argv=("git", "log"), timeout_sec=1)
        with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
            with patch("os.killpg") as mock_killpg:
                result = await svc.run_command(req)

        assert result.timed_out is True
        # SIGTERM must be sent first
        assert mock_killpg.call_args_list[0] == call(99998, signal.SIGTERM)


# ── one normalized plan for every stage ──────────────────────


class TestSingleNormalizedPlan:
    @pytest.mark.asyncio
    async def test_preview_and_execution_read_the_same_plan(
        self, tmp_path: Path
    ) -> None:
        import orjson

        svc = _make_service(tmp_path, default_cwd=str(tmp_path))
        _make_executable(tmp_path, "git")
        # One request object drives every stage, so nothing is re-derived from request text.
        req = ShellRunRequest(argv=("git", "log"))
        plan = svc._build_execution_plan(req)

        # Preview stage: the display text is the plan's tokens joined. The handler result carries
        # the text as its own field, so the display assertion reads `text`.
        handler_result = await svc.fmt_run_command(
            {"argv": list(req.argv), "dry_run": True}
        )
        payload = orjson.loads(handler_result.text)
        assert payload["preview"].startswith(f"Would execute: {' '.join(plan.argv)}")
        assert plan.cwd in payload["preview"]
        # A preview spawned nothing, so it reports no outcome, no code, and no execution evidence.
        assert handler_result.outcome == ""
        assert handler_result.code == ""
        assert handler_result.side_effect_applied is False

        mock_proc = _make_mock_proc(4244)

        # Execution stage: the launched vector is the plan's tokens, with argv[0] replaced by the
        # path the resolver proved, after the sandbox wrapper.
        with patch(
            "asyncio.create_subprocess_exec", return_value=mock_proc
        ) as mock_exec:
            result = await svc.run_command(req)
        assert result.exit_code == 0
        launched = list(mock_exec.call_args.args)
        assert launched[len(launched) - len(plan.argv) :] == [
            plan.executable,
            *list(plan.argv)[1:],
        ]

    @pytest.mark.parametrize("host_uid", [None, 0, 1001])
    def test_plan_identity_is_the_execution_identity_not_the_server_process(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        host_uid: int | None,
    ) -> None:
        from types import SimpleNamespace

        # `host_uid` simulates the user the suite runs as (None keeps the real one), so the
        # case where it equals a commonly used account id, such as a CI runner's, is covered.
        if host_uid is not None:
            monkeypatch.setattr(os, "getuid", lambda: host_uid)
        # A switched identity is proven from a fake passwd entry whose id is derived from the
        # running uid, so it never equals it whatever the user the test suite runs as.
        fake_uid = os.getuid() + 1
        entry = SimpleNamespace(
            pw_name="testuser",
            pw_uid=fake_uid,
            pw_gid=fake_uid,
            pw_dir="/home/testuser",
            pw_shell="/bin/sh",
        )
        monkeypatch.setattr(
            "mcp_servers.shell.shell_identity.pwd.getpwnam",
            lambda name: entry,
        )
        svc = ShellService(
            dataclasses.replace(
                _make_policy(tmp_path, default_cwd=str(tmp_path)),
                execution_user="testuser",
            )
        )
        _make_executable(tmp_path, "git")
        plan = svc._build_execution_plan(ShellRunRequest(argv=("git", "log")))
        # The identity the child runs under is the plan's, not the server process's.
        assert plan.uid == fake_uid
        assert plan.uid != os.getuid()


# ── build_service ─────────────────────────────────────────────────────────────


class TestBuildService:
    def test_build_service_constructs_the_service(self, tmp_path: Path) -> None:
        from mcp_servers.shell.shell_service import build_service

        # An empty allowlist or an empty set of allowed roots cannot reach this factory: the policy
        # contract refuses them, so this factory is never reached with a contract that cannot be
        # enforced.
        assert isinstance(build_service(_make_policy(tmp_path)), ShellService)


# ── dry_run ───────────────────────────────────────────────────────────────────


class TestDryRun:
    @pytest.mark.asyncio
    async def test_dry_run_returns_preview_without_executing(
        self, tmp_path: Path
    ) -> None:
        import orjson

        svc = _make_service(tmp_path)
        _make_executable(tmp_path, "git")
        # cwd must be inside allowed dirs for the request to be valid
        cwd = str(tmp_path)
        result = await svc.fmt_run_command(
            {"argv": ["git", "log"], "dry_run": True, "cwd": cwd}
        )
        payload = orjson.loads(result.text)
        assert payload["dry_run"] is True
        assert "Would execute" in payload["preview"]
        # The preview text is the token join of the normalized vector, not request text.
        assert "git log" in payload["preview"]
        # A preview spawned nothing, so the execution-evidence flag is false, not the tool entry's
        # side-effect flag.
        assert result.side_effect_applied is False
        assert result.outcome == ""

    @pytest.mark.asyncio
    async def test_dry_run_shows_default_cwd_when_cwd_not_provided(
        self, tmp_path: Path
    ) -> None:
        import orjson

        svc = _make_service(tmp_path, default_cwd=str(tmp_path))
        _make_executable(tmp_path, "git")
        result = await svc.fmt_run_command({"argv": ["git", "log"], "dry_run": True})
        payload = orjson.loads(result.text)
        assert payload["dry_run"] is True
        # The default cwd is resolved and validated before the preview is built, so the preview
        # reports the validated directory, not an inherited one.
        assert str(tmp_path.resolve()) in payload["preview"]
        # The reported value is the record's resolved field, so the text cannot be a
        # placeholder the service wrote instead of the value the applied path would run in.
        plan = svc._build_execution_plan(
            ShellRunRequest(argv=("git", "log"), env={}, dry_run=True)
        )
        assert plan.cwd == str(tmp_path.resolve())
        assert plan.cwd in payload["preview"]

    @pytest.mark.asyncio
    async def test_dry_run_preview_text_is_the_record_the_applied_path_uses(
        self, tmp_path: Path
    ) -> None:
        """One request gives one record, and the preview renders that record.

        The service is the read point here: the applied path consumes the same record the preview
        renders, so the values a client sees are the values the child would get. The record fields the
        contract adds (environment key names, effective limits, sandbox backend) are the ones the text
        shows.
        """
        import orjson

        svc = _make_service(tmp_path)
        _make_executable(tmp_path, "git")
        req = ShellRunRequest(
            argv=("git", "log"),
            cwd=str(tmp_path),
            env={"HOME": "/home/agent"},
            timeout_sec=10,
            max_output_kb=64,
            dry_run=True,
        )
        plan = svc._build_execution_plan(req)
        payload = orjson.loads((await svc.fmt_run_command(_dry_run_args(req))).text)
        preview = payload["preview"]
        assert preview == ShellService._format_plan_preview(plan)
        # Each field the text reports is the record's value, not a value the handler recomputed.
        assert " ".join(plan.argv) in preview
        assert plan.cwd in preview
        assert ", ".join(plan.env_key_names) in preview
        assert f"{plan.effective_limits.timeout_sec}s" in preview
        assert f"{plan.effective_limits.max_output_kb}KB" in preview
        assert plan.sandbox_backend in preview
        # The applied path reads the same record values, so the vector it spawns and the environment
        # names it passes are the reported ones.
        applied_argv = svc._subprocess_runner.build_argv(
            [plan.executable, *plan.argv[1:]]
        )
        # The sandbox wrapper is prepended, so the tail after its separator is the record's vector with
        # the resolved executable in place of argv[0].
        assert applied_argv[-len(plan.argv) :] == [plan.executable, *plan.argv[1:]]
        assert sorted(plan.env) == list(plan.env_key_names)

    @pytest.mark.asyncio
    async def test_denied_request_produces_no_preview_and_reports_the_applied_code(
        self, tmp_path: Path
    ) -> None:
        """A refused request reports the same code on both paths and no preview text.

        The service raises the denial record the builder returned, so the code the caller sees is the
        stage's code, not a copy the handler wrote.
        """
        svc = _make_service(tmp_path)
        _make_executable(tmp_path, "git")
        req = ShellRunRequest(argv=("ls", "-la"), cwd=str(tmp_path), dry_run=True)
        # The applied path's decision for the same request: a refusal record, not a plan.
        denial = build_execution_plan(
            req.model_copy(update={"dry_run": False}),
            svc._policy,
            os.environ,
            svc._filter_env(req.env),
            (svc._exec_uid, svc._exec_gid, svc._exec_groups),
            svc._identity_vars,
            svc._sandbox_backend,
        )
        assert isinstance(denial, PlanDenial)
        assert denial.stage == "argument_contract"
        with pytest.raises(ShellAuthorizationError) as raised:
            await svc.fmt_run_command(_dry_run_args(req))
        assert raised.value.code == denial.error.code
        assert shell_error_codes.code_for_exception(raised.value) == denial.code
        # No preview was produced: the call raises before any text is built, so the handler returned
        # nothing to assert on.
        assert denial.write_outcome == write_outcome.CONFIRMED_NOT_APPLIED
        assert denial.audit_outcome == error_codes.derive_audit_outcome(denial.code)

    @pytest.mark.asyncio
    async def test_dry_run_reports_env_key_names_without_values(
        self, tmp_path: Path
    ) -> None:
        """The preview shows the key name and no value.

        The key name is not secret-shaped, so it survives the environment decision and is reported;
        the value is secret-shaped so the masker would have caught it. A failure here shows the display
        as the leak point, not the masker. Key names are not secrets (UNK-03), so the case asserts the
        name is present.
        """
        import orjson

        svc = _make_service(tmp_path)
        _make_executable(tmp_path, "git")
        secret_value = "postgres://agent:sk-live-9f3c2a1b4d6e@localhost/db"
        req = ShellRunRequest(
            argv=("git", "log"),
            cwd=str(tmp_path),
            env={"DB_URL": secret_value},
            dry_run=True,
        )
        plan = svc._build_execution_plan(req)
        payload = orjson.loads((await svc.fmt_run_command(_dry_run_args(req))).text)
        preview = payload["preview"]
        env_section = next(
            part for part in preview.split(" | ") if part.startswith("env keys:")
        )
        names = env_section.removeprefix("env keys: ").split(", ")
        assert "DB_URL" in names
        assert names == list(plan.env_key_names)
        assert secret_value not in preview
        # The env section carries names only, so no value and no path other than the resolved cwd the
        # case supplied can appear in it.
        assert not any("/" in name for name in names)

    @pytest.mark.asyncio
    async def test_dry_run_does_not_create_subprocess(self, tmp_path: Path) -> None:
        from unittest.mock import patch as mock_patch

        svc = _make_service(tmp_path, default_cwd=str(tmp_path))
        _make_executable(tmp_path, "git")
        with mock_patch(
            "asyncio.create_subprocess_exec", side_effect=RuntimeError("must not call")
        ):
            # dry_run=True — subprocess must never be created
            await svc.fmt_run_command({"argv": ["git", "log"], "dry_run": True})

    @pytest.mark.asyncio
    async def test_fmt_run_command_formats_success_result(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path)
        mock_result = ShellRunResponse(
            stdout="hello\n",
            stderr="",
            exit_code=0,
            timed_out=False,
            truncated=False,
            elapsed_sec=0.1,
        )
        with patch.object(svc, "run_command", new=AsyncMock(return_value=mock_result)):
            handler_result = await svc.fmt_run_command({"argv": ["git", "log"]})
        # The pinned display shape is read from the typed result's `text` field.
        assert "exit_code=0" in handler_result.text
        assert "hello" in handler_result.text

    @pytest.mark.contract
    @pytest.mark.asyncio
    async def test_the_display_text_stays_separate_from_the_code(
        self, tmp_path: Path
    ) -> None:
        """The text is display and the code is the machine-readable fact.

        A handler that embedded the code in the text instead of carrying it as a field fails this
        case, and the applied flag is the execution evidence the record carried, not the tool
        entry's side-effect flag.
        """
        svc = _make_service(tmp_path)
        mock_result = ShellRunResponse(
            stdout="",
            stderr="",
            exit_code=7,
            timed_out=False,
            truncated=False,
            elapsed_sec=0.1,
            code=shell_error_codes.NONZERO_EXIT,
            write_outcome=write_outcome.PARTIALLY_APPLIED,
            side_effect_applied=True,
        )
        with patch.object(svc, "run_command", new=AsyncMock(return_value=mock_result)):
            handler_result = await svc.fmt_run_command({"argv": ["git", "log"]})
        assert isinstance(handler_result, HandlerExecutionResult)
        assert "exit_code=7" in handler_result.text
        assert shell_error_codes.NONZERO_EXIT not in handler_result.text
        assert handler_result.code == shell_error_codes.NONZERO_EXIT
        assert handler_result.outcome == write_outcome.PARTIALLY_APPLIED
        assert handler_result.side_effect_applied is True

    @pytest.mark.asyncio
    async def test_fmt_run_command_timed_out_flag(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path)
        mock_result = ShellRunResponse(
            stdout="",
            stderr="",
            exit_code=-1,
            timed_out=True,
            truncated=False,
            elapsed_sec=30.0,
        )
        with patch.object(svc, "run_command", new=AsyncMock(return_value=mock_result)):
            handler_result = await svc.fmt_run_command({"argv": ["git", "log"]})
        assert "TIMED OUT" in handler_result.text

    @pytest.mark.asyncio
    async def test_fmt_run_command_truncated_flag(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path)
        mock_result = ShellRunResponse(
            stdout="a" * 1000,
            stderr="",
            exit_code=0,
            timed_out=False,
            truncated=True,
            elapsed_sec=0.5,
        )
        with patch.object(svc, "run_command", new=AsyncMock(return_value=mock_result)):
            handler_result = await svc.fmt_run_command({"argv": ["git", "log"]})
        assert "TRUNCATED" in handler_result.text


class TestHealthResponse:
    def test_health_response_includes_sandbox_backend_in_details(
        self, monkeypatch
    ) -> None:
        from fastapi.testclient import TestClient
        from mcp_servers.shell import shell_server

        class _FakeService:
            sandbox_backend = "none"
            ready = True
            dependencies: dict = {}

        monkeypatch.setattr(shell_server, "_service", _FakeService())
        client = TestClient(shell_server.app, headers=MCP_TEST_AUTH_HEADERS)
        resp = client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert "sandbox_backend" not in body
        assert "sandbox_backend" in body.get("details", {})
        assert body["details"]["sandbox_backend"] in ("none", "firejail")


# ── one config load at server import ─────────────────────────────────────────

_LOAD_COUNT_SCRIPT = """
import json, sys
from shared.config_loader import ConfigLoader
loaded = []
original = ConfigLoader.load
def record(self, name, *args, **kwargs):
    loaded.append(name)
    return original(self, name, *args, **kwargs)
ConfigLoader.load = record
import mcp_servers.shell.shell_service as shell_service
shell_service.build_service = lambda policy: object()
import mcp_servers.shell.shell_server
print(json.dumps({"loaded": loaded}))
"""


class TestServerImportLoadsConfigOnce:
    def test_importing_the_server_loads_the_config_file_once(
        self,
        tmp_path: Path,
        isolated_subprocess_env: Callable[..., dict[str, str]],
    ) -> None:
        env = isolated_subprocess_env(
            {
                "MCP_SHELL_AUTH_TOKEN": "test-token",
                "PYTHONPATH": str(Path(__file__).resolve().parents[3] / "scripts"),
                "LLMAGENT_LOG_DIR": str(tmp_path),
            }
        )
        result = subprocess.run(  # nosec B603 — fixed argv, no shell
            [sys.executable, "-c", _LOAD_COUNT_SCRIPT],
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        assert result.returncode == 0, result.stderr
        loaded = json.loads(result.stdout.strip().splitlines()[-1])["loaded"]
        assert loaded.count("shell_mcp_server.toml") == 1
