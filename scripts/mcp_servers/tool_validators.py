"""scripts/mcp_servers/tool_validators.py

Tool-specific argument validators for high-risk MCP tools.

Usage:
    @register_validator("my_tool")
    def _validate_my_tool(args: dict[str, object]) -> None:
        if not isinstance(args.get("required_field"), str) or not args.get("required_field", "").strip():
            raise ValueError("required_field must not be blank")

CallToolRequest.validate_args() calls validate_tool_args(name, args),
which runs the registered validator (if any) and propagates ValueError.

ADR-014: MCP Server owns the technical safety of external operations, including
this argument validation layer — not duplicated in Orchestrator/ToolExecutor.
"""

# ADR-014: MCP Server owns technical safety validation of tool arguments
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, ValidationError

_VALIDATORS: dict[str, Callable[[dict[str, object]], None]] = {}

# Tool name to request model, registered from each server's *_tools.py module.
# Kept separate from _VALIDATORS so the handwritten path keeps its exact behavior.
# The registry stays a leaf: models are passed in, never imported from per-server
# model modules (see the module docstring dependency direction).
_MODEL_VALIDATORS: dict[str, type[BaseModel]] = {}


def register_validator(
    tool_name: str,
) -> Callable[
    [Callable[[dict[str, object]], None]], Callable[[dict[str, object]], None]
]:
    """Decorator that registers a validator function for tool_name."""

    def decorator(
        fn: Callable[[dict[str, object]], None],
    ) -> Callable[[dict[str, object]], None]:
        """Register this validator under the given tool name."""
        _VALIDATORS[tool_name] = fn
        return fn

    return decorator


def register_model_validator(tool_name: str, model: type[BaseModel]) -> type[BaseModel]:
    """Register *model* as the request model for *tool_name*; returns the model.

    Called at import time from each server's *_tools.py module. Registration
    flows upward: the registry never imports per-server model modules.
    """
    _MODEL_VALIDATORS[tool_name] = model
    return model


def validate_tool_args(
    tool_name: str, args: dict[str, object]
) -> dict[str, Any] | None:
    """Run the registered validator for tool_name; no-op if none registered.

    Handwritten validators keep their behavior and return None. A registered
    request model validates the whole args dict and returns the validated dump;
    the caller may use it to replace the raw args. The message names the model
    and the offending fields without echoing the offending values.
    """
    fn = _VALIDATORS.get(tool_name)
    if fn:
        fn(args)
    model = _MODEL_VALIDATORS.get(tool_name)
    if model is None:
        return None
    try:
        return model.model_validate(args).model_dump()
    except ValidationError as e:
        fields = sorted({str(err["loc"][0]) for err in e.errors() if err["loc"]})
        raise ValueError(
            f"model {model.__name__}: invalid fields: {', '.join(fields)}"
        ) from e


# ── Shared helpers ─────────────────────────────────────────────────────────────


def _assert_absolute_path(value: object, tool_name: str) -> None:
    """Validate that *value* is a non-empty string starting with '/'.

    Used by git-related tool validators to enforce absolute paths.
    Raises ValueError if the path is relative or empty.
    """
    if isinstance(value, str) and value and not value.startswith("/"):
        raise ValueError(f"{tool_name}: repo_path must be absolute, got {value!r}")


def _assert_non_blank_str(value: object, tool_name: str, field_name: str) -> None:
    """Validate that *value* is a non-blank string.

    Shared by validators that reject a missing/whitespace-only string field.
    Raises ValueError(f"{tool_name}: {field_name} must not be blank") otherwise.
    """
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{tool_name}: {field_name} must not be blank")


# ── High-risk tool validators ─────────────────────────────────────────────────


@register_validator("git_commit")
def _validate_git_commit(args: dict[str, object]) -> None:
    """Validate git_commit arguments: message must be non-blank, repo_path must be absolute."""
    _assert_non_blank_str(args.get("message", ""), "git_commit", "message")
    repo_path = args.get("repo_path", "")
    _assert_absolute_path(repo_path, "git_commit")


@register_validator("git_push")
def _validate_git_push(args: dict[str, object]) -> None:
    """Validate git_push arguments: repo_path must be absolute, remote must be non-blank."""
    repo_path = args.get("repo_path", "")
    _assert_absolute_path(repo_path, "git_push")
    _assert_non_blank_str(args.get("remote", "origin"), "git_push", "remote")


@register_validator("trigger_workflow")
def _validate_trigger_workflow(args: dict[str, object]) -> None:
    """Validate trigger_workflow arguments: repo and workflow_id must be non-blank."""
    _assert_non_blank_str(args.get("repo", ""), "trigger_workflow", "repo")
    _assert_non_blank_str(
        args.get("workflow_id", ""), "trigger_workflow", "workflow_id"
    )


@register_validator("shell_run")
def _validate_shell_run(args: dict[str, object]) -> None:
    """Validate shell_run arguments: `argv` is the only input form and must be non-empty.

    The shape rules (oversized vector, control characters, unsupported token form) are decided
    by `normalize_vector` in the Shell model layer, which this leaf registry does not import, so
    this validator only enforces the input form before the model layer normalizes it.
    """
    argv = args.get("argv")
    if not isinstance(argv, list) or not argv:
        raise ValueError("shell_run: argv must be a non-empty list of tokens")
    for token in argv:
        if not isinstance(token, str) or not token:
            raise ValueError("shell_run: argv must be a list of non-empty tokens")
