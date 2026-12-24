---
title: "Shared Runtime and Execution Infrastructure — LLM and MCP Clients"
area: shared
tags:
  - shared
  - llm-client
  - mcp-client
related:
  - shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md
  - shared_03_04_runtime_and_execution-caching-and-reference.md
  - shared_00_document-guide.md
  - agent_08_03_configuration-tools-memory.md
  - mcp_03_01_dispatch-and-routing.md
  - agent_05_llm-and-streaming.md
  - mcp_06_01_configuration-file-inventory.md
  - agent_08_01_configuration-loading-agent-config.md
  - agent_06_01_tool-execution-and-approval-execution.md
---
# Shared Runtime and Execution Infrastructure

- Overview → [shared_00_document-guide.md](shared_00_document-guide.md)

## 9. `ToolExecutor` and Surrounding Concepts (`shared/tool_executor.py`)

**Responsibility:** Core engine for tool dispatching — handles tool → server resolution, concurrency limits, health gating, and transport communication.

**Result contract:** `ToolCallResult` (see [shared_02_02](shared_02_02_types_and_protocols-tool-and-execution-dto.md)).

**Execution Flow:** Resolve `tool_name` → `server_key` via `ToolRouteResolver`, then run the gate chain in the order stated on [shared_03_02](shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md): health check, disabled-server gate, lifecycle readiness, transport resolution, per-server semaphore execution; return `ToolCallResult`.

**Health Gate:** `McpServerHealthRegistry.is_unavailable()` blocks dispatch when `UNAVAILABLE`; states and transitions are described in [shared_03_04](shared_03_04_runtime_and_execution-caching-and-reference.md).

**Concurrency Behavior:** `concurrency_limits` maps `server_key` → max concurrent calls; semaphore-based throttling in `ToolTransportInvoker`; tool-call-batch parallel/serial scheduling is unified under a single path — `agent/tool_runner.py::_execute_with_dag()`, which delegates to `agent/tool_scheduler.py::build_execution_groups()`. `ctx.cfg.tool.serial_tool_calls=True` feeds `force_serial=True` into the scheduler instead of selecting a different execution engine.

**Side-Effect Detection:** `build_execution_groups()` reads each call's `is_write` from `PreparedToolCall.spec` (resolved once during `agent/tool_preparation.py::prepare_tool_calls()`, sourced from `RuntimeToolRegistry.tool_spec_for_call()`) — an unregistered tool is rejected fail-closed during preparation and never reaches scheduling. See [agent_08_03_configuration-tools-memory.md](../23_agent/agent_08_03_configuration-tools-memory.md) for the scheduler's grouping rules.

**Routing:** `RuntimeToolRegistry` is the sole routing authority; unknown tools result in an immediate `ValueError` (see `shared_03_02` for the ownership split). `ToolRegistry` is seed data for startup drift validation only. For detailed routing info, see [mcp_03_01_dispatch-and-routing.md](../22_mcp/mcp_03_01_dispatch-and-routing.md) and [agent_06_01_tool-execution-and-approval-execution.md](../23_agent/agent_06_01_tool-execution-and-approval-execution.md).

---

## 10. `LLMClient` (`shared/llm_client.py`)

**Responsibility:** An HTTP client for LLM API communication featuring retry logic, SSE streaming, and error handling.

**Primary APIs:** `LLMClient` wraps `AsyncClient` with SSE streaming and error handling; construction parameters cover retry backoff, sampling limits, token/usage callbacks and the SSE tolerance settings.

**Error Behavior:** Transport and stream errors raise `LLMTransportError`, classified by kind (HTTP 429/503 are retryable, other HTTP statuses are fatal; connect, read-timeout, heartbeat-timeout, malformed-frame and premature-EOF kinds are distinguished). SSE heartbeat timeouts trigger retries if enabled; malformed chunks are retried up to `sse_malformed_retry` times before raising `MALFORMED_SSE_FRAME`. Retry exhaustion raises `LLMTransportError` with `partial_text` containing accumulated output.

**Retries:** `LLMClient` only streams. Reconnection uses exponential backoff starting from `retry_base_delay` and is bounded by `sse_reconnect_max`; there is no separate retry limit for non-streaming requests.

**Statistics (Instance-level):** the instance counts reconnects, heartbeat timeouts and parse errors. Partial completions are not accumulated: `LlmReconnectHandler.stream()` returns them but `LLMClient.stream()` discards them.

**Configuration:** hot reload is handled by `LlmHotConfigHandler` (see [shared_03_04](shared_03_04_runtime_and_execution-caching-and-reference.md)).

**Details:** For details on the streaming protocol and the internal implementation of the SSE parser, see [agent_05_llm-and-streaming.md](../23_agent/agent_05_llm-and-streaming.md).

---

## 11. `McpServerConfig` / `McpServerHealthRegistry`

`McpServerConfig` is defined in `shared/mcp_config.py`; `McpServerHealthRegistry` and `McpServerHealthState` are defined in `shared/mcp_health.py`. For a full field reference, see [mcp_06_01_configuration-file-inventory.md](../22_mcp/mcp_06_01_configuration-file-inventory.md) and [agent_08_01_configuration-loading-agent-config.md](../23_agent/agent_08_01_configuration-loading-agent-config.md).

**Overview:** Per-server transport config validated by `__post_init__` (URL scheme, timeout range, env type). The `McpServerHealthState` vocabulary is described in [shared_03_04](shared_03_04_runtime_and_execution-caching-and-reference.md).

> **Note:** `McpServerConfig.transport` uses the `TransportType` enum instead of a plain string. Related enums include `StartupMode` (none/persistent/subprocess). MCP auth enforcement is unconditional.

---

## Keywords

- shared
- llm-client
- mcp-client
