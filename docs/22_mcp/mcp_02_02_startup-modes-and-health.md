---
title: "MCP Protocol and Transport: Startup Modes, Authentication, and Health Checks"
area: mcp
tags:
  - mcp
  - startup-modes
  - health-checks
related:
  - mcp_00_document-guide.md
  - mcp_03_03_transport-and-health.md
  - mcp_06_07_mcp-failure-diagnosis.md
  - mcp_05_05_mdq-enforcement-and-lockdown.md
---
# MCP Protocol and Transport: Startup Modes, Authentication, and Health Checks

## Startup Modes

`startup_mode` is a per-server key under `[mcp_servers.<key>]` in `config/agent.toml` (field rules: [mcp_06_02](mcp_06_02_mcpserverconfig-fields-agenttoml-mcp_servers.md)). The code default is `none` (`McpServerConfig`): a section that omits `startup_mode` describes a disabled server. The distributed `config/agent.toml` states `startup_mode` for each server, so a server runs because the file enables it and not because of a default; the current values are in that file.

| Mode | Process owner | Startup behavior | Tool calls |
|---|---|---|---|
| `none` | none | Not started. Excluded from the startup readiness check, tool discovery, and the startup `auth_token` check; registers no tools | Rejected at the invocation boundary with a `disabled (startup_mode=none)` error before any network access |
| `persistent` | external | The Agent neither starts nor stops it. Readiness and tool discovery check the configured HTTP endpoint | Routed normally |
| `subprocess` | Agent | The Agent starts uvicorn from `cmd`, polls `/health` until ready, and manages restart and shutdown. Requires a non-empty `cmd` and `required = true` | Routed normally |

HTTP is the only transport (Explicit in code — `scripts/shared/mcp_config.py`, `scripts/shared/tool_transport_invoker.py`, `scripts/agent/startup_validation.py`).

### HTTP Startup Modes

`persistent` and `subprocess` use the same wire contract (POST `/v1/call_tool`, `X-Session-Id` header, `GET /v1/tools` for the tool list check, `GET /health`). They differ only in process ownership, as the table above states.

### Startup Readiness Rule

Readiness is decided from the parsed `/health` report, not from the HTTP status code:

- The proof is the server's catalog `required_capability` reported `ok`.
- A body with no capability block, or a server with no declared `required_capability`, is read through its `ready` flag.
- `liveness` alone is never proof.
- A body that is not JSON, is not an object, or violates the contract is not proof: the poll keeps running instead of failing startup on an unreadable response.

- When the poll times out for a server whose catalog `required_capability` was resolved and whose last parsed body carried a capability block, the refusal reason names the refused capability with its last observed state, or states that the name was absent from the last capability block, so the log line alone says what the proof could not prove; a legacy body or an unresolved `required_capability` keeps the plain timeout report.

### Health Check Timeout Rules

- Each request timeout is the server's effective health timeout capped by the time left to the startup deadline, so a single check cannot outlive the deadline.
- No request starts once the deadline has passed.
- The effective health timeout is always a positive value, so the cap needs no unlimited branch; the field rule is stated in [mcp_06_02](mcp_06_02_mcpserverconfig-fields-agenttoml-mcp_servers.md).

---

### Standard `/health` Response Semantics

All MCP server `/health` endpoints follow consistent semantics for response fields.

The body shape is defined once by the shared health contract (`scripts/shared/mcp_health_contract.py`), the single definition both sides read: the servers produce it and the Agent parses it. The Agent parses it with strict typing and no truthy coercion — a present field of the wrong type, a reason code outside the closed vocabulary, or an unknown capability state is a contract violation, not a value. An absent field is not a violation: it parses as its default, which is what keeps a legacy body readable.

**Contract fields**: `health_schema_version`, `liveness`, `ready`, `degraded_reasons`, and `capabilities`. The semantics of `liveness` and `ready` are stated below; the fields the contract added are:

| Field | Meaning |
|---|---|
| `health_schema_version` | Contract version the body conforms to; a body that predates the capability block is read as a legacy report |
| `degraded_reasons` | Reason codes for the degraded state, from the closed vocabulary defined in [mcp_06_10](mcp_06_10_health-reasons-and-error-kinds.md) |
| `capabilities` | Capability name to state, each entry `ok`, `degraded`, or `unavailable` with an optional `reason_code` from the same vocabulary |

Legacy-body rule: a body with no `capabilities` block is a legacy report, and readiness for it is its `ready` flag. A server that does not declare capabilities stays correct through this branch.

**`status`**: `"ok"` if fully healthy, `"degraded"` if dependency failures are detected.

**`ready`**: `true` if there are no dependency failures, `false` otherwise. At startup this field is the readiness proof only for a legacy body or a server with no declared `required_capability`; see the Startup Readiness Rule above.

**`liveness`**: Defaults to `true` (base class); subclasses can override it to indicate critical internal states where the process cannot accept requests.

**RAG pipeline server readiness**: the posture gate runs at the start of the server lifespan on every launch path (direct, ASGI import, test client, launcher), so a failed posture refuses to start and no route answers before the gate passes. Liveness stays unconditional and never depends on an external service; readiness is derived from the dependency results plus the posture `validated` flag. From its immutable process configuration the server probes its database (readable, required tables present), the sqlite-vec extension (an actual load), the embedding endpoint, and the LLM endpoint only when MQE, rerank or the refiner is enabled. Each probe is time-bounded and cached, every dependency value is a fixed state string, and no database path, extension path, host or token appears in a probe result, a log line or the response; the `security` block carries the non-secret configuration fingerprint. The gate body lives once in `shared.security.startup_flow.enforce_posture_gate`; each server's `_enforce_posture_gate()` wrapper supplies its posture, logger, and label, so a gate policy change lands in one place. `MCPServer._enforce_startup_posture_gate()` resolves the private name `_enforce_posture_gate` from the server module named in `app_module` at startup; a module in the `mcp_servers.` namespace that defines no gate is refused fail-closed before any socket is created, and each wrapper supplies only its posture, logger, and label.

**`restart_recommended`**: Setting this to `true` indicates that restarting the process may resolve the issue; `false` means a restart will not help. No live consumer acts on this field today; it is surfaced read-only via `/mcp status`.

No health implementation returns `restart_recommended=True` (base class and all 10 servers, `scripts/mcp_servers/health_response.py::make_health_response()` included), so no automatic restart occurs regardless of this field.

**`operator_action_required`**: `true` if human intervention is required (e.g., missing credentials, missing binaries). This field is surfaced via `/mcp status`; no automated action is taken.

The `make_health_response()` helper sets `operator_action_required = not ready`, so any dependency failure that makes a server not ready is also reported as operator action required. The base `MCPServer.health()` fixes it at `False`.

**`dependencies`**: A dictionary mapping dependency names to error messages. Empty if healthy.

**`details`**: Server-specific supplementary information (e.g., `sandbox_backend`, `service`). Empty dict if not applicable.

The 10 servers with a `[dedup]` table may carry the single key `dedup` in `details`, computed
read-only (SELECT and PRAGMA reads only) by `dedup_health_details()`
(`scripts/mcp_servers/health_response.py`). The top-level payload keys are unchanged. Field set:

| Field | Meaning |
|---|---|
| `schema_version`, `db_path`, `generated_epoch` | payload contract version, store path, read time |
| `row_states` | per-status row counts |
| `pending_overdue` | `pending` rows with `lease_expires_epoch` past the read time |
| `growth_rows_per_hour` | rows created within the last hour |
| `wal_size_bytes` | size of the store's `-wal` file |
| `lock_wait_ms` | elapsed milliseconds to acquire the store lock and run the reads |
| `legal_hold_states` | the configured held states |
| `held_past_retention` | held-state rows past the retention cutoff |
| `rows`, `growth`, `wal` | per-threshold blocks `value`, `threshold`, `status` (`ok`, `warning`, `fail`) |

Status rule: a per-metric status is reported only when its threshold key
(`max_dedup_rows`, `max_dedup_growth_per_hour`, `max_dedup_wal_mb`) is configured; absent keys
report no status. `legal_hold_states` and `held_past_retention` report held rows as held, not as
retained-at-large. A reported status never changes store or dispatcher behaviour and never
alters `status`, `ready`, or `operator_action_required`.

Degradation rule: when the dedup store is unavailable or the open is refused, `details` gains no
`dedup` key and the existing degradation path is unchanged.

**`security`**: Security Posture block. Every MCP server validates its own security settings at startup and publishes the result here, so the key is present in all 10 server responses. `ready` requires `security.validated` in addition to an empty `dependencies` dict. The block carries exactly these keys:

| Key | Meaning |
|---|---|
| `contract_version` | Version of the posture contract the block conforms to |
| `server_key` | Server key the posture belongs to; matches the `[mcp_servers.<key>]` section |
| `policy_version` | Version of that server's own check policy |
| `validated` | `true` when no check reported `failed` |
| `ready` | Mirrors `validated`; a posture is never ready without validation |
| `fingerprint` | 64-character lowercase hex digest over the server's non-secret security settings (scalars and counts only) |
| `checks` | Ordered list of that server's checks; each entry carries `id`, `status`, `reason_code`, `message` |

`status` is one of `ok`, `warning`, `failed`, `not_applicable`. Only `failed` blocks `validated`. `warning` is reported and the server still binds. `not_applicable` means the check does not apply to that server and is never treated as a failure. Check messages carry setting names and counts, never secrets, allowlist entries, or absolute paths. The posture check runs in the common start path used by the Agent-launched binaries, `mcp_launcher.py` and `python -m`, so no launch route skips it. The posture gate runs at most once per server process: a launch-path gate call after a completed gate run in the same process is a no-op. In `run_http` the gate runs before the dedup store bootstrap, so a startup refused by the posture leaves no store file, installation marker, or WAL state behind.

The published posture is a snapshot taken at startup (`scripts/mcp_servers/file/common.py` calls it the startup-time view); later permission or directory changes do not change a published posture.

The Agent reads this block during startup readiness and MCP tool discovery. How a `FAILED` posture is handled — intent, the fail-closed abort regardless of `required`, and treating an unverifiable probe as a failure — is defined by ADR-004, the single normative authority for posture handling. See [ADR-004](../10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md).

**HTTP Status Codes**:
- `200` if `status="ok"` and `ready=true` (fully healthy)
- `503` if `status="degraded"` or `ready=false` (dependency failure, or a security posture that did not validate)

**Dependency Values**: Any non-empty dependency value (`"not configured"`, `"unreachable"`, `"not_set"`, `"check failed"`, etc.) constitutes a degraded state — a server is not healthy until all dependencies are satisfied. These values are not just informational; they always indicate an actual missing or failed dependency. `"unreachable"` (used by `rag-pipeline-mcp` for `dependencies.embed_url`) means the endpoint is configured but the reachability probe could not confirm it; it carries the same degraded response shape (HTTP 503, `ready:false`, `liveness:true`) as the other values.

**Interpretation in `/mcp status`**: `McpStatusService.probe_all()` (`agent/services/mcp_status.py`) reads the HTTP status code and the `restart_recommended`/`operator_action_required` fields from the body and reflects them in the `health_reason` column of `/mcp status`. This is display-only and does not trigger automatic restarts or change server states.
- Reflected in `health_reason` as the body `reason` (fallback `message`) string when present, or as `restart_recommended` when `restart_recommended=true` and no body reason exists.
- Reflected in `health_reason` as `operator_action_required` if `operator_action_required=true` and no body reason exists.
- `McpServerHealthRegistry` (`shared/mcp_health.py`) is updated by the tool execution layer through a different path (`record_failure()`/`record_success()` from `ToolTransportInvoker`); it does not store a degraded reason.

There is no automatic restart of MCP servers. For manual recovery procedures, see [mcp_06_07_mcp-failure-diagnosis.md](mcp_06_07_mcp-failure-diagnosis.md).

A healthy response has `status="ok"`, `ready=true`, empty `dependencies`, and a validated `security` block. A degraded response (for example github-mcp with `dependencies.github_token="not_set"`) has `status="degraded"`, `ready=false`, and `operator_action_required=true`, with no restart recommended.

---

## Bearer Authentication

Every HTTP MCP server MUST have a non-empty `McpServerConfig.auth_token`; Agent startup rejects an enabled HTTP server whose `auth_token` is empty. This also applies to mdq-mcp, whose server verifies the Bearer token like every other HTTP MCP server (see `mcp_05_05_mdq-enforcement-and-lockdown.md`). With a non-empty token:
- **Server-side**: `attach_auth_middleware(app, token)` registers middleware and validates `Authorization: Bearer <token>`. Mismatched requests receive an HTTP 401.
  - Every HTTP MCP server registers this middleware and enforces the configured Bearer token (see `mcp_06_14_mcp-authentication-setup.md`).
- **Client-side**: `HttpTransport` injects `Authorization: Bearer <token>` into all POST requests.
- Authentication is fail-closed: an empty server-side token makes `attach_auth_middleware()` reject every request with HTTP 401; the full rule (one shared variable per server on both sides, no bypass, restart required) is defined by [adr_02_03_017_mcp-authentication.md](../10_adr/adr_02_03_017_mcp-authentication.md).

---

## Response Size

`/v1/call_tool` results are returned in full: the server applies no size bound and appends no
truncation notice. The agent's context budget bounds prompts, not tool responses, so an
oversized tool output reaches the agent unchanged.

---

## Server-Specific Health Response Fields

Every server reports unmet prerequisites through `dependencies` (a non-empty value means degraded). Server-specific content:

| Server | `/health` content |
|---|---|
| web-search-mcp | `details.provider`, `details.browser_provider`; `browser_fetch` state is reported separately from `search_web` |
| github-mcp, cicd-mcp | `dependencies.github_token` when the token is missing |
| mdq-mcp | `details` with document, chunk, and FTS row counts, last indexed time, and stale document count (stale detection via `documents.mtime_ns`); `dependencies.db_schema` is reported when required tables or sync triggers are missing. `mdq.sqlite` is validated at startup against the current canonical schema by the shared fingerprint; a mismatch is refused |
| shell-mcp | readiness is the single derivation's result for the prerequisite names, read through `scripts/shared/mcp_health_contract.py`, so the handler writes no `dependencies` entry and does not decide readiness itself: each prerequisite is a named entry in `capabilities` with a code from the closed vocabulary enumerated in [mcp_06_10](mcp_06_10_health-reasons-and-error-kinds.md), and `counts` carries numbers only, with no path or user name. `sh` is not a readiness input and is reported nowhere; `details.sandbox_backend` (`firejail` or `none`) is unchanged |
| file-read/write/delete-mcp | `dependencies.filesystem` when the workspace root is not a directory |
| rag-pipeline-mcp | `dependencies.embed_url` is `"not configured"` (embedding URL unset), `"unreachable"` (embedding URL configured but the reachability probe fails), or `dependencies.config` is `"check failed"` (failed config check) |
| git-mcp | `dependencies.git` when `git` is not found |
| the 10 servers with a `[dedup]` table | `details.dedup` is the metrics block defined in Standard `/health` Response Semantics above, read-only; per-server content (for example mdq's row counts or web-search's `metrics`) is unchanged. Retention eligibility matrix: [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md); `[dedup]` key inventory: [mcp_06_01](mcp_06_01_configuration-file-inventory.md) |

---

## Keywords

- mcp
- protocol
- transport
- auth
- bearer
- health
- truncation
