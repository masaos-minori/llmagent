---
title: "Agent Configuration - ToolConfig and MemoryConfig"
area: agent
tags:
  - agent
  - configuration
related:
  - agent_00_document-guide.md
  - agent_08_01_configuration-loading-agent-config.md
  - agent_08_02_configuration-llm-rag.md
  - agent_08_04_configuration-mcp-approval-obs.md
  - agent_10_01_operations-and-observability-startup-and-health.md
---

# Agent Configuration

- Operations → [agent_10_01_operations-and-observability-startup-and-health.md](agent_10_01_operations-and-observability-startup-and-health.md)

## Purpose

Documents the structure and constraints of tool and memory configurations.

## Design Intent

### Tool Configuration

#### Safety

- A startup tool-definition mismatch or detected routing drift always aborts startup; there is no strict toggle. A key that is not part of the schema is rejected as an unknown key by the production config validator.
- `plan_blocked_tools` is an operational exception denylist on top of the plan-mode tier rule: a tool is blocked in plan mode unless it declares the `READ_ONLY` safety tier, and the list blocks the tools it names regardless of their declared tier.
- `masked_fields` replaces configured argument keys with `"***"` anywhere in the argument tree, at any depth (recursing through nested dicts and lists), before the values reach any sink: audit events, logger writes, the REPL tool-call line, the plan-mode blocked notice, and the approval preview. The default names are `content`, `old_text`, and `new_text`; an explicit `masked_fields` replaces the default. In addition to key-based replacement, string values under any other key are scrubbed for content-pattern secrets (the shapes are listed in [agent_10_01](agent_10_01_operations-and-observability-startup-and-health.md), Secret Masking), applied at every depth and idempotently; the shared masker `agent/secrets_masker.py` is the single source of these patterns. Dry-run output and error text pass the same masker before truncation ([agent_06_02](agent_06_02_tool-execution-and-approval-approval.md)) (Explicit in code — `scripts/agent/tool_result_formatter.py::mask_args`, `scripts/agent/tool_approval.py`).
- `allowed_tools` is the session tool whitelist; an empty value is valid and does not deny (base visibility applies) under `discovered`, and denies every tool at runtime (including after a config reload) under `explicit_allowlist`; the production validator does not reject it at load (Explicit in code — `scripts/shared/runtime_tool_registry.py` `apply_policy`).

#### Execution Control and Context Bloat

Loop limits (`max_tool_turns`, cycle-detection window, stagnation window `progress_stagnation_window`, consecutive-error and per-`(name, args)` retry limits) and context-bloat caps (`tool_result_max_llm_tokens` per result, `tool_results_turn_max_tokens` per turn) are plain bounds defined by `ToolConfig`. `serial_tool_calls = true` serializes all tool execution and bypasses the conflict graph (`force_serial`).

Two repeat guards have independent thresholds, both default 0 (disabled): `tool_empty_result_max_repeats` (consecutive empty results of one tool) and `tool_unavailable_repeat_max_repeats` (consecutive server-unavailable hints for one server). A value above 0 enables only its own guard.

#### Parallel Execution

`tool_concurrency_limits` maps a server key to its maximum concurrent calls. A configured positive value caps that server. A server with no entry is capped at the process-wide default concurrency ceiling. An explicit `0` or negative value opts out: the server stays unlimited, no per-server semaphore is created, and one warning is logged for that key. A key that names no configured server logs a warning and is not applied (Explicit in code — `scripts/shared/tool_transport_invoker.py`).

Scopes are not defined in `config/agent.toml`; each MCP server declares `resource_scope_kind`/`resource_scope_keys` (Schema 2.0 contract, mandatory fields) via `/v1/tools`, and the scope is resolved per call from the actual invocation arguments (Explicit in code — `shared/resource_scope.py::resolve_resource_scopes()`, `agent/tool_scheduler.py::build_execution_groups()`). Conflict grouping is per call id, not per tool name. Scheduling classes:

- Write tools with a resolvable scope (filesystem, git repo, GitHub repo, CI/CD workflow): calls whose scopes conflict are grouped into one connected component and run in order; non-conflicting groups run as a concurrent batch.
- Tools with `requires_serial = True` (index/store mutation tools and `shell_run`): serial barrier; `requires_serial` takes precedence over scope.
- Read and other unscoped tools: `parallel`, concurrent batch.

A write tool that declares a scope kind but whose scope value cannot be resolved from the arguments returns `("global:write",)` as a fail-closed fallback; it does NOT fall back to the tool name or an empty tuple. The per-tool declarations are canonical in the MCP documents (see [mcp_03_01](../22_mcp/mcp_03_01_dispatch-and-routing.md)).

### Memory Configuration

#### Activation Modes

Determined by the combination of `use_memory_layer`, `memory_embed_enabled`, and the state of the embedding circuit:

| `use_memory_layer` | `memory_embed_enabled` | Circuit | Mode |
|---|---|---|---|
| `false` | any | any | `disabled` |
| `true` | `false` | any | `fts-only` |
| `true` | `true` | open | `degraded` |
| `true` | `true` | closed | `hybrid` |

#### Embedding, Retention and Limits

- `memory_embed_url` is the embedding endpoint, owned by the Memory section, and must be non-empty when `memory_embed_enabled=True` (a `MemoryConfig` validation on the Memory section, not a cross-section read).
- `memory_local_only` rejects a non-loopback `memory_embed_url` at startup; the rejection itself is enforced by the runtime check in `scripts/agent/memory/embedding_client.py`.
- `memory_recall_unscoped` (default true, startup-only) also recalls memories stored without a repository identity. Set it to false once unrelated projects must not see those older entries; the stored rows are not changed.
- `memory_embed_enabled` enables embedding and KNN for memory search (startup-only).
- The keys of the retired dual memory model are not supported configuration (ADR-008). `memory_retention_days` and `memory_max_pinned` are defined nowhere in the current configuration and are historical record tracked under SHARED-003. `memory_max_inject_semantic` was removed from `MemoryConfig` and from `config/agent.toml`: a deployed file still carrying it is rejected as an unknown key by `ProductionConfigValidator` in `agent/production_config_validator.py`, which names the key with the generic unknown-key message. `memory_min_importance` and `agent_memory_max_startup_snippets` were removed the same way.
- `memory_max_content_chars` is a per-entry storage limit and the injected snippet length; it is validated between 1 and 500, the stored event content limit, so a larger configured value is rejected instead of being silently truncated.
- `memory_max_events_per_session` sets both extraction limits of one session. `memory_fts_limit` governs the FTS candidate limit only; the KNN candidate bound is a fixed constant. `memory_rrf_k` and `memory_recency_days` configure the hybrid retriever. All of them are applied where `_build_memory_services` in `scripts/agent/factory.py` constructs the layer, and their defaults live once in `scripts/shared/memory_defaults.py`.
- `memory_vector_max_distance` drops vector hits farther than this L2 distance at recall; duplicate detection is not affected. The code default `0` disables it, because every embedding model has its own distance scale. The shipped `1.0` was measured with Qwen3-Embedding-0.6B (Q8) on a small synthetic set (20 memories, 38 related and 26 unrelated queries): together with the content-word text rule it found 36 related queries and matched 2 unrelated ones. It is a starting value, not a calibrated one.
- `memory_embed_dim` is the Memory-side embedding dimension key: `MemoryConfig` carries it, the section builder reads it, and the startup check compares it with the store constant, so a deployment that configures a different value is stopped at startup.
- The RAG-side embedding dimension is not a config key: it is a fixed code-level constant (`scripts/shared/vector_validation.py::get_embedding_dims()`) used identically by `MemoryStore` and the RAG pipeline, and it is the value the comparison above reads.

The deduplication threshold (`memory_dedup_threshold`) is the only source of the `duplicate_of` link bound; its unit, default, and calibration status are in the [per-key reference](agent_08_01_configuration-loading-agent-config.md#memory).

## Responsibility Boundary

- **Canonical Source**: `Tool`/`Memory` sections in `config/agent.toml`.
- **Validation**: `agent/services/config_validators.py`.
- **Schema**: `ToolConfig` / `MemoryConfig` in `agent/config_dataclasses.py`.

## Keywords

- ToolConfig
- MemoryConfig
