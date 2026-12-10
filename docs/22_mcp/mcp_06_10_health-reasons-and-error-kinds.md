---
title: "MCP Health Reasons and Error Kinds"
area: mcp
tags:
  - mcp
  - health-reasons
  - scheduling
related:
  - mcp_00_document-guide.md
  - mcp_02_02_startup-modes-and-health.md
  - mcp_06_01_configuration-file-inventory.md
  - mcp_06_05_reading-audit-logs.md
  - mcp_06_06_end-to-end-tool-call-tracing.md
  - agent_08_03_configuration-tools-memory.md
---

# MCP Health Reasons and Error Kinds

This document owns the health contracts, one section each: the `/health` producer schema,
the Agent parser contract, capability states, the closed reason-code vocabulary, dynamic
availability hints, the display-only reason, and the tool-versus-transport error
classification. Each section states what the producer must emit and what the consumer may
infer from it.

Audit-record query guidance is not owned here. Serialization statistics are not owned here;
this document carries only a pointer to the canonical serialization reference.

## Producer Contract: The `/health` Body

Producer: each MCP server's health endpoint. Consumer: the Agent, through the parser contract
below. The body shape is defined once by the shared health contract
(`scripts/shared/mcp_health_contract.py`), the single definition both sides read.

| Field | Contract |
|---|---|
| `health_schema_version` | Version 1 is the current contract. A body with no `capabilities` block is a legacy report and reports version 0. |
| `liveness` | Boolean. |
| `ready` | Boolean. |
| `degraded_reasons` | A list of reason codes from the closed vocabulary below. |
| `capabilities` | A map of capability name to a capability state plus an optional reason code. |

Producer responsibilities:

- Emit only reason codes from the closed vocabulary, and only capability states from the closed
  state set.
- Emit no free-text reason. A reason that is not a member of the vocabulary is not an unknown
  value the consumer can tolerate; it is a contract violation at parse time.
- Report a capability state even when nothing supplies a reason code for it.

## Consumer Contract: The Agent Parser

`parse_health_body()` (`scripts/shared/mcp_health_contract.py`) is strict typing with no truthy
coercion: a present field of the wrong type, a reason code outside the closed vocabulary, or an
unknown capability state raises `ValueError` naming the field. An absent field is not a wrong
type; it parses as its default, which is what makes a legacy body (only `liveness` and `ready`)
parseable.

Consumer responsibilities:

- Treat a parse failure as a contract violation, not as a degraded reading. A mistyped reason
  name fails at parse time rather than at comparison.
- Read `capabilities` as read-only: the parser returns a read-only mapping.
- Do not read `is_legacy` as a health signal; it only records that the body carried no capability
  block.

Canonical constant ownership sits outside the contract module: `config_missing` is owned by
`scripts/shared/security/result_dto.py` and the two availability-hint codes by
`scripts/shared/mcp_health.py`. The contract references them instead of redefining them, which is
what makes a mistyped name fail at import.

## Capability States And Reason Codes Are Separate Axes

Capability state answers "what does this component report"; a reason code answers "why". They are
two closed sets and must not be read as one field.

| Closed capability state | Meaning |
|---|---|
| `ok` | Reporting normally |
| `degraded` | Reporting a problem that does not make the capability unserviceable |
| `unavailable` | The capability cannot be served |

A capability entry carries a state and an optional reason code, so an entry with a state and no
code is a valid reading. The reason codes a `/health` body reports are a closed vocabulary defined
once by the constants module named in the ownership statement above, and read through the shared
health contract:

| Code | Meaning |
|---|---|
| `config_missing` | A prerequisite the server needs is not configured |
| `server_unavailable` | Availability hint: the server is in the `UNAVAILABLE` circuit state |
| `half_open_trial_in_progress` | Availability hint: a recovery trial is in progress |
| `capacity_critical` | The process that owns a store reports that store at critical capacity |
| `contract_version_unsupported` | Readiness: `sandbox_contract` is not satisfied by the observed backend |
| `sandbox_option_unsupported` | Readiness: `sandbox_contract` — the observed option set does not provide a required option |
| `sandbox_version_below_policy` | Readiness: `sandbox_contract` — the observed version is below the declared policy |
| `capability_unavailable` | Readiness: the required compile-time support set is not provided, or `audit_writer_readiness` cannot be served |
| `cwd_policy_mismatch` | Readiness: `cwd_policy` — the effective working directory does not match the policy boundary |
| `contract_coverage_gap` | Readiness: `command_contract_coverage` — an allowlisted base name is not covered by the argument contract |
| `identity_unavailable` | Readiness: `execution_identity` — the execution identity cannot be applied |
| `limits_not_appliable` | Readiness: `resource_limits` — a declared limit cannot be applied to the child process |
| `readiness_scope_mismatch` | Readiness: `dedup_readiness` — the deduplicator cannot prove its readiness |

- Producers may emit only these codes, and the same set is the vocabulary for a capability
  entry's reason. The enumerated rows are the closed degraded vocabulary; the prerequisite rule codes
  named in the shell-scoped subset below are members of the same vocabulary.
- A readiness code names the state it is the code for. A prerequisite result reports the code its
  owning rule decided, and the derivation reports that code unchanged, so a producer can report a
  rule code where the readiness code above is the code for the state, and both are members.
- `static_prerequisite_denied` is a check-level code owned by the startup gate and is not a member
  of the health vocabulary: a startup refusal is reported as a posture failure, which is what keeps
  it distinct from a runtime degradation.
- `counts` is an optional report-level field of numbers, not part of a capability entry. The
  readiness count is the number of proven prerequisites, and the producer writes counts at the report
  level, which is the shape the round-trip contract keeps.
- Codes and counts carry no path, user name, or binary location: the readiness vocabulary is names
  and numbers only, which is what keeps an operational value out of a health body.
- `capacity_critical` is emitted only by the process that owns the store, through the producer-side
  mapping in `scripts/mcp_servers/health_response.py`. A warning level reports `degraded` with no
  code, because this vocabulary has one capacity code and it names the critical condition; an
  unconfigured store reports no level and therefore no code.
- The vocabulary is a parse-time rule for the body. It does not store a reason per server,
  consistent with the display-reason section below.

### Shell-Scoped Codes

The closed code vocabulary named above has one owner, the shared result-DTO module. The names below
are its shell-scoped members, listed as a subset rather than as a copy of the vocabulary, so the
document cannot drift against the module when a code is added.

| Code | Condition it names |
|---|---|
| `vector_invalid` | An empty vector, a vector over the declared token or byte limits, or an operand that is not a vector |
| `null_or_control_character` | A token that carries NUL or a control character |
| `token_form_unsupported` | A token that is empty, not a string, or a form only a shell would interpret |
| `contract_entry_missing` | An allowlisted base name with no argument-shape contract entry |
| `cwd_not_validated` | No working directory can be validated, because the policy names no boundary |
| `identity_not_applied` | The configured execution identity cannot be applied, or resolves to the root identity |
| `unknown_key` | A configuration key outside the declared key set |
| `duplicate_basename` | A base name found in more than one search directory, so resolution is ambiguous |
| `config_invalid` | A configured value fails its own validation rule |
| `path_out_of_boundary` | A resolved path falls outside the declared boundary |
| `symlink_escape` | A resolved symlink escapes the declared boundary |
| `sandbox_backend_missing` | The backend binary is not found on the server search path |
| `sandbox_backend_unsupported` | The backend value is outside the accepted set |

A denial reports the code of the violated rule and never the input text, which is what keeps a
refusal attributable to a rule.

**Shell fail-closed list:** the conditions that make the shell posture fail before the server binds
its port are an unsupported backend, a missing backend binary, an empty command allowlist, a
non-positive resource-limit constant, an empty or entry-less server search path, a working-directory
policy with no allowed directory, an allowlist entry with no argument-shape contract entry, and an
execution identity that cannot be applied. The check ids and the failure results are in the
startup-validation table of [mcp_05_03](./mcp_05_03_fail-open-fail-closed-and-risk-tiers.md);
shell-mcp has no fail-open exception in that table.

## Display Reason And Its Priority Order

The display reason is a derived string, and it is free text outside the closed reason-code
vocabulary. It is what the operator sees; it authorizes no action by itself.

Priority for deriving `health_reason` (`extract_health_reason()` in
`scripts/agent/shared/health_models.py`), against an empty body: no match returns `None`.

| Priority | Condition | Result |
|---|---|---|
| 1 | `reason` present | Its value as text |
| 2 | No `reason`, `message` present | Its value as text |
| 3 | No `reason` or `message`, and a dependency entry is not `ok` | `"Dependency failure: "` plus the dependency summaries, joined |
| 4 | No `reason`, `message`, or dependency summary, and a detail entry exists | `"Issue: "` plus the detail summaries, joined |
| 5 | Nothing above, and `operator_action_required` is set | `"Operator action required"` |
| 6 | Nothing above, and `restart_recommended` is set | `"Restart recommended"` |
| — | Nothing matches | `None` |

Consumer responsibilities:

- Read priorities 3 and 4 as assembled summaries, not as single-entry values. The dependency
  summary covers every entry whose status is not `ok`; the detail summary covers every detail
  entry, and both are truncated at the summarizer's length limits.
- Do not read the display reason as a stored field. The `/health` body reason is used for display
  only, and `record_failure()` takes no reason argument.

### The Two Sources Of `restart_recommended`

`McpProbeResult` carries `restart_recommended` (true when the health endpoint says so, or
`lifecycle_state == FAILED`) and `operator_action_required` (true only when the health endpoint
sets it).

1. **From the `/health` endpoint**: proactive recommendation from the server itself.
2. **From `LifecycleProtocol.ensure_ready()`**: set when `lifecycle_state == FAILED`, so reactive
   detection from transport-layer failures.

Both are treated equally at the display level, and neither is a display-level authority to
restart a service.

### Display Reasons Are Not Stored

`McpServerHealthRegistry` does not store a degraded reason. A server's state changes only through
`record_failure()` (`DEGRADED` below the failure threshold, `UNAVAILABLE` at or above it) and
`record_success()` (back to `HEALTHY`, clearing the failure count and the unavailable timestamp).

## Dynamic Availability Hints

When a tool call is rejected by the circuit breaker, the structured tool result may carry a
dynamic availability hint whose reason is one of the two availability-hint codes of the closed
vocabulary:

| Code | Circuit state at rejection | `retry_after_seconds` |
|---|---|---|
| `server_unavailable` | `UNAVAILABLE` | Cooldown remainder in seconds (rounded up) |
| `half_open_trial_in_progress` | `HALF_OPEN` | Absent |

- The codes are derived from the circuit state at rejection time, not from the `/health` body.
  They are not a stored per-server field.
- `retry_after_seconds` is a computed cooldown remainder, present only for the unavailable case,
  and is never stored.
- Boundary: the codes never gate, reroute, or retry a call, and they do not change LLM tool
  visibility (ADR-003 Decision 17). The reason set is closed and never carries server-supplied
  free text.

## Static Availability vs Dynamic Health In Diagnostics

`/mcp status` shows two separate labeled values per server:

- `Static visibility: visible|excluded` — the config-derived fact (startup_mode=none means the
  server's tools are excluded from the LLM tool surface).
- `Dynamic health: <state>` — the circuit state, optionally followed by `reason=<code>` and
  `retry_after=<seconds>`.

Static visibility is computed once at startup and is unchanged by any dynamic health state or
hint.

## MDQ Readiness Conditions

The mdq health path names the condition its probe observed as a `details` entry,
`readiness_condition`. Each condition reports through the closed vocabulary above; the condition
names themselves are neither capability states nor reason codes, and both closed sets are
unchanged.

| Readiness condition | Capability state it reports | Reason code |
|---|---|---|
| `healthy` | `ok` | none |
| `rebuild_in_progress` | `degraded` | none |
| `degraded` | `degraded` | none |
| `inconsistent` | `degraded` | none |
| `failed` | `unavailable` | none |

- A condition reports its state without a reason code, so the mapping adds no code and no new
  producer rule. A condition that does not block readiness still reports its state, and `ready` is
  derived from the dependency result plus the posture's validated flag, not from the condition name
  alone.
- A reason code appears only when a dependency or configuration check supplies one:
  `config_missing` for a prerequisite that is not configured, and `server_unavailable` when the
  corpus cannot be served at all. A `failed` condition therefore reports `unavailable` with no code
  when nothing else supplies one.
- The condition names are internal labels for what the probe observed (`_readiness_condition()` and
  the `READY_CONDITION_*` constants in `scripts/mcp_servers/mdq/health_check.py`), so they are not
  part of the parse-time rule and a body carrying one as a reason is a contract violation.

## Tool Errors And Transport Errors

In an MCP server, errors are divided into two categories:

1. **Transport Error**: failures in communication itself, such as network issues, timeouts, or
   server unreachability.
2. **Tool Error**: the server is reachable, but a specific tool execution failed (invalid
   arguments, upstream API error).

Transport errors affect the MCP server's health state (`McpServerHealthRegistry`). Tool errors do
not — the server is operating normally, but a specific tool call failed.

Per-server tool and transport error counters are kept in memory by `ToolTransportInvoker`
(inherited by `ToolExecutor`) and drive no automatic warning or threshold. The similarly named
`AgentContext.stats.stat_tool_errors` is a separate agent-session aggregate for `/stats`, so the
two counters are not the same measurement.

## Audit Boundary And Query Delegation

Audit records are appended to the `audit.sqlite` store through the audit client
(`scripts/audit_store/client.py`, `AuditClient`); no process writes an audit log file, and an
application log line is never an audit record. The record shape and the closed vocabularies are
owned by [mcp_02_03](mcp_02_03_audit-logging-and-errors.md).

- Query guidance for those records is not duplicated here: the canonical audit runbook
  [mcp_06_05](mcp_06_05_reading-audit-logs.md) owns the reading source and the fields a reader
  identifies a record by.
- Per-server application logs are not audit evidence. Only the store carries audit records; a
  server's own application log is a different evidence class and carries the counted-failure
  warning line a consumer reports, not a record.
- **READ-tool availability rule.** An audit-required operation is a side-effecting operation
  (`classify_operation_type`, ADR-018), so a READ tool runs without an audit event when the append
  path cannot be reached: its record is best-effort, counted, and reported, never a denial. The
  health wording for that state is the server `degraded` with the side-effecting capabilities
  `unavailable`. `audit_availability` is the contract field that names the append path's state
  (`scripts/mcp_servers/health_response.py`, `audit_availability_state()`): `ok` when the client bound at
  the call boundary can be reached and the store it reports is `ok`; `degraded` when that store is
  at warning and the path stays serviceable; `unavailable` when the client cannot be reached, when the
  store reports `critical`, or for a body that carries no field, which is the fail-closed default.
  `degraded` is also the state for a counted best-effort failure that leaves the path serviceable. The
  state is the capacity decision the Writer's own classification made, reported through the client, not
  a second decision taken here. `degraded` carries no reason code, consistent with the code table above,
  and the audit field never carries one: `capacity_critical` belongs to a capability that reports
  capacity through the producer-side mapping above, while the audit field reports only a state, so its
  `critical` case reads `unavailable` rather than the `degraded` that mapping gives. The field states a
  state, not an action: no alert, escalation, or operator step is attached to it, which keeps this
  section consistent with the monitoring document that only reports. A saturated queue keeps its own
  code, so queue saturation and a critical store stay distinguishable. The state is a gate on new
  side-effecting calls: `scripts/mcp_servers/dispatch.py` (`audit_client_available()`) reads the
  client's decision on new operations, so a critical store refuses a new side-effecting call, while a
  read-only call still runs because its record is best-effort. `scripts/agent/services/mcp_tool_discovery.py`
  (`_audit_unavailable_servers()`) reads the field from the parsed report, so an emitting server
  that cannot prove audit availability never has its tools reported ready.
- The `audit.sqlite` store is approved (ADR-018) and consumers append through the client, and the
  Audit Writer process (`scripts/audit_store/writer_main.py`) also serves the bounded read path for it,
  so the audit query interface is the operator command path the canonical audit runbook
  [mcp_06_05](./mcp_06_05_reading-audit-logs.md) states; this document delegates by reference only and
  states no SQL for audit data. The health mapping above is current behavior.

## Serialization And Statistics

Serialization of side-effecting tool calls, its triggers, the `ROUND_SERIALIZATION` log format,
and the serialization statistics counters are owned by
[mcp_06_06](mcp_06_06_end-to-end-tool-call-tracing.md). This document keeps no statistics
section; scheduling content belongs to the serialization reference.

## Verification

Proven by tests:

- Priority table: `tests/agent/shared/test_mcp_health_interpretation.py`
  (`test_priority_3_dependencies_when_no_reason_or_message`,
  `test_priority_4_details_when_deps_and_reason_absent`,
  `test_priority_5_operator_action_required`,
  `test_priority_6_restart_recommended`, `test_no_reason_when_everything_absent`).
- MDQ readiness: `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`
  (`test_details_names_the_readiness_condition`,
  `test_definition_refusal_names_the_failed_condition`,
  `test_degraded_body_names_the_capability_as_unavailable`) and
  `tests/mcp_servers/mdq/test_mdq_health_posture.py`
  (`test_empty_index_over_rows_is_not_validated_and_refuses_bind`). The `healthy` and `failed` rows
  of the readiness table are the ones pinned by tests.
- Shell-scoped codes: `tests/shared/test_security_result_dto.py`
  (`test_vocabulary_size_matches_the_declared_codes`, `test_emitted_codes_are_in_the_vocabulary`) and
  `tests/mcp_servers/shell/test_shell_config_baseline.py` (`test_unknown_key_is_rejected`).
- Shell fail-closed list: `tests/mcp_servers/shell/test_shell_security_validation.py`
  (`test_emits_the_required_check_ids_in_the_declared_order`, `test_a_non_positive_constant_fails_the_check`,
  `test_empty_search_path_fails_the_check`, `test_missing_boundary_fails_the_check`,
  `test_uncovered_entry_fails_with_the_contract_reason`, `test_root_identity_fails_the_check`,
  `test_unresolvable_identity_fails_the_check`) and `tests/mcp_servers/shell/test_shell_health_posture.py`
  (`test_gate_refuses_bind_and_logs_reason_codes`,
  `test_gate_refuses_bind_and_logs_the_contract_coverage_code`,
  `test_shipped_config_publishes_the_new_checks_as_passed`).

Verification gap: the `rebuild_in_progress`, `degraded`, and `inconsistent` readiness rows are
implemented in `scripts/mcp_servers/mdq/health_check.py` (`_readiness_condition()`) but no test
drives those conditions, so they are stated as current implementation with code evidence and carry
no test provenance. `test_degraded_body_names_the_capability_as_unavailable` pins display naming
only, not the readiness decision behind it.

## Keywords

- health-reasons
- scheduling
- availability hint
- config_missing
- server_unavailable
- half_open_trial_in_progress
- retry_after_seconds
- static visibility
