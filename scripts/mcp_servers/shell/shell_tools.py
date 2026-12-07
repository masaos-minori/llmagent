#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_tools.py

MCP tool schema definitions for shell-mcp server (inputSchema format).
"""

from __future__ import annotations

from shared.tool_metadata import TOOL_FIELD_SET_VERSION

from mcp_servers.models import McpTool

TOOL_LIST: list[McpTool] = [
    {
        "name": "shell_run",
        "description": (
            "Execute a sandboxed shell command. "
            "argv[0] must be in the configured allowlist. "
            "cwd must be under an allowed directory."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "argv": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": (
                        "Normalized argv vector; the only input form (argv[0] is the executable). "
                        "An empty vector, NUL or control characters, oversized input, or a token "
                        "form the contract does not accept is refused before any decision."
                    ),
                },
                "timeout_sec": {
                    "type": "integer",
                    "description": "Timeout in seconds (default: 30, max: server-configured)",
                },
                "cwd": {
                    "type": "string",
                    "description": "Working directory (must be under allowed dirs)",
                },
                "env": {
                    "type": "object",
                    "description": "Additional environment variables to merge",
                },
                "max_output_kb": {
                    "type": "integer",
                    "description": "Output size limit in KB (default: 512)",
                },
                "dry_run": {
                    "type": "boolean",
                    "description": "Preview only; command is not executed",
                },
            },
            "required": ["argv"],
        },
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
