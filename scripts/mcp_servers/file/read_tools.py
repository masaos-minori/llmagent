#!/usr/bin/env python3
"""scripts/mcp_servers/file/read_tools.py

MCP tool schema definitions for file-read-mcp server (inputSchema format).

Schemas are derived from the Pydantic request models in read_models.py via the
shared `build_input_schema()` generator so that tool definitions and models stay
in sync.

Dependency direction: mcp_servers.file.read_tools → mcp_servers.request_contract,
mcp_servers.tool_validators (registration only; the registry never imports back)

Imported by mcp/file/read_server.py to keep the server module under 400 lines.
"""

from __future__ import annotations

from pydantic import BaseModel
from shared.tool_metadata import TOOL_FIELD_SET_VERSION

from mcp_servers.file.read_models import (
    DirectoryTreeRequest,
    GetFileInfoRequest,
    GrepFilesRequest,
    ListDirectoryRequest,
    ReadMediaFileRequest,
    ReadMultipleFilesRequest,
    ReadTextFileRequest,
    SearchFilesRequest,
)
from mcp_servers.models import McpTool
from mcp_servers.request_contract import build_input_schema
from mcp_servers.tool_validators import register_model_validator

# Shared metadata block: every tool in this module is a filesystem read, so these
# fields are byte-for-byte identical across all TOOL_LIST entries except
# resource_scope_keys (read_multiple_files scopes on "paths", not "path").
# Kept inline for clarity.
TOOL_LIST: list[McpTool] = [
    {
        "name": "list_directory",
        "description": "Return immediate entries of the specified directory",
        "inputSchema": build_input_schema(ListDirectoryRequest),
        "status": "production",
        "config_dependent": False,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "filesystem",
        "resource_scope_keys": {"path": "path"},
    },
    {
        "name": "list_directory_with_sizes",
        "description": "Return directory entries with sizes including stat size for directories",
        "inputSchema": build_input_schema(ListDirectoryRequest),
        "status": "production",
        "config_dependent": False,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "filesystem",
        "resource_scope_keys": {"path": "path"},
    },
    {
        "name": "directory_tree",
        "description": "Recursively return the tree structure of a directory",
        "inputSchema": build_input_schema(DirectoryTreeRequest),
        "status": "production",
        "config_dependent": False,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "filesystem",
        "resource_scope_keys": {"path": "path"},
    },
    {
        "name": "read_text_file",
        "description": "Read file contents as UTF-8 text. head/tail options limit the number of lines returned",
        "inputSchema": build_input_schema(ReadTextFileRequest),
        "status": "production",
        "config_dependent": False,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "filesystem",
        "resource_scope_keys": {"path": "path"},
    },
    {
        "name": "read_media_file",
        "description": "Return a media file (image/audio etc.) base64-encoded with its MIME type",
        "inputSchema": build_input_schema(ReadMediaFileRequest),
        "status": "production",
        "config_dependent": False,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "filesystem",
        "resource_scope_keys": {"path": "path"},
    },
    {
        "name": "read_multiple_files",
        "description": "Retrieve multiple files in a single request. Continues even if individual errors occur",
        "inputSchema": build_input_schema(ReadMultipleFilesRequest),
        "status": "production",
        "config_dependent": False,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "filesystem",
        "resource_scope_keys": {"paths": "path"},
    },
    {
        "name": "search_files",
        "description": "Recursively search for files matching a glob pattern within a directory",
        "inputSchema": build_input_schema(SearchFilesRequest),
        "status": "production",
        "config_dependent": False,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "filesystem",
        "resource_scope_keys": {"path": "path"},
    },
    {
        "name": "grep_files",
        "description": "Search file contents under a directory using a regex pattern",
        "inputSchema": build_input_schema(GrepFilesRequest),
        "status": "production",
        "config_dependent": False,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "filesystem",
        "resource_scope_keys": {"path": "path"},
    },
    {
        "name": "get_file_info",
        "description": "Return metadata (size, timestamps, permissions) for a file or directory",
        "inputSchema": build_input_schema(GetFileInfoRequest),
        "status": "production",
        "config_dependent": False,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "filesystem",
        "resource_scope_keys": {"path": "path"},
    },
]

# Name-to-model mapping: the single source that build_input_schema() above already
# uses, now also registered so CallToolRequest.validate_args() enforces the same
# contract on the wire for these names. `list_directory_with_sizes` shares
# ListDirectoryRequest, so the table form keeps the name explicit rather than
# deriving it from the class name.
_MODELS: dict[str, type[BaseModel]] = {
    "list_directory": ListDirectoryRequest,
    "list_directory_with_sizes": ListDirectoryRequest,
    "directory_tree": DirectoryTreeRequest,
    "read_text_file": ReadTextFileRequest,
    "read_media_file": ReadMediaFileRequest,
    "read_multiple_files": ReadMultipleFilesRequest,
    "search_files": SearchFilesRequest,
    "grep_files": GrepFilesRequest,
    "get_file_info": GetFileInfoRequest,
}

# Import-time registration: read_server imports this module at startup, so the
# registry is populated before the first request is served.
for _name, _model in _MODELS.items():
    register_model_validator(_name, _model)
