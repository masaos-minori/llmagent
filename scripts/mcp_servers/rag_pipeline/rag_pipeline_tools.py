#!/usr/bin/env python3
"""scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py

MCP tool schema definitions for rag-pipeline-mcp server (inputSchema format).

Each `inputSchema` is generated from its request model in `rag_pipeline_models.py` through
`build_input_schema()`, so the published schema and the argument validation share one source.
"""

from __future__ import annotations

from shared.tool_metadata import TOOL_FIELD_SET_VERSION

from mcp_servers.models import McpTool
from mcp_servers.rag_pipeline.rag_pipeline_models import (
    RagDebugRequest,
    RagDeleteDocumentRequest,
    RagListDocumentsRequest,
    RagRunRequest,
)
from mcp_servers.request_contract import build_input_schema

TOOL_LIST: list[McpTool] = [
    {
        "name": "rag_run_pipeline",
        "description": "Run the full RAG pipeline (MQE→Search→RRF→Rerank→Dedup→Augment) for multi-format, semantic retrieval. Production-ready.",
        "inputSchema": build_input_schema(RagRunRequest),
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
        "resource_scope_kind": "",
        "resource_scope_keys": {},
    },
    {
        "name": "rag_debug_pipeline",
        "description": "Run the RAG pipeline and return all intermediate stage outputs for debugging. Multi-format, semantic retrieval. Production-ready.",
        "inputSchema": build_input_schema(RagDebugRequest),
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
        "resource_scope_kind": "",
        "resource_scope_keys": {},
    },
    {
        "name": "rag_list_documents",
        "description": "List indexed documents in the production RAG store (multi-format: PDF, HTML, text, code, Markdown).",
        "inputSchema": build_input_schema(RagListDocumentsRequest),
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
        "resource_scope_kind": "",
        "resource_scope_keys": {},
    },
    {
        "name": "rag_delete_document",
        "description": "Delete a document and all its chunks from the production RAG store by URL (multi-format store).",
        "inputSchema": build_input_schema(RagDeleteDocumentRequest),
        "status": "production",
        "config_dependent": False,
        "is_write": True,
        "agent_safety_tier": "WRITE_DANGEROUS",
        "side_effect_class": "local_write",
        "retry_policy": "same_logical_call_only",
        "reconciliation_policy": "local_state",
        "idempotency_required": True,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": True,
        "resource_scope_kind": "rag_store",
        "resource_scope_keys": {"url": "non_escalating"},
    },
]
