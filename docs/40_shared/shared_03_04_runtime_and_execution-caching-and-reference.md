---
title: "Shared Runtime and Execution Infrastructure — Caching and Reference"
area: shared
tags:
  - shared
  - caching
  - reference
related:
  - shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md
  - shared_03_03_runtime_and_execution-llm-and-mcp-clients.md
  - shared_00_document-guide.md
  - shared_02_02_types_and_protocols-tool-and-execution-dto.md
  - shared_03_01_runtime_and_execution-config-and-logging.md
---
# Shared Runtime and Execution Infrastructure

- Overview → [shared_00_document-guide.md](shared_00_document-guide.md)

## 17. `McpServerHealthState` / `McpServerHealthRegistry` (`shared/mcp_health.py`)

Per-server health tracking for `ToolExecutor` dispatch gating, configured by a consecutive-failure threshold (`failure_threshold`) and a cooldown (`half_open_cooldown_sec`). `McpServerHealthState` is a closed four-member vocabulary:

| State | Dispatch | Transition |
| --- | --- | --- |
| `HEALTHY` | admitted | to `DEGRADED` on the first failure |
| `DEGRADED` | admitted (an observation below the threshold that gates nothing) | to `UNAVAILABLE` on `failure_threshold` consecutive failures |
| `UNAVAILABLE` | blocked until the cooldown window opens (circuit breaker open) | to `HALF_OPEN` after `half_open_cooldown_sec` |
| `HALF_OPEN` | at most one probe attempt | to `HEALTHY` on probe success; to `UNAVAILABLE` on probe failure (cooldown resets) |

A successful response from any state resets it to `HEALTHY` and clears the failure count and unavailable timestamp, which prevents an immediate re-`UNAVAILABLE` from stale counts. Unregistered keys report `HEALTHY` through the `get_state()` default and are never blocked by health. The registry gates admission only: it never routes, authorizes or retries. It stores no degraded reason.

---

## 18. `LlmPayloadHandler` (`shared/llm_reconnect.py`)

`parse_response()` accepts the raw parsed JSON dict (not `httpx.Response`), validates the `choices`/`message` structure, raises `ValueError` on invalid input and delegates usage parsing to `LlmSseHelpers.parse_usage()`, which invokes the optional `on_usage(prompt_tokens, completion_tokens)` callback.

---

## 19. `LlmHotConfigHandler` (`shared/llm_hot_config.py`)

Manages hot-reloadable config fields for `LLMClient`; `apply_config()` is a partial update that applies only non-`None` values (`None` leaves the existing setting unchanged). The hot-reloadable set (sampling limits and retry/SSE tolerance settings, not the endpoint) is defined by `HOT_CONFIG_FIELDS` in `shared/llm_hot_config.py`.

---

## 20. Reference Notes

- `ToolExecutor` does not cache tool results; there is no tool-result cache.
- The durable dedup store contract (lifecycle, state vocabularies, module family) is owned by [db_09_mcp_dedup_and_execution_snapshot.md](../41_db/db_09_mcp_dedup_and_execution_snapshot.md).

## Keywords

- shared
- caching
- reference
