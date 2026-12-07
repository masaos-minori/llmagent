#!/usr/bin/env python3
"""scripts/shared/protocols/shell.py

Execution policy dataclass for shell-mcp.

Pure dataclass — no fastapi, mcp, or agent dependencies allowed.
Dependency direction: shared -> external only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar


def _check_min(name: str, value: float, minimum: float) -> None:
    """Raise ValueError if value is below minimum, using the shared message shape."""
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}")


@dataclass(frozen=True)
class ShellPolicy:
    """Immutable execution policy consumed by ShellService.

    Every field is validated here, so a constructed policy is already a validated
    result and the Security Posture is built from the same values (REQ-010).

    Fields the normalized execution plan consumes: ``allowed_commands`` and
    ``shell_path`` for executable resolution, ``cwd_allowed_dirs`` and
    ``default_cwd`` for the required working directory, ``execution_user`` for the
    execution identity, ``env_allowlist`` and ``env_denylist`` for the command
    environment, ``timeout_sec`` and ``max_output_kb`` for the run limits,
    ``kill_policy`` and ``kill_grace_sec`` for termination, and ``sandbox_backend``
    for the sandbox wrapper.
    """

    allowed_commands: frozenset[str]
    cwd_allowed_dirs: tuple[str, ...]
    default_cwd: str
    timeout_sec: int
    max_output_kb: int
    max_memory_mb: int
    kill_policy: str  # "sigterm_then_sigkill" | "sigkill_only"
    kill_grace_sec: float  # grace period before SIGKILL (sigterm_then_sigkill only)
    execution_user: (
        str  # "" = no switch; non-empty requires root (CAP_SETUID); "root" is refused
    )
    shell_path: str
    audit_log_path: str
    sandbox_backend: str  # "firejail" only; "none" is refused by __post_init__
    env_allowlist: tuple[str, ...]
    env_denylist: tuple[str, ...]

    _VALID_KILL_POLICIES: ClassVar[frozenset[str]] = frozenset(
        {"sigterm_then_sigkill", "sigkill_only"}
    )
    # The set the service can actually enforce: "none" is not a sandboxing backend and is
    # refused here, so the policy cannot accept a value the execution path rejects.
    _VALID_SANDBOX_BACKENDS: ClassVar[frozenset[str]] = frozenset({"firejail"})
    # Declared value contracts: a field the execution plan consumes cannot be empty, and the
    # execution identity may not be the privileged account (REQ-008).
    _REQUIRED_NON_EMPTY_FIELDS: ClassVar[tuple[str, ...]] = (
        "allowed_commands",
        "cwd_allowed_dirs",
        "shell_path",
    )

    def __post_init__(self) -> None:
        """Validate all fields after initialization."""
        if self.kill_policy not in self._VALID_KILL_POLICIES:
            raise ValueError(
                f"kill_policy must be one of {sorted(self._VALID_KILL_POLICIES)!r}, got {self.kill_policy!r}"
            )
        if self.sandbox_backend not in self._VALID_SANDBOX_BACKENDS:
            raise ValueError(
                f"sandbox_backend must be one of {sorted(self._VALID_SANDBOX_BACKENDS)!r}, got {self.sandbox_backend!r}"
            )
        if self.execution_user == "root":
            raise ValueError(
                "execution_user must not be the privileged identity 'root'"
            )
        for field_name in self._REQUIRED_NON_EMPTY_FIELDS:
            value = getattr(self, field_name)
            if not value:
                raise ValueError(f"{field_name} must not be empty, got {value!r}")
        _check_min("timeout_sec", self.timeout_sec, 1)
        _check_min("max_output_kb", self.max_output_kb, 1)
        _check_min("max_memory_mb", self.max_memory_mb, 1)
        _check_min("kill_grace_sec", self.kill_grace_sec, 0)
