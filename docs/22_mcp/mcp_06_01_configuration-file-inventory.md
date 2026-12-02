---
title: "Configuration File Inventory"
area: mcp
tags:
  - mcp
  - configuration
  - defaults
related:
  - mcp_00_document-guide.md
  - adr_02_01_002_platform-config-isolation.md
  - shared_03_01_runtime_and_execution-config-and-logging.md
  - mcp_06_07_mcp-failure-diagnosis.md
  - agent_10_01_operations-and-observability-startup-and-health.md
  - deployment_01_deployment.md
  - mcp_04_01_web-search-file-read-github.md
---

# Configuration File Inventory

This document and its siblings cover all MCP configuration files, per-server config keys, startup validation, health probes, how to read audit logs, and the new server addition checklists.

## Process Isolation Policy

Each MCP server is an independent process and **only reads its own configuration file (`*_mcp_server.toml`)**. It does not read `agent.toml`. Even when values such as DB paths or external service URLs need to be shared with other processes, they must be described individually in each configuration file rather than using a common file.

The rule is enforced at runtime by `ConfigLoader.restrict_to(own_config_file)`, which raises `ConfigPermissionError` upon violation. The Agent-launched binaries and `mcp_launcher.py` apply it before the server module is imported, so no config is read ahead of the restriction; `python -m <server module>` is a development path that applies it in `MCPServer.run_http()`. A server never imports another server module.

→ Details: [ADR-002](../10_adr/adr_02_01_002_platform-config-isolation.md) / [Process Separation Policy](../40_shared/shared_03_01_runtime_and_execution-config-and-logging.md#2a-process-separation-policy-config-isolation-policy)

## Layer 1 — Agent Process Configuration (`config/agent.toml`)

Only the agent process reads `config/agent.toml` via `ConfigLoader().load_all()`.

| Key | Scope |
|---|---|
| `config/agent.toml` → `[mcp_servers.*]` | Transport settings for all servers (McpServerConfig) — used by the agent to manage connections to MCP servers |
| `config/agent.toml` → `[mcp_servers.*].auth_token` | Bearer token sent by the agent to that server; must be a non-empty `"${ENV:MCP_<SERVER_KEY>_AUTH_TOKEN}"` reference (resolved by `shared.config_utils.resolve_env_ref()`) — `McpServerConfig` rejects an empty value at construction time unless the server is disabled; the receiving server verifies it, including mdq-mcp; and `agent.startup_validation` re-checks it before tool discovery |
| `config/agent.toml` → `tool_definitions` | Tool names exposed to the LLM |
| `config/agent.toml` → `tool_safety_tiers` (removed key) | No longer a live field: the safety tier is declared per tool as `agent_safety_tier` by the tool's producer in the tool definitions under `scripts/mcp_servers/`; removal history defers to the migration mapping in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` |

**Non-empty required keys:** `allowed_root` in `config/agent.toml` and `protected_branches` in the git and github server files must be non-empty or config load fails (Explicit in code — scripts/agent/config_section_builders.py; scripts/mcp_servers/git/git_models.py; scripts/mcp_servers/github/github_models_config.py). An empty `path_denylist` remains permitted as a registered ADR-004 exception.

github-mcp additionally refuses to start when its configuration violates any of these rules:

- Each boolean setting must be a boolean value, not a string or number.
- `max_file_size_kb` and `max_file_read_size_kb` must not be negative; `0` still means unlimited.
- `default_per_page` and `max_per_page` must be positive, and `default_per_page` must not exceed `max_per_page`.
- Every `allowed_repos` entry must be a canonical lower-case `owner/repo` key; entries that normalize to the same key are collapsed into one.
- `connect_timeout_sec` and `read_timeout_sec` must be strictly positive numbers, so a timeout can never disable itself; the shipped config sets them to 5 and 30.

The shipped `config/github_mcp_server.toml` satisfies all of them, so no config change accompanies these rules. → Canonical source: `scripts/mcp_servers/github/github_models_config.py` (`GitHubConfig.load()`).

**Reload vs. restart:** `/reload` never modifies `[mcp_servers.*]` at
runtime — MCP server definition changes (URL, startup mode,
transport, command, environment) are always reported as restart-required
and require a full agent restart to take effect. Authentication tokens
are resolved from secrets (env vars or secret files), not from config files.
There is no background auto-restart process (see [mcp_06_07_mcp-failure-diagnosis.md](mcp_06_07_mcp-failure-diagnosis.md) for manual recovery).
A crashed subprocess-mode server is retried automatically only on the next
tool dispatch via `ensure_ready()` (`agent/lifecycle_router.py`); it does not read or
apply any pending `/reload` config change either. See
[Agent Operations: MCP restart requirement](../23_agent/agent_10_01_operations-and-observability-startup-and-health.md)
for the full explanation.

**`cmd` target invariant:** for every `[mcp_servers.<name>]` entry with
`startup_mode = "subprocess"`, the last element of `cmd` must point to a valid
launch target. `ConfigLoader` does not verify this at load time, so a stale or
renamed path loads silently and fails only when the subprocess is spawned. The
production target is the compiled binary `/opt/llm/bin/mcp_<server key>`; binaries
are build-host artifacts absent from the development environment, so the guarding
test (`tests/agent/test_mcp_server_cmd_paths.py`) asserts the binary naming
convention against the real `config/agent.toml` instead of file existence.

## Layer 2 — MCP Server Local Application Configuration (`config/*_mcp_server.toml`)

Each server owns exactly one `config/<key>_mcp_server.toml`; the file list is the
`config/` directory itself. Servers do not read `agent.toml`, so values needed on both sides
(DB paths, external URLs) are duplicated per file by design.

Bearer-token constraint: every HTTP MCP server carries its own server-side `auth_token`
as an `"${ENV:...}"` reference, and the agent presents the matching token from
`agent.toml`'s `[mcp_servers.*].auth_token`. Both sides must resolve to one shared-secret
value, so the agent and the server reference the same environment variable
### The `[dedup]` key contract

The `[dedup]` table in `config/<key>_mcp_server.toml` is read once per process at bootstrap by
`load_dedup_section()` (`scripts/shared/mcp_dedup_config.py`), the startup gate
`scripts/mcp_servers/server.py` runs. It covers the 10 servers that have a `[dedup]` table.

| Key | Scope |
|---|---|
| `db_path` | Existing key. Dedup store path, pinned to the dedup database directory contract in [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md) |
| `retention_days` | Existing key (default 14). Retention sweep window; sweep eligibility matrix in [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md) |
| `lease_seconds` | Existing key (30, accepted range 1..3600). Acquisition lease |
| `max_attempts` | Existing key (3, accepted range 1..10). Attempt cap |
| `max_dedup_rows` | Optional integer, accepted range 1..10000000. Per-metric row-count status only |
| `max_dedup_growth_per_hour` | Optional integer, accepted range 1..1000000. Per-metric growth status only |
| `max_dedup_wal_mb` | Optional integer, accepted range 1..4096. Per-metric WAL status only |
| `legal_hold_states` | Optional list of stored state names (`pending`, `completed`, `failed`, `interrupted`) excluded from the retention sweep |

Rules: absent means unset — no per-metric status is computed for that key, and an absent or empty
`legal_hold_states` means no hold. Out-of-range, non-integer, or unknown state-name values fail
closed at startup (`ConfigParseError`), like the existing four keys. The new keys are optional:
the 10 committed `config/*_mcp_server.toml` files carry none of them and stay valid unchanged, so
no config file changes. The new keys are excluded from the store identity fingerprint
(`_config_fingerprint`), so store identity is unchanged. The reported status never gates store or
dispatcher behaviour. Sweep and hold semantics: [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md);
the health `details.dedup` exposure: [mcp_02_02](mcp_02_02_startup-modes-and-health.md).

## API key env files (`conf.d/`)

`conf.d/<server>-mcp` files hold server-side secrets (for example `GITHUB_TOKEN` for
github-mcp and cicd-mcp). The web-search placeholders (`BRAVE_API_KEY`, `BING_API_KEY`) are
not read by the server code (see `deployment_01_deployment.md`).

## Configuration Value Ownership

Default values live in the config models and config files, not in this document
(`McpServerConfig` in `shared/mcp_config.py` for transport timeouts; `McpServerHealthRegistry`
in `shared/mcp_health.py` for the consecutive-failure threshold, which is a code constant and
not a configuration key). Per-server limits (GitHub `max_per_page`, `connect_timeout_sec`, and
`read_timeout_sec`, shell `max_timeout_sec`, git `max_log_entries`) are set in the owning
`config/*_mcp_server.toml`.

**Sandbox note:** `shell_sandbox_backend` in `config/shell_mcp_server.toml` is a plain config
parameter; no profile switches it automatically. The only accepted backend is
`"firejail"`: an empty, `"none"`, or unrecognized value is rejected, and if the binary is
not on `PATH` the server raises `RuntimeError` at init (`scripts/mcp_servers/shell/shell_service_static_helpers.py` `init_sandbox`).

## Keywords

- configuration
- defaults
