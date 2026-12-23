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
  - db_10_audit_store.md
  - mcp_03_03_transport-and-health.md
---

# MCP Protocol and Transport: Audit Logs and Error Formats

## Audit Log Format

One audit path exists and the record shape is named once here; the per-server documents point to this section instead of restating the field list.

| Aspect | Authoritative location | Current behavior |
|---|---|---|
| Entry point | `scripts/audit_store/client.py` (`AuditClient`) | the only append path, one client per process, built with that process's server key, which is the `service` value the client stamps at append |
| Record shape | `scripts/audit_store/events.py` (`AuditEvent`) | the 29 contract fields; a consumer supplies the event-specific fields and the client stamps the identity fields, so no consumer defines a shape of its own |
| Vocabularies | `scripts/shared/error_codes.py` (the source of the closed code set), read through `scripts/audit_store/events.py` (`EVENT_TYPES`, `OUTCOMES`, `ERROR_CODES`, `WRITE_OUTCOME_VALUES`) | closed sets that every consumer reads; `ERROR_CODES` is the derived reading of the shared source, so no layer restates a code, and `validate_event()` refuses a value outside a closed set. A per-server set such as `MDQ_DOMAIN_ERROR_CODES`, `CICD_ERROR_CODES`, or `SHELL_DOMAIN_ERROR_CODES` is a subset of `ERROR_CODES` and never a competing vocabulary; the shell subset is defined in `scripts/mcp_servers/shell/shell_error_codes.py` |
| Detail keys | `scripts/audit_store/events.py` (`DETAILS_ALLOW_LIST`) | `details_json` accepts only the keys allow-listed for its `event_type`; the optional condition and target fields are entries under `mcp_tool_exec`, together with the recorded `termination_result` step the git write path emits, and a path-shaped or URL-shaped value enters as sha256 hex |
| Destination | the `audit.sqlite` store | every record from every consumer; `recorded_at`, `event_seq`, and `record_hash` are stamped by the store during the append transaction |
| Unavailable state | `AuditUnavailableError` (`scripts/audit_store/client.py`) | the caller-visible failure state: an audit-required append to an unreachable Writer is refused before the operation runs, never dropped; the Writer is a separate process reached over its socket (ADR-018) |

**Consumer inventory outcome.** Every writer in the consumer inventory reaches the store through the client. `scripts/mcp_servers/audit.py` is the MCP-side consumer surface: `build_event()` supplies the event-specific contract fields, `append_event()` appends through the bound client, and `AuditEmission` keeps the exactly-once rule for one call. The four per-server writers named in the server documents (`scripts/mcp_servers/github/github_service_security.py`, `scripts/mcp_servers/shell/shell_service.py`, `scripts/mcp_servers/file/write_service.py`, `scripts/mcp_servers/file/delete_service.py`) are wrappers over the same two functions, so they share the destination with every other server and no server writes an audit file. The Agent-side writers append through the same client: `append_event()` in `scripts/agent/tool_audit.py` is the single Agent-side append entry point, so no Agent module reaches the store by another path, and no consumer carries a private failure counter: each side counts through one shared function. On the MCP side `count_and_report()` in `scripts/mcp_servers/audit.py` is that counter, and the github-mcp, git-mcp, and cicd-mcp health responses report it. On the Agent side `count_and_report()` in `scripts/agent/tool_audit.py` is a separate process-local counter that is reported by a log warning and is not part of a health response. The per-server audit-write decisions recorded in the server documents apply to the append call the wrapper makes.

Each `POST /v1/call_tool` invocation on a server that audits appends one `mcp_tool_exec` event. Those servers are web-search-mcp, github-mcp, shell-mcp, cicd-mcp, mdq-mcp, git-mcp, file-write-mcp, file-delete-mcp, and rag-pipeline-mcp. file-read-mcp emits no event (see the Note below and `mcp_06_05_reading-audit-logs.md`). Proven by `tests/mcp_servers/file/test_file_server_audit_records.py` (`test_accepted_call_emits_one_ok_record`, `test_disabled_allowed_dirs_emits_rejected_record`). For cicd-mcp the event is appended from `call_tool()`'s `finally` block through `AuditEmission`, so every path is covered: success, disabled tool, unknown tool, validation, authorization, upstream, dedup, and unexpected outcome.

The consumer-supplied fields of one `mcp_tool_exec` event; the identity fields are the connection's and are stamped by the client:

```json
{"event_type":"mcp_tool_exec","source":"mcp_server","occurred_at":1719500000.0,"session_id":"sess-abc","request_id":"req-uuid","tool_name":"search_web","target_type":"","target_id":"sha256:9a3c1e7b0d4f2a68","outcome":"ok","error_code":"","details_json":{"max_results":"10","latency_ms":"240","query_len":"14"},"service":"web_search"}
```

| Field | Source | Always Present? | Value if Missing/Empty |
|---|---|---|---|
| `session_id` | `x-session-id` request header | Yes | `""` |
| `request_id` | `x-request-id` (UUID injected by middleware) | Yes | `""` |
| `tool_name` | `req.name` (tool name) | Yes | `""` |
| `target_type` | the kind of target the server names: `file` for file-write-mcp and file-delete-mcp, `repository` for git-mcp, `document` for rag-pipeline-mcp, `command` for shell-mcp (`scripts/mcp_servers/shell/shell_server.py`); a server that emits at the call boundary without naming a kind leaves it empty | Yes | `""` |
| `target_id` | Server-specific: a query hash (`sha256:<16 hex>`) for web-search-mcp `search_web` and the same hash of a redacted URL (scheme, host, redacted path) for `browser_fetch`, never the raw query or URL / `path_identifier()` for the file servers, git-mcp, and mdq-mcp: a root-relative identifier inside an authorized root, otherwise the same 16 hex characters, so no absolute path is stored / for shell-mcp the allow-listed executable base name or its hash, which is what `command_identity()` in `scripts/mcp_servers/shell/shell_audit_details.py` returns, never raw command text. Truncation length is defined per server for the servers that truncate a value, for example `scripts/mcp_servers/mdq/audit_target.py` | Yes | `""` |
| `outcome` | `OUTCOMES`: `"ok"`, `"error"`, `"rejected"`, `"allowed"` (the call was rejected by a policy guard before or instead of execution; the value is present in every record and is the value the derivation rule stated below produces from the reported code. `"rejected"` is produced by web-search-mcp, git-mcp, shell-mcp, file-write-mcp, file-delete-mcp, and cicd-mcp, where a call refused before the tool's work is `rejected` and a failure during it is `error`) | Yes | refused by `validate_event()` |
| `error_code` | the shared registry `ERROR_CODES`; the `dispatch_tool()` set is the Tool-level results table below, and a per-server code set is a member of the registry | Yes | `""` |
| `write_outcome` | the closed enum, read from [the event contract](../41_db/db_10_audit_store.md#event-contract); recorded when the call classified a write outcome; a write outcome is never carried as `outcome` | Yes | `""` |
| `details_json` | Optional supplementary info, only the keys [the event contract](../41_db/db_10_audit_store.md#event-contract) allow-lists per `event_type` | No | `{}` |
| `service` | the server key the process built its client with, stamped as [the event contract](../41_db/db_10_audit_store.md#event-contract) defines (e.g., `"web_search"`, `"cicd"`, `"mdq"`, `"shell"`, `"github"`) | Yes | `""` |
| `idempotency_key_hash` | the `x-idempotency-key` value, carried as sha256 hex | Yes | `""` |
| `requested_target` | Redacted caller-supplied target captured before canonical path resolution; a `details_json` entry, emitted only when the caller supplies it, by git-mcp only, mirroring the `canonical_target` pattern | No | Omitted |
| `canonical_target` | The `path_identifier()` identity of the resolved repository path as a `details_json` entry, emitted by git-mcp only, so the stored value is the same identifier `target_id` carries | No | Omitted |
| `pre_condition` | Serialized repository state before the operation as a `details_json` entry, emitted by git-mcp only | No | Omitted |
| `post_condition` | Serialized repository state after the operation as a `details_json` entry, emitted by git-mcp only | No | Omitted |
| `termination_result` | The step of the bounded write termination sequence that confirmed the stop (`exited_after_term`, `exited_after_kill`, or `unconfirmed`) as a `details_json` entry, emitted by git-mcp only when the write path recorded one; registered for `mcp_tool_exec` in `DETAILS_ALLOW_LIST` | No | Omitted |

**Note:** every server above writes through the same client, so there is one destination and one shape; correlation between records uses the contract fields. file-read-mcp emits no event. `operation_id` groups the records of one operation, which is how a writer that records an operation before and after it stays joinable: the two records are the two phases of one operation, `intent` appended before the operation runs and `completion` after the result exists (`AUDIT_PHASES` in `scripts/shared/write_outcome.py`). file-write-mcp appends after the write and the post-condition size check (`scripts/mcp_servers/file/write_service.py::write_file`), while file-delete-mcp appends the record of the intent before the destructive call so a delete never runs with no record of the intent (`scripts/mcp_servers/file/delete_service.py::_write_audit_log`). On the Agent tool-call path the pair is written by `scripts/agent/tool_result_audit.py` (`record_tool_intent`, `record_tool_exec`) and joins on `idempotency_key_hash` and `args_hash`; `phase` is an `mcp_tool_exec` detail key and not a `tool_exec` one, so the Agent pair is told apart by `outcome`: `allowed` for the intent record, `ok` for the completion record, the convention the File delete reference implementation uses. On the Agent side the audit record and the `tool_call_state` row take `args_hash` from one function, `_canonical_args_hash` in `scripts/agent/tool_preparation.py` (sorted keys, compact separators, ASCII-escaped JSON, SHA-256 hex), so `args_hash` is a join key within the Agent pair only; the durable ledger uses the dispatcher's own rule (`_normalize_args_hash` in `scripts/mcp_servers/dispatch.py`) and joins to the audit store through `idempotency_key_hash`. Correlation with an approval relies on the Agent-side record, which carries `session_id`, `task_id`, and `request_id`. Shell contributes only the completion record: no shell path writes an intent record, so the intent record of a shell call is the Agent-side one, which is the same rule and not an exception to it. `build_event()` on the MCP side takes no `args_hash` value, so a shell event carries the empty value and joins with the Agent record and the dedup row through `idempotency_key_hash` plus `session_id` and `request_id`; `operation_id` stays empty for a shell event. Proven by `tests/integration/test_shell_audit_correlation.py`.

### Audit outcome derivation

The recorded `outcome` is the value the derivation rule produces from the reported code, not the error flag the response carries. The rule is defined once, in `derive_audit_outcome()` in `scripts/shared/error_codes.py`, and both audit writers call it rather than restating it: the MCP-side writer through `build_event()` and the Agent-side writer through `record_tool_exec()`. A code the rule reads is a member of the closed code set, and the closed stage sets it branches on are `PRE_SPAWN_REFUSAL_CODES` and `POST_SPAWN_FAILURE_CODES` in the same module: a refusal decided before the tool's work produced `rejected`, a failure after that point produced `error`, and a completed call produced `ok`. `failed` is consulted only when no code is reported, so a consumer that reports nothing for an unclassified failure keeps its current behavior. Because the rule reads a code and never message text, exception text cannot change a recorded outcome, and a run that partially applied is not recorded as a clean success. Server documents reference this rule instead of restating it.

### Redaction and exactly-once rule

Audit records must not contain raw sensitive content. `scripts/mcp_servers/audit.py` provides the shared helpers: `hash_query_value()` returns the first 16 hex characters of the SHA-256 of a trimmed, lowercased value, `redact_url()` keeps only the scheme, the host, and a redacted path (it drops the port, user information, query, and fragment, keeps at most 8 path segments, keeps a segment only when it is short, made of plain characters, and not token-shaped, and replaces every other segment with `*`; a URL without scheme or host becomes `invalid-url`), `path_identifier()` returns a root-relative identifier for a path inside an authorized root and the same 16 hex characters otherwise, `idempotency_key_hash()` carries the logical call key as sha256 hex, and `AuditEmission` lets one call append exactly one event (a second emission is ignored with a warning). The contract refuses an absolute path or URL in any string value, so a path-shaped or URL-shaped value enters `details_json` as sha256 hex through `carry_value()`. The web-search-mcp `search_web` record carries `max_results`, `latency_ms`, and `query_len`, and its `browser_fetch` record carries `latency_ms` and the normalized `host`. The shell values are produced at the source by `scripts/mcp_servers/shell/shell_audit_details.py`: `cmd` and `argv` enter as the 16 hex hash, and `cwd` as the root-relative identifier inside an authorized root or the same 16 hex characters otherwise, so no raw command text, argument value, or absolute working directory reaches `build_event()`. The argument list is hashed by the shell module because `carry_value()` hashes only path-shaped or URL-shaped strings, and a list value would otherwise enter as canonical JSON text. CI/CD and MDQ servers may reuse the helpers.

Every authenticated `POST /v1/call_tool` call produces exactly one record in web-search-mcp and in cicd-mcp: a success, a disabled tool (`outcome` `"rejected"`, `error_code` `"tool_disabled"`), an unknown tool, a validation error, an authorization error, a malformed request envelope (`outcome` `"rejected"`, `error_code` `"validation_error"`, `tool_name` and `target_id` `"-"`), a dedup refusal, and an unexpected failure. A rejected call does not change provider health counts. In cicd-mcp the record is appended from `call_tool()`'s `finally` block, so an exception raised by the handler is covered as well; `error_code` is the stable CI/CD code from `CICD_ERROR_CODES` rather than the exception class name for a domain exception, and the dispatch category name for a dispatch result (`unknown_tool`, `idempotency_key_reused`, `validation_error`, `dedup_store_error`) plus `tool_disabled` for the disabled gate. `unexpected_error` names the category for a failure with no CI/CD exception class. A call refused before the tool's work is `rejected`; a failure during it is `error`, so `dedup_store_error` is `error` while the other dispatch categories are `rejected`. `target_id` is the normalized `owner/repo` key.

The exactly-once guarantee holds for web-search-mcp, cicd-mcp, mdq-mcp, shell-mcp, and git-mcp (single boundary), where the shell boundary is `call_tool()`'s emission helper and a disabled-tool rejection emits through it rather than returning before the audit call, and the git boundary is the `AuditEmission` guard `call_tool()` builds at the start of the call and emits from once in its `finally` block, so a rejection branch cannot return before the record is written. The file-write-mcp and file-delete-mcp boundaries are the same guard shape: `call_tool()` builds one `AuditEmission` at the start of the call and emits from once in its `finally` block, so a branch that returns early still writes the record, and a cancelled call is recorded as `error` with `unexpected_error`. The file read server emits no record. Other servers record what their server documents state. Stored content differs by server: query and URL values are hashed or redacted (web-search-mcp, mdq-mcp), and the shell command, its argument list, and its working directory are hashed or root-relative, so a secret placed in a shell command cannot enter a record; a file path is stored as a root-relative identifier inside an authorized root, or as a hash when it is outside every authorized root, so an absolute path never enters the record.

**Audit-write failure policy.** An append failure is the typed `AuditUnavailableError` and the writers do not swallow it. cicd-mcp never propagates it: `call_tool()` reports the refusal through `count_and_report()` and `/health` publishes `audit_failure_count`. git-mcp appends through the `AuditEmission` guard in `scripts/mcp_servers/audit.py` from `_emit_audit_event()`, reports the refusal through `count_and_report()` as it does today rather than propagating it, and names the refusal `audit_unavailable`; when the append was refused after a Git write landed, the boundary reports `applied_audit_failed` on the structured field, so a call whose completion record is missing is never reported as a plain success, and the guard's refusal is reported rather than raised over an in-flight exception. github-mcp raises `GitHubAuditError` when the append cannot be written (`scripts/mcp_servers/github/github_service_security.py`), and a completion-phase failure after an applied write is reported as `applied_audit_failed`. file-delete-mcp raises before the destructive call when the intent-phase record cannot be appended and reports `applied_audit_failed` when only the completion record fails (see `mcp_04_02_file-write-file-delete-shell.md`). file-write-mcp appends its record on a best-effort basis: a refused append is counted and reported and never propagates (`scripts/mcp_servers/file/write_service.py::_write_audit_log`), so an audit failure cannot undo an operation that already landed. It does change how the result is reported: the classified outcome is returned to the caller on the response DTO's `write_outcome` field, so a refused append is delivered as `applied_audit_failed` and never as a plain success (owner decision of 2026-12-05). The write handlers return the formatter text together with that outcome, which is the pair the dispatcher normalizes into `DispatchResult.write_outcome`. This is the approved policy (owner decision 2026-12-03, reporting refined 2026-12-05): the record written after the write and its postcondition check is supplemental observability, so it cannot gate an operation whose effect is already visible to the caller, while the missing record stays visible to the caller as the no-auto-retry outcome. It contrasts with the delete side's fail-closed intent policy (`scripts/mcp_servers/file/delete_service.py::_write_audit_log`, `fail_closed=True`), where a destructive call never runs without a record of the intent, and matches the delete side on the completion phase, where both report `applied_audit_failed` on the structured field. shell-mcp reports the refusal on the result contract as well: the call boundary returns `audit_unavailable` with `is_error` true and the write outcome the mapping table gives that code (`CODE_OUTCOME` in `scripts/mcp_servers/shell/shell_outcome_mapping.py`), which is `applied_audit_failed`, so a call whose record was refused is never reported as a plain success; the failure is also counted through `count_and_report()`. The two names answer different questions, and the paragraph must be read with that split: `audit_unavailable` is the Writer that cannot be reached at append time, and `audit_persist_failed` is a persist refused after the call's work landed. Shell reports only the first, because the shell service has one audit path and a failure on that path is the Writer being unreachable.

**Health impact.** An audit-write failure does not affect readiness for the File servers: their `/health` reports configuration posture and dependencies only, and neither file server publishes an audit-failure count. `audit_failure_count()` in `scripts/mcp_servers/audit.py` is the shared counter every consumer reports through `count_and_report()`, and it is published by github-mcp, git-mcp, and cicd-mcp. No audit-failure path causes unsafe automatic retry: `applied_audit_failed` is a `NO_AUTO_RETRY_OUTCOMES` member (`scripts/shared/write_outcome.py`), so `ToolLoopGuard.check_retry` never makes such a call eligible for automatic retry regardless of the declared `RetryPolicy`.

The CI/CD record follows the redaction contract above: no token, no workflow input value, and no raw upstream payload text. The bounded upstream error text is produced by the redaction helper in `scripts/mcp_servers/cicd/cicd_service_github_actions.py`, which bounds the message at `MAX_ERROR_TEXT_LENGTH` (500) and replaces token-shaped content with `[redacted]`.

### Approval correlation

The `mcp_tool_exec` record correlates with the Agent-side audit events through shared keys rather than a server-side approval check. The Agent writes a `tool_approval` event (`scripts/agent/tool_audit.py`) carrying `session_id` and `task_id`, then a `tool_exec` event carrying the same `session_id`/`task_id` plus `request_id`. The server records `session_id` and `request_id` from the request (the middleware injects the `x-request-id` value), and the Agent records the same `x-request-id` value it received in the response as `tool_exec.request_id`, so the two records hold the same call identity for the same call. Joining on `session_id` (plus `task_id`, and `request_id`) reconstructs the `tool_approval` -> `tool_exec` -> `mcp_tool_exec` path end to end, and both sides carry `idempotency_key_hash` as the logical call key. No MCP server performs an approval check itself: the servers read only `x-session-id`, `x-request-id`, and `x-idempotency-key`, and the Agent sends no approval identifier server-side (see `scripts/mcp_servers/server.py`).

The audit record for a call is written at the server's call boundary, not inside a handler: in web-search-mcp, cicd-mcp, and mdq-mcp the record is appended from `call_tool()`'s single boundary, so an exception raised by a handler is covered as well and the handler renders only the transport response. `mdq-mcp` records under the shared closed lowercase-snake vocabulary: `error_code` is one of `validation_error`, `authorization_error`, `tool_disabled`, `not_found`, `database_unavailable`, `consistency_error`, `timeout`, or `unexpected_error`, never the exception class name, and a code carries no exception text, SQLite detail, or path. `MDQ_DOMAIN_ERROR_CODES` (`scripts/mcp_servers/mdq/mdq_error_codes.py`) is a subset of `ERROR_CODES`, so the registry is the vocabulary and the per-server set only names the codes that server emits. Its `target_id` is a redacted value — a query or pattern hash, or a root-relative identifier for a path inside an authorized root — never raw query text, a regex, a chunk identifier, or an absolute path.

---

## Common Error Formats

### Tool-level results

A tool-level outcome returned by the dispatcher is HTTP 200 with `{"result": ..., "is_error": true}`; `DispatchResult` (`scripts/mcp_servers/dispatch.py`) also carries an `error_type`, which the audit record stores as `error_code`. This table is the canonical `error_code` vocabulary of `dispatch_tool()` and every value in it is a member of `ERROR_CODES` in `scripts/audit_store/events.py`:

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

The result fields the Agent reads from a response are `output`, `is_error`, `request_id`, `error_type`, `execution_mode`, `side_effect_applied`, `dedup_state`, and `write_outcome` (`ToolCallResult`, `scripts/shared/transport_dto.py`). `error_type` is the code the server reported and is a member of the closed code set, so the audit record stores it as `error_code`; `transport`, `tool`, and `routing` are the classes the Agent uses when the server reported no code, and `routing` marks a failure before any transport call. A reported value outside the code set is refused at the parse boundary, and the display reason stays in `detail`, which is never read as a code. Per-server status mappings live in the server documents.

### Write outcomes

`scripts/shared/write_outcome.py` defines the write-outcome vocabulary, and `WRITE_OUTCOME_VALUES` in `scripts/audit_store/events.py` is the contract's reading of it. The outcome is a typed optional field, not display text: it is carried on the control response (`CallToolResponse`), parsed and retained on the transport DTO (`ToolCallResult`) with values outside the vocabulary rejected at the parser boundary, and recorded as the `write_outcome` contract field of the audit event. `ToolLoopGuard.check_retry` treats `NO_AUTO_RETRY_OUTCOMES` members as never eligible for automatic retry, regardless of the declared `RetryPolicy`. An empty value means no outcome was classified. An unconfirmed termination reads differently from an ordinary timeout at the record level: the ordinary case is a stop the bounded sequence confirmed, so the record carries the confirming step in the `termination_result` detail key plus the outcome the reconciliation attributed, while the unconfirmed case is a stop the bounded final wait could not confirm, recorded as `termination_unconfirmed` with `unconfirmed` in the same key. The distinction is carried by record fields, not by message text.

| Outcome | Meaning | Retry |
|---|---|---|
| `outcome_unknown` | the write may have been applied; github-mcp reports it as HTTP 504 with `outcome` in the body, which the Agent never retries for a write | never automatic |
| `applied_audit_failed` | the write was applied and its completion audit record could not be written; delivered as the structured field, from which the formatter renders the warning | never automatic; resolved by an operator through [the per-call step](../41_db/db_10_audit_store.md#per-call-resolution-after-a-writer-outage) |
| `confirmed_not_applied` | defined as a proof that the write did not land; git-mcp currently attaches it to a Stage 7 postcondition failure, which does not prove that (see [mcp_04_05](./mcp_04_05_git.md#postcondition-verification-implemented)) | replay only after the repository state is checked |
| `applied` | the write completed and the terminal state was confirmed from the execution evidence, as a shell run with a confirmed zero exit | declared `RetryPolicy` |
| `partially_applied` | the operation ran and part of it landed, or it ended with the evidence of a partial run, so a run that spawned is never read as proof that nothing landed | never automatic |
| `termination_unconfirmed` | the parent did not confirm how the process ended, so the record carries no proof that the process stopped | never automatic |

A tool that declares `reconciliation_policy` `not_required` has nothing to resolve, so the control path reports `not_reconcilable` even when a reconciler is registered for it. The audit-side result for a lost response is produced by the audit reconciler, as stated in [the per-call step](../41_db/db_10_audit_store.md#per-call-resolution-after-a-writer-outage).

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
