---
title: "Shared Runtime and Execution Infrastructure — Tool Executor and Infrastructure"
area: shared
tags:
  - shared
  - tool-executor
  - infrastructure
related:
  - shared_03_03_runtime_and_execution-llm-and-mcp-clients.md
  - shared_03_04_runtime_and_execution-caching-and-reference.md
  - shared_00_document-guide.md
  - agent_08_03_configuration-tools-memory.md
---
# Shared Runtime and Execution Infrastructure

- Overview → [shared_00_document-guide.md](shared_00_document-guide.md)

## 4. `ToolExecutor` (`shared/tool_executor.py`, `shared/tool_executor_helpers.py`)

`ToolExecutor` inherits from `ToolTransportInvoker`; `apply_config()` enables hot-reloading. Each logical call runs the gate chain in a fixed order: health check, disabled-server gate, lifecycle readiness, transport resolution, per-server semaphore execution. Retries inside the transport do not re-run these gates.

Parallel/serial determination for tool call batches is delegated to `agent/tool_scheduler.py::build_execution_groups()`, which references the `is_write` flag registered in `RuntimeToolRegistry` (see [shared_03_03](shared_03_03_runtime_and_execution-llm-and-mcp-clients.md)). `tool_hash_key()` returns an MD5 hash used for failure tracking, not as a cache key.

**Concurrency admission** (`tool_concurrency_limits`, per server key): the shared-layer rule has five cases.

| Case | Meaning |
| --- | --- |
| configured positive value | caps that server at the configured value |
| no entry for the server | caps at the process-wide default ceiling |
| `0` | opts out: the server stays unlimited, one warning per key |
| negative value | opts out: the server stays unlimited, one warning per key |
| unknown server key | reported once at construction, never applied |

A limit value that is not an `int`, including `bool` and `float`, is refused at construction. Caution: a `0` or negative value removes the per-server concurrency protection, and its unlimited meaning awaits owner approval (Needs confirmation; see NC-021). The canonical statement of the five cases lives in [agent_08_03_configuration-tools-memory.md](../23_agent/agent_08_03_configuration-tools-memory.md).

**Error taxonomy for operators.** Each `ToolCallResult` failure class carries its health effect, dispatch stage and retry decision:

| Class | Health effect | `dispatch_stage` | Retry decision |
| --- | --- | --- | --- |
| `routing` | none | empty | agent layer; no dispatch happened |
| `tool` (gate rejection) | none recorded by the gate | empty | agent layer |
| `transport` (lifecycle failure) | health failure recorded | empty | agent layer; nothing was sent, so no in-call retry applies |
| `transport` (transport failure) | health failure recorded | the stage the transport reported (`sent` or `response`) | transport in-call retry, then the agent layer; a reported stage keeps the failed call out of replay |
| `tool` (tool outcome) | recorded as a health success | empty | agent layer |

The shared layer decides no retry. The availability hint carried by the two health-gate rejections is advisory: it never gates, reroutes or retries.

---

## 4a. `ToolRegistry` / `route_resolver` / `tool_routing_validation` (Tool Ownership and Routing)

**Separation of Concerns:**
- `shared/runtime_tool_registry.py`: **Routing Authority** (the sole source of truth). Constructed via `McpToolDiscoveryService` through live `/v1/tools` discovery and connected via `ToolExecutor.set_runtime_registry()`.
- `shared/tool_registry.py`: **Input for Drift Detection** (not used for routing). Populated at import time by `frozenset` groups from `tool_constants.py`.
- `shared/route_resolver.py`: `ToolRouteResolver` — resolves `tool_name` → `server_key`. **Refers exclusively to `RuntimeToolRegistry` for resolution; unknown tool names result in an immediate `ValueError`.**
- `shared/tool_routing_validation.py`: Validates consistency between configuration, live `/v1/tools` responses, and the registry (dedicated to drift detection; not used for runtime routing).

### `ToolRegistry` (`shared/tool_registry.py`)

`ToolRegistry` is the static ownership reference for `ToolDefinition` objects: `get_server_for_tool()` is a static ownership lookup, `get_tool_names()` retrieves tools by server, and the registered entries are the seed data for drift validation between config and live tool lists. It is not a runtime route resolver. `get_registry()` returns a global singleton that auto-registers tools from `tool_constants` upon first call.

`ToolDefinition.description` and `input_schema` are optional fields that default registration does not populate and that no caller reads. The authoritative tool schema for LLMs is the `TOOL_LIST` defined in each server's `tools.py`. Default registration maps the `tool_constants.py` category frozensets to their corresponding `server_key`. The four concepts stay separate with one owner each: static ownership (`ToolRegistry`), runtime routing (`RuntimeToolRegistry`, resolved by `ToolRouteResolver`), the LLM-visible schema (each server's own `TOOL_LIST`), and the per-call scheduling view (`ToolSpec`).

### `ToolRouteResolver` (`shared/route_resolver.py`)

Resolves `tool_name` → `server_key` using `RuntimeToolRegistry` as sole authority; raises `ValueError` for unresolved names.

**Current behavior:**
- `resolve()` consults `runtime_registry` only; when it has no match, `ValueError` is raised (no fallback).

### Validation functions (`shared/tool_routing_validation.py`)

`validate_routing_against_live`/`all` return an empty dictionary if no drift is detected. The two safety-tier checks in this module compare the reference seed registry with the live `RuntimeToolRegistry` and return drift findings; they return empty lists when no runtime registry is available, and neither is a gate on a configuration map.

## 4b. `LifecycleProtocol` (`shared/tool_lifecycle.py`)

`LifecycleProtocol` is the minimum protocol (`ensure_ready(server_key)`) for lifecycle managers injected into `ToolExecutor`. Implementations reside on the MCP side (see MCP documentation).

---

## 5. `token_counter` (`shared/token_counter.py`)

Calls `POST {tokenize_url}/tokenize` for exact counts (`is_exact=True`); otherwise, it falls back to category-based character-to-token estimation (per-category ratios defined in the token counter implementation), returning an estimated count (`is_exact=False`). Connection errors fail silently to the fallback.

Category-based estimation improves accuracy for multilingual text and structured tool payloads. Token estimation returns `(total_tokens, breakdown: dict[str, int])` including category-specific counts.

---

## 6. `otel_tracer` (`shared/otel_tracer.py`)

`build_tracer` returns a `NoOp` stub when `enabled=False`; a `ConsoleSpanExporter` when `otlp_endpoint` is empty; or an `OTLP HTTP` exporter when an endpoint is set. It uses a private `TracerProvider` and does not affect the global OTel provider.

---

## 7. `git_helper` (`shared/git_helper.py`)

`get_repo_info` never returns `None` and does not raise for repository errors: on failure it returns `RepoInfoResult(success=False, failure_reason=...)`, with a distinct `failure_reason` per failure class (missing GitPython, invalid repository, permission, git and OS errors).

---

## 8. `formatters` (`shared/formatters.py`)

Small pure text helpers (truncation, key=value log formatting, size and Markdown-link formatting) and the snippet display limit constant. See `shared/formatters.py`.

## Keywords

- shared
- tool-executor
- infrastructure
