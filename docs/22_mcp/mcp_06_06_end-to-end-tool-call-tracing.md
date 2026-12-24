---
title: "End-to-End Tool Call Tracing"
area: mcp
tags:
  - mcp
  - tracing
  - observability
related:
  - mcp_06_01_configuration-file-inventory.md
  - mcp_03_03_transport-and-health.md
  - db_09_mcp_dedup_and_execution_snapshot.md
---
# End-to-End Tool Call Tracing

To trace a failed tool call through agent, transport, and server logs, follow these steps:

1. The Agent records the call identity as `request_id` on its audit records. Records are read through the store by the bounded read path the canonical audit runbook [mcp_06_05](./mcp_06_05_reading-audit-logs.md) states; the record shape is owned by [mcp_02_03](./mcp_02_03_audit-logging-and-errors.md#audit-log-format), so this step names the identifier to join on rather than a command to run.
2. The server-side `mcp_tool_exec` record for the same call carries the same `request_id`, so the Agent-side record and the server-side record join on it.
3. The same value is returned as the `X-Request-Id` response header, which is the header the server read for its record.
4. Check the health status of the `server_key` at that time in `<log_dir>/agent.log`.
5. If the health status has changed: check the current DEGRADED/UNAVAILABLE state and `health_reason` via `/mcp status`. Note that automatic restarts are not performed (for subprocess-mode servers, `ensure_ready()` will only attempt a restart during the next tool dispatch).

---

## Error Type Distinction in Audit Records (Agent Side)

**Regarding cross-layer correlation:** every audit record is one contract event appended through the single client entry point to one store, owned by the Audit Writer (ADR-018), so records share the same correlation fields — `session_id`, `task_id`, `request_id`, and the hashed logical call key — and join to each other on the values they carry (see [mcp_02_03](./mcp_02_03_audit-logging-and-errors.md#approval-correlation)). The file-write completion record and the file-delete intent and completion records take `session_id`, `request_id`, and the logical call key (also written as `operation_id`) from the identity the server binds around each dispatch (`bind_call_identity()` in `scripts/mcp_servers/file/common.py`); a programmatic call with no HTTP request leaves them empty. The GitHub writer (`scripts/mcp_servers/github/github_service_security.py`) passes its bound call identity to `build_event()` as `session_id`, `request_id`, and `operation_id`, so a GitHub record can be joined to the Agent-side record on `operation_id` and this document's join passages below name by its hashed key ([mcp_02_03](./mcp_02_03_audit-logging-and-errors.md#approval-correlation)).

The agent-side audit event carries the error classification in `error_code` — `error_type` is the argument name in `scripts/agent/tool_audit.py`, which records it as the contract field. See `scripts/agent/tool_audit.py` for the exact values and their assignment logic.

`error_code` is a member of the closed vocabulary `ERROR_CODES` (`scripts/audit_store/events.py`), or empty when no failure occurred. It holds the code the server or the Agent reported; `transport` (server or network issue) and `tool` (tool-level failure) are the classes used when the server reported no code.

## Idempotency and Dedup Fields in the Audit Trace

The `details_json` of the agent-side `tool_exec` record carries `operation_type`, `resource_scope`, the argument preview keys (`args_preview_length`, `args_preview_hash`, `args_preview_truncated`), `artifact_uri` (only when non-empty), and the following two:

| details_json key | Presence | Content |
|---|---|---|
| `execution_snapshot_json` | always | Canonical JSON of the deployment fingerprint captured at call start: `deployed_rev`, `git_sha`, `config_hash`, per-DB `schema_versions`. Values are hashes only — never config contents or result bodies. |
| `dedup_state` | only when non-empty | The dispatcher dedup branch taken: `duplicate_hit`, `in_progress`, `outcome_unknown`, `replay_unavailable`, `replayed`, `store_error`, `lease_conflict`, `reconciliation_required`, `interrupted`. Empty for freshly executed or non-dispatch-originated calls. |

The call is dispatched under the uuid7 logical call id generated once at tool-call preparation
(`scripts/agent/tool_preparation.py::_new_logical_call_id`) and read through the accessor
(`scripts/agent/tool_call_identity.py::_logical_call_id`), the same value the transport carries as
`X-Idempotency-Key`. The
audit record carries the hashed key as `idempotency_key_hash`, never the raw value; the durable
store that keys on the raw id is [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md). To
follow one call, join on `request_id` and `idempotency_key_hash` as described at the top of this
document.

Two records of one operation join on the logical call id, `args_hash`, and `call`. `call` is
`operation_id` in the contract (`scripts/audit_store/events.py`), and the GitHub writer passes the
logical call id into it (`scripts/mcp_servers/github/github_service_security.py`), so the intent
record and the completion record of one operation share the three values. The Agent-side pair is
told apart by `outcome`: `allowed` for the intent record appended before dispatch and `ok` for the
completion record written after the result (`scripts/agent/tool_result_audit.py`), because `phase`
is an `mcp_tool_exec` detail key and not a `tool_exec` one (owner decision of 2026-12-06). On the
Agent side `args_hash` is the same value in the audit records and in `tool_call_state.args_hash`
(`_canonical_args_hash` in `scripts/agent/tool_preparation.py`); the dedup ledger uses its own
argument hash, so `args_hash` is not a join key between the ledger and the audit store, and those
two join through `idempotency_key_hash`. The GitHub records carry `phase` directly: `intent` before
the API call, `completion` after an applied
write (`_write_github_audit_log()` in `scripts/mcp_servers/github/github_service_security.py`). The two phases of one
operation are the record shape described in
[mcp_02_03](./mcp_02_03_audit-logging-and-errors.md#audit-log-format), which owns the shape.

## Identity Fields in the Audit Trace

| Field | Content |
|---|---|
| `idempotency_key_hash` | Hash of the uuid7 logical call id, carried hashed and never raw. The transport carries the raw id as `X-Idempotency-Key` and the durable store keys on it ([db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md)). |
| `call_id` | The same logical call id, named `call_id` on the preparation-phase execution context (`tool_call_identity._logical_call_id()` in `scripts/agent/tool_call_identity.py`). It is the sole key of the `tool_call_state` row and the `call` field of a GitHub dedicated audit record; nothing is derived from other ids. |
| `turn_id` | The turn id the call belongs to. |
| `task_id` | The workflow task id, on audit events and on the `transport_failure` diagnostic record. |
| `task_linkage` | The workflow task id the call belongs to. |
| `workflow_id` | Generated by the workflow engine at workflow start (`ctx.workflow.workflow_id`); observed as the `workflow_id` field of agent-side audit events. A mandatory writer refuses when it cannot resolve it; a best-effort writer counts and reports the failure and skips the record (`_workflow_id_or_count()` in `scripts/agent/tool_audit.py`). |
| `session_id` | Generated by the session layer (`ctx.session.session_id`); observed as the `session_id` field of agent-side audit events and as the `session` field of a GitHub dedicated audit record. Empty when the call has no session identity. |
| `request_id` | The transport request identity carried by `ExecutionContext.request_id` (`scripts/mcp_servers/execution_context.py`); observed as `request_id` in agent-side audit events, as `request_id` in the server-side `mcp_tool_exec` record, and as the `X-Request-Id` response header. A programmatic call with no HTTP request carries an empty value (`ExecutionContext.for_programmatic_call()`). The stored key is stripped so a padded header value compares identically (`tests/mcp_servers/test_execution_context.py::test_fields_and_stripped_key`). |

Replay identity is Agent-managed: a reissued call keeps the interrupted call's id — `_resolve_replay_call_id()` (`scripts/agent/tool_preparation.py`) returns the `ReplayDirective.original_call_id` instead of generating a new one, and the directive is built at turn entry from a persisted `interrupted` replayable `tool_call_state` row, so the LLM never sees the id the call carries (`tests/agent/test_tool_preparation.py::test_replay_directive_id_is_kept_on_the_prepared_context`). A claimed `X-Idempotency-Key` header is accepted only when it agrees with the resolved identity (`tests/mcp_servers/test_execution_context.py::test_agreeing_header_is_accepted`).

Dedup outcome tags arrive as `error_code` values when the dispatcher refuses a call:
`idempotency_key_reused` (key seen with different content), `dedup_unreplayable` (interrupted
call refused for a `non_retryable` tool, or a member of the no-auto-retry set refused for any
retry class; the routing rule is owned by
[mcp_03_01](./mcp_03_01_dispatch-and-routing.md#idempotency-and-retry)), and `dedup_store_error`
(store unavailable, `non_retryable` tool fails closed).

Snapshot equality decides replay: a completed row is served from the store only when its stored
snapshot equals the snapshot built at the new call's start, compared per component —
`mismatching_components` names each differing component, so ops can tell a config-only change
from a code-revision change. Tolerant readers record `"unknown"` (missing revision file) or
`"absent"` (missing DB) instead of failing. Storage and replay semantics:
[db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md); transport-side key handling:
[mcp_03_03](mcp_03_03_transport-and-health.md).

Example line (synthetic values) — a replayed completed-hit served from the durable store:

``` text
{"event_type":"tool_exec","tool_name":"write_file","error_code":"","request_id":"req-000000000000","idempotency_key_hash":"7f3a9c1e8b52d604","details_json":"{\"dedup_state\":\"duplicate_hit\",\"execution_snapshot_json\":\"{\\\"config_hash\\\":\\\"…\\\",\\\"deployed_rev\\\":\\\"…\\\",\\\"git_sha\\\":\\\"…\\\",\\\"schema_versions\\\":{…}}\"}","occurred_at":1761900000.0}
```

## Detecting Repeated Failures

`ToolLoopGuard` (`scripts/agent/tool_loop_guard.py`) guards against repetition within a turn: identical calls, retries of an already failed call, repeated empty results, repeated server unavailability, and progress stagnation. A guard that fires logs a WARNING, for example:

``` text
Retry of failed tool call blocked: 'shell_run'
```

> **Note:** `McpServerHealthRegistry` (`shared/mcp_health.py`) only tracks transport availability. Tool-layer errors (`error_type=tool`) do not affect the McpServerHealthRegistry state — only transport failures (`error_type=transport`) affect the server's health state.

---

## Serialization of Side Effects

When a round contains tools with side effects (write operations), the scheduler groups them together to prevent concurrent modifications. This is intentional behavior for safety, though it reduces concurrency.

**Serialization Triggers:**

| Trigger | Condition | Effect |
|---|---|---|
| `requires_serial` | `requires_serial=true` is set in tool metadata | The tool is executed alone as a single-element group |
| `forced_serial` | `serial_tool_calls=true` forces serial execution | Every call runs in its own serial phase |
| `resource_read_write_conflict` / `resource_write_write_conflict` | Multiple tool calls have overlapping `resource_scopes` (exact match, or filesystem scope ancestor/descendant relationship) and at least one is a write | All tool calls in the conflicting component are executed serially |
| `global_write_scope` | Multiple writes without a specific scope (each is treated as occupying the synthetic `global:write` scope) | The scope-less writes are executed serially |

**Log Format:** `ROUND_SERIALIZATION: triggered by <tool> (<reason>) — <N> tools serialized in this round`. `/mcp status` summarizes the serialization events of the current session.

**Why this information is important:**
While serialization reduces concurrency, it prevents race conditions on shared resources. Before attempting to optimize concurrency, check the serialization logs to identify which tools and scopes are most frequently causing grouping.

**Serialization Statistics:**

`ctx.stats.stat_serialization_events` (`agent/context.py`, `RuntimeStats`) is the only store of
serialization events: `_record_round_serialization_events()` in `scripts/agent/tool_run_recorder.py`
appends one entry per event and mirrors it into the diagnostics records. No process-wide counters
are kept.

`/mcp status` summarizes the events of the current session as
`Serialization <N> events (avg <avg> tools/event)` followed by the per-reason breakdown and the top
triggers, and prints nothing when the session list is empty. `/clear` resets the session, so the
summary always reflects the current session only.

Interpretation: a high number of serialization events relative to total tool calls is a candidate
for adding `resource_scope_kind`/`resource_scope_keys` annotations or reviewing
`requires_serial=False`, and that decision belongs to the analysis of which tools cause the
grouping, not to the counter value alone. Proven by `tests/agent/test_tool_run_recorder.py`
(`TestSerializationEventRecording`) and `tests/agent/commands/test_cmd_mcp.py`
(`test_serialization_stats_hidden_after_session_reset`).

---


## Keywords

- configuration
