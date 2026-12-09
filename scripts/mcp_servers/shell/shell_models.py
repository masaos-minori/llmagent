#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_models.py

Config loading, Pydantic models, domain exceptions, the command argument-shape
contract, and the plan records for shell-mcp.
"""

from __future__ import annotations

import dataclasses
import logging
from collections.abc import Mapping, Sequence
from typing import Any, Final, Literal

from pydantic import BaseModel, Field
from shared.config_field_types import (
    ConfigFieldTypeError,
    FieldRule,
    reject_unknown_keys,
    strict_float,
    strict_int,
    strict_str,
    strict_str_list,
)
from shared.config_loader import ConfigLoader
from shared.config_utils import get_str
from shared.protocols.shell import ShellPolicy
from shared.security.result_dto import (
    REASON_NULL_OR_CONTROL_CHARACTER,
    REASON_TOKEN_FORM_UNSUPPORTED,
    REASON_VECTOR_INVALID,
)
from shared.write_outcome import WriteOutcome

logger = logging.getLogger(__name__)

# Declared rule for the numeric shell config fields: an explicit 0 or a negative value is a
# contract violation, not a value that falls back to the default (REQ-009).
RULE_POSITIVE_NUMBER = FieldRule(name="positive_number", type_label="positive number")

# `argv` is the only input form (REQ-001): nothing is tokenized here, so the vector validated
# by `normalize_vector` is the vector every later stage consumes.
_MAX_ARGV_TOKENS: Final[int] = 128
_MAX_ARGV_BYTES: Final[int] = 8192
# Token forms only a shell would interpret are not argv tokens (Plan UNK-03). The accepted
# shape set is not widened by this row; it is narrowed to plain tokens.
_SHELL_SYNTAX_CHARS: Final[frozenset[str]] = frozenset(";|&<>()$`\\\"'")
_MAX_CONTROL_CODEPOINT: Final[int] = 0x1F


class ShellAuthorizationError(RuntimeError):
    """Raised when a command/cwd/permission policy check fails (HTTP 403).

    Attributes:
        code: reason code from `SECURITY_REASON_CODES` naming the violated rule, so a denial
            is reportable without echoing the input text (REQ-004). The shell mapping
            (`shell_error_codes.py`) turns it into a REQ-009 domain code; the value is read, not
            redefined, and `None` means no condition was recorded at the raise site.
    """

    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.code = code


class ShellValidationError(ValueError):
    """Raised on invalid input (HTTP 400/422).

    Attributes:
        code: the reason-code field shared with `ShellAuthorizationError`, whose meaning is
            stated there (REQ-004).
    """

    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.code = code


def normalize_vector(values: Sequence[str]) -> tuple[str, ...]:
    """Return the normalized argv vector, or raise with the violated rule's reason code.

    The single normalizer for the request (REQ-002): the object it returns is the input to
    preview, approval, authorization, environment, CWD, identity, audit identity, and
    execution, so no later stage re-derives the arguments.

    Raises:
        ShellValidationError: empty or oversized vector (`REASON_VECTOR_INVALID`), a token
            carrying NUL or control characters (`REASON_NULL_OR_CONTROL_CHARACTER`), or an
            unsupported token form (`REASON_TOKEN_FORM_UNSUPPORTED`). The message names the
            rule, never the token content.
    """
    if not isinstance(values, Sequence) or isinstance(values, (str, bytes)):
        raise ShellValidationError(
            "argv must be a vector of tokens", code=REASON_VECTOR_INVALID
        )
    if not values:
        raise ShellValidationError("argv vector is empty", code=REASON_VECTOR_INVALID)
    if len(values) > _MAX_ARGV_TOKENS:
        raise ShellValidationError(
            f"argv vector exceeds {_MAX_ARGV_TOKENS} tokens", code=REASON_VECTOR_INVALID
        )
    if sum(len(str(token)) for token in values) > _MAX_ARGV_BYTES:
        raise ShellValidationError(
            f"argv vector exceeds {_MAX_ARGV_BYTES} bytes", code=REASON_VECTOR_INVALID
        )
    for index, token in enumerate(values):
        if not isinstance(token, str):
            raise ShellValidationError(
                f"argv token {index} is not a string token",
                code=REASON_TOKEN_FORM_UNSUPPORTED,
            )
        if not token:
            raise ShellValidationError(
                f"argv token {index} is empty", code=REASON_TOKEN_FORM_UNSUPPORTED
            )
        if any(ord(char) <= _MAX_CONTROL_CODEPOINT for char in token):
            raise ShellValidationError(
                f"argv token {index} carries a control character",
                code=REASON_NULL_OR_CONTROL_CHARACTER,
            )
        if any(char in _SHELL_SYNTAX_CHARS for char in token):
            raise ShellValidationError(
                f"argv token {index} is not a plain token",
                code=REASON_TOKEN_FORM_UNSUPPORTED,
            )
    return tuple(values)


# ──────────────────────────────────────────────────────────────────────────────
# Typed config object
# ──────────────────────────────────────────────────────────────────────────────


# The declared key set for the shell config section (REQ-009): the keys `from_dict` reads, plus
# the two tables this file carries that the shared server layer reads (`dedup` and `control`), so
# a legitimate table is not rejected as an unknown key. A key outside this set is rejected by name,
# never dropped or silently defaulted.
_SHELL_CONFIG_KEYS: tuple[str, ...] = (
    "command_allowlist",
    "shell_cwd_allowed_dirs",
    "default_cwd",
    "max_timeout_sec",
    "max_output_kb",
    "max_memory_mb",
    "kill_policy",
    "kill_grace_sec",
    "execution_user",
    "shell_path",
    "audit_log_path",
    "shell_sandbox_backend",
    "env_allowlist",
    "env_denylist",
    "auth_token",
    "dedup",
    "control",
)
# Fields whose contract allows an empty value: no default cwd, no identity switch, no
# environment filter, and the optional audit path and token. Every other field's contract
# requires a value, and a numeric contract requires a positive one.
_EMPTY_ALLOWED_KEYS: frozenset[str] = frozenset(
    {
        "default_cwd",
        "execution_user",
        "audit_log_path",
        "env_allowlist",
        "env_denylist",
        "auth_token",
    }
)


def _read_str(d: dict[str, Any], key: str, section: str, default: str) -> str:
    """Return the value for a key, or the default when the key is absent.

    Only an absent key takes its default (REQ-009): a key present with an empty value is a
    contract violation unless the field's contract allows emptiness. The message names the key,
    never the value.
    """
    if key not in d:
        return default
    return strict_str(
        d[key], f"{section}.{key}", allow_empty=key in _EMPTY_ALLOWED_KEYS
    )


def _read_str_list(d: dict[str, Any], key: str, section: str) -> list[str]:
    """Return the list value for a key, or the default when the key is absent."""
    if key not in d:
        return []
    return strict_str_list(
        d[key], f"{section}.{key}", allow_empty=key in _EMPTY_ALLOWED_KEYS
    )


def _read_positive_int(d: dict[str, Any], key: str, section: str, default: int) -> int:
    """Return a positive int for a key, or the default when the key is absent.

    An explicit `0`, a negative value, and `None` are contract violations (REQ-009).
    """
    if key not in d:
        return default
    value = strict_int(d[key], f"{section}.{key}")
    if value <= 0:
        raise ConfigFieldTypeError(
            f"{section}.{key}",
            RULE_POSITIVE_NUMBER.name,
            f"config key {section}.{key} must be {RULE_POSITIVE_NUMBER.type_label}",
        )
    return value


def _read_positive_float(
    d: dict[str, Any], key: str, section: str, default: float
) -> float:
    """Return a positive float for a key, or the default when the key is absent."""
    if key not in d:
        return default
    value = strict_float(d[key], f"{section}.{key}")
    if value <= 0:
        raise ConfigFieldTypeError(
            f"{section}.{key}",
            RULE_POSITIVE_NUMBER.name,
            f"config key {section}.{key} must be {RULE_POSITIVE_NUMBER.type_label}",
        )
    return value


@dataclasses.dataclass
class ShellConfig:
    """Typed configuration for the Shell MCP server."""

    command_allowlist: list[str] = dataclasses.field(default_factory=list)
    shell_cwd_allowed_dirs: list[str] = dataclasses.field(default_factory=list)
    default_cwd: str = ""
    max_timeout_sec: int = 300
    max_output_kb: int = 4096
    max_memory_mb: int = 512
    kill_policy: str = "sigterm_then_sigkill"
    kill_grace_sec: float = 2.0
    execution_user: str = ""
    shell_path: str = "/usr/bin:/bin"
    audit_log_path: str = ""
    shell_sandbox_backend: str = "firejail"
    env_allowlist: list[str] = dataclasses.field(default_factory=list)
    env_denylist: list[str] = dataclasses.field(default_factory=list)
    auth_token: str = ""

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> ShellConfig:
        """Construct from a raw config dict (e.g. loaded from TOML).

        Defaults apply only to an absent key (REQ-009). A key present with `None`, an empty
        value, or a negative number is refused as a contract violation, so an explicit invalid
        value is never silently defaulted. The declared key set rejects an unknown key by name.
        """
        section = "shell_mcp_server.toml"
        reject_unknown_keys(d, _SHELL_CONFIG_KEYS, section=section)
        return cls(
            command_allowlist=_read_str_list(d, "command_allowlist", section),
            shell_cwd_allowed_dirs=_read_str_list(d, "shell_cwd_allowed_dirs", section),
            default_cwd=_read_str(d, "default_cwd", section, ""),
            max_timeout_sec=_read_positive_int(d, "max_timeout_sec", section, 300),
            max_output_kb=_read_positive_int(d, "max_output_kb", section, 4096),
            max_memory_mb=_read_positive_int(d, "max_memory_mb", section, 512),
            kill_policy=_read_str(d, "kill_policy", section, "sigterm_then_sigkill"),
            kill_grace_sec=_read_positive_float(d, "kill_grace_sec", section, 2.0),
            execution_user=_read_str(d, "execution_user", section, ""),
            shell_path=_read_str(d, "shell_path", section, "/usr/bin:/bin"),
            audit_log_path=_read_str(d, "audit_log_path", section, ""),
            shell_sandbox_backend=_read_str(
                d, "shell_sandbox_backend", section, "firejail"
            ),
            env_allowlist=_read_str_list(d, "env_allowlist", section),
            env_denylist=_read_str_list(d, "env_denylist", section),
            auth_token=get_str(d, "auth_token"),
        )

    @classmethod
    def load(cls) -> ShellConfig:
        """Load from shell_mcp_server.toml; raises on failure (fail-fast)."""
        return cls.from_dict(ConfigLoader().load("shell_mcp_server.toml"))


# ──────────────────────────────────────────────────────────────────────────────
# Policy builder
# ──────────────────────────────────────────────────────────────────────────────


def load_shell_policy() -> ShellPolicy:
    """Build ShellPolicy from shell_mcp_server.toml via ShellConfig."""
    cfg = ShellConfig.load()
    return ShellPolicy(
        allowed_commands=frozenset(cfg.command_allowlist),
        cwd_allowed_dirs=tuple(cfg.shell_cwd_allowed_dirs),
        default_cwd=cfg.default_cwd,
        timeout_sec=cfg.max_timeout_sec,
        max_output_kb=cfg.max_output_kb,
        max_memory_mb=cfg.max_memory_mb,
        kill_policy=cfg.kill_policy,
        kill_grace_sec=cfg.kill_grace_sec,
        execution_user=cfg.execution_user,
        shell_path=cfg.shell_path,
        audit_log_path=cfg.audit_log_path,
        sandbox_backend=cfg.shell_sandbox_backend,
        env_allowlist=tuple(cfg.env_allowlist),
        env_denylist=tuple(cfg.env_denylist),
    )


# ──────────────────────────────────────────────────────────────────────────────
# Command argument-shape contracts
# ──────────────────────────────────────────────────────────────────────────────
#
# Each allowlisted command has an immutable, deny-by-default contract describing
# the exact argv shape the harness will accept. Any argv that does not match
# raises ShellAuthorizationError. A basename with no contract entry is denied:
# the basename allowlist alone is not a permission to execute (REQ-003, AC-2).
#
# The table is declared here, and read by `shell_execution_plan.py` and
# `shell_server.py`, because the decision it feeds is the plan builder's, and the
# builder cannot import `shell_service.py`, which is its consumer.


@dataclasses.dataclass(frozen=True)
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


# ──────────────────────────────────────────────────────────────────────────────
# Pydantic schema definitions (shell execution)
# ──────────────────────────────────────────────────────────────────────────────


class ShellRunRequest(BaseModel):
    """Request body for shell command execution: the normalized vector only (REQ-001).

    `command` is removed, so there is no second input form and no tokenization fallback;
    pydantic type-checks `argv`, and `normalize_vector` is the single place its shape is
    decided, which keeps the reason code on the raised denial.
    """

    argv: tuple[str, ...] = Field(
        ...,
        description="Normalized argv vector; the only input form (argv[0] is the executable)",
    )
    timeout_sec: int = Field(
        default=30,
        ge=1,
        le=3600,
        description="Timeout in seconds (default: 30, max: server-configured)",
    )
    cwd: str | None = Field(
        default=None,
        description="Working directory (must be under allowed dirs)",
    )
    env: dict[str, str] = Field(
        default_factory=dict,
        description="Additional environment variables to merge",
    )
    max_output_kb: int = Field(
        default=512,
        ge=1,
        le=65536,
        description="Output size limit in KB (default: 512)",
    )
    dry_run: bool = Field(
        default=False,
        description="Preview only; command is not executed",
    )


@dataclasses.dataclass(frozen=True)
class EffectiveLimits:
    """The resource values one request resolves to, computed without applying them (REQ-003).

    `timeout_sec` and `max_output_kb` are the clamped effective values, not the request values;
    the other five are the ceilings `set_resource_limits()` applies in the child. Declared here
    because `shell_service_static_helpers.py` computes them and already imports this module, so
    no other row can own the record (plan row 3 amendment, approved 2026-12-09). Enforceability
    is not asserted: the parent observes only the exit result (plan UNK-01).
    """

    timeout_sec: int
    max_output_kb: int
    cpu_sec: int
    memory_bytes: int
    nofile: int
    nproc: int
    fsize_bytes: int


@dataclasses.dataclass(frozen=True)
class NormalizedExecutionPlan:
    """The one decision result every stage reads (REQ-001).

    Produced once by the parse and validation path: preview text, approval, command
    authorization, environment policy, CWD policy, process identity, audit identity, and
    execution all consume this object, so no stage re-derives from request fields.

    The three fields after the identity are the display fields the preview reports: environment
    key names only, never values (REQ-009), the effective clamped limits, and the resolved sandbox
    backend. `env` keeps the mapping the applied path passes to the child; the reported view is
    `env_key_names`. These fields are not request fields, so they do not enter the published schema.
    """

    argv: tuple[str, ...]
    executable: str
    cwd: str
    env: Mapping[str, str]
    uid: int | None
    gid: int | None
    groups: tuple[int, ...]
    env_key_names: tuple[str, ...]
    effective_limits: EffectiveLimits
    sandbox_backend: str


class ShellRunResponse(BaseModel):
    """Response body from shell command execution.

    The display fields describe what the run produced; the three fields after them carry the values
    the mapping decided, so the handler reads a decided outcome and code instead of deciding one
    (REQ-006, REQ-008). The empty values are the ones the contract defines for a call the mapping
    could not classify, and the code is what the response boundary reports as `error_type` (REQ-010).
    """

    stdout: str
    stderr: str
    exit_code: int
    timed_out: bool
    truncated: bool
    elapsed_sec: float
    code: str = Field(
        default="",
        description="Stable code from the closed vocabulary ('' when the mapping decided none)",
    )
    write_outcome: WriteOutcome | Literal[""] = Field(
        default="",
        description=(
            "Write outcome from the closed vocabulary in "
            "scripts/shared/write_outcome.py ('' when no outcome was classified)"
        ),
    )
    side_effect_applied: bool = Field(
        default=False,
        description="True when the run spawned and the outcome is applied evidence (REQ-008)",
    )


# The kinds the runner records (row 6): what the parent observed, not the code the mapping
# derives from it. `signal_exit` covers an unattributable resource-limit death, which is why the
# attribution rule lives in the mapping (UNK-01, owner 2026-12-08).
ShellTerminationKind = Literal[
    "confirmed_exit",
    "nonzero_exit",
    "signal_exit",
    "timeout",
    "resource_limit_kill",
    "spawn_failed",
    "unconfirmed_exit",
]

ShellKillStep = Literal["graceful_signal", "forced_kill", "final_wait"]


@dataclasses.dataclass(frozen=True)
class ShellProcessResult:
    """The execution evidence a process ended with, produced by the runner (REQ-001, REQ-004).

    Every field is an observation, not a decision: `returncode` is the exit the parent confirmed,
    `signal_number` is the signal the process died from, and `kill_steps` lists the steps the
    runner performed. `stdout` and `stderr` are the bounded partial output the pipes delivered,
    so a timeout keeps its evidence, and `truncated` is the flag the bound produced, which the
    caller cannot recompute from a bounded pair. `spawned` is the spawn evidence the mapping reads
    for `side_effect_applied` (REQ-008). `code` is the name the caller already decided at a decision
    point, such as `audit_persist_failed`, or `None` when the mapping must derive it from the
    evidence; it is a plain string because this module cannot read the vocabulary module that owns
    the names, which imports this module.
    """

    termination_kind: ShellTerminationKind
    returncode: int | None
    signal_number: int | None
    kill_steps: tuple[ShellKillStep, ...]
    stdout: bytes
    stderr: bytes
    truncated: bool
    spawned: bool
    code: str | None
