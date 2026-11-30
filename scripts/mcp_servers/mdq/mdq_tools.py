#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/mdq_tools.py

MCP tool schema definitions for mdq-mcp server (inputSchema format).

Each `inputSchema` is generated from its strict request model through
`build_input_schema()`, so the contract a client discovers at `/v1/tools` is the
contract the server enforces at call time. Field descriptions live on the model
fields (`mdq_models.py`), not here.

Dependency direction: tools → models, request_contract
"""

from __future__ import annotations

from shared.tool_metadata import TOOL_FIELD_SET_VERSION

from mcp_servers.mdq.mdq_models import (
    GetChunkRequest,
    GrepDocsRequest,
    IndexPathsRequest,
    OutlineRequest,
    RefreshIndexRequest,
    SearchDocsRequest,
    StatsRequest,
)
from mcp_servers.models import McpTool
from mcp_servers.request_contract import build_input_schema

TOOL_LIST: list[McpTool] = [
    {
        "name": "search_docs",
        "description": "Search indexed Markdown documents using BM25/FTS5. Markdown-only, structure-aware retrieval: ATX headings and fenced code blocks are the supported features, the searchable text is the section body, and content inside a fence is not part of it.",
        "inputSchema": build_input_schema(SearchDocsRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "",
        "resource_scope_keys": {},
    },
    {
        "name": "get_chunk",
        "description": "Retrieve a Markdown chunk by ID. Markdown-only.",
        "inputSchema": build_input_schema(GetChunkRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "",
        "resource_scope_keys": {},
    },
    {
        "name": "outline",
        "description": "Get the heading hierarchy of a Markdown file. Structure-aware, Markdown-only.",
        "inputSchema": build_input_schema(OutlineRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "",
        "resource_scope_keys": {},
    },
    {
        "name": "index_paths",
        "description": "Index Markdown file paths into the MDQ store. Markdown-only ingestion.",
        "inputSchema": build_input_schema(IndexPathsRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": True,
        "agent_safety_tier": "WRITE_DANGEROUS",
        "side_effect_class": "local_write",
        "retry_policy": "never",
        "reconciliation_policy": "local_state",
        "idempotency_required": True,
        "preview_capability": "dry_run",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": True,
        "resource_scope_kind": "mdq_store",
        "resource_scope_keys": {},
    },
    {
        "name": "refresh_index",
        "description": "Incrementally refresh the index for changed Markdown files. Markdown-only.",
        "inputSchema": build_input_schema(RefreshIndexRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": True,
        "agent_safety_tier": "WRITE_DANGEROUS",
        "side_effect_class": "local_write",
        "retry_policy": "never",
        "reconciliation_policy": "local_state",
        "idempotency_required": True,
        "preview_capability": "dry_run",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": True,
        "resource_scope_kind": "mdq_store",
        "resource_scope_keys": {},
    },
    {
        "name": "stats",
        "description": "Return document/chunk counts and FTS5 index metadata for the Markdown store.",
        "inputSchema": build_input_schema(StatsRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "",
        "resource_scope_keys": {},
    },
    {
        "name": "grep_docs",
        "description": "Search Markdown chunks with a regex pattern. Structure-aware, Markdown-only: ATX headings and fenced code blocks are the supported features, the searchable text is the indexed section body, and content inside a fence is not part of it.",
        "inputSchema": build_input_schema(GrepDocsRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "",
        "resource_scope_keys": {},
    },
]

# Write/admin tools that require serialization and concurrency limits.
_WRITE_TOOLS = frozenset(("index_paths", "refresh_index"))
