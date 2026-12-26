---
title: "Agent Configuration - Loading and AgentConfig Structure"
area: agent
class: Reference
tags:
  - agent
  - configuration
  - config-loading
related:
  - agent_00_document-guide.md
  - agent_08_02_configuration-llm-rag.md
  - agent_08_03_configuration-tools-memory.md
  - agent_08_04_configuration-mcp-approval-obs.md
  - agent_10_01_operations-and-observability-startup-and-health.md
---

# Agent Configuration

- Operations → [agent_10_01_operations-and-observability-startup-and-health.md](agent_10_01_operations-and-observability-startup-and-health.md)

## Purpose

Documents the `AgentConfig` structure, configuration file ownership, the classification of hot-reloads, and the per-key reference for the keys `config/agent.toml` defines.

## Design Intent

### Configuration Loading

`build_agent_config()` merges all configuration files through `ConfigLoader.load_all()` and then constructs the `AgentConfig` dataclass. Loading and assembly (including production validation) are separated from per-section construction, so the loader owns no per-section key reading (Explicit in code — `scripts/agent/config_builders.py`, `scripts/agent/config_section_builders.py`).

**Canonical Configuration File:** `config/agent.toml` (LLM/RAG/DB/Tools/Memory/Observability/Approval/MCP Lifecycle/Diagnostics)

**Fail-closed behavior:** When `agent.toml` is missing, `ConfigLoader.load_all()` raises `ConfigMissingError` (inherits `ValueError`), which `load_config()` re-raises as `ConfigLoadError` (inherits `RuntimeError`). Execution aborts before the security profile is resolved, so production config validation never runs on incomplete configuration.

### Configuration File Ownership

| File | Responsibility | Hot-Reloadable |
|---|---|---|
| `config/agent.toml` | Agent process settings | Mostly possible (exceptions: Settings Requiring Restart) |
| `config/*_mcp_server.toml` | MCP server specific settings | Requires restart (on add/remove/rename) |

### Settings Requiring Restart

- Changes to MCP server URL, authentication tokens, startup modes, commands, or environment variables, and to MCP server-side allowlists/denylists.
- `diagnostics.*` — `DiagnosticStore` keeps the settings it was constructed with (`/reload` reports it as `[STARTUP-ONLY]`).
- `use_memory_layer` — Enabling/disabling the memory subsystem (startup only).
- `memory_embed_enabled` — Enabling/disabling embedding generation and KNN search (startup only).
- `shutdown_deadline_seconds`, `shutdown_settle_seconds`, `shutdown_termination_confirm_seconds`, `shutdown_force_exit_on_second_sigint` — Read into `AgentConfig` at startup; no reload path re-arms a live shutdown budget.

### Hot-Reloadable Scope

The hot-reloadable set is exactly the `CONFIG_FIELD_REGISTRY` entries with `hot_reloadable=True`, the set
`registry_for` returns:

- LLM: `llm_url`, `llm_temperature`, `llm_max_tokens`, `llm_retry_base_delay`, `http_timeout`,
  `sse_heartbeat_timeout`, `sse_malformed_retry`, `sse_reconnect_max`,
  `llm_stream_retry_on_heartbeat_timeout`, `llm_stream_retry_on_malformed_chunk`
- Tool policy: `tool_policy_mode`, `allowed_tools`, `allowed_root`, `disabled_tools`,
  `plan_blocked_tools`, `serial_tool_calls`, `max_tool_turns`, `tool_result_max_llm_tokens`
- Approval: `approval_github_allowed_repos`, `approval_high_risk_branches`,
  `approval_protected_paths`, `approval_shell_safe_prefixes`
- Memory: `memory_embed_url`, `memory_local_only`, `memory_recall_unscoped`, `memory_vector_max_distance`,
  `memory_episodic_retention_periods`, `memory_episodic_retention_batch_size`,
  `memory_episodic_retention_max_rows_per_cycle`, `memory_episodic_retention_importance_threshold`,
  `memory_episodic_retention_recurrence_step`
- Repository Context: `repository_context_enabled`, `repository_context_sources`,
  `repository_context_max_files`, `repository_context_max_total_chars`, `repository_context_max_tokens`,
  `repository_context_reload_behavior`
- Capacity thresholds: `db_size_warning_mb`, `db_size_critical_mb`, `wal_size_warning_mb`,
  `wal_size_critical_mb`, `free_disk_warning_mb`, `free_disk_critical_mb`,
  `growth_rate_warning_mb_per_hour`, `growth_rate_critical_mb_per_hour`, `backup_age_warning_days`,
  `backup_age_critical_days`, `retention_lag_warning_seconds`, `retention_lag_critical_seconds`.
  `CapacityMonitor` reads the current thresholds on each refresh and re-measures when they changed.

`masked_fields` is the one applied field outside the registry: it reaches the tool section through
the typed candidate built from the payload, so it is reported as applied.

- Startup-only: the entries `startup_only_for` returns — `context_high_watermark`,
  `context_low_watermark`, `context_protected_tokens`, `llm_context_window_tokens`,
  `llm_response_reserve_tokens`, `llm_safety_margin_tokens`, `use_memory_layer`, `memory_embed_enabled`,
  `memory_embed_dim`, `memory_max_content_chars`, `memory_max_events_per_session`,
  `approval_medium_preview_fallback`, `gitops_push_blocked`. `/reload` records a changed one as pending
  restart and applies nothing to the running process.
- MCP server definitions are never applied by `/reload`. An added, changed, or removed definition is
  recorded as pending and applied by the next restart of the owning process.
- `tokenize_url` is not a registry entry: `HistoryManager` reads it when the process builds it, so it
  stays restart-required and `/reload` reports nothing for it.
- System Prompt: prompt content is read from the single source (`registry/manifests/prompt_source.toml`) through the typed model; `ctx.conv.system_prompt_content` is the live copy, updated only in the reload commit phase

### Operational Impact of Changes

Check the `[OK]` / `[RESTART]` / `[STARTUP-ONLY]` categories reported after `/reload`; their meaning is defined in [agent_07_06](agent_07_06_cli-and-commands-hot-reload.md).

## Responsibility Boundary

- **Field-level Mapping**: `agent/services/config_reload.py` is the canonical per-field classification.
- **Per-Key Reference**: this document owns the per-key reference.

## Per-Key Reference (config/agent.toml)

Reference for every key `config/agent.toml` defines: the component that reads the key, the value type,
the unit the reading code applies, the default the owning dataclass declares, and the reload
classification.

Reading rules:

- The deployed value is not copied here. `config/agent.toml` is the canonical source for the current
  operational value (`skills/DESIGN.md` No concrete configuration values); this reference states only
  the code default.
- A unit is named only where the reading code establishes it. `n/a` means the value carries no unit. Where the reading code does not establish one, the Unit cell states that the unit is unverified rather than guessing it.
- Reload class reuses the categories defined in
  [agent_07_06](agent_07_06_cli-and-commands-hot-reload.md) and the classification
  `agent/services/config_reload.py` performs:
  - `[OK]` - `CONFIG_FIELD_REGISTRY` entry, applied by `/reload`.
  - `[STARTUP-ONLY]` - `CONFIG_FIELD_REGISTRY` entry with `hot_reloadable=False`; reported as
    startup-only. `diagnostics.*` is reported the same way although it is not a registry entry,
    because `DiagnosticStore` keeps its construction-time settings.
  - `[RESTART]` - key is not a `CONFIG_FIELD_REGISTRY` entry, so `/reload` reports nothing for it and
    the running object keeps the value read at build time.
- A key read by another process is scoped to that process's own configuration file. The RAG Pipeline MCP
  process reads the database paths, the SQLite extension path, and the two SQLite timeouts from
  `config/rag_pipeline_mcp_server.toml`; the rows below describe the Agent process.
- `pending_timeout_minutes` accepts the range 1..1440, enforced at config load by the production config
  validator, and a reload does not change the running window because the engine reads the value once at
  construction.
- `mdq_rag_mode` accepts `auto`, `mdq`, or `rag`; any other value is rejected at config load by the
  production config validator, naming the key.

### Explicit Values Equal Code Defaults

The default declared by the dataclass that owns a key is the single source of that key's value when the
key is absent from `config/agent.toml`. A value written in the file MUST equal that default: the file and
the code cannot disagree, and a difference is accepted only as an explicit, commented operational override
recorded in the file itself. Stating a value that equals the default records the deployed posture without
creating a second source. Auditing
the policy means comparing each key the file states with the Code default column below.

### Database and retention

| Key name | Reading component | Value type | Unit | Code default | Reload class |
|---|---|---|---|---|---|
| `rag_db_path` | SQLiteHelper | string | path | `(no default: required)` | [RESTART] |
| `session_db_path` | rotate_session_db() | string | path | `(no default: required)` | [RESTART] |
| `workflow_db_path` | rotate_workflow_db() | string | path | `'/opt/llm/db/workflow.sqlite'` | [RESTART] |
| `sqlite_vec_so` | SQLiteHelper | string | path | `''` | [RESTART] |
| `session_vector_enabled` | SQLiteHelper and the session schema builder | boolean | n/a | `True` | [RESTART] (a change on an existing database needs operator Archive/Recreate) |
| `sqlite_timeout` | SQLiteHelper | integer | seconds | `30` | [RESTART] |
| `sqlite_busy_timeout_ms` | apply_connection_pragmas() | integer | milliseconds | `30000` | [RESTART] |
| `sqlite_wal_checkpoint_mode` | checkpoint_wal() | string | mode name | `'TRUNCATE'` | [RESTART] |
| `sqlite_retention_max_sessions` | _delete_sessions_beyond_limit() | integer | session rows | `100` | [RESTART] |
| `sqlite_retention_max_age_days` | _delete_sessions_by_age() | integer | days | `90` | [RESTART] |
| `sqlite_archive_dir` | rotate_session_db() | string | path | `''` | [RESTART] |
| `sqlite_corrupt_archive_max_files` | purge_corrupt_archives() | integer | artifact files | `10` | [RESTART] |
| `sqlite_corrupt_archive_max_age_days` | purge_corrupt_archives() | integer | days | `30` | [RESTART] |
| `sqlite_archive_max_files` | _sweep_rotation_archives() | integer | artifact files | `14` | [RESTART] |
| `sqlite_archive_max_age_days` | _sweep_rotation_archives() | integer | days | `30` | [RESTART] |
| `sqlite_drill_artifact_max_files` | _sweep_drill_artifacts() | integer | artifact files | `14` | [RESTART] |
| `sqlite_drill_artifact_max_age_days` | _sweep_drill_artifacts() | integer | days | `30` | [RESTART] |
| `sqlite_quarantine_max_files` | _sweep_quarantine_dirs() | integer | artifact entries | `10` | [RESTART] |
| `sqlite_quarantine_max_age_days` | _sweep_quarantine_dirs() | integer | days | `90` | [RESTART] |
| `pending_timeout_minutes` | WorkflowEngine | integer (1..1440) | minutes | `10` | [RESTART] |
| `mdq_rag_mode` | mode_classification.classify_and_inject_mode | string (`auto`, `mdq`, `rag`) | n/a | `auto` | [RESTART] |
| `db_size_warning_mb` | CapacityMonitor | integer | megabytes | `None` | [OK] |
| `db_size_critical_mb` | CapacityMonitor | integer | megabytes | `None` | [OK] |
| `wal_size_warning_mb` | CapacityMonitor | integer | megabytes | `None` | [OK] |
| `wal_size_critical_mb` | CapacityMonitor | integer | megabytes | `None` | [OK] |
| `free_disk_warning_mb` | CapacityMonitor | integer | megabytes | `None` | [OK] |
| `free_disk_critical_mb` | CapacityMonitor | integer | megabytes | `None` | [OK] |
| `growth_rate_warning_mb_per_hour` | CapacityMonitor | float | megabytes per hour | `None` | [OK] |
| `growth_rate_critical_mb_per_hour` | CapacityMonitor | float | megabytes per hour | `None` | [OK] |

### LLM and context

| Key name | Reading component | Value type | Unit | Code default | Reload class |
|---|---|---|---|---|---|
| `llm_url` | LLMClient | string | URL | `''` | [OK] |
| `llm_retry_base_delay` | LLMClient | float | seconds | `1.0` | [OK] |
| `http_timeout` | LLMClient | float | seconds | `30.0` | [OK] |
| `context_high_watermark` | context assembly | float | fraction of the variable budget | `0.8` | [STARTUP-ONLY] |
| `context_low_watermark` | context assembly | float | fraction of the variable budget | `0.6` | [STARTUP-ONLY] |
| `context_protected_tokens` | context assembly | integer | tokens | `4000` | [STARTUP-ONLY] |
| `llm_context_window_tokens` | check_final_payload_budget() | integer | tokens | `None` | [STARTUP-ONLY] |
| `llm_response_reserve_tokens` | check_final_payload_budget() | integer | tokens | `None` | [STARTUP-ONLY] |
| `llm_safety_margin_tokens` | check_final_payload_budget() | integer | tokens | `None` | [STARTUP-ONLY] |
| `tokenize_url` | HistoryManager | string | URL | `''` | [RESTART] |
| `llm_max_tokens` | LLMClient | integer | tokens | `1024` | [OK] |
| `llm_temperature` | LLMClient | float | n/a | `0.2` | [OK] |
| `sse_heartbeat_timeout` | LlmSseStreamHandler | float | seconds | `30.0` | [OK] |
| `sse_malformed_retry` | RobustSSEParser | integer | attempts | `2` | [OK] |
| `sse_reconnect_max` | LLMClient | integer | attempts | `1` | [OK] |
| `llm_stream_retry_on_heartbeat_timeout` | LLMClient | boolean | n/a | `True` | [OK] |
| `llm_stream_retry_on_malformed_chunk` | LLMClient | boolean | n/a | `False` | [OK] |

`llm_max_tokens` must not exceed a configured `llm_context_window_tokens`: a completion cannot be longer than the model window, and the window is the deployment contract recorded in `config/agent.toml`. The cap is skipped while the window is unset (`None`, the automatic-value marker), and a non-positive or non-integer window is refused by the window's own rule. Operator migration note: a deployment that set `llm_max_tokens` above its `llm_context_window_tokens` must lower it before upgrading; the load fails with `llm_max_tokens must be <= <window>, got <value>`. `llm_max_tokens` is `[OK]` and the window is `[STARTUP-ONLY]`, so a hot reload that raises `llm_max_tokens` above the startup window is refused as a failed reload.

#### Numeric guard ceilings

The numeric guards in `scripts/agent/services/config_validators.py` fall into three classes. A ceiling is added only where a repository-owned contract supplies the limit; no number is invented.

- Bounded here: `llm_max_tokens` (the configured window, above).
- Already bounded elsewhere: `llm_response_reserve_tokens` (`LLM_RESPONSE_RESERVE_MAX`), `memory_max_content_chars` (the shared `MEMORY_MAX_CONTENT_CHARS`), and `memory_embed_dim` (the startup embedding-dimension check against the store constant, which keeps its own remediation message).
- Deliberately unbounded, because a larger value only weakens a bound or costs latency and no external contract exists: timeouts and delays (`http_timeout`, `sse_heartbeat_timeout`, `llm_retry_base_delay`, `memory_embed_timeout_sec`), attempt and loop guards (`sse_malformed_retry`, `sse_reconnect_max`, `max_tool_turns`, the `tool_*` loop and error counters, `progress_stagnation_window`), truncation and injection caps (`context_char_limit`, `context_token_limit`, `tool_result_max_llm_chars`, the repository-context limits), retrieval and retention tuning (the `memory_*` limits and retention keys), and the budget values `llm_context_window_tokens` (the provider contract itself) and `llm_safety_margin_tokens` (a margin above the window is refused fail-closed by the budget model).

### Tool execution and approval

| Key name | Reading component | Value type | Unit | Code default | Reload class |
|---|---|---|---|---|---|
| `max_tool_turns` | llm_turn_runner.run() | integer | turns | `5` | [OK] |
| `serial_tool_calls` | execute_all_tool_calls() | boolean | n/a | `False` | [OK] |
| `tool_dedup_max_repeats` | ToolLoopGuard | integer | identical calls | `3` | [RESTART] |
| `tool_cycle_detect_window` | ToolLoopGuard | integer | consecutive calls | `2` | [RESTART] |
| `tool_error_max_consecutive` | ToolLoopGuard | integer | consecutive failures | `3` | [RESTART] |
| `tool_error_retry_max` | ToolLoopGuard | integer | retries | `1` | [RESTART] |
| `tool_concurrency_limits` | ToolTransportInvoker | mapping | concurrent calls | `{}` | [RESTART] |
| `tool_result_max_llm_tokens` | execute_one_tool_call() | integer | tokens | `2000` | [OK] |
| `tool_results_turn_max_tokens` | _collect_tool_result_msgs() | integer | tokens | `12000` | [RESTART] |
| `masked_fields` | mask_args() | string list | field name | `['content', 'old_text', 'new_text']` | [OK] |
| `plan_blocked_tools` | ToolPolicy | string list | tool name | `list(_DEFAULT_PLAN_BLOCKED_TOOLS))` | [OK] |
| `tool_policy_mode` | check_preflight() | string | mode name | `'explicit_allowlist'` | [OK] |
| `allowed_tools` | check_preflight() | string list | tool name | `[]` | [OK] |
| `allowed_root` | ToolPolicy | string | path prefix | `''` | [OK] |
| `approval_github_allowed_repos` | check_allowed_repo() | string list | repo name | `[]` | [OK] |
| `approval_high_risk_branches` | _escalate_for_github_branch() | string list | branch name | `['main', 'master']` | [OK] |
| `approval_protected_paths` | _escalate_for_path() | string list | path prefix | `list(_DEFAULT_PROTECTED_PATHS))` | [OK] |
| `approval_shell_safe_prefixes` | _special_case_risk() | string list | command prefix | `list(_DEFAULT_SHELL_SAFE_PREFIXES))` | [OK] |
| `approval_grant_ttl_seconds` | prepared-call approval in `agent/tool_approval.py` | float | seconds | `300.0` | [RESTART] |

### Memory

| Key name | Reading component | Value type | Unit | Code default | Reload class |
|---|---|---|---|---|---|
| `use_memory_layer` | memory service factory | boolean | n/a | `True` | [STARTUP-ONLY] |
| `memory_max_inject_episodic` | `InjectionPolicy.max_episodic`, set by `_build_memory_services` in `agent/factory.py` | integer | entries | `3` | [RESTART] |
| `memory_dedup_threshold` | `DedupPolicy.threshold` set by `_build_memory_services`, applied by `_canonical_neighbor_ids()` in `agent/memory/ingestion.py`; the shipped 0.3 is provisional until calibrated on real event pairs, a condition of production enablement | float | L2 distance | `0.3` | [RESTART] |
| `memory_embed_url` | embedding client | string | URL | `''` | [OK] |
| `memory_embed_enabled` | memory service factory | boolean | n/a | `True` | [STARTUP-ONLY] |
| `memory_local_only` | memory service factory | boolean | n/a | `False` | [OK] |
| `memory_recall_unscoped` | memory service factory | boolean | n/a | `True` | [RESTART] |
| `memory_embed_timeout_sec` | embedding client built by `_build_memory_services` | float | seconds | `5.0` | [RESTART] |
| `memory_embed_query_max_chars` | `InjectionPolicy.embed_query_max_chars`, set by `_build_memory_services`; the masked recall query is cut to this length before embedding | integer | characters | `2000` | [RESTART] |
| `memory_embed_dim` | startup validation (`agent/startup_validation.py`) | integer | dimensions | `1024` | [STARTUP-ONLY] |
| `memory_max_content_chars` | `InjectionPolicy.max_snippet_length` and the ingestion service, set by `_build_memory_services`; validated 1 to 500 (the stored event content limit) | integer | characters | `500` | [STARTUP-ONLY] |
| `memory_max_events_per_session` | `ExtractionPolicy`, set by `_build_memory_services` | integer | events | `20` | [STARTUP-ONLY] |
| `memory_fts_limit` | `HybridRetriever` FTS candidate limit (the KNN bound is a fixed constant) | integer | candidates | `50` | [RESTART] |
| `memory_rrf_k` | `HybridRetriever` rank-fusion constant | integer | n/a | `60` | [RESTART] |
| `memory_vector_max_distance` | `HybridRetriever` vector distance floor; `0` disables | float | L2 distance | `0.0` (shipped file: `1.0`) | [RESTART] |
| `memory_recency_days` | `HybridRetriever` recency window | float | days | `7.0` | [RESTART] |
| `memory_episodic_retention_periods` | episodic retention engine | mapping | days | `{failure: 180, resolution: 180, review_finding: 180, investigation_result: 90, work_result: 90, decision_history: 365}` | [OK] |
| `memory_episodic_retention_batch_size` | episodic retention engine | integer | rows | `500` | [OK] |
| `memory_episodic_retention_max_rows_per_cycle` | episodic retention engine | integer | rows | `1000` | [OK] |
| `memory_episodic_retention_importance_threshold` | episodic retention engine | float | importance score | `0.8` | [OK] |
| `memory_episodic_retention_recurrence_step` | episodic retention engine | integer | days | `0` (no extension; the candidate value is unapproved, NC-013) | [OK] |

### Repository Context

| Key name | Reading component | Value type | Unit | Code default | Reload class |
|---|---|---|---|---|---|
| `repository_context_enabled` | Repository Context loader | boolean | n/a | `False` | [OK] |
| `repository_context_sources` | Repository Context loader | table list | n/a | `[]` | [OK] |
| `repository_context_max_files` | Repository Context loader | integer | files | `0` | [OK] |
| `repository_context_max_total_chars` | Repository Context loader | integer | characters | `0` | [OK] |
| `repository_context_max_tokens` | Repository Context framing | integer | tokens | `4000` | [OK] |
| `repository_context_reload_behavior` | Repository Context reload | string | mode name | `'atomic_candidate'` | [OK] |

### Observability

| Key name | Reading component | Value type | Unit | Code default | Reload class |
|---|---|---|---|---|---|
| `otel_enabled` | build_tracer() | boolean | n/a | `False` | [RESTART] |
| `otel_endpoint` | build_tracer() | string | URL | `''` | [RESTART] |
| `otel_service_name` | build_tracer() | string | name | `'llm-agent'` | [RESTART] |

### Diagnostics

| Key name | Reading component | Value type | Unit | Code default | Reload class |
|---|---|---|---|---|---|
| `diagnostics.encryption_key` | DiagnosticStore | string | key | `''` | [STARTUP-ONLY] |
| `diagnostics.retention_days` | DiagnosticStore | integer | days | `30` | [STARTUP-ONLY] |

### MCP server definitions

| Key name | Reading component | Value type | Unit | Code default | Reload class |
|---|---|---|---|---|---|
| `mcp_servers.*.transport` | McpServerConfig | enum | n/a | `(no default: required)` | [RESTART] |
| `mcp_servers.*.url` | McpServerConfig | string | n/a | `(no default: required)` | [RESTART] |
| `mcp_servers.*.startup_mode` | McpServerConfig | enum | n/a | `StartupMode.NONE` | [RESTART] |
| `mcp_servers.*.auth_token` | McpServerConfig | string | n/a | `''` | [RESTART] |
| `mcp_servers.*.control_auth_token` | McpServerConfig | string | n/a | `''` | [RESTART] |
| `mcp_servers.*.role` | McpServerConfig | string | n/a | `''` | [RESTART] |
| `mcp_servers.*.cmd` | McpServerConfig | string list | n/a | `[]` | [RESTART] |

### Shutdown and termination

| Key name | Reading component | Value type | Unit | Code default | Reload class |
|---|---|---|---|---|---|
| `shutdown_deadline_seconds` | ShutdownBudget (built in `scripts/agent/repl.py`) | float | seconds | `45.0` | [RESTART] |
| `shutdown_settle_seconds` | ResourceShutdownCoordinator | float | seconds | `10.0` | [RESTART] |
| `shutdown_termination_confirm_seconds` | ProcessTerminator (injected by `scripts/agent/factory.py`) | float | seconds | `2.0` | [RESTART] |
| `shutdown_force_exit_on_second_sigint` | SignalHandler | boolean | n/a | `False` | [RESTART] |

## Keywords

- configuration loading
- config file ownership
- hot-reload eligibility
- per-key configuration reference

## Removed Key Migration Reference (auto-generated)

A configuration key that was removed from the schema is rejected at load as an unknown key. The four former keys below carry a replacement hint so an operator with an older configuration is pointed to the current source; the hint is guidance only, and no key is read, migrated, or rewritten.

<!-- AUTO-GENERATED: generate_reference_table.py agent-config-migration-reference -->
Generated from `_REMOVED_KEY_REPLACEMENTS` in `scripts/agent/production_config_validator.py` — the same mapping the fatal unknown-key error reads. Do not hand-edit between the guard comments; run `python tools/generate_reference_table.py --manifests` to refresh.

| Removed key (`config/agent.toml`) | Replacement (single source) |
|---|---|
| `approval_dry_run_tools` | the per-tool preview_capability field declared by each tool's producer |
| `approval_resource_keys` | the per-tool resource_scope_keys field declared by each tool's producer |
| `approval_risk_rules` | the declared agent_safety_tier (the single risk source; no config replacement key) |
| `tool_safety_tiers` | the per-tool agent_safety_tier field declared by each tool's producer |
<!-- END AUTO-GENERATED -->
