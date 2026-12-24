---
title: "Shared Runtime and Execution - Config and Logging"
area: shared
tags:
  - shared
  - runtime
  - config-loader
  - config-isolation
  - logger
related:
  - shared_00_document-guide.md
  - shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md
  - shared_03_03_runtime_and_execution-llm-and-mcp-clients.md
  - shared_03_04_runtime_and_execution-caching-and-reference.md
  - security_01_architecture-and-trust-boundaries.md
  - agent_08_04_configuration-mcp-approval-obs.md
  - agent_10_01_operations-and-observability-startup-and-health.md
---

# Shared Runtime and Execution

- Overview → [shared_00_document-guide.md](shared_00_document-guide.md)

## 1. Purpose

Documents the runtime infrastructure and utilities within `shared/`: configuration loading, logging, token counting, OTel tracing, git helpers, formatters, `ToolExecutor`, and `McpServerConfig`.

---

## 2. `ConfigLoader` (`shared/config_loader.py`)

`ConfigLoader` reads TOML/JSON files sequentially and performs a shallow merge using `dict.update`. Keys prefixed with `_` are excluded. `ConfigMissingError`, `ConfigParseError`, and `ConfigReadError` are all subclasses of `ValueError`. If `restrict_to()` is called, any attempt to access files outside the permitted set raises a `ConfigPermissionError`. `ConfigIsolationError`, also a `RuntimeError`, is raised by `MCPServer.run_http()` when `own_config_file` is falsy. `load_all()` targets only `agent.toml` and raises an error if mandatory files are missing when `strict=True`.

`restrict_to()` authorization and path resolution share one normalization rule (the basename, with `.toml` appended when the name carries no `.toml` or `.json` suffix), so the file a name is authorized for is the file a read reaches.

Path-resolution modes: the four supported modes are (1) explicit argument, (2) `LLMAGENT_*` environment variable, (3) compiled-binary adjacent root, (4) repository-root development mode. `shared/runtime_paths.py` states the precedence for each resolver.

Hot-config rollback scope: a snapshot restores only what its participant captured; fields no participant captures are startup-only and require a process restart; a failed restore is reported as a degraded reload stage rather than hidden.

**Environment-variable secret references:** `shared/config_utils.py`'s `get_str()` resolves any string value matching `"${ENV:VAR_NAME}"` via `resolve_env_ref()`, substituting `os.environ[VAR_NAME]` and raising `ValueError` if that variable is unset. Every `auth_token` field across `agent.toml`'s `[mcp_servers.*]` and all ten `*_mcp_server.toml` files uses this convention (`MCP_<SERVER_KEY>_AUTH_TOKEN` naming; the `[control]` tables use `MCP_<SERVER_KEY>_CONTROL_TOKEN`, which the agent's config load resolves to empty rather than raising when unset: `resolve_control_token()`) — no raw secret values are committed to any config file. Secret fields left as empty-string placeholders in committed config files (for example EventBus tokens) hold no value; a secret is supplied through an environment variable reference or the process environment, never as a literal in a committed file. This matches the secret storage description in [security_01](../91_security/security_01_architecture-and-trust-boundaries.md).

---

## 2a. Process Separation Policy (Config Isolation Policy)

**Each process reads only its own configuration file.**

The agent, each MCP server, crawler, ingester, and chunk_splitter operate as independent processes. Each process reads exactly one corresponding configuration file via `ConfigLoader().load("xxx.toml")` at startup. Configuration files for other processes are not read. Values required by multiple processes (e.g., DB paths, external service URLs) should not be placed in a shared file but instead specified individually in each process's respective configuration file. Calling `ConfigLoader.restrict_to(own_config_file)` immediately after process startup enforces this rule at runtime. MCP servers call `restrict_to()` via `MCPServer.run_http()`. Crawler/ingester/chunk_splitter call it within `if __name__ == "__main__":`. The eventbus is one documented exception to this enforcement mechanism: it does not call `restrict_to()`, and instead loads its configuration through `ConfigLoader` with an explicit config path supplied by `get_config_path()` (a local invariant in `scripts/eventbus/config.py`). Another documented exception is the tool catalog (`shared/tool_catalog.py`): it is data read outside `ConfigLoader`, so no `restrict_to()` authorization applies to that read. The set of readable files is unchanged. The Audit Writer entry points (`audit_store.writer_main`, `audit_store.maintenance_cli`) call `restrict_to("audit_writer.toml")` in their `__main__` blocks and read that file with `tomllib` (`scripts/audit_store/writer_config.py`), which keeps the `AUDIT_WRITER_CONFIG_PATH` override. See ADR-002 Exceptions and [security_01](../91_security/security_01_architecture-and-trust-boundaries.md) for the trust-boundary owner.

---

## 2b. `RagConfigValidator` (`shared/config_validator.py`)

The RAG validator returns a `ConfigValidationResult(errors, warnings)` (with an `ok` property) and performs two checks on the `rag` section: a warning when `use_rrf=false` (degrades retrieval quality), and an error when a removed semantic-cache key is still present (rejection rule). Rejection messages name the found keys and the removal action without referencing archived issues. It does not check `embedding_dim`/`vec_dim` consistency or cache thresholds.

The production configuration validator (`ProductionConfigValidator`) lives in the agent package (`agent/production_config_validator.py`); its rules are described in `agent_08_04_configuration-mcp-approval-obs.md`.

---

## 3. `Logger` (`shared/logger.py`)

`Logger` takes a logger `name` and a `log_file` (both must be non-empty strings, otherwise `ValueError`) and an optional `structured_log` flag.

- Configures a file handler and a stream handler (`propagate=False` prevents duplicate output).
- If a handler is already set for a logger with the same `name`, initialization is a no-op (safe when several `Logger` instances share a name).
- `structured_log=True` writes JSON Lines (timestamp, level, function, message, and exception text).
- File write errors (`OSError`) → A WARNING is logged via the `shared.logger.fallback` logger (displayed on stderr), and execution falls back to `StreamHandler` only; no exception is raised.
- **Log messages must be in English only** (Japanese is not allowed) — per `rules/coding.md` convention.
- **Secret redaction:** `register_secret(value)` adds a string to a module-level registry. Redaction is construction-based: the registered-value and Bearer rules are applied to the emitted line by both formatters (`_RedactingFormatter` and `_JsonFormatter`), so formatted exception text is covered regardless of handler or formatter order. `shared.mcp_config._build_single_server()` calls `register_secret()` on every resolved MCP `auth_token` immediately after `resolve_env_ref()` resolves it, so a token never reaches a log line even if a caller accidentally logs a raw header or config value.

- **Configuration validation messages:** shared-layer validation errors carry the field name, expected type, received type name, and a safe category; they never contain the configured value.

- **Known Limitations — value-based coverage:** `_RedactionFilter` redacts only `Bearer <token>`-pattern matches and exact matches against values registered via `register_secret()`; it rewrites `record.msg` for those matches and does not parse or scrub arbitrary log bodies. Coverage is therefore limited to Bearer headers and registered secrets.
- **Tool-result log line:** `tool_runner._emit_tool_result` logs a result longer than `TOOL_RESULT_MAX_CHARS` as a pattern-masked excerpt capped at that length, never the full text. The masking uses the `agent.secrets_masker` patterns and runs before the cap; the registered-secret and `Bearer` filter still applies on top.
- **Residual gap:** an unregistered secret that no `agent.secrets_masker` pattern recognizes, inside the capped excerpt (for example a bare API key returned in a JSON payload), is still written to the log file unmasked. This is an inherent limitation of pattern-based redaction, not a code defect.
- **Why only the logged copy is masked:** tool results must reach the LLM intact, so the LLM copy is never masked; only the copy written to the log is masked and capped.
- **Extending coverage:** registering additional high-value secrets via `register_secret()` extends redaction coverage.

### Logging-port decision (2026-12-21)

`Logger` is the entry-point logging port and the port for modules whose records must persist in that process's log file; construct it with the shared path constants (`AGENT_LOG_PATH` for the agent process, `server_log_path` for MCP servers). Library modules that do not own a process log file use `logging.getLogger(__name__)`. This section is the contract the repository follows; recording it here rather than as an ADR is itself revisable by an owner decision (no governed decision target for logging exists in `config/adr_authority.toml` today).

- **No root handler:** the agent process configures no root logging handler, and this decision adds none. A `logging.getLogger`-side record in the agent process therefore propagates to a handler-less root: the standard library `lastResort` handler emits WARNING-or-higher on stderr and INFO records are dropped, so only `Logger`-side records reach `agent.log`. This is why the startup and runtime modules in the inventory below are on the `Logger` side and are not interchangeable with `logging.getLogger` without a separate root-logging owner decision.
- **Verbose-mode exception:** while `/debug verbose` is on, the agent process attaches a redacting DEBUG file handler (to the agent log) and a redacting WARNING stderr handler to the `agent` package logger, and `/debug normal` removes them (`enable_debug_handlers` / `disable_debug_handlers` in `scripts/shared/logger.py`). The root logger and third-party loggers get no handler, and DEBUG arguments are redacted by registered value and Bearer rules only.
- **Exempt classes:** process entry scripts (`if __name__ == "__main__":` server and pipeline scripts, which construct the process's `Logger`), and tools that own their own log file (MCP server entry scripts under their own `server_log_path`). The event bus and MCP server process logging ports are outside this record.
- **Migration constraints:** any later per-module conversion is an owner-reviewed change, keeps `AGENT_LOG_PATH` as the single agent-log path literal (no new path literals), and creates no new destination for secrets or secrets-masked content: the value-based redaction model above does not scrub arbitrary log bodies, so routing third-party library logs into `agent.log` through a future root handler requires its own decision.
- **Inventory:** measured 2026-12-24 at HEAD `cde5d1ad343f3dacf2e599a75f761a67eac991af` by AST classification of every `scripts/**/*.py` file (not text grep). `scripts/agent/`: 168 modules — 12 import `shared.logger` (`agent/bg_task_monitor.py`, `agent/capacity_monitor.py`, `agent/commands/cmd_debug.py`, `agent/orchestrator.py`, `agent/services/mcp_health.py`, `agent/services/workflow_schema.py`, `agent/shared/retry_helper.py`, `agent/startup.py`, `agent/startup_component_init.py`, `agent/startup_mcp_starter.py`, `agent/startup_reporter.py`, `agent/startup_validation.py`; one of them also calls `logging.getLogger`), 76 call `logging.getLogger` only (example: `agent/startup_banner.py`), 80 use neither port, and 0 receive a logger by injection. `scripts/mcp_servers/`: 10 of the 11 entry scripts use `Logger` (`mcp_servers/mdq/__main__.py` logs neither way); 13 modules import `shared.logger` and 36 call `logging.getLogger` only (including the shared runtime library `mcp_servers/server.py`). `scripts/rag/`: 11 modules import `shared.logger`, 20 use `logging.getLogger` only. `scripts/shared/`: 4 modules import `shared.logger` (including `shared/security/startup_flow.py`, for `AGENT_LOG_PATH`). 28 non-agent modules import `shared.logger` in total. The numbers are a dated measurement, not figures a tool maintains.

---

## Keywords

- shared
- runtime
- config-loader
- config-isolation
- logger
