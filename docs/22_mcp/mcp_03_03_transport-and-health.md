---
title: "HttpTransport, McpServerHealthRegistry, and Tracing Correlation Keys"
area: mcp
tags:
  - mcp
  - transport
  - health-registry
related:
  - mcp_00_document-guide.md
  - mcp_03_01_dispatch-and-routing.md
  - mcp_03_02_tool-registry.md
  - mcp_03_04_tool-call-tracing-and-lifecycle.md
  - mcp_03_05_lifecycle-and-new-server.md
  - db_09_mcp_dedup_and_execution_snapshot.md
---

# HttpTransport, McpServerHealthRegistry, and Tracing Correlation Keys

## HttpTransport

`HttpTransport` (`shared/http_transport.py`) provides POST `/v1/call_tool` over httpx. `ToolTransportInvoker` instantiates and retains it; `ToolExecutor` only imports the `TransportError` type.

- If `cfg.auth_token` is not empty, `Authorization: Bearer <token>` is added.
- All transport-level failures (timeouts, non-2xx HTTP outside the tool-level set, malformed responses, exhaustion of retries) raise a `TransportError`; it never directly returns `is_error=True`.
- Transport error handlers catch `TransportError` and convert it to `ToolCallResult(error_type="transport")`.
- `set_session_id(session_id)` injects an `X-Session-Id` header into every request (via `ToolTransportInvoker`).
- **Retries:** Retries are performed on HTTP 429/502/503/504 and on non-timeout `httpx.RequestError` (e.g. connection errors). Side-effecting tools are retried more narrowly (see [Idempotency and retry](mcp_03_01_dispatch-and-routing.md#idempotency-and-retry)). The number of attempts is bounded, the delay between attempts for retryable HTTP statuses increases exponentially, and no sleep follows the last attempt. Only the final result (success or `TransportError` after all retries exhausted) is recorded in the McpServerHealthRegistry. The `TransportError` message (`"[Retry exhausted] ..."`) includes the tool name, the last retryable HTTP status (if any), the last request-error cause (`last_error=<class>: <message>`, when a non-timeout `httpx.RequestError` was retried), and the attempt count, in that order; raw response bodies are not included.
- **Status classification:** `/v1/call_tool` responses with tool-level statuses `400/403/404/409/422` do NOT raise `TransportError`; they return `ToolCallResult(is_error=True, error_type="tool")` with the server's reason (`detail` or `result` body field, raw-text fallback for any other body) and count as health-registry successes (`record_success`), so repeated tool errors never cool the server down — tool-level outcomes are server-domain results, not transport faults. `401`, all `5xx`, timeouts, malformed bodies and retry exhaustion remain `TransportError` and record health failures; `401` deliberately stays transport so auth faults remain visible.
- **Non-retryable errors:** HTTP timeouts (`httpx.TimeoutException`) and `HTTPStatusError` for status codes other than 429/502/503/504 and the tool-level set are propagated immediately without retries.

### Idempotency Key Contract and Durable Dedup

Key generation, transmission, server-side dedup, refusal codes, and retry rules are in [mcp_03_01](mcp_03_01_dispatch-and-routing.md#idempotency-and-retry); row states and replay rules are in [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md).

---

## McpServerHealthRegistry (`shared/mcp_health.py`)

The canonical and only import path is `shared/mcp_health.py`.

**State Transitions:**

``` text
HEALTHY ──(failure < threshold)──→ DEGRADED ──(failure × threshold)──→ UNAVAILABLE
   ▲                │                                                      │
   │            (record_success)                                (cooldown elapsed)
   │                │                                                      ↓
   └──(record_success)────────── HALF_OPEN (trial probe) ──────────────────┘
                                     │
                                   (failure)
                                     │
                                     ↓
                          UNAVAILABLE (cooldown reset)
```

| State | Condition |
|---|---|
| `HEALTHY` | No failures, or after a successful call |
| `DEGRADED` | number of failures < threshold |
| `UNAVAILABLE` | number of failures ≥ threshold; dispatch is blocked |
| `HALF_OPEN` | After the cooldown; allows one trial dispatch |

Semantics: `record_failure` increments the failure count (`HALF_OPEN` goes straight back to `UNAVAILABLE` with the cooldown reset); `record_success` resets the failure count and unavailable timestamp (`HALF_OPEN` goes to `HEALTHY`); `get_state` returns `HEALTHY` for unknown keys; `is_unavailable` returns `True` only while `UNAVAILABLE` and the cooldown has not elapsed, and transitions to `HALF_OPEN` as a side effect when the cooldown expires. Constructor parameters are `failure_threshold` and `half_open_cooldown_sec`; the cooldown is a fixed value, not exponential backoff.

**Shared Wiring (invariant):** one registry instance is created while the tool executor is built (`factory.py`) and shared by the writer (`ToolTransportInvoker`, holding the registry injected at construction via its `health_registry=` parameter and calling `record_failure`/`record_success`) and the readers (`AppServices.health_registry`, used by `McpStatusService.probe_all()` and dispatch gating through `is_unavailable()`). Because they hold the same object, transport failures are visible to dispatch gating and `/mcp status` without synchronization lag. Replacing or rebuilding the registry object (for example creating a second `McpServerHealthRegistry()`) would desynchronize writers and readers and break dispatch gating, so changes must keep a single shared instance.

---

## End-to-End Tool Call Tracing

Correlation keys (`X-Session-Id`, `X-Request-Id`, `server_key`, `tool_name`) are defined in [mcp_02_01](mcp_02_01_endpoints-and-transport.md#correlation-keys). To trace a single tool call, combine `X-Request-Id` (unique per call) and `X-Session-Id` (spans the entire session). The Agent audit record stores the server request id as `request_id` (record shape: [mcp_02_03](mcp_02_03_audit-logging-and-errors.md)).

### Example Success Path

1. The LLM emits a tool call; `ToolRouteResolver` resolves `server_key` (for example `file_read`).
2. The Agent POSTs `/v1/call_tool` with `X-Session-Id`.
3. The server answers with an `X-Request-Id` and `is_error=false`.
4. The Agent builds `ToolCallResult(output, is_error=False, request_id, server_key)`.
5. `audit_tool_exec()` appends a `tool_exec` event through the audit client to the audit store, carrying the call's `request_id`, with the record shape read from [mcp_02_03](mcp_02_03_audit-logging-and-errors.md).
6. `McpServerHealthRegistry.record_success(server_key)` keeps the state `HEALTHY`.

The failure path is in [mcp_03_04](mcp_03_04_tool-call-tracing-and-lifecycle.md).

## Keywords

- mcp
- HttpTransport
- McpServerHealthRegistry
- health state
- retry
- correlation keys
- tool call tracing
- end-to-end tracing
- transport
- health-registry
