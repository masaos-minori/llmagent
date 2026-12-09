#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_tools.py

MCP tool schema definitions for shell-mcp server (inputSchema format).
"""

from __future__ import annotations

from shared.tool_metadata import TOOL_FIELD_SET_VERSION

from mcp_servers.models import McpTool
from mcp_servers.request_contract import build_input_schema
from mcp_servers.shell.shell_models import ShellRunRequest

TOOL_LIST: list[McpTool] = [
    {
        "name": "shell_run",
        "description": (
            "Execute a sandboxed shell command. "
            "argv[0] must be in the configured allowlist. "
            "cwd must be under an allowed directory."
        ),
        # The request model is the single source of the published schema (REQ-006): the bounds and
        # the required list are the model's, so the wire contract cannot drift from runtime
        # validation. Tool metadata stays outside the input schema (REQ-007).
        "inputSchema": build_input_schema(ShellRunRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": True,
        "agent_safety_tier": "ADMIN",
        "side_effect_class": "local_write",
        "retry_policy": "never",
        "reconciliation_policy": "local_state",
        "idempotency_required": True,
        "preview_capability": "dry_run",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": True,
        "resource_scope_kind": "process",
        "resource_scope_keys": {},
    },
]
