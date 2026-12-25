---
title: "Agent Operations and Observability - Startup and Health"
area: agent
tags:
  - agent
  - operations
  - startup
  - health-probes
  - operational-verification
related:
  - agent_00_document-guide.md
  - agent_10_02_operations-and-observability-audit-and-otel.md
  - agent_10_03_operations-and-observability-workflow-observability.md
  - agent_10_04_operations-and-observability-validation-and-troubleshooting.md
  - agent_10_05_operations-and-observability-monitoring.md
  - agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md
  - agent_09_01_data-layer-session-db.md
  - agent_09_02_data-layer-access-patterns.md
  - agent_08_04_configuration-mcp-approval-obs.md
  - mcp_06_01_configuration-file-inventory.md
  - mcp_06_09_startup-validation-behavior-tool_definitions_strict.md
  - agent_11_01_memory-overview-and-modes.md
  - shared_03_01_runtime_and_execution-config-and-logging.md
---

# Agent Operations and Observability

- Configuration → [agent_08_04_configuration-mcp-approval-obs.md](agent_08_04_configuration-mcp-approval-obs.md)

## Purpose

Documents the agent startup procedure, operational verification, health checks, and resource cleanup during shutdown.

## Design Intent

Startup validates configuration before it spawns anything, then starts the servers and checks their health. A configuration-only validation stage runs first, so a configuration failure is reported before any MCP subprocess exists and needs no rollback. If an exception occurs after servers have started, a rollback is triggered to ensure all started subprocesses are reliably terminated.

`StartupOrchestrator` centrally manages the entire startup sequence. If startup fails, it closes all resources via `shutdown_all()` and re-raises the original exception. Even if the rollback itself fails, the original exception is preserved (only a log is recorded).

SIGTERM/SIGINT signals can be fired even during the startup sequence. The MCP stages observe the shutdown event at their per-server boundaries and in stagger and retry delays; service validation and prompt setup race it with `asyncio.wait(FIRST_COMPLETED)`, and a stage that loses the race is cancelled and ended cleanly. Event boundary checks run before every stage in `run()` and after the last one, so a request seen between stages aborts before the next stage starts.

## Responsibility Boundary

- **Scope**: The lifecycle from agent process startup to shutdown.
- **Out of Scope**: Implementation of MCP servers, RAG pipeline details, internal workings of LLM endpoints.
- **Owners**: `agent/startup.py` (`StartupOrchestrator`), `agent/repl.py` (`AgentREPL`).

## Key Constraints

- MCP server `/health` endpoints require the server's Bearer token. The startup readiness poll (`HttpServerLifecycleManager._health_poll_until_ready`), the post-startup verification (`McpServerStarter.verify_health`), the liveness re-check (`verify_running_async`) and the `/mcp` status probe send `Authorization: Bearer <auth_token>` built by `McpServerConfig.auth_headers()`; a missing or wrong token yields HTTP 401 and is treated as unhealthy.
- Workflow definition files must always be loaded at startup. If they are missing or invalid, startup fails. There is no fallback to direct execution.
- An unreachable LLM health probe is treated as startup failure (FATAL). When the LLM probe succeeds, `tokenize_url` must also return an exact token count; an empty or unusable value is FATAL (`llm-tokenizer`), because the pre-send budget check would refuse every LLM call. It is also FATAL when `/props` gives no chat template (`llm-chat-template`) or `llm_context_window_tokens` exceeds the server's `n_ctx` (`llm-context-window`). An unreachable embedding service (`embed-llm`, optional) is only a WARNING and startup continues. A failed embedding probe does not switch the memory layer to `fts-only`; that mode is selected only by configuration (see `agent_11_01_memory-overview-and-modes.md`).
- Embedding dimension mismatches are treated as startup failures to prevent vector search data corruption.
- LLM tool exposure reports a single runtime authority, `RuntimeToolRegistry` (ADR-003, sole routing authority). When the registry is absent after startup, `LLMTurnRunner._stream_llm()` fails closed by raising an error; `RuntimeToolRegistry.llm_tool_definitions()` is the only source of tool definitions; an empty registry (constructed with zero tools) remains a valid no-tools surface where component mandatoriness permits.
- During rolling upgrades for session startup, the new process's startup is verified before the old process is shut down; if issues arise, the old process is maintained.
- Agent diagnostics land in different places depending on the logging port: the agent process configures no root logging handler, so records written through `Logger` (the startup sequence modules `startup.py`, `startup_validation.py`, `startup_mcp_starter.py`, `startup_component_init.py`, `startup_reporter.py`, and the other `Logger`-side modules in the list of the port contract) reach `/opt/llm/logs/agent.log`, while modules using `logging.getLogger` (for example `agent/startup_banner.py`) reach only stderr at WARNING or higher and drop INFO records. The port contract is recorded in `shared_03_01_runtime_and_execution-config-and-logging.md`.

## Operational Notes

### Severity Mapping for Startup Verification

Startup validation runs in two stages. The config-only stage (`mcp_auth`, `component_mandatoriness`) reads only configuration and static registries, so it runs before any MCP subprocess is spawned, reports its checks together, and aborts startup without a rollback. The runtime stage (`embedding_dimensions`, `readiness`, `mcp_tool_discovery`, `rag_consistency`) needs running services and runs after the servers are started and verified; it returns before the readiness probe on an `embedding_dimensions` FATAL, and skips tool discovery and the RAG check on any other runtime-stage FATAL (readiness or tool discovery). The RAG consistency check runs under a startup bound; when the bound expires the check is stopped and its database connection is released, and startup continues with RAG consistency unverified. A timed-out, failed, or unverified check is reported as a warning distinct from a consistent result; startup continues and no function is disabled (ADR-004 Decision Group 2 item 7), while confirmed fatal findings stay fatal. This decision lives in one policy point in `scripts/agent/startup_validation.py`, which keeps the failure category and the safe diagnostic text. A check that reads only configuration belongs to the config-only stage, and a check that needs a running service belongs to the runtime stage. The `embedding_dimensions` check is the recorded exception to that rule: it reads only the typed configuration, but it runs first in the runtime stage so that a dimension mismatch aborts startup before a service is probed or any tool is published.

| Severity | Meaning | Behavior |
|---|---|---|
| FATAL | Condition preventing startup | Throws `RuntimeError` after the checks of the failing stage complete, aborting startup |
| WARNING | Check performed but problem detected | Continues startup, but requires operator attention |
| OK | Check performed successfully | Indicates normal state (`readiness` OK means every required service is available and every MCP server posture gate passed) |

**Important Notes:**
- `component_mandatoriness` records no outcome when it finds nothing (silence means healthy).
- Safety tiers and routing drift are covered at tool discovery, not by a separate stage: schema-2.0 entry validation rejects a tool without a declared `agent_safety_tier` (FATAL for a required server; otherwise the tool is not registered), and discovery reports live routing drift as FATAL.
- Tool-definition and drift findings reported through `mcp_tool_discovery` are always FATAL. The startup check is strict-only and no configuration key changes it (see [agent_08_03](agent_08_03_configuration-tools-memory.md)).
- `mcp_tool_discovery` follows the ADR-004 rule: an unreachable or invalid required MCP server (`McpServerConfig.required`), a missing required tool, a duplicate tool name, or an unexpected discovery exception is FATAL and aborts startup; an unreachable or invalid non-required server is WARNING and startup continues with that server's tools disabled. See [mcp_06_09](../22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md).
- `mcp_auth` ("1. MCP authentication check", runs in the config-only stage, before any MCP subprocess is spawned): FATAL if any enabled `[mcp_servers.*]` entry (`startup_mode` other than `none`) has an empty `auth_token`, listing every offending enabled server key in one outcome. A disabled entry is exempt, because configuration construction accepts an empty `auth_token` for it. For an enabled entry the check is a defense in depth: construction itself already rejects an empty `auth_token` (see [mcp_06_01](../22_mcp/mcp_06_01_configuration-file-inventory.md)), so it only fires for a `ctx` assembled some other way than the normal config-load path. The config-only checks always run and report together before the abort decision. The runtime stage skips tool discovery and the RAG check on any runtime-stage FATAL (readiness or tool discovery); only the aggregated `has_fatal` of a stage decides whether startup aborts.
- `readiness` covers required-service availability and every MCP server's Security Posture gate. How a `FAILED` posture is handled — intent, the fail-closed abort regardless of `required`, and treating an unverifiable probe as a failure — is defined by ADR-004, the single normative authority for posture handling. See [ADR-004](../10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md) and [mcp_02_02](../22_mcp/mcp_02_02_startup-modes-and-health.md). The posture of each MCP server is observed once per startup: readiness classifies that single observation, and tool discovery runs under the same observation instead of probing again.

### Resource Cleanup on Shutdown

Resources are closed once, when the interactive session ends or when startup fails or is interrupted; they are not closed during a successful startup. The exit sequence runs in a single `finally` block as one bounded sequence: the first shutdown request arms one deadline (`shutdown_deadline_seconds`), every step is given the time that remains, and each step records exactly one outcome (`completed`, `timed_out`, `failed`, `not_started`, `outcome_unknown`). A step with no time left is recorded `not_started` rather than silently skipped. A coordinator built without an armed budget bounds every blocking step by its own `_SHUTDOWN_TIMEOUT_S` fallback, and `_SETTLE_TIMEOUT_S` guards a non-numeric `shutdown_settle_seconds`; the production `AgentREPL` construction always arms a budget and the config path validates the settle value, so both fallbacks are kept construction-path guards, not legacy paths (the decision is recorded in `scripts/agent/resource_shutdown_coordinator.py`). The steps run in this order:

1. `enter_shutdown` — arms the deadline and closes the write gate: new turns, commands, and writes are refused, not queued.
2. `settle_writers` — interrupts and joins the in-flight tracked writers within the settling window (`shutdown_settle_seconds`); a writer that did not finish is reported as unsettled rather than counted as settled.
3. `persist_snapshot` — writes the session summary and session memory from one captured snapshot, but only when a session was started. On a startup failure or interrupt no session exists, so this step runs and writes nothing, by design (the write-or-skip decision is owned by `SessionPersister`, keyed on `ctx.session.session_id`). A section that ran out of time is reported as partial instead of being dropped.
4. `checkpoint` — WAL checkpoint (with PASSIVE → TRUNCATE fallback), retried only while the remaining deadline allows.
5. `backup` — WAL backup (with path validation), published atomically.
6. `terminate_lifecycles` — `lifecycle.shutdown_all()` terminates every started MCP subprocess server and closes the HTTP client in the same step; the confirmation waits are clamped to the remaining deadline, while SIGTERM and SIGKILL are still sent to every server. A server whose exit remains unconfirmed is recorded on this step's record as an unconfirmed outcome (`http_termination` entry, `<server_key> (<outcome>)`), so a clean shutdown means every started server was confirmed gone (the process group was observed to exit, including after SIGKILL).
7. `close_hooks` — runs the registered close hooks (for example the workflow store close) after every turn-processing step.
8. `report` — always runs, even when the deadline is spent: prints one warning line for each step that did not complete, plus a summary line.

Persist precedes the steps that close services because it reads `ctx.services` clients that the termination step releases; a persistence failure is contained and reported as non-fatal, so it cannot replace the exception the process was already reporting.

Each step is independently guarded so that if one fails, others still execute. WAL backups are allowed only within paths matching `allowed_root`, and symlinks are resolved before validation.

### SIGINT/SIGTERM Interruption During Startup

If SIGINT/SIGTERM is received during the startup sequence, the shutdown event is observed at the MCP stages' per-server boundaries and delay waits, and raced against the service validation and prompt setup stages. The stage in progress is cancelled and ended cleanly — cancelling the service validation stage also stops the RAG consistency check through its stop event — a `StartupInterrupted` exception is raised, and the servers started so far are rolled back through `shutdown_all()`, which is given the remaining shutdown deadline so the rollback cannot run past it. After the rollback the process exits with status 0 and prints no traceback, because the entry function treats a requested shutdown during startup as a normal end; a genuine startup failure still ends with a non-zero status and a visible fatal message.

### Secret Masking in MCP Subprocess Failure Reports

When an MCP subprocess fails to start, the tail of its stderr is included in the startup failure report, and a failed first start attempt is logged. Both pass through `agent/secrets_masker.py`, which masks these shapes case-insensitively: `key=value` pairs for key names such as `password`, `passwd`, `pwd`, `api_key`, `apikey`, `secret` and `token`; the same keys in `key: value` form, quoted (`key: "value"`, `key: 'value'`) or unquoted, including keys that end in one of them such as `access_token` and `X-Api-Key`; quoted JSON keys such as `"password": "hunter2"`, which also cover the composite names `"access_token"`, `"auth_token"` and `"client_secret"` because quoted keys must match from the key start inside the quotes; the arrow form `key => value`; `bearer`, `authorization`, `credential` and `private_key` in `=` and `:` form; `Authorization:` header lines such as `Authorization: Bearer <token>` or `Authorization: Basic <token>` (the token is masked, the scheme keyword — `Bearer`, `Basic` or `Digest` — is preserved; any other value after `authorization:` is masked); standalone `Bearer <token>` tokens that appear without an `Authorization:` prefix; standalone JWT tokens (the three-segment `eyJ...` form); GitHub, Anthropic/OpenAI style, AWS access key id, Slack and Google API key prefixes; PEM private key blocks; `access_key` and `secret_key` assignments; and credentials embedded in URLs (`scheme://user:password@host` — only the password between `:` and `@` is masked and the username is preserved; a userinfo without a colon, such as `scheme://token@host`, is a bare credential and is masked entirely, which also covers a username-only userinfo like `ssh://git@host`). An unquoted value is masked only up to the first whitespace or newline, so a secret that contains spaces must be quoted to be masked in full. The same pattern set backs `detects_secrets()`, the shared detector used by the diagnostic store's fail-closed guard (see `agent_09_01_data-layer-session-db.md`).

### Manual Recovery: workflow.sqlite / eventbus.sqlite

A corrupted `workflow.sqlite` or `eventbus.sqlite` is recovered by the operator: `recover_corruption()` returns `no_recovery_allowed` for `workflow` and `unsupported_target` for `eventbus`, and restores neither (ADR-020 INV-06). The procedure — restoring from a rotation archive, and recreating empty databases only when no valid backup exists — is owned by [db_06](../41_db/db_06_api_and_operations-maintenance-and-rotation.md#71-manual-restoration-of-workflowsqlite-and-eventbussqlite-from-a-rotation-archive). On the Agent side, stop the Agent process (and the standalone EventBus service when it is enabled) before the procedure, and start the Agent again afterwards and confirm normal startup (see Severity Mapping for Startup Verification).

## Known Limitations / Unresolved Issues

- Every shutdown step shares one deadline, `shutdown_deadline_seconds` (default 45.0, configurable in `config/agent.toml`); a step that runs out of time is abandoned, recorded on its step record with its outcome (`timed_out`, or `not_started` when it never got a window), and reported by the `report` step. An abandoned checkpoint still leaves the WAL to be replayed or checkpointed on the next open ("timed out" means "not rolled back", never "left clean") (Explicit in code — `scripts/agent/resource_shutdown_coordinator.py`, `scripts/agent/wal_checkpoint_manager.py`).
- The rollback `shutdown_all()` is bounded by the remaining shutdown deadline when one is armed. Its failure, or a server whose stop it could not confirm, is logged and shown on the console with the rollback error or the unconfirmed server keys and outcomes and the startup cause; an unconfirmed server keeps its process-group and stderr-log tracking for manual cleanup, and the shutdown sequence's `terminate_lifecycles` step never attempts the same server twice because the rollback already removed its process entry. The original startup exception is still the one re-raised (Explicit in code — `scripts/agent/startup.py`, `StartupOrchestrator._rollback_servers`).
- Secret masking of MCP subprocess output is incomplete (see Secret Masking in MCP Subprocess Failure Reports).
- Whether the agent process should configure a root logging handler so `logging.getLogger` diagnostics reach `agent.log` is an open owner decision; the recorded logging-port contract (`shared_03_01_runtime_and_execution-config-and-logging.md`) adds no root handler, and the value-based redaction model limits what such a handler would capture.
- The destination owners want for banner-stage diagnostics (`agent/startup_banner.py`, today stderr-only at WARNING or higher) is an open owner preference; the recorded logging-port decision changes no module, so the banner stays on `logging.getLogger` until that decision is taken.

## Keywords

- agent
- operations
- startup
- health-probes
- operational-verification
