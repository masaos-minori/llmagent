---
title: "Shared Types and Protocols - Tool and Execution DTOs"
area: shared
tags:
  - shared
  - types
  - dto
related:
  - shared_02_01_types_and_protocols-core-types.md
  - shared_02_03_types_and_protocols-reference.md
  - shared_00_document-guide.md
  - shared_03_04_runtime_and_execution-caching-and-reference.md
---
# Shared Types and Protocols - Tool and Execution DTOs

- Overview → [shared_00_document-guide.md](shared_00_document-guide.md)

## 6. `LLMUsage` / `LLMResponse` (`shared/types.py`)

`LLMUsage` (token counting) and `LLMResponse` (message, finish reason, usage wrapper). Decoupled from `llm_client.py` so callers can import DTOs without importing the full `LLMClient`.

---

## 6a. `ToolCallResult` (`shared/transport_dto.py`)

`ToolCallResult` is the standard result contract for all tool executions (transport) — includes output/error metadata, transport information, and audit info. The output is not truncated server-side; `server_key` is the routing target, the MCP `X-Request-Id` is empty when unavailable, and `source` is `"mcp"` for MCP calls and empty on error paths. `error_type` holds the classes `transport`, `tool` and `routing` plus the server-reported codes from the closed error-code vocabulary; it drives the health record (transport and lifecycle failures count as server health failures, a tool error result as a health success). The `dedup_state` field carries the dispatcher dedup branch reported by the server and is `""` when no branch applies; it stays an opaque `str` here because `shared` is an import-linter leaf and holds no dedup vocabulary. The optional typed `write_outcome` field carries the closed-vocabulary write outcome and is `""` when no outcome was classified (vocabulary and meanings: [mcp_02_03](../22_mcp/mcp_02_03_audit-logging-and-errors.md#write-outcomes)); `from_transport()` accepts the field and rejects values outside the vocabulary at the parser boundary.

---

## 7a. `ToolSpec` (`shared/tool_spec.py`)

A frozen dataclass of DAG scheduling metadata; `scripts/shared/tool_spec.py` owns the field list and each field's meaning. `agent/tool_preparation.py` builds one per approved tool call through `RuntimeToolRegistry.tool_spec_for_call()`, so `ToolSpec` is the per-call scheduler projection of a `RuntimeTool` entry; scheduling logic resides in `agent/tool_scheduler.py`. `RuntimeTool` is the metadata authority for retry policy, reconciliation policy, safety tier, and the full tool definition; `ToolSpec` carries none of those. The ownership split among the routing and metadata views is stated in [shared_03_02](shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md).

---

## 7c. `RuntimeTool` (`shared/runtime_tool.py`)

Represents normalized tool execution metadata (routing, LLM schema, scheduler metadata, side-effect detection, safety tier, approval requirement, argument validation relaxation) in a single type. `AgentSafetyTier` is defined locally as `Literal` types within this module to avoid circular imports due to `shared-is-leaf` constraints (not imported from `agent.tool_enums`).

`build_runtime_tool()` requires `is_write`, `requires_serial`, `resource_scope_kind`, `resource_scope_keys`, `agent_safety_tier`, `side_effect_class`, `retry_policy`, `reconciliation_policy`, `idempotency_required`, `preview_capability` and `policy_version` and rejects a missing or `None` value; no safety tier has a default. Among the remaining annotation fields, the defaults are conservative (not visible to the LLM, no capabilities, extra fields rejected). `allow_extra_fields` is a per-tool flag read during the preparation phase (before approval) and passed to argument validation.

---

## 7d. `RuntimeToolRegistry` (`shared/runtime_tool_registry.py`)

An in-memory registry holding `{name: RuntimeTool}`. `resolve()` returns `None` for unregistered names, while `get()` raises `KeyError` — designed to distinguish between "registered but missing annotations" and "non-existent in registry".

`apply_policy()` accepts plain mappings and sequences rather than agent-layer types (also due to `shared-is-leaf` constraints).

**MCP Discovery (`McpToolDiscoveryService`) populates the registry with real data, which is then connected via `ToolExecutor.set_runtime_registry()`.**

**Verification-outcome caution:** the routing and safety-tier drift checks report `passed`, `skipped`, or `failed`. A `skipped` result names a reason (no live data, or discovery not run) and must not be read as a verified check; only `passed` means the comparison actually ran.

---

## 7e. `ToolDefinition` (`shared/tool_registry.py`)

Immutable tool definition — each tool belongs to exactly one MCP server.

**Boundary Conditions:** `name` and `server_key` are the fields validation reads
(`shared/tool_routing_validation.py`). The authoritative tool schema for LLMs is the
`TOOL_LIST` from each server's own `tools.py`, not from this `ToolRegistry`.

`ToolRegistry` handles static tool ownership only; it is not a runtime route resolver. Live `/v1/tools` responses are used solely for startup drift validation, not for runtime routing decisions.

---

## 9. `ShellPolicy` (`shared/protocols/shell.py`)

An immutable `frozen=True` dataclass — has no dependencies on FastAPI, MCP, or agents (depends only on `shared` → external). Used by `mcp_servers/shell/shell_service.py` (`ShellService`) as its configuration object.

**Failure Intent:** `__post_init__` raises `ValueError` for an unknown `kill_policy` or `sandbox_backend` and for out-of-range timeout, output, memory or grace limits, so an invalid policy cannot be constructed.

Purpose: To decouple shell execution policy from MCP server implementations.

## Keywords

- shared
- types
- dto
