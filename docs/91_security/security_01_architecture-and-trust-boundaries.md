---
title: "System Security Architecture and Trust Boundaries"
area: governance
tags:
  - security
  - architecture
  - trust-boundaries
  - threat-model
  - auth
  - audit
related:
  - security_02_high-risk-tool-common-policy.md
  - governance_01_documentation-policy.md
  - mcp_05_01_access-control-and-allowlists.md
  - mcp_05_03_fail-open-fail-closed-and-risk-tiers.md
  - agent_06_01_tool-execution-and-approval-execution.md
  - rag_03_05_query_pipeline-augment-stages.md
  - mcp_06_13_pre-production-fail-open-checklist.md
  - mcp_06_14_mcp-authentication-setup.md
  - mcp_02_03_audit-logging-and-errors.md
  - shared_03_01_runtime_and_execution-config-and-logging.md
  - mcp_06_05_reading-audit-logs.md
  - agent_10_02_operations-and-observability-audit-and-otel.md
  - agent_10_04_operations-and-observability-validation-and-troubleshooting.md
  - rag_04_dto-models-types.md
  - rag_05_02-execution-guide.md
  - mcp_05_05_mdq-enforcement-and-lockdown.md
  - mcp_04_01_web-search-file-read-github.md
  - mcp_05_02_auth-profiles-and-sandboxing.md
  - agent_06_02_tool-execution-and-approval-approval.md
  - adr_02_04_013_eventbus-authentication-authorization.md
---

# System Security Architecture and Trust Boundaries

## Purpose / how to use this doc

This document is the cross-cutting security architecture overview for the project. It is not a canonical source: security constraints are normative in the Accepted security ADRs registered in the Canonical Source Registry, and this overview only points to them. It synthesizes trust boundaries, protected assets, threat model, per-API authentication/authorization, secret lifecycle, log redaction, audit retention, production behavior (applied in every environment), fail-open/closed behavior, and prompt-injection responsibility boundaries from existing scattered documentation. Other documents should cross-reference this document rather than duplicate its content.

## Trust-boundary diagram

```
Agent -> LLM -> MCP -> target resource
      \-> RAG ingestion path -> vector store

External client (Publisher/Consumer role) -> EventBus process -> SQLite / SSE delivery
```

Three primary boundary crossings exist:

1. **Agent → MCP**: The Agent invokes MCP tools via the MCP protocol. This boundary crosses from the Agent process (which handles LLM interaction, approval workflows, and session state) to MCP server processes (which execute tools against external resources). The boundary enforces tool-level approval, path allowlist validation, and command allowlist checks.

2. **RAG ingestion path → vector store**: During ingestion, external content (web pages, documents) is fetched, processed, and embedded. The boundary crosses from the ingestion pipeline (which handles untrusted external content) into the vector store (which stores embeddings for retrieval). This boundary enforces content sanitization, size limits, and embedding model consistency.

3. **Client → EventBus**: Publisher/Consumer-role clients call the EventBus HTTP API. The boundary crosses from external callers into the trusted EventBus process. The boundary enforces per-route Bearer-token authentication, role and `consumer_id`/topic authorization, and loopback-only binding. Authority: [ADR-013-eventbus-authentication-authorization](../10_adr/adr_02_04_013_eventbus-authentication-authorization.md); controls detailed in the [EventBus Authentication and Authorization](#eventbus-authentication-and-authorization) section below.

## Protected assets

The following assets are protected by the security architecture:

- **Filesystem under `allowed_dirs`**: MCP file servers restrict operations to configured allowlist directories
- **Git repositories**: Git MCP server restricts operations to `allowed_repo_paths`
- **GitHub repositories**: GitHub MCP server restricts to `allowed_repos`
- **CI/CD workflows**: CI/CD MCP server restricts to allowed workflows/repos
- **DB files**: SQLite databases (agent, RAG, EventBus) protected by filesystem permissions and SQLite-level constraints
- **Audit records**: contract events appended through the single client entry point to the audit store owned by the Audit Writer (ADR-018), protected by filesystem permissions; no application-level retention or rotation is applied
- **Secrets**: API keys and tokens held in the process environment and referenced from config files as `${ENV:VAR_NAME}`; config files contain references, not secret values

## Threat model

The threat model covers the following threat vectors:

- **Untrusted LLM output**: LLM may generate malicious tool calls, paths, or arguments; mitigated by tool argument validation, path allowlists, command allowlists, and approval workflows
- **Untrusted RAG-ingested content**: Ingested web content may contain malicious payloads; mitigated by `sanitize_document()` in `rag_03_05`, size limits, and content-type validation
- **Untrusted tool arguments**: Tool arguments may contain path traversal, command injection, or SQL injection; mitigated by `validate_tool_arguments()` in `agent_06_01`, path resolution via `Path.resolve()`, and command allowlists
- **Path/symlink escape**: Attempts to escape `allowed_dirs`/`allowed_repo_paths`; mitigated by `Path.resolve()` before allowlist comparison
- **Command-allowlist bypass**: Attempts to execute unauthorized commands; mitigated by command allowlist enforcement in shell MCP and shell tool
- **Unauthorized repo/workflow access**: Attempts to access unauthorized GitHub repos or CI/CD workflows; mitigated by `allowed_repos` and workflow allowlists
- **Execution without approval**: High-risk tools executed without required approval; mitigated by approval workflow in `agent_06_01`/`agent_06_02`
- **Unauthorized EventBus access**: an unauthenticated or wrongly-scoped caller publishes, consumes, acknowledges, or administers delivery state; mitigated by ADR-013's fail-closed authentication and authorization boundary and the loopback-only bind (INV-01, INV-02, INV-06, INV-07)

## Per-externally-reachable-API authN/authZ table

| MCP Server | Transport | AuthN | AuthZ | Notes |
|---|---|---|---|---|
| file-read | HTTP | Bearer token (required) | `allowed_dirs` allowlist | Read-only; path allowlist enforced |
| file-write | HTTP | Bearer token (required) | `allowed_dirs` allowlist | `write_file` / `edit_file` / `create_directory` / `move_file` are `WRITE_SAFE`, which resolves to no risk, so they run without approval |
| file-delete | HTTP | Bearer token (required) | `allowed_dirs` allowlist + approval | Delete requires approval |
| shell | HTTP | Bearer token (required) | Command allowlist + approval | `command_allowlist` restricts executable commands |
| git | HTTP | Bearer token (required) | `allowed_repo_paths` + approval | `git_checkout`/`git_pull`/`git_push` require full-word `yes` approval; `git_add`/`git_commit` have no prompt by default; protected branches enforced |
| github | HTTP | Bearer token (required) | `allowed_repos` + `protected_branches` | `protected_branches` escalate to high risk |
| cicd | HTTP | Bearer token (required) | Workflow allowlist | Workflow execution restricted to allowlisted workflows |
| mdq | HTTP | Bearer token on every endpoint; the server refuses to start with an empty token (see `mcp_05_05_mdq-enforcement-and-lockdown.md`) | `allowed_dirs` allowlist (fail-closed) | Path traversal prevention via `Path.resolve()` |
| rag-pipeline | HTTP | Bearer token (required) | Tool safety tiers + approval | Search and list tools are `READ_ONLY`; `rag_delete_document` is `WRITE_DANGEROUS` and requires approval; no ingestion tool is exposed |
| web-search | HTTP | Bearer token (required; server-side key `auth_token`) | `browser_allowed_domains` allowlist (fail-closed; empty disables `browser_fetch`) | `browser_fetch` additionally rejects loopback, link-local, private, reserved, and multicast IP literals regardless of the allowlist; `search_web` fetches no caller-specified URL (see `mcp_04_01_web-search-file-read-github.md`) |

The shell, github, and file servers register the Bearer-token middleware and enforce the `Authorization` header, matching their "Bearer token (required)" entries above.

*Source: `mcp_05_01_access-control-and-allowlists.md`, `mcp_05_02_auth-profiles-and-sandboxing.md`*

## Secret lifecycle

Secret lifecycle management covers:

- **Provisioning**: Secrets are provisioned as environment variables; `config/agent.toml` and `config/*_mcp_server.toml` reference them with `${ENV:VAR_NAME}` (resolved by `resolve_env_ref()` in `scripts/shared/config_utils.py`, which raises `ValueError` when the variable is unset); no hardcoded secrets in code
- **Storage**: Secret values live only in the process environment (or the operator's secret management); config files committed to git hold only `${ENV:VAR_NAME}` references, so no secret values enter git history. File permissions on config files are not enforced by application code
- **Rotation**: Operator replaces the secret value in the environment (or secret source) and restarts affected services; no hot-reload for secrets (per `mcp_06_14_mcp-authentication-setup.md`)
- **Revocation**: Removing the secret from the environment and restarting services invalidates it immediately; no separate revocation list

*Source: `mcp_06_14_mcp-authentication-setup.md`*

## Log redaction rules

Log redaction follows these rules:

- **Secret redaction in log records**: every configured logger applies `_RedactionFilter`, which redacts any `Bearer <token>` match and any exact match against a registered secret value. `register_secret()` is called for every resolved MCP `auth_token`, so a token does not reach a log line even if a caller logs a raw header or config value. No other pattern-based redaction (for example generic API-key or password regexes) exists.
- **Session diagnostics payload**: list-valued sensitive fields (`artifacts`, `rag_stage_outcomes`, plus any fields configured in `[diagnostics]`) are replaced with `{_redacted: true, count: N}` by `DiagnosticStore`. This applies to `session_diagnostics` rows, not to MCP audit records.
- **Preserved**: Non-sensitive fields and operational metadata.

*Source: `shared_03_01_runtime_and_execution-config-and-logging.md`* (Explicit in code — `scripts/shared/logger.py`, `scripts/agent/diagnostic_store.py`)

## Audit retention

Audit retention policy:

- **Audit store**: audit records are contract events appended through the single client entry point to one store, owned by the Audit Writer (ADR-018); the Audit Writer process is implemented in `scripts/audit_store/` (see `docs/41_db/db_10_audit_store.md`) and the store is append-only at the write path; retention and purge run through the Writer's maintenance surface (`scripts/audit_store/retention.py`, `maintenance_cli.py`). The EventBus audit functions in `scripts/eventbus/audit.py` log JSON records through the standard logger and are not part of the audit store. (Explicit in code — `scripts/mcp_servers/audit.py`, `scripts/audit_store/client.py`, `scripts/eventbus/audit.py`)
- **Session diagnostics (separate from the audit store)**: `retention_days` in the `[diagnostics]` section of `config/agent.toml` governs `session_diagnostics` rows only. Rows older than `retention_days` are purged lazily on each `DiagnosticStore.save()`; `retention_days <= 0` disables the purge. (Explicit in code — `scripts/agent/config_dataclasses.py`)

*Source: `mcp_06_05_reading-audit-logs.md`, `agent_10_02_operations-and-observability-audit-and-otel.md`*

## Production behavior

Production behavior applies unconditionally in every environment. Event Bus and every MCP server bind to loopback
(`127.0.0.1`/`::1`) only, with no override possible.

| Aspect | Behavior |
|---|---|
| Bind address | Loopback-only, no override |
| Bearer token | The agent-side `auth_token` must be non-empty for every enabled HTTP MCP server (enforced at startup); every HTTP MCP server, including mdq-mcp, verifies it on every endpoint and refuses to start with an empty token (see `mcp_05_05_mdq-enforcement-and-lockdown.md`) |
| Tool safety tiers | Fatal on unknown keys |
| `approval_github_allowed_repos` | Empty = deny all (fail-closed) |
| `gitops_push_blocked` | `true` recommended |
| Audit log redaction | Enforced |
| Approval dry-run | Enforced per the producer-declared per-tool `preview_capability` |

*Source: `mcp_06_13_pre-production-fail-open-checklist.md`, `mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` Audit during startup*

## Fail-open-vs-fail-closed behavior

Fail-open vs fail-closed behavior by component, applied identically in every environment:

| Component | Behavior | Notes |
|---|---|---|
| Tool safety tier missing or unknown | Fail-closed (rejected at registration) | A tool whose producer declares no `agent_safety_tier` is rejected by the strict builder (`shared/runtime_tool.py`); at classification time a tool absent from the registry resolves to `high` |
| `approval_github_allowed_repos` empty | Fail-closed (deny all GitHub mutation tools) | Pre-flight check in `agent/tool_policy.py` |
| `allowed_dirs` empty | Fail-closed (allow none) | |
| `allowed_repos` (github-mcp) empty | Fail-closed (denies all writes; no fail-open mode exists) | See `mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` Fail-Open vs Fail-Closed Summary |
| Agent `allowed_tools` empty | Fail-closed (denies every tool, including after a config reload) under `explicit_allowlist`; valid (base visibility applies) under `discovered` | No longer a production-validator error at load: `validate_allowed_tools` accepts an empty list; mode semantics in `shared/runtime_tool_registry.py` `apply_policy` |
| Agent `allowed_root` empty or absent | Fail-closed (config load error; the path jail is never skipped) | `agent/production_config_validator.py` |
| `protected_branches` empty (git-mcp and github-mcp) | Fail-closed (config load error) | Enforced in each server's config build |
| `path_denylist` empty (github-mcp) | Permitted — the registered ADR-004 exception (denies no paths) | The only permitted empty-safety-list relaxation; rationale recorded in ADR-004 Group 1 (pending) |
| MCP server bind address | Loopback-only binding is unconditional | No override key exists |
| MCP tool approval | Declared tier mapped through `_TIER_TO_RISK` plus argument-dependent escalation; no per-tool override source exists | Tier mapping and prompt behavior: `agent_06_02_tool-execution-and-approval-approval.md` |
| Shell command allowlist | Empty = none allowed | Fail-closed by default |

*Source: `mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` Summary of Fail-Open vs Fail-Closed*

## Prompt-injection responsibility boundaries

Prompt injection responsibility is distributed across layers:

| Boundary Crossing | Responsible Layer | Mechanism |
|---|---|---|
| User input → Agent | Agent | Message structure validation when appended to history (disallowed keys are stripped); user-input content is not filtered for injection patterns |
| Agent → LLM | Agent | Two kinds of content enter system-role messages: memory snippets (a `--- USER MEMORY ---` block, PII-redacted, length-limited, and neutralized to single-line text by `snippet_filter.py`; snippets are untrusted data, and a fixed framing line presents them to the model as recalled data, not instructions, which lowers but does not remove the risk that a model follows instruction-like recalled text) and fixed MDQ/RAG routing hints. Ephemeral markers are accepted only from trusted sources (Explicit in code — `scripts/agent/conversation_state_manager.py`, `scripts/agent/memory/snippet_filter.py`) |
| LLM output → Tool args | Agent | `validate_tool_arguments()` in `agent_06_01`; schema validation |
| Tool args → MCP server | MCP | Path allowlist, command allowlist, schema validation |
| RAG ingestion → Vector store | RAG ingestion | `sanitize_document()` in `rag_03_05` removes scripts, iframes, suspicious patterns |
| RAG query → LLM | Agent | Retrieved chunks passed as context; `was_sanitized` flag in `rag_04_dto-models-types.md` |

*Source: `rag_03_05_query_pipeline-augment-stages.md` (`sanitize_document()`), `rag_04_dto-models-types.md` (`was_sanitized`, `patterns_detected`)*

## Failure modes and operational readiness

### Failure mode categories

| Category | Impact | Recovery |
|---|---|---|
| MCP server unavailable | Capability unavailable | One startup retry, then restart on the next tool dispatch (subprocess); manual restart (persistent) |
| MCP server degraded | Capability degraded | Operator intervention required |
| Workflow schema missing | Agent startup fails | Run `bash deploy/init_db.sh` |
| Workflow definition invalid | Agent startup fails | Fix JSON per validation error |
| Tokenizer (`tokenize_url`) unusable at startup | Agent startup fails: the pre-send budget check would refuse every LLM call | Set `tokenize_url` to the LLM server's `/tokenize` endpoint |
| Embedding service unreachable at startup | Startup logs a warning and continues; affected searches fall back to FTS | Restore embed-llm |
| Embedding service down at runtime | Affected searches fall back to FTS; the memory layer becomes degraded when its circuit opens | Restart embed-llm service |
| Memory layer circuit open | Memory degraded | Wait for cooldown, then verify |
| Database corruption | Data loss risk | Restore from backup |
| Network partition | Multiple capabilities affected | Verify network connectivity |

### MCP failure behavior

| Startup Mode | Health Check | Failure Response | Recovery |
|---|---|---|---|
| `none` | None | Server treated as unavailable | Manual configuration change |
| `persistent` | `/health` endpoint | 503 on degraded; no automatic recovery by the agent | Operator restarts external server |
| `subprocess` | On-demand check at tool dispatch (`ensure_ready()`); no background watchdog | Start/restart on the next tool dispatch; a failed start triggers a cooldown during which dispatch is rejected | Wait for cooldown, or restart manually; use external process monitoring for liveness |

MCP startup failure handling follows [ADR-004](../10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md), which applies one policy to every environment; an environment name never relaxes a safety or integrity requirement. The outcome depends on the failure class and the server's classification:

| Case | Startup result |
|---|---|
| Required MCP server unavailable | Startup is aborted (`RuntimeError`; no REPL starts) |
| Safety or integrity failure (for example duplicate Tool ownership or invalid Allowlist configuration), including in a non-mandatory component | Startup is aborted; no partial availability |
| Availability failure of an explicitly non-mandatory server | The server is disabled and startup continues in an observable partial-availability state; its Tools are not exposed and new calls are rejected |
| Agent-launched `subprocess` server that fails to start after its single retry | Startup is aborted regardless of `required` (ADR-004 Exceptions) |

*Source: `shared/mcp_health.py`, `agent/factory.py`*

### Workflow deployment failures

Full failure-scenario table (missing definition, invalid JSON, checksum mismatch, schema incomplete/version mismatch, stage execution failure) and remediation commands: [Workflow Deployment Runbook](../23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md#workflow-deployment-runbook).

### RAG failure behavior

| Scenario | Degraded State | Recovery |
|---|---|---|
| Embedding API down (HTTP 503) at runtime | Affected searches fall back to FTS; memory circuit open means degraded | Restart embed-llm |
| Embedding dimension mismatch | At ingest time, chunk skipped, WARNING logged | Verify the embedding model's output matches `scripts/shared/vector_validation.py::get_embedding_dims()` (a fixed code-level constant, not a config key) |
| Vector store corruption | RAG unavailable | Restore from backup |
| FTS index desync (`fts_gap != 0`) | Search results incomplete | Run `/session rag-consistency` to inspect (`scripts/db/rag_consistency.py` is a library module, not a CLI entry point) |
| Orphan vector rows (`orphan_vec_count > 0`) | Search returns stale results | Run `/session rag-prune-vec` |
| Crawler timeout | URL skipped, WARNING logged | Retry crawler execution |

When embedding is unavailable: existing documents remain searchable via FTS, new documents cannot be indexed, `memory_embed_enabled` remains `true` but embeddings are not generated, and the system logs a WARNING on each failed embedding attempt.

*Source: [rag_05_02-execution-guide.md](../21_rag/rag_05_02-execution-guide.md#rag-consistency-check-dbrag_consistencypy)*

### Memory layer failure behavior

| Mode | Condition | Behavior |
|---|---|---|
| disabled | `use_memory_layer=false` | No memory operations |
| fts-only | `memory_embed_enabled=false` or no embedding client (configuration only; never entered because of a health-check failure) | FTS search only, no embeddings |
| degraded | `circuit_open=True` | Circuit breaker open, skip embedding |
| hybrid | Normal operation | Full embedding + vector search |

Degraded condition: the embedding client's circuit opens when consecutive failures reach `circuit_open_after` (default 3) and resets automatically once `circuit_reset_sec` (default 60 seconds) has elapsed; this breaker has no half-open probe state.

### Maintenance run approval and cancellation

Maintenance runs are recorded as jobs, and approval is a property of the operation decided at registration, not a flag on the command line. A `none` operation starts without a grant; a `confirm` or `guard` operation is refused unless a grant is recorded for that run, and the recorded grant comes from the request-bound confirmation path (`agent_06_02_tool-execution-and-approval-approval.md`), so `--confirm` or `--allow-loss` alone does not authorize a run. A registered write job is interrupted at its next progress callback when a cancellation request is recorded for it; an operation declared `not_cancelable` is refused with the reason the registry recorded, rather than appearing to hang. Only one running writer is allowed per store, so a write job registered against a store that already has one is refused at registration.

### Capability readiness model

| State | Meaning | HTTP Status |
|---|---|---|
| healthy | All dependencies operational | 200 |
| degraded | Some dependencies failing | 503 |
| unavailable | Critical dependency missing | 503 |
| unknown | Cannot determine status | N/A |

| Capability | Required Services | Degraded/Unavailable When |
|---|---|---|
| Repository Operations | git-mcp (+ optional github-mcp) | git-mcp degraded / unavailable |
| File Operations | file-read, file-write, file-delete | file-read / file-write / file-delete degraded / unavailable |
| Code Search | mdq-mcp | mdq-mcp degraded / unavailable |
| Web Search | web-search-mcp | web-search-mcp degraded / unavailable |
| CI/CD | cicd-mcp | cicd-mcp degraded / unavailable |
| Shell Execution | shell-mcp | shell-mcp degraded / unavailable |
| Document Retrieval | rag-pipeline-mcp (+ embed-llm) | embed-llm down / rag-pipeline-mcp unavailable |
| GitHub Operations | github-mcp | github-mcp degraded / unavailable |
| Memory Search | Agent memory store (embed-llm; optional) | embed-llm unreachable at startup: warning, startup continues; down at runtime: per-search FTS fallback, degraded when the circuit opens |

*Source: `agent/startup.py`*

### Operator-facing examples

```
[Retry exhausted] tool=<tool_name> [status=<last retryable HTTP status>] [last_error=<error class>: <error message>] after <attempts> attempts
```
```
[FATAL] Session schema missing. Run: bash deploy/init_db.sh to initialize the database.
```

## EventBus Authentication and Authorization

The EventBus API enforces authentication and authorization as a fail-closed security boundary.

### Authentication

All EventBus routes require Bearer-token authentication. Requests without a valid
`Authorization: Bearer <token>` header receive HTTP 401 Unauthorized.

See [ADR-013-eventbus-authentication-authorization](../10_adr/adr_02_04_013_eventbus-authentication-authorization.md)
for the authentication mechanism decision and configuration details.

### Authorization

Roles control access to EventBus routes:

| Role | Access |
|------|--------|
| Publisher | POST `/publish` |
| Consumer | GET `/subscribe`, POST `/events/{event_id}/ack`, POST `/nack` |
| Operator | GET `/dlq`, POST `/dlq/{event_id}/requeue`, GET `/replay` |
| Monitoring | GET `/health` |
| Admin | `/admin/*` routes |

A consumer's authenticated identity is bound to allowed `consumer_id`s and topics —
a caller cannot act as another consumer or access unauthorized topics.

DLQ administration (`/dlq`, `/dlq/{event_id}/requeue`) and privileged replay
(`/replay`) require operator permission.

See [ADR-013-eventbus-authentication-authorization](../10_adr/adr_02_04_013_eventbus-authentication-authorization.md)
for the authorization model decision and role definitions.

### Loopback-only Binding

**Note**: The EventBus process already enforces loopback-only binding via
`EventBusConfig.__post_init__` and `_LoopbackVerifyingServer` (Explicit in code).
It is independent of the authentication/authorization controls described above and
acts as defense-in-depth.

## Keywords

- security
- architecture
- trust-boundaries
- threat-model
- auth
- audit
- prompt-injection
- failure-modes
- readiness
- degradation
- operational
