"""scripts/agent/tool_result_formatter.py

Tool argument masking and result preview/display helpers.
"""

from __future__ import annotations

import os
from typing import Any, cast

from shared.json_utils import dumps as _json_dumps

from agent.secrets_masker import _mask_secrets


def turn_limit_hint(omitted_chars: int, omitted_lines: int, limit: int) -> str:
    """Build the hint shown to the LLM in place of a tool result dropped for
    exceeding the per-turn char limit.

    Reports the omitted result's size (so the LLM can gauge how much was cut)
    without including the omitted content itself.
    """
    return (
        f"[Result omitted: per-turn tool result limit reached. "
        f"Omitted result: {omitted_chars} chars, {omitted_lines} lines. "
        f"Configured per-turn limit: {limit} chars.]"
    )


def build_execution_failure_text(exc: Exception) -> str:
    """Build the LLM-facing text for a tool call whose execution raised.

    Mirrors turn_limit_hint(): a fixed bracketed marker that distinguishes an
    execution failure from a tool-reported error and from a preparation
    rejection, followed by the exception class name and message so the model
    can gauge severity. An empty message still yields a usable single-line
    marker.
    """
    class_name = type(exc).__name__
    message = str(exc).strip()
    detail = f"{class_name}: {message}" if message else class_name
    return f"[Tool execution failed: {detail}]"


def _mask_value(value: object, masked_fields: list[str]) -> object:
    """Recursively replace masked_fields keys with '***' at any depth, returning a new tree.

    Dicts are rebuilt with matching keys set to '***' and other values recursed;
    lists are rebuilt with each item recursed; string leaves are additionally
    scrubbed for content-pattern secrets via the shared masker; every other
    value is returned as-is.
    """
    if isinstance(value, dict):
        return {
            k: ("***" if k in masked_fields else _mask_value(v, masked_fields))
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [_mask_value(item, masked_fields) for item in value]
    if isinstance(value, str):
        return _mask_secrets(value)
    return value


def mask_args(args: dict[str, Any], masked_fields: list[str]) -> dict[str, Any]:
    """Return a copy of args with masked_fields keys replaced by '***' at any depth.

    Masking is applied before logging, audit writes and the interactive approval
    preview (tool_approval masks the arguments before calling build_preview, so
    redaction precedes truncation). String values under any
    other key are additionally scrubbed for content-pattern secrets
    (agent/secrets_masker.py), so audit previews, logger writes and REPL
    tool-call lines never carry a secret embedded in a free-form argument.
    """
    return cast(dict[str, Any], _mask_value(args, masked_fields))


def build_github_preview(args: dict[str, Any]) -> str:
    """Build preview string for github_* tools showing repo and extra args."""
    _owner = args.get("owner")
    owner = _owner if isinstance(_owner, str) else ""
    _repo = args.get("repo")
    repo = _repo if isinstance(_repo, str) else ""
    repo_str = f"{owner}/{repo}" if owner and repo else owner or repo or "?"
    extra = {k: v for k, v in args.items() if k not in ("owner", "repo")}
    extra_str = _json_dumps(extra)[:200]
    return f"{repo_str} {extra_str}"


def _preview_file_write(args: dict[str, Any]) -> str:
    """Generate a preview string for file write/edit operations showing path and content snippet."""
    path = args.get("path") or args.get("file_path", "?")
    raw_content = args.get("content") or args.get("new_content") or ""
    content = raw_content[:200] if isinstance(raw_content, str) else ""
    return f"{path}\n    content: {content!r}"


def _preview_file_path(args: dict[str, Any]) -> str:
    """Generate a preview string for directory/file path operations."""
    raw_path = args.get("path") or args.get("directory_path")
    return raw_path if isinstance(raw_path, str) else "?"


def _preview_shell_cmd(args: dict[str, Any]) -> str:
    """Generate a preview string for shell command execution.

    The display is the join of the normalized vector's tokens, so the text the operator approves is
    the tokens the service executes (REQ-011, AC-14). A missing, empty, or non-string vector is not
    a validated input, so it returns the same `?` the other preview helpers return for it.
    """
    argv = args.get("argv")
    if not isinstance(argv, list) or not argv:
        return "?"
    if not all(isinstance(token, str) for token in argv):
        return "?"
    return " ".join(argv)


_MDQ_PREVIEW_TOOLS = ("index_paths", "refresh_index")
_MDQ_PREVIEW_SAMPLE_LIMIT = 10


def _preview_mdq_paths(args: dict[str, Any]) -> str:
    """Generate a preview string for the mdq write tools: common root and a bounded sample.

    The display describes the requested paths only, since the formatter receives the masked
    arguments and not the server-side decision; the planned counts come from the tool result
    metadata, not from here. A list-valued argument is read element by element and a non-string
    element is skipped, and an argument with nothing usable returns the same `?` the other path
    helpers return. The result stays inside the 300-character display ceiling the JSON
    fallthrough applies, so a large path list does not expand the approval prompt.
    """
    raw_paths = args.get("paths")
    if isinstance(raw_paths, str):
        values = [raw_paths]
    elif isinstance(raw_paths, list):
        values = [p for p in raw_paths if isinstance(p, str)]
    else:
        return "?"
    if not values:
        return "?"
    try:
        root = os.path.commonpath(values)
    except ValueError:  # mixed absolute and relative paths have no common root
        root = "?"
    sample = ", ".join(values[:_MDQ_PREVIEW_SAMPLE_LIMIT])
    return f"common_root={root} paths={len(values)} sample={sample}"[:300]


def build_preview(tool_name: str, args: dict[str, Any]) -> str:
    """Build a human-readable operation preview shown before approval prompts."""
    if tool_name in ("write_file", "edit_file"):
        return _preview_file_write(args)
    if tool_name in ("delete_file", "delete_directory", "create_directory"):
        return _preview_file_path(args)
    if tool_name == "move_file":
        return f"{args.get('source', '?')} → {args.get('destination', '?')}"
    if tool_name == "shell_run":
        return _preview_shell_cmd(args)
    if tool_name.startswith("github_"):
        return build_github_preview(args)
    if tool_name.startswith("git_"):
        repo = args.get("repo_path", "?")
        branch = args.get("branch")
        remote = args.get("remote")
        parts = [f"git@{repo}"]
        if branch:
            parts.append(f"branch={branch}")
        if remote:
            parts.append(f"remote={remote}")
        return " ".join(parts)
    if tool_name in _MDQ_PREVIEW_TOOLS:
        return _preview_mdq_paths(args)
    return _json_dumps(args)[:300]
