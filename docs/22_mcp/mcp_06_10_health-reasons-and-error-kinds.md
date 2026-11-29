---
title: "MCP Health Reasons and Error Kinds"
area: mcp
tags:
  - mcp
  - health-reasons
  - scheduling
related:
  - mcp_00_document-guide.md
  - mcp_06_01_configuration-file-inventory.md
  - agent_08_03_configuration-tools-memory.md
---

# MCP Health Reasons and Error Kinds

## Health Reasons Priority

When probing an HTTP MCP server via `/health`, structured fields are returned that determine both LIFECYCLE actions and display reasons.

`McpProbeResult` carries `restart_recommended` (true if the health endpoint says so, or `lifecycle_state == FAILED`), `operator_action_required` (true only if the health endpoint sets it), and a derived `health_reason`.

Priority for deriving `health_reason`:

| Priority | Condition | Result |
|-----------|-----------|--------|
| 1 | The `/health` body has a `reason` (fallback `message`) string | That string |
| 2 | No body reason and the health endpoint set `operator_action_required` | `"operator_action_required"` |
| 3 | No body reason and `restart_recommended` is true | `"restart_recommended"` |
| - | All other cases | Empty string |

The `restart_recommended` field has two different sources with distinct semantics:

1. **From the `/health` endpoint**: Indicates proactive recommendation from the server itself.
2. **From `LifecycleProtocol.ensure_ready()`**: Set when `lifecycle_state == FAILED` — indicates reactive detection based on transport layer failures.

Both are treated equally at the display level.

#### Degraded Reasons Are Not Stored

The `/health` body reason is used for display only; `record_failure()` takes no reason argument.


`McpServerHealthRegistry` does not store a degraded reason. A server's state changes only through `record_failure()` (`DEGRADED` below the failure threshold, `UNAVAILABLE` at or above it) and `record_success()` (back to `HEALTHY`, clearing the failure count).

#### Degraded Reason-Code Vocabulary

The reason codes a `/health` body reports are a closed vocabulary defined once by the shared health contract (`scripts/shared/mcp_health_contract.py`), the single definition both sides read:

| Code | Meaning |
|------|---------|
| `config_missing` | A prerequisite the server needs is not configured |
| `server_unavailable` | Availability hint: the server is in the `UNAVAILABLE` circuit state |
| `half_open_trial_in_progress` | Availability hint: a recovery trial is in progress |

- Producers may emit only these codes, and the same set is the vocabulary for a capability entry's reason.
- A code outside the set is not accepted as an unknown value: the strict parser rejects the body as a contract violation, so a mistyped name fails at parse time rather than at comparison.
- The canonical constants are owned outside the contract module: `config_missing` by `result_dto.py` and the two availability hints by `mcp_health.py`. The contract references them instead of redefining them, which is what makes a mistyped name fail at import.
- The vocabulary is a parse-time rule for the body. It does not store a reason per server, consistent with "Degraded Reasons Are Not Stored" above.

##### mdq Readiness Conditions

The mdq health path names the condition its probe observed as a `details` entry, `readiness_condition`. Each condition reports through the closed vocabulary above; the condition names themselves are neither capability states nor reason codes, and both closed sets are unchanged.

| Readiness condition | Capability state it reports | Reason code |
|---------------------|-----------------------------|-------------|
| `healthy` | `ok` | none |
| `rebuild_in_progress` | `degraded` | none |
| `degraded` | `degraded` | none |
| `inconsistent` | `degraded` | none |
| `failed` | `unavailable` | none |

- A condition reports its state without a reason code, so the mapping adds no code and no new producer rule. A condition that does not block readiness still reports its state, and `ready` is derived from the dependency result plus the posture's validated flag, not from the condition name alone.
- A reason code appears only when a dependency or configuration check supplies one: `config_missing` for a prerequisite that is not configured, and `server_unavailable` when the corpus cannot be served at all. A `failed` condition therefore reports `unavailable` with no code when nothing else supplies one.
- The condition names are internal labels for what the probe observed, so they are not part of the parse-time rule and a body carrying one as a reason is a contract violation. Proven by `tests/mcp_servers/mdq/test_mdq_health_endpoint.py` (`test_details_names_the_readiness_condition`, `test_definition_refusal_names_the_failed_condition`, `test_degraded_body_names_the_capability_as_unavailable`) and `tests/mcp_servers/mdq/test_mdq_health_posture.py` (`test_empty_index_over_rows_is_not_validated_and_refuses_bind`). The `healthy` and `failed` rows of the table are the ones pinned by tests; the three middle rows are the mapping as the code applies it, and no test drives a `rebuild_in_progress`, `degraded`, or `inconsistent` condition, so those rows carry no test provenance.

---

## Availability Hint Reason Codes

When a tool call is rejected by the circuit breaker, the structured tool result may carry a dynamic availability hint whose reason is one of the two availability-hint codes of the closed vocabulary above:

| Code | Circuit state at rejection | `retry_after_seconds` |
|------|---------------------------|----------------------|
| `server_unavailable` | `UNAVAILABLE` | Cooldown remainder in seconds (rounded up) |
| `half_open_trial_in_progress` | `HALF_OPEN` | Absent |

- The codes are derived from the circuit state at rejection time, not from the `/health` body. They are not a stored per-server field, consistent with "Degraded Reasons Are Not Stored" above.
- `retry_after_seconds` is a computed cooldown remainder, present only for the unavailable case, and is never stored.
- Boundary: the codes never gate, reroute, or retry a call, and they do not change LLM tool visibility (ADR-003 Decision 17). The reason set is closed and never carries server-supplied free text.

## Static Availability vs Dynamic Health in Diagnostics

`/mcp status` shows two separate labeled values per server:

- `Static visibility: visible|excluded` — the config-derived fact (startup_mode=none means the server's tools are excluded from the LLM tool surface).
- `Dynamic health: <state>` — the circuit state, optionally followed by `reason=<code>` and `retry_after=<seconds>`.

Static visibility is computed once at startup and is unchanged by any dynamic health state or hint.

---

## Difference Between Tool Errors and Transport Errors

In an MCP server, errors are divided into two categories:

1. **Transport Error**: Failures in communication itself, such as network issues, timeouts, or server unreachability.
2. **Tool Error**: The server is reachable, but a specific tool execution failed (e.g., invalid arguments, upstream API error).

Transport errors affect the MCP server's health state (`McpServerHealthRegistry`). Tool errors do not — the server is operating normally, but a specific tool call failed.

#### Error Counter Tracking

Per-server tool and transport error counters are kept in memory by `ToolTransportInvoker` (inherited by `ToolExecutor`) and drive no automatic warning or threshold. The similarly named `AgentContext.stats.stat_tool_errors` is a separate agent-session aggregate for `/stats`.

#### Audit Log Detail Verification

Each `tool_exec` audit event carries `error_type` of `"tool"`, `"transport"`, or `""` (success); filter with `jq 'select(.error_type == "tool")' <log_dir>/audit.log`.

---

### Tool Scheduling and Serialization

An agent executes tool calls grouped by resource scope through a single DAG scheduler. Serialization is an intentional safety measure against concurrent writes to shared resources, not a configuration error. The triggers (`requires_serial`, `forced_serial`, resource read/write and write/write conflicts, `global_write_scope`) and the `ROUND_SERIALIZATION` log format are defined in [mcp_06_06](mcp_06_06_end-to-end-tool-call-tracing.md#serialization-of-side-effects); `serial_tool_calls` is described in [agent_08_03](../23_agent/agent_08_03_configuration-tools-memory.md).

#### Serialization Statistics via `/mcp status`

Running `/mcp status` allows you to view cumulative session statistics.

``` text
--- Tool Scheduling ---
  Serialization events this session: 5
  Tools affected by serialization:   12
```

These counters are reset upon agent restart. If the number of serialization events is high relative to total tool calls, it may be a candidate for adding `resource_scope_kind`/`resource_scope_keys` annotations or reviewing `requires_serial=False` — however, this should only be decided after analyzing which tools are causing them.

#### Before Optimization

Do not change `requires_serial` or `resource_scope_kind`/`resource_scope_keys` values without reviewing the serialization log data. The observability layer provides the necessary data for safe decision-making.

---

## Keywords

- health-reasons
- scheduling
- availability hint
- config_missing
- server_unavailable
- half_open_trial_in_progress
- retry_after_seconds
- static visibility
