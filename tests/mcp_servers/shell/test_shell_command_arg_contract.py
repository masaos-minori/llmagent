"""tests/mcp_servers/shell/test_shell_command_arg_contract.py

Unit tests for the per-command argument-shape contract enforced by
``check_argument_shape()``.

Code-execution (``python -c``) and mutating-git (``git push``, ``git branch -D``)
forms are rejected; read-only git and static-analysis shapes are accepted;
unrecognized shapes fail closed, and a command with no contract entry is denied.
Requests carry ``argv`` only, because ``command`` no longer exists.
No subprocess is launched: rejections fire on
the exception raised by the argument check before ``run_command`` builds the
subprocess argv.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterable, Iterator
from pathlib import Path
from unittest.mock import patch

import pytest
from mcp_servers.shell.shell_execution_plan import check_argument_shape
from mcp_servers.shell.shell_models import (
    ShellAuthorizationError,
    ShellRunRequest,
    normalize_vector,
)
from mcp_servers.shell.shell_service import ShellService
from shared.security.result_dto import REASON_CONTRACT_ENTRY_MISSING

from tests.mcp_servers.shell.test_shell_mcp_service import _make_policy


@pytest.fixture(autouse=True)
def _firejail_present() -> Iterator[None]:
    """Make the firejail binary present so ShellService construction succeeds."""
    with patch(
        "mcp_servers.shell.shell_security_checks.shutil.which",
        return_value="/usr/bin/firejail",
    ):
        yield


def _contract_service(tmp_path: Path, commands: Iterable[str]) -> ShellService:
    """Build a ``ShellService`` whose allowlist is exactly ``commands``.

    Reuses ``_make_policy`` from the sibling module and swaps only
    ``allowed_commands`` via ``dataclasses.replace`` (``ShellPolicy`` is frozen).
    """
    policy = dataclasses.replace(
        _make_policy(tmp_path), allowed_commands=frozenset(commands)
    )
    return ShellService(policy)


def _req(argv: list[str]) -> ShellRunRequest:
    """Build a request from the normalized vector only."""
    return ShellRunRequest(argv=tuple(argv))


def _check_argv(svc: ShellService, req: ShellRunRequest) -> tuple[str, ...]:
    """Run the plan's normalization and argument stages and return the vector."""
    argv = normalize_vector(req.argv)
    check_argument_shape(svc._policy, argv)
    return argv


# ── rejections: code execution ─────────────────────────────────────


class TestInterpreterCodeExecutionRejected:
    def test_python_c_rejected(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["python", "python3", "git", "ruff", "mypy"])
        # The operand is a plain token so the shape decision is reached: an operand carrying shell
        # control syntax is denied earlier, at normalization.
        with pytest.raises(ShellAuthorizationError):
            _check_argv(svc, _req(["python", "-c", "print"]))

    def test_python3_c_rejected(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["python", "python3", "git", "ruff", "mypy"])
        with pytest.raises(ShellAuthorizationError):
            _check_argv(svc, _req(["python3", "-c", "import os"]))

    def test_python_module_flag_rejected(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["python", "python3"])
        with pytest.raises(ShellAuthorizationError):
            _check_argv(svc, _req(["python", "-m", "pip", "install", "x"]))


# ── rejections: mutating git ───────────────────────────────────────


class TestMutatingGitRejected:
    def test_git_branch_delete_rejected(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["git"])
        with pytest.raises(ShellAuthorizationError):
            _check_argv(svc, _req(["git", "branch", "-D", "feature"]))

    def test_git_push_rejected(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["git"])
        with pytest.raises(ShellAuthorizationError):
            _check_argv(svc, _req(["git", "push"]))

    def test_git_reset_hard_rejected(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["git"])
        with pytest.raises(ShellAuthorizationError):
            _check_argv(svc, _req(["git", "reset", "--hard"]))


# ── acceptances: read-only git and static analysis ─────────────────


class TestSafeFormsAccepted:
    def test_git_log_accepted(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["git"])
        assert _check_argv(svc, _req(["git", "log"])) == ("git", "log")

    def test_git_status_accepted(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["git"])
        assert _check_argv(svc, _req(["git", "status"])) == ("git", "status")

    def test_git_push_dry_run_accepted(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["git"])
        assert _check_argv(svc, _req(["git", "push", "--dry-run", "origin"])) == (
            "git",
            "push",
            "--dry-run",
            "origin",
        )

    def test_git_branch_create_accepted(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["git"])
        assert _check_argv(svc, _req(["git", "branch", "feature"])) == (
            "git",
            "branch",
            "feature",
        )

    def test_ruff_check_accepted(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["ruff"])
        assert _check_argv(svc, _req(["ruff", "check", "."])) == (
            "ruff",
            "check",
            ".",
        )

    def test_mypy_path_accepted(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["mypy"])
        assert _check_argv(svc, _req(["mypy", "path"])) == ("mypy", "path")


# ── fail closed: unrecognized shapes ───────────────────────────────


class TestFailClosed:
    def test_unknown_subcommand_rejected(self, tmp_path: Path) -> None:
        # deny-by-default: an unknown git subcommand must not pass through.
        svc = _contract_service(tmp_path, ["git"])
        with pytest.raises(ShellAuthorizationError):
            _check_argv(svc, _req(["git", "foo", "bar"]))

    def test_unknown_flag_rejected(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["git"])
        with pytest.raises(ShellAuthorizationError):
            _check_argv(svc, _req(["git", "--unknown-flag"]))

    def test_unknown_flag_for_ruff_rejected(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["ruff"])
        with pytest.raises(ShellAuthorizationError):
            _check_argv(svc, _req(["ruff", "--bad-flag", "."]))

    def test_pytest_denied_by_default(self, tmp_path: Path) -> None:
        # pytest imports and runs repository code; shipped default fails closed.
        svc = _contract_service(tmp_path, ["pytest"])
        with pytest.raises(ShellAuthorizationError):
            _check_argv(svc, _req(["pytest", "tests/", "-q"]))


# ── fail closed: no contract entry is a denial ────────────────


class TestMissingContractEntryDenied:
    def test_command_without_contract_entry_is_denied(self, tmp_path: Path) -> None:
        # The allowlist admits the basename, but without a contract entry the command cannot run.
        svc = _contract_service(tmp_path, ["ls", "echo"])
        with pytest.raises(ShellAuthorizationError) as exc:
            _check_argv(svc, _req(["ls", "-la"]))
        assert exc.value.code == REASON_CONTRACT_ENTRY_MISSING


# ── no subprocess launched on rejection ────────────────────────────


class TestNoSubprocessOnRejection:
    @pytest.mark.asyncio
    async def test_rejection_raises_before_subprocess(self, tmp_path: Path) -> None:
        svc = _contract_service(tmp_path, ["git", "python"])
        req = _req(["git", "push"])
        # If run_command reached subprocess construction it would raise here;
        # The argument check must reject first.
        with patch(
            "asyncio.create_subprocess_exec",
            side_effect=RuntimeError("subprocess must not be created"),
        ):
            with pytest.raises(ShellAuthorizationError):
                await svc.run_command(req)
