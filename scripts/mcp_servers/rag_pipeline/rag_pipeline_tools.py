#!/usr/bin/env python3
"""scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py

MCP tool schema definitions for rag-pipeline-mcp server (inputSchema format).
"""

from __future__ import annotations

from shared.tool_metadata import TOOL_FIELD_SET_VERSION

from mcp_servers.models import McpTool

TOOL_LIST: list[McpTool] = [
    {
        "name": "rag_run_pipeline",
        "description": "Run the full RAG pipeline (MQE→Search→RRF→Rerank→Dedup→Augment) for multi-format, semantic retrieval. Production-ready.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Original user query.",
                },
                "history_context": {
                    "type": "array",
                    "items": {"type": "string", "maxLength": 1000},
                    "maxItems": 10,
                    "description": "Recent user utterances used only for MQE.",
                },
                "debug": {
                    "type": "boolean",
                    "description": "Return intermediate outputs when true.",
                },
            },
            "required": ["query"],
        },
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
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Original user query.",
                },
                "history_context": {
                    "type": "array",
                    "description": "Recent user utterances used only for MQE.",
                    "items": {"type": "string", "maxLength": 1000},
                    "maxItems": 10,
                },
            },
            "required": ["query"],
        },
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
        "inputSchema": {
            "type": "object",
            "properties": {
                "lang": {
                    "type": "string",
                    "enum": ["ja", "en"],
                    "description": "Filter by language ('ja' or 'en').",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                    "description": "Max results (1 to 200, default 20).",
                },
            },
            "required": [],
        },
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
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Exact document URL to delete.",
                },
            },
            "required": ["url"],
        },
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
