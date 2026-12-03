---
title: "MCP Audit Log Format and Common Error Handling"
area: mcp
tags:
  - mcp
  - audit
  - logging
  - errors
related:
  - mcp_00_document-guide.md
  - mcp_02_01_endpoints-and-transport.md
  - mcp_02_02_startup-modes-and-health.md
  - security_01_architecture-and-trust-boundaries.md
  - mcp_06_05_reading-audit-logs.md
  - mcp_03_03_transport-and-health.md
---

# MCP Protocol and Transport: Audit Logs and Error Formats

## Audit Log Format

Three audit layers exist and each is named once here; the per-server documents point to this section instead of restating the field list.

| Layer | Authoritative location | Written by | Destination |
|---|---|---|---|
| Agent-side `tool_exec` event | `scripts/agent/tool_audit.py::audit_tool_exec` | the Agent, not a server; carries `session_id`, `task_id`, `mcp_request_id` | the Agent audit log, `obs.audit_log_file` (`/opt/llm/logs/audit.log` by default) |
| Shared server-side `mcp_tool_exec` record | `scripts/mcp_servers/audit.py::_audit_log` | every server listed below | the server's own application log, `<log_dir>/<server key>-mcp.log`: the last statement of `_audit_log` writes the serialized record through `server_logger.info(...)`, so the record lands in the per-server log rather than a separate audit file |
| Per-server dedicated audit log | each server's own writer: `scripts/mcp_servers/github/github_service_security.py::_write_github_audit_log`, `scripts/mcp_servers/shell/shell_service.py::_write_audit_log`, `scripts/mcp_servers/file/write_service.py::_write_audit_log`, `scripts/mcp_servers/file/delete_service.py::_write_audit_log` | github-mcp, shell-mcp, file-write-mcp, file-delete-mcp | the server's own dedicated audit file: the configured `audit_log_path` for github-mcp and shell-mcp, and the fixed defaults `/opt/llm/logs/write_audit.log` and `/opt/llm/logs/delete_audit.log` for the two file servers |

Each `POST /v1/call_tool` invocation on a server that writes the shared audit log outputs one JSON-lines audit record. Those servers are web-search-mcp, github-mcp, shell-mcp, cicd-mcp, mdq-mcp, git-mcp, file-write-mcp, file-delete-mcp, and rag-pipeline-mcp. file-read-mcp writes no audit log (see the Note below and `mcp_06_05_reading-audit-logs.md`). Proven by `tests/mcp_servers/file/test_file_server_audit_records.py` (`test_accepted_call_emits_one_ok_record`, `test_disabled_allowed_dirs_emits_rejected_record`). For cicd-mcp the record is written from `call_tool()`'s `finally` block through `AuditEmission`, so every path is covered: success, disabled tool, unknown tool, validation, authorization, upstream, dedup, and unexpected outcome.

```json
{"event":"mcp_tool_exec","source":"mcp_server","ts":1719500000.0,"session_id":"sess-abc","request_id":"req-uuid","tool":"search_web","target":"example query","outcome":"ok","server_key":"web_search","error_type":""}
```

| Field | Source | Always Present? | Value if Missing/Empty |
|---|---|---|---|
| `session_id` | `X-Session-Id` request header | Yes | `"-"` |
| `request_id` | `X-Request-Id` (UUID injected by middleware) | Yes | `"-"` |
| `tool` | `req.name` (tool name) | Yes | — |
| `target` | Server-specific: repository slug / truncated command / a query hash (`sha256:<16 hex>`) for web-search-mcp `search_web` and a redacted URL (scheme, host, redacted path) for `browser_fetch`, never the raw query or URL / requested file path (truncation length defined per server, e.g. `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/mdq/audit_target.py`). file-write-mcp and file-delete-mcp record the caller-supplied path truncated to 80 characters rather than a resolved canonical path. | Yes | — |
| `outcome` | `"ok"`, `"error"`, or `"rejected"` (the call was rejected by a policy guard before or instead of execution; the value is present in every shared record, and `"rejected"` is produced by web-search-mcp, git-mcp, file-write-mcp, file-delete-mcp, and cicd-mcp, where a call refused before the tool's work is `rejected` and a failure during it is `error`) | Yes | — |
| `detail` | Optional supplementary info | No | Omitted |
| `server_key` | Server identifier (e.g., `"web_search"`, `"cicd"`, `"mdq"`, `"shell"`, `"github"`) | Yes | `""` |
| `error_type` | Failure-mode identifier; the `dispatch_tool()` vocabulary is the Tool-level results table below, per-server codes are in the server documents | Yes | `""` |
| `requested_target` | Redacted caller-supplied target captured before canonical path resolution; emitted only when the caller supplies it, by git-mcp only, mirroring the `canonical_target` pattern | No | Omitted |
| `canonical_target` | Resolved canonical repository path; emitted by git-mcp only | No | Omitted |
| `pre_condition` | Serialized repository state before the operation; emitted by git-mcp only | No | Omitted |
| `post_condition` | Serialized repository state after the operation; emitted by git-mcp only | No | Omitted |


**Note:** github-mcp, shell-mcp, file-write-mcp, and file-delete-mcp write to both the shared and a dedicated audit log; rag-pipeline-mcp writes only the shared audit log. file-read-mcp does not write audit logs. Dedicated audit logs use ISO8601 timestamps + `op=<operation>` plus the operation identity (path/repo/command); file-write-mcp and file-delete-mcp also carry `before=`/`after=` states. file-write-mcp writes its dedicated record after the write and the post-condition size check (`scripts/mcp_servers/file/write_service.py::write_file`), while file-delete-mcp's intent-phase record precedes the destructive call so a delete never runs with no record of the intent (`scripts/mcp_servers/file/delete_service.py::_write_audit_log`). These do not have X-Session-Id or X-Request-Id correlation fields. Correlation between logs should be based on the agent-side audit logs.

### Redaction and exactly-once rule

Audit records must not contain raw sensitive content. `scripts/mcp_servers/audit.py` provides the shared helpers: `hash_query_value()` returns the first 16 hex characters of the SHA-256 of a trimmed, lowercased value, `redact_url()` keeps only the scheme, the host, and a redacted path (it drops the port, user information, query, and fragment, keeps at most 8 path segments, keeps a segment only when it is short, made of plain characters, and not token-shaped, and replaces every other segment with `*`; a URL without scheme or host becomes `invalid-url`), and `AuditEmission` lets one call write exactly one record (a second emission is ignored with a warning). The web-search-mcp `search_web` detail carries `max_results`, `latency_ms`, and `query_len`, and its `browser_fetch` detail carries `latency_ms` and the normalized `host`. CI/CD and MDQ servers may reuse the helpers.

Every authenticated `POST /v1/call_tool` call produces exactly one record in web-search-mcp and in cicd-mcp: a success, a disabled tool (`outcome` `"rejected"`, `error_type` `"tool_disabled"`), an unknown tool, a validation error, an authorization error, a malformed request envelope (`outcome` `"rejected"`, `error_type` `"validation_error"`, `target` `"-"`), a dedup refusal, and an unexpected failure. A rejected call does not change provider health counts. In cicd-mcp the record is written from `call_tool()`'s `finally` block, so an exception raised by the handler is covered as well; `error_type` is the stable CI/CD code from `CICD_ERROR_CODES` rather than the exception class name for a domain exception, and the dispatch category name for a dispatch result (`unknown_tool`, `idempotency_key_reused`, `validation_error`, `dedup_store_error`) plus `tool_disabled` for the disabled gate. `unexpected_error` names the category for a failure with no CI/CD exception class. A call refused before the tool's work is `rejected`; a failure during it is `error`, so `dedup_store_error` is `error` while the other dispatch categories are `rejected`. `target` is the normalized `owner/repo` key.

The exactly-once guarantee holds for web-search-mcp, cicd-mcp, and mdq-mcp (single boundary). Other servers record what their server documents state: git-mcp does not audit a disabled-tool or schema-validation rejection, and shell-mcp returns a disabled-tool rejection before the audit call. Stored content differs by server: query and URL values are hashed or redacted (web-search-mcp, mdq-mcp), while shell-mcp records the command truncated to 80 characters and the file servers record the caller-supplied path truncated to 80 characters; neither is redacted, so a secret placed in a command or path would be stored.

**Audit-write failure policy.** cicd-mcp never propagates an audit-write failure: `call_tool()` logs the failure and increments `audit_failure_count`, which `/health` reports. git-mcp wraps its record in `_audit_log_safe()` and does not propagate a failure either. github-mcp raises `GitHubAuditError` from its dedicated audit writer (`scripts/mcp_servers/github/github_service_security.py`), and a completion-phase failure after an applied write is reported as `applied_audit_failed`. file-delete-mcp raises before the destructive call when the intent-phase record cannot be written and reports `applied_audit_failed` when only the completion record fails (see `mcp_04_02_file-write-file-delete-shell.md`). file-write-mcp writes its dedicated record on a best-effort basis: a write error is logged and never propagates (`scripts/mcp_servers/file/write_service.py::_write_audit_log`), so an audit failure cannot change the result of an operation that already landed. This is the approved policy (owner decision 2026-12-03): the dedicated record is supplemental observability written after the write and its postcondition check, so it cannot gate an operation whose effect is already visible to the caller. It contrasts with the delete side's fail-closed intent policy (`scripts/mcp_servers/file/delete_service.py::_write_audit_log`, `fail_closed=True`), where a destructive call never runs without a record of the intent.

**Health impact.** An audit-write failure does not affect readiness for the File servers: their `/health` reports configuration posture and dependencies only, and neither file server publishes an audit-failure count — `file-delete-mcp` counts failures internally (`scripts/mcp_servers/file/delete_server.py`) without reporting them, and `file-write-mcp` has no counter. `audit_failure_count` is published by github-mcp, git-mcp, and cicd-mcp. No audit-failure path causes unsafe automatic retry: `applied_audit_failed` is a `NO_AUTO_RETRY_OUTCOMES` member (`scripts/shared/write_outcome.py`), so `ToolLoopGuard.check_retry` never makes such a call eligible for automatic retry regardless of the declared `RetryPolicy`.

The CI/CD record follows the redaction contract above: no token, no workflow input value, and no raw upstream payload text. The bounded upstream error text is produced by the redaction helper in `scripts/mcp_servers/cicd/cicd_service_github_actions.py`, which bounds the message at `MAX_ERROR_TEXT_LENGTH` (500) and replaces token-shaped content with `[redacted]`.

### Approval correlation

The shared `mcp_tool_exec` record correlates with the Agent-side audit events through shared keys rather than a server-side approval check. The Agent writes a `tool_approval` event (`scripts/agent/tool_audit.py`) carrying `session_id` and `task_id`, then a `tool_exec` event carrying the same `session_id`/`task_id` plus `mcp_request_id`. The server echoes `session_id` and `request_id` into the `mcp_tool_exec` record, where `request_id` equals the Agent-side `tool_exec.mcp_request_id`. Joining on `session_id` (plus `task_id`, and `request_id` = `mcp_request_id`) reconstructs the `tool_approval` -> `tool_exec` -> `mcp_tool_exec` path end to end. No MCP server performs an approval check itself: the servers read only `x-session-id`, `x-request-id`, and `x-idempotency-key`, and the Agent sends no approval identifier server-side (see `scripts/mcp_servers/server.py`). Correlation across the dedicated (non-shared) audit logs therefore relies on these agent-side keys.

The audit record for a call is written at the server's call boundary, not inside a handler: in web-search-mcp, cicd-mcp, and mdq-mcp the record is emitted from `call_tool()`'s single boundary, so an exception raised by a handler is covered as well and the handler renders only the transport response. `mdq-mcp` is recorded under the single closed lowercase-snake code vocabulary: `error_type` is one of `validation_error`, `authorization_error`, `tool_disabled`, `not_found`, `database_unavailable`, `consistency_error`, `timeout`, or `unexpected_error`, never the exception class name, and a code carries no exception text, SQLite detail, or path. Its `target` is a redacted value — a query or pattern hash, or a root-relative identifier for a path inside an authorized root — never raw query text, a regex, a chunk identifier, or an absolute path.

---

## Common Error Formats

### Tool-level results

A tool-level outcome returned by the dispatcher is HTTP 200 with `{"result": ..., "is_error": true}`; `DispatchResult` (`scripts/mcp_servers/dispatch.py`) also carries an `error_type` that the audit record stores. This table is the canonical `error_type` vocabulary of `dispatch_tool()`:

| `error_type` | Cause | Output text |
|---|---|---|
| `invalid_tool_name` | empty or whitespace tool name | `Tool name must be a non-empty string` |
| `unknown_tool` | name not in the dispatch table | `Unknown tool: <name>` |
| `validation_error` | handler raised `ValueError` | `Validation error: <e>` |
| `idempotency_key_required` | side-effecting call without a key | refusal before the handler runs |
| `idempotency_key_reused` | key reused with a different tool or arguments | refusal before the handler runs |
| `dedup_in_progress` | a live lease holds the key | refusal before the handler runs |
| `dedup_unreplayable` | terminal or uncertain durable outcome that cannot be replayed | refusal before the handler runs |
| `dedup_store_error` | ledger unavailable for a `non_retryable` tool | fail-closed refusal |

Dedup semantics behind the last four rows: [mcp_03_01](./mcp_03_01_dispatch-and-routing.md#idempotency-and-retry) and [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md). A handler exception other than `ValueError` is not converted: it propagates to the transport-level handler (a pending ledger row is first closed as failed).

### HTTP status classification

The Agent (`HttpTransport.call()`) classifies the response status once, and the classification decides retry, health accounting, and the result `error_type`:

| Situation | HTTP status | Agent result | Health registry |
|---|---|---|---|
| Success, or a dispatcher tool-level failure | 200 | `ToolCallResult` from the body; `is_error` per the body | `record_success` |
| Tool-domain rejection (for example a keyless side-effecting call at the request boundary, or a per-server domain error) | 400, 403, 404, 409, 422 | `ToolCallResult(is_error=True, error_type="tool")` with the reason from `detail` or `result` | `record_success` |
| Authentication failure | 401 | `TransportError` | failure |
| Rate limit | 429 | retried, then `TransportError` | failure after retries |
| Server or upstream failure | other 5xx | `TransportError` (a write on 502, 503, or 504 is not retried) | failure |
| Truncated response | 200 | `is_error=false`; content is provided | `record_success` |

The result fields the Agent reads from a response are `output`, `is_error`, `request_id`, `error_type` (`tool`, `transport`, `routing`, or empty on success), `execution_mode`, `side_effect_applied`, `dedup_state`, and `write_outcome` (`ToolCallResult`, `scripts/shared/transport_dto.py`). `routing` marks a failure before any transport call. Per-server status mappings live in the server documents.

### Write outcomes

`scripts/shared/write_outcome.py` defines the write-outcome vocabulary. The outcome is a typed optional field, not display text: it is carried on the control response (`CallToolResponse`), parsed and retained on the transport DTO (`ToolCallResult`) with values outside the vocabulary rejected at the parser boundary, and recorded as event data on the `ToolExecEvent` audit record. `ToolLoopGuard.check_retry` treats `NO_AUTO_RETRY_OUTCOMES` members as never eligible for automatic retry, regardless of the declared `RetryPolicy`. An empty value means no outcome was classified.

| Outcome | Meaning | Retry |
|---|---|---|
| `outcome_unknown` | the write may have been applied; github-mcp reports it as HTTP 504 with `outcome` in the body, which the Agent never retries for a write | never automatic |
| `applied_audit_failed` | the write was applied and its completion audit record could not be written; delivered as the structured field, from which the formatter renders the warning | never automatic; resolved by an operator |
| `confirmed-not-applied` | defined as a proof that the write did not land; git-mcp currently attaches it to a Stage 7 postcondition failure, which does not prove that (see [mcp_04_05](./mcp_04_05_git.md#postcondition-verification-implemented)) | replay only after the repository state is checked |

`execution_mode` and `side_effect_applied` distinguish a preview (`preview`, nothing applied), an applied call, and a no-op (`no_op`, for example a refused call): a preview never reports `side_effect_applied`.

The CI/CD server's status-to-error-code classification is described in `mcp_04_03_rag-pipeline-and-cicd.md` and is not duplicated here. Transport behavior (retry, timeout, health accounting): [mcp_03_03](./mcp_03_03_transport-and-health.md#httptransport).

HTTP transport errors (4xx/5xx) are caught by `HttpTransport.call()`, which raises a `TransportError` exception. The transport error handler converts this into `ToolCallResult(output=str(e), is_error=True, error_type="transport")`.

> **Note:** `HttpTransport.call()` does not directly return `is_error=True` for transport failures. Instead, it raises a `TransportError`. The transport error handler catches this and returns `ToolCallResult(error_type="transport")`. See [mcp_03 HttpTransport](./mcp_03_03_transport-and-health.md#httptransport).

### McpServerHealthRegistry Updates

- **Transport Failure** (after all retries exhausted): `McpServerHealthRegistry.record_failure(server_key)` — Increments failure count; may transition the server to DEGRADED/UNAVAILABLE.
- **Transport Success** (including tool-level errors from the server): `McpServerHealthRegistry.record_success(server_key)` — Resets failure count to 0. Tool-level errors are tracked separately via `stat_tool_errors`.
- **Rejected by preflight health check**: `record_failure()` is not called — because the attempt itself was not made.
- **Retry Behavior**: Only the final result is recorded in McpServerHealthRegistry (Success, or TransportError after all retries exhausted). Intermediate retry attempts are not counted.

The HTTP-status and retryability classification per transport failure kind is owned by `McpServerHealthRegistry.record_failure()` and its callers (`scripts/shared/mcp_health.py`). For all transport failures `request_id=""` is set because the request did not complete normally. For tool-level errors (HTTP 200 and `is_error=True`), the actual server `request_id` is used and `record_success()` is called.

---

## dispatch_tool helper (`scripts/mcp_servers/dispatch.py`)

Servers route calls through the shared `dispatch_tool(dispatch_table, name, args)` helper (`scripts/mcp_servers/dispatch.py`), which returns `DispatchResult` (`output`, `is_error`, `error_type`). Its error results and `error_type` values are listed in the Tool-level results table above.

**Disabled call handling:** When a tool is disabled, the MCP server returns a response with `is_error=True` and includes the concrete reason in the result field. This follows the standard error response format but specifically indicates the tool is disabled rather than encountering a runtime error.

## Keywords

- mcp
- protocol
- transport
- audit
- error
- McpServerHealthRegistry
- TransportError
- dispatch_tool
