---
title: "Tool Registry: Drift Verification, Adding Tools, Cache and Concurrency"
area: mcp
tags:
  - mcp
  - routing
  - tool-registry
related:
  - mcp_00_document-guide.md
  - mcp_03_01_dispatch-and-routing.md
  - mcp_03_03_transport-and-health.md
  - mcp_03_04_tool-call-tracing-and-lifecycle.md
  - mcp_03_05_lifecycle-and-new-server.md
  - mcp_03_06_tool-runtime-availability-metadata.md
  - mcp_07_tool_schema_export_policy.md
  - mcp_06_09_startup-validation-behavior-tool_definitions_strict.md
---

# Tool Registry: Drift Verification, Adding Tools, Cache and Concurrency

The responsibility of `ToolRegistry` is to manage the ownership relationship from tools to servers, not as a schema registry. Runtime routing is exclusively authorized by `RuntimeToolRegistry`, and `ToolRegistry` is NOT used for routing decisions (see the "`RuntimeToolRegistry` and Live Discovery" section at the end of this document for details). `ToolRegistry` has one production use: input data for `McpToolDiscoveryService`'s drift detection. This use is a formalized architectural decision — see ADR-003 Decision Detail #15 / INV-04 (Decision Detail #15 approval pending, AAL-021). `agent/tool_policy.py::classify_operation_type()` takes the declared `side_effect_class` on the tool's `RuntimeTool` entry as its decision input: `read_only` resolves to READ, and a side-effect class is sub-classified into DELETE, EXECUTE, API_WRITE, or WRITE using the `tool_constants.py` frozensets, which are reference data only and decide no class by themselves. With no registry or an unregistered tool the function fails closed to UNKNOWN. Disagreement between a declared class and the reference sets is reported by `check_write_classification()`, per ADR-003 Decision Detail #8 and INV-03. The canonical source for the schemas of tools visible to the LLM is each server's `TOOL_LIST` ([mcp_07_tool_schema_export_policy.md](mcp_07_tool_schema_export_policy.md)).

## Responsibilities

| Concern | Owner | Source of truth |
|---|---|---|
| Routing (tool name to server) | `RuntimeToolRegistry` through `ToolRouteResolver.resolve()` | live `/v1/tools` discovery |
| LLM exposure | `RuntimeToolRegistry.llm_tool_definitions()` (`enabled_for_llm`, taken from the entry's `enabled`) | the server's `TOOL_LIST` entry |
| Scheduling metadata (`is_write`, `requires_serial`, scopes) | `RuntimeToolRegistry.tool_spec_for_call()` | the server's `TOOL_LIST` entry |
| Drift detection at startup | `validate_routing_against_live()` over the static `ToolRegistry` | `shared/tool_constants.py` frozensets |
| Safety tier | the tool's `agent_safety_tier` declaration | the server's `TOOL_LIST` entry |

The static `ToolRegistry` never decides routing, LLM exposure, or approval.

## Drift Verification

### Drift validation

`validate_routing_against_live()` (`shared/tool_routing_validation.py`) detects drift between the static registry and the live tool lists.

| Function | Comparison Target | When Called |
|---|---|---|
| `validate_routing_against_live()` | live `/v1/tools` vs. Registry | At startup (`McpToolDiscoveryService` drift verification) |

> **Startup Verification Semantics** — `validate_routing_against_live()` compares the live `/v1/tools` against the static ownership registry, and `McpToolDiscoveryService` surfaces its findings at startup. For startup validation behavior, see [mcp_06 Startup Validation Behavior](mcp_06_09_startup-validation-behavior-tool_definitions_strict.md#startup-validation-behavior).

A detected drift at startup is FATAL and aborts startup (no toggle). To resolve it, make the owning server's `/v1/tools` response and the static registry source (`shared/tool_constants.py`) agree.

A registered tool listed in `CONFIG_GATED_TOOLS` is exempt from the registry-versus-live absence check, because its server withholds it until a config prerequisite is met. Currently this is `browser_fetch`, which web-search-mcp withholds while `browser_allowed_domains` is empty. The absence of any other registered tool, and any live tool name that is not in the registry, is still drift. (`CONFIG_GATED_TOOLS` in `scripts/shared/tool_constants.py`)

### Adding a New Tool

For detailed procedures, refer to [Adding a new tool](mcp_03_05_lifecycle-and-new-server.md#adding-a-new-tool). The static frozensets are drift-detection input only, not a routing input.

### Verification

After registration is complete, run the routing tests (`tests/shared/test_tool_constants.py`, `tests/shared/test_route_resolver.py`); all must pass. Restart the agent and verify that no `Routing drift` finding appears in the startup logs; a drift finding is always FATAL and aborts startup.

### Concurrency Limits

The `tool_concurrency_limits` table (`{"server_key": N}`) limits concurrent calls per server to `N`; it reaches `ToolTransportInvoker` as `concurrency_limits`. Implemented as lazily generated `asyncio.Semaphore`. An unknown server key only produces a warning log.

### Side-effect Detection

Parallel/serial determination is owned by the DAG scheduler and reads `PreparedToolCall.spec.is_write`, resolved via `RuntimeToolRegistry` before the approval phase. Unregistered tools, or calls without a `RuntimeToolRegistry` connection, are rejected in the preparation phase (fail-closed) and never reach scheduling. `serial_tool_calls` is passed to the scheduler as `force_serial` rather than selecting another engine. Details: [mcp_03_01](mcp_03_01_dispatch-and-routing.md#serialization-mechanism-integrated-into-a-single-scheduler).

### Safety Tier Verification

- `check_tool_safety_tiers()`: reports reference-seed tools with no entry in the live `RuntimeToolRegistry` — a seed tool whose producer declared no tier is reported as drift. Findings only; no startup caller (used by `verify_tool_safety_tiers()`). Startup covers safety tiers and routing drift at tool discovery: schema-2.0 entry validation rejects an undeclared `agent_safety_tier`, and live routing drift is FATAL.
- `check_unknown_tool_safety_tiers()`: the mirror check over the live registry — entries present there but absent from the reference seed. Findings only; no production caller, used only by `tests/shared/test_tool_safety_tiers.py`.
- Both functions return an empty list when no runtime registry is available. No caller may use their results to classify a tool.

### ToolSpec

`ToolSpec` (`shared/tool_spec.py`, frozen) carries the execution metadata of one approved tool call: `call_id`, `name`, `args`, kind-prefixed `resource_scopes`, `requires_serial`, `is_write`. It is built per call by `RuntimeToolRegistry.tool_spec_for_call()` and consumed by the scheduler as a `dict[str, ToolSpec]` keyed by `call_id`; see [mcp_03_01](mcp_03_01_dispatch-and-routing.md#data-source-for-dag-scheduling).

### `RuntimeToolRegistry` and Live Discovery

`RuntimeToolRegistry` (`shared/runtime_tool_registry.py`) is separate from `ToolRegistry`. `McpToolDiscoveryService` (`agent/services/mcp_tool_discovery.py`) fetches `/v1/tools` live from each HTTP MCP server and validates the response shape; the fetch and response/entry validation live in `agent/services/mcp_tool_discovery_fetch.py`, and registry building in `mcp_tool_discovery_registry.py`. The fields every entry must declare, and the single enforcement point (`shared/resource_scope.py::validate_tool_schema_v2()`), are defined in the Tool Entry Contract of [mcp_07](mcp_07_tool_schema_export_policy.md). A tool with missing or invalid fields is excluded from the registry; silent default application is not allowed. Tools with duplicate names across servers are excluded and a `FATAL` `StartupCheckOutcome` is returned regardless of `required`; startup propagates it via `pipeline.add_fatal()` and aborts.

Discovery runs at startup and the result is connected through `ToolExecutor.set_runtime_registry()`. `ToolRouteResolver.resolve()` refers only to `RuntimeToolRegistry`. `ToolRegistry` is NOT used for routing decisions—it functions solely as drift detection data for the `tool_constants.py` frozenset (see the explanation at the beginning of this document; `agent/tool_policy.py::classify_operation_type()` does not consult `ToolRegistry` — see ADR-003 Decision Detail #8).

## Keywords

- mcp
- routing
- ToolRegistry
- ToolSpec
- concurrency limits
- side effect detection
- routing drift
- tool safety tiers
- RuntimeToolRegistry
- McpToolDiscoveryService
