---
title: "MCP Server Catalog: rag-pipeline-mcp / cicd-mcp"
area: mcp
tags:
  - mcp
  - server-catalog
  - rag-pipeline
  - cicd
related:
  - mcp_00_document-guide.md
  - mcp_04_01_web-search-file-read-github.md
  - mcp_04_02_file-write-file-delete-shell.md
  - mcp_04_04_mdq.md
  - mcp_04_05_git.md
  - security_02_high-risk-tool-common-policy.md
  - mcp_03_06_tool-runtime-availability-metadata.md
---

# MCP Server Catalog: rag-pipeline-mcp / cicd-mcp

Tool membership and risk tiers: [mcp_01_tool_ownership_matrix.md](mcp_01_tool_ownership_matrix.md). Health response semantics common to all servers: [mcp_02_02](mcp_02_02_startup-modes-and-health.md). Availability metadata: [mcp_03_06_tool-runtime-availability-metadata.md](mcp_03_06_tool-runtime-availability-metadata.md).

## rag-pipeline-mcp

**Purpose:** RAG search pipeline (MQE -> Search -> Fusion -> Rerank -> Augment, followed by the optional Refiner). All RAG tool calls from the agent go through this server. All tools are production (not stub/experimental).
**Startup Mode:** `subprocess` (HTTP)
**Configuration:** `config/rag_pipeline_mcp_server.toml` (`RagPipelineConfig`; defaults are owned by these two)

Tool output contract:

- `rag_run_pipeline` returns plain text: the `augmented_text` context block, or a fixed no-results message when it is empty.
- `rag_debug_pipeline` returns a JSON summary (query, expanded queries, per-stage hit counts, elapsed time, `augmented_text`).
- `rag_list_documents` and `rag_delete_document` (by `url`) operate over the RAG database; no ingestion or indexing tool is exposed.
- Tool inputs are bounded: `query` and `url` must not be blank, `history_context` holds at most 10 entries of at most 1000 characters, `rag_list_documents` takes `lang` of `ja` or `en` and an integer `limit` from 1 to 200 (default 20), and a violation returns an argument error. `rag_debug_pipeline` takes no `debug` argument and always returns the stage summary; `rag_delete_document` declares its `url` argument as a non-escalating resource scope key.
- Tools return text through `POST /v1/call_tool`, the server's only execution path. `selected_hits` (the final selected chunks) is a pipeline-internal diagnostics field and is not part of the `/v1/call_tool` result.

Configuration notes:

- Pipeline stages are switched by `use_mqe`, `use_rrf`, `use_rerank`, `use_refiner`; result limits by `top_k_search`, `top_k_rerank`, `rag_top_k`, `rag_min_score`, `max_chunks_per_doc`; refiner limits by `refiner_*`. `llm_url`, `embed_url`, `rag_db_path`, and `sqlite_vec_so` locate the backing services. The LLM endpoint is shared infrastructure with the Agent's own LLM client: the rag server's config file and `config/agent.toml` must resolve to the same LLM base URL, and the contract test tests/mcp_servers/test_llm_endpoint_agreement.py fails in CI when the two files drift.
- `auth_token` is the inbound Bearer token required by this server (resolved from `MCP_RAG_PIPELINE_AUTH_TOKEN`).
- The server builds one immutable configuration object at startup; boolean keys accept only TOML booleans and numeric keys are range-checked (see `rag_05_01-configuration-reference.md`).
- host, port, and http_timeout are not configuration keys: `RagPipelineConfig` does not load them and they are fixed in code.

Operations:

- Availability: `rag_run_pipeline` and `rag_debug_pipeline` are disabled with reason `"embed_url is not configured"` when `embed_url` is empty; `/v1/call_tool` rejects them with `Tool disabled: <reason>`.
- `/health`: `dependencies.embed_url` is `"not configured"` (embedding URL unset), `"unreachable"` (embedding URL configured but the reachability probe fails), or `dependencies.config` is `"check failed"` (degraded, HTTP 503); otherwise `ok`.
- Logs: `<log_dir>/rag-mcp.log` in the log directory. Audit: Layer1 `tool_exec`, Layer2 `mcp_tool_exec` (one shared audit record per dispatched tool call, appended through the audit client, which stamps `service` as `rag_pipeline` for this server; `target_id` is the requested `url` for `rag_delete_document`, empty otherwise; a disabled-tool rejection is also recorded once, with `outcome` `rejected` and `error_code` `tool_disabled`), Layer3 none. No dedicated audit log.

---

## cicd-mcp

See also: [security_02_high-risk-tool-common-policy.md](../91_security/security_02_high-risk-tool-common-policy.md) for the cross-cutting canonical policy governing cicd-mcp as a high-risk tool. Agent-side approval confirms user intent only; it is not a bypass for any check below.

**Purpose:** GitHub Actions workflow management (`trigger_workflow` is `WRITE_DANGEROUS`; the others are read-only run, status, and log tools). All tools are `config_dependent: true`.
**Startup Mode:** `subprocess` (HTTP)
**Configuration:** `config/cicd_mcp_server.toml` (`repo_allowlist`, `workflow_allowlist`, `max_log_size_kb`, `auth_token`, `github_token`)
**Authentication:** the effective GitHub credential. The `GITHUB_TOKEN` environment variable wins; the config `github_token` value is the fallback used only when the variable is unset or empty (via `conf.d/cicd-mcp`). A write-capable start with no effective credential fails posture validation, so the server does not bind.

Security and availability:

- `repo_allowlist` and `workflow_allowlist` are fail-closed: empty rejects everything and logs a warning at startup. Tools are disabled with reason `"repo_allowlist is empty"` (all tools) or `"workflow_allowlist is empty"` (`trigger_workflow`); `/v1/call_tool` rejects with `Tool disabled: <reason>`.
- `trigger_workflow` supports `dry_run` (exposed via the tool schema).
- Log retrieval is bounded by a job count limit (`_MAX_JOBS_FOR_LOGS`) and four independent byte limits: raw download 1 MiB (`MAX_RAW_DOWNLOAD_BYTES`), decompressed 1 MiB (`MAX_DECOMPRESSED_BYTES`), the selected job body (the remaining output budget handed to the job assembly), and the returned output (`max_log_size_kb`, 256 in the shipped config, hard maximum 1024). The returned-output budget is exact and includes job headers, log text, and the truncation marker; a job whose header no longer fits is recorded as `skipped`, and truncation cuts on a UTF-8 character boundary so no replacement character appears. Values are module constants in `scripts/mcp_servers/cicd/cicd_models.py`, recorded in `config/cicd_mcp_server.toml`, not configuration keys.
- Log download uses the shared bounded helper (`scripts/mcp_servers/bounded_fetch.py`): at most 3 redirects (`MAX_REDIRECTS`) and a 10 s per-hop timeout (`LOG_FETCH_TIMEOUT_S`, overall deadline 40 s), and every hop must be a trusted GitHub log host — `api.github.com`, `results-receiver.actions.githubusercontent.com`, or `productionresultssa*.blob.core.windows.net` (prefix match). A hop outside the trusted hosts is rejected. Access-control boundaries are covered by `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`.
- Log result contract: per-job status (`included`, `failed`, `skipped`), included bytes, error code, and truncation state; `partial_success` is true for a mixed result; a tool error is returned when every job fails; totals report job count, included and failed jobs, downloaded bytes, visible bytes, and the truncation reason. Raw transport text never appears in the result — a per-job failure is a stable error code.
- Required GitHub Actions permissions: Actions read permission on the allowlisted repositories for the read tools, and Actions write (workflow dispatch) permission for `trigger_workflow`. Write permission has no side-effect-free endpoint, so the probe reports read permission, API reachability, and rate-limit status, and reports dispatch permission as `not_applicable`. The probe runs in the server's lifespan after HTTP bind and is published as the posture check `server.credential_probe`; its message carries dimension statuses only, never the token.
- `/health`: `dependencies.github_token="not_set"` when no effective credential resolves, `dependencies.credential_probe` only when the lifespan probe fails (read permission denied or the API is unreachable), or `dependencies.config="check failed"` (degraded, HTTP 503); otherwise `ok`. An OK or `not_applicable` probe adds no dependency entry, so the ready rule is unchanged. Health uses the same probe policy as the posture, so the two cannot disagree. The details report `service` and `audit_failure_count`, the number of audit-write failures since startup.
- Architecture: `CiCdService` delegates to a `CiBackend` Protocol. The implementations are `GitHubActionsBackend` (workflow dispatch and run status), `GitHubActionsJobBackend` (job logs), and `GitHubActionsCompositeBackend`, which composes the two. The service is built in the server's lifespan, which owns the HTTP client.

### Guard and postcondition coverage

- **Agent approval:** not applicable server-side; cicd enforces only its own technical constraints (`GITHUB_TOKEN`, repository and workflow allowlists).
- **Common guard:** `call_tool` rejects a disabled tool first. Every operation asserts its `repo` argument against `repo_allowlist` as a canonical `owner/repo` key (`_assert_allowed_repo()` for `trigger_workflow`, `_validate_and_parse_repo()` for the read tools); an empty allowlist denies all calls. Each handler canonicalizes the request values at entry, so the guard and the backend receive the same value, and a form the canonicalizer rejects stays an authorization denial. Enforcement: `scripts/mcp_servers/cicd/cicd_service_guards.py`.
- **Command-specific guard:** `trigger_workflow` runs `_assert_allowed_workflow()`: it denies all triggers when `workflow_allowlist` is empty, rejects a `workflow` value carrying a path separator, percent-encoding, or a wildcard, or equal to `.` or `..`, and compares the request value against `workflow_allowlist` as canonical identifiers produced by `canonical_workflow_id()`. A workflow identifier is either a workflow file name or a numeric workflow id, and both forms go through the same canonicalizer. The same rule is checked at startup by the Security Posture check `server.workflow_pattern_valid`, so a configured pattern with a rejected form fails posture validation. The read tools are gated by the repository allowlist only. `get_workflow_runs` rejects the same `workflow` forms through the same canonicalizer and keeps the caller's letter case. The dispatch and run-list URLs encode the identifier as one path segment, so a separator cannot alter the path.
- **Postcondition verification:** the dispatch response alone does not prove run creation. Triggering a workflow is asynchronous, so `trigger_workflow` returns a structured outcome with five states: `accepted`, `confirmed`, `accepted_unconfirmed`, `outcome_unknown`, and `reconciliation_required`. A 2xx response never becomes `confirmed` without a matched run. Run state is read afterwards through `get_workflow_status` and `get_workflow_runs`, and the bounded polling window (`POLL_TIMEOUT_S` / `POLL_INTERVAL_S`, module constants, not configuration) decides `confirmed` on a unique match, `accepted_unconfirmed` when no run is found, and `reconciliation_required` for multiple candidates; a lost response or a timeout produces `outcome_unknown`.
- **Correlation:** the dispatch records a correlation for the call — the fallback correlation on workflow identifier, ref, actor, and dispatch time, recorded as a non-sensitive digest keyed by the call key before the dispatch POST — so the registered reconciler for `trigger_workflow` can answer for a lost response without re-executing the call. No marker is added to the workflow inputs: a marker would change the args hash and therefore the dedup key of the same logical call. Outcome mapping: a record hit is `evidence_found`, a record missed after a process restart is `unverifiable`, a recorded-but-not-attempted call is `no_evidence`, and multiple candidates recorded by the pre-dispatch search are `ambiguous`. The same logical call is searched for an existing run before a repeat dispatch.
- **Retry:** automatic retry stays disabled. `trigger_workflow` is declared non-retryable (`CICD_WRITE_TOOLS`), and a call whose outcome is a member of the no-auto-retry set (`scripts/shared/write_outcome.py`, recorded in [mcp_02_03](mcp_02_03_audit-logging-and-errors.md#write-outcomes)) is never retried automatically for any declared `RetryPolicy`, which covers `outcome_unknown`. `accepted_unconfirmed` is this server's polling state, not a member of that set, and is also never retried automatically: an unknown outcome may already have been applied remotely.
- **Audit:** Layer1 `tool_exec`, Layer2 `mcp_tool_exec`, Layer3 none. One shared `mcp_tool_exec` record per authenticated call is appended through the audit client, which stamps `service` as `cicd`, to the single audit store; it is written from `call_tool()`'s `finally` block through `AuditEmission`, so every path produces exactly one record: success, disabled tool, unknown tool, validation, authorization, upstream, dedup, and unexpected outcome. `target` is the normalized `owner/repo` key produced by `scripts/shared/repo_identity.py`; `outcome` is `ok`, `error`, or `rejected` (a call refused before the tool's work is `rejected`, a failure during it is `error`), and `error_type` is the stable CI/CD code from `CICD_ERROR_CODES` in `scripts/mcp_servers/cicd/cicd_models.py` for a domain exception, or the dispatch category name for a dispatch result (`unknown_tool`, `idempotency_key_reused`, `validation_error`, `dedup_store_error`) and `tool_disabled` for the disabled gate. The record carries no token, no workflow input value, and no raw upstream payload text. An audit-write failure never propagates: it is logged and counted in `audit_failure_count`, which `/health` reports. No dedicated audit log; before/after state snapshots are not applicable.

### Error mapping

The upstream status classification is implemented in `scripts/mcp_servers/cicd/cicd_service_github_actions.py`: 401 and 403 become `CicdAuthorizationError` (HTTP 403, `authorization_error`), 404 `CicdNotFoundError` (404, `not_found`), 409 `CicdConflictError` (409, `conflict`), 422 `CicdValidationError` (422, `validation_error`), and 429 `CicdRateLimitError` (429, `rate_limit`). Every other non-2xx status and every DNS, TLS, connection, or timeout failure becomes `CicdUpstreamError` (HTTP 502, `upstream_error`). The closed `error_code` set is `CICD_ERROR_CODES` in `scripts/mcp_servers/cicd/cicd_models.py`. The handler body is `{"detail": str(exc), "error_code": <code>}`, and the preserved `Retry-After` and `X-RateLimit-Reset` values appear as `retry_after` and `rate_limit_reset` fields when the exception carries them.

A 403 whose message mentions the rate limit stays an authorization denial: only a genuine 429 status becomes `rate_limit`. The transport wrap applies to `get_workflow_runs` and `get_workflow_status`; the dispatch POST and the pre-dispatch run search keep their fail-closed behaviors (`DispatchOutcome(state=OUTCOME_UNKNOWN)` and `None`), which are pinned by `tests/mcp_servers/cicd/test_service_github_actions_error_edges.py`. The upstream message is bounded at `MAX_ERROR_TEXT_LENGTH` (500) and token-shaped content is redacted, so raw transport text never appears in an error.

---

## Keywords

- mcp
- server-catalog
- rag-pipeline-mcp
- cicd-mcp
