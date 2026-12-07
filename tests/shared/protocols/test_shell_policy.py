"""
tests/shared/protocols/test_shell_policy.py
Fail-closed tests for ShellPolicy.__post_init__ validation branches.

These assert the accepted value sets and the declared value contracts
(shellmcp001, REQ-009, REQ-014); the characterization assertion that accepted
sandbox_backend "none" is replaced by the rejection assertion here.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from shared.protocols.shell import ShellPolicy


def _valid_kwargs(tmp_path: Path) -> dict[str, Any]:
    return {
        "allowed_commands": frozenset(["ls"]),
        "cwd_allowed_dirs": (str(tmp_path),),
        "default_cwd": "",
        "timeout_sec": 30,
        "max_output_kb": 512,
        "max_memory_mb": 256,
        "kill_policy": "sigterm_then_sigkill",
        "kill_grace_sec": 2.0,
        "execution_user": "",
        "shell_path": "/usr/bin:/bin",
        "audit_log_path": str(tmp_path / "audit.log"),
        "sandbox_backend": "firejail",
        "env_allowlist": (),
        "env_denylist": (),
    }


class TestValidConstruction:
    def test_valid_kwargs_construct_without_error(self, tmp_path: Path) -> None:
        policy = ShellPolicy(**_valid_kwargs(tmp_path))
        assert policy.timeout_sec == 30
        assert policy.kill_policy == "sigterm_then_sigkill"
        assert policy.sandbox_backend == "firejail"


class TestKillPolicyValidation:
    def test_invalid_kill_policy_raises_value_error(self, tmp_path: Path) -> None:
        kwargs = _valid_kwargs(tmp_path)
        kwargs["kill_policy"] = "bogus"
        with pytest.raises(ValueError, match=r"kill_policy must be one of"):
            ShellPolicy(**kwargs)

    def test_invalid_kill_policy_message_contains_value(self, tmp_path: Path) -> None:
        kwargs = _valid_kwargs(tmp_path)
        kwargs["kill_policy"] = "bogus"
        with pytest.raises(ValueError, match=r"got 'bogus'"):
            ShellPolicy(**kwargs)


class TestSandboxBackendValidation:
    def test_invalid_sandbox_backend_raises_value_error(self, tmp_path: Path) -> None:
        kwargs = _valid_kwargs(tmp_path)
        kwargs["sandbox_backend"] = "docker"
        with pytest.raises(ValueError, match=r"sandbox_backend must be one of"):
            ShellPolicy(**kwargs)

    def test_invalid_sandbox_backend_message_contains_value(
        self, tmp_path: Path
    ) -> None:
        kwargs = _valid_kwargs(tmp_path)
        kwargs["sandbox_backend"] = "docker"
        with pytest.raises(ValueError, match=r"got 'docker'"):
            ShellPolicy(**kwargs)

    def test_none_backend_is_refused(self, tmp_path: Path) -> None:
        """REQ-009: "none" is not a sandboxing backend, so only firejail is accepted."""
        kwargs = _valid_kwargs(tmp_path)
        kwargs["sandbox_backend"] = "none"
        with pytest.raises(ValueError, match=r"sandbox_backend must be one of"):
            ShellPolicy(**kwargs)


class TestValueContractValidation:
    """A field the normalized execution plan consumes cannot be empty (REQ-009, AC-6)."""

    @pytest.mark.parametrize(
        "field_name", ["allowed_commands", "cwd_allowed_dirs", "shell_path"]
    )
    def test_empty_field_raises_value_error(
        self, tmp_path: Path, field_name: str
    ) -> None:
        kwargs = _valid_kwargs(tmp_path)
        kwargs[field_name] = "" if field_name == "shell_path" else ()
        with pytest.raises(ValueError, match=rf"{field_name} must not be empty"):
            ShellPolicy(**kwargs)

    def test_root_execution_identity_raises_value_error(self, tmp_path: Path) -> None:
        kwargs = _valid_kwargs(tmp_path)
        kwargs["execution_user"] = "root"
        with pytest.raises(ValueError, match=r"execution_user must not be"):
            ShellPolicy(**kwargs)

    def test_no_identity_switch_is_still_accepted(self, tmp_path: Path) -> None:
        """An empty execution_user means no switch; the contract does not require one."""
        policy = ShellPolicy(**_valid_kwargs(tmp_path))
        assert policy.execution_user == ""


class TestNumericBoundaryValidation:
    def test_timeout_sec_zero_raises_value_error(self, tmp_path: Path) -> None:
        kwargs = _valid_kwargs(tmp_path)
        kwargs["timeout_sec"] = 0
        with pytest.raises(ValueError, match=r"timeout_sec must be >= 1, got 0"):
            ShellPolicy(**kwargs)

    def test_max_output_kb_zero_raises_value_error(self, tmp_path: Path) -> None:
        kwargs = _valid_kwargs(tmp_path)
        kwargs["max_output_kb"] = 0
        with pytest.raises(ValueError, match=r"max_output_kb must be >= 1, got 0"):
            ShellPolicy(**kwargs)

    def test_max_memory_mb_zero_raises_value_error(self, tmp_path: Path) -> None:
        kwargs = _valid_kwargs(tmp_path)
        kwargs["max_memory_mb"] = 0
        with pytest.raises(ValueError, match=r"max_memory_mb must be >= 1, got 0"):
            ShellPolicy(**kwargs)

    def test_kill_grace_sec_negative_raises_value_error(self, tmp_path: Path) -> None:
        kwargs = _valid_kwargs(tmp_path)
        kwargs["kill_grace_sec"] = -0.5
        with pytest.raises(ValueError, match=r"kill_grace_sec must be >= 0, got -0.5"):
            ShellPolicy(**kwargs)

    def test_kill_grace_sec_zero_is_allowed(self, tmp_path: Path) -> None:
        kwargs = _valid_kwargs(tmp_path)
        kwargs["kill_grace_sec"] = 0.0
        policy = ShellPolicy(**kwargs)
        assert policy.kill_grace_sec == 0.0
