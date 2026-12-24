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
  - mcp_05_01_access-control-and-allowlists.md
---

# Configuration File Inventory

This document and its siblings cover all MCP configuration files, per-server config keys, startup validation, health probes, how to read audit logs, and the new server addition checklists.

## Process Isolation Policy

Each MCP server is an independent process and **only reads its own configuration file (`*_mcp_server.toml`)**. It does not read `agent.toml`. Even when values such as DB paths or external service URLs need to be shared with other processes, they must be described individually in each configuration file rather than using a common file.

The rule is enforced at runtime by `ConfigLoader.restrict_to(own_config_file)`, which raises `ConfigPermissionError` upon violation. The Agent-launched binaries and `mcp_launcher.py` apply it before the server module is imported, so no config is read ahead of the restriction; `python -m <server module>` is a development path that applies it in `MCPServer.run_http()`. A server never imports another server module. Both no-config states refuse startup: a falsy `own_config_file` with `ConfigIsolationError`, and a truthy `own_config_file` pointing to a missing file with `ConfigMissingError`. An empty `server_key` also refuses startup with `ConfigIsolationError`.

→ Details: [ADR-002](../10_adr/adr_02_01_002_platform-config-isolation.md) / [Process Separation Policy](../40_shared/shared_03_01_runtime_and_execution-config-and-logging.md#2a-process-separation-policy-config-isolation-policy)

## Layer 1 — Agent Process Configuration (`config/agent.toml`)

Only the agent process reads `config/agent.toml` via `ConfigLoader().load_all()`.

| Key | Scope |
|---|---|
| `config/agent.toml` → `[mcp_servers.*]` | Transport settings for all servers (McpServerConfig) — used by the agent to manage connections to MCP servers |
| `config/agent.toml` → `[mcp_servers.*].auth_token` | Bearer token sent by the agent to that server; must be a non-empty `"${ENV:MCP_<SERVER_KEY>_AUTH_TOKEN}"` reference (resolved by `shared.config_utils.resolve_env_ref()`) — `McpServerConfig` rejects an empty value at construction time unless the server is disabled; the receiving server verifies it, including mdq-mcp; and `agent.startup_validation` re-checks it before tool discovery |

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

### File server key ownership

Keys are owned by the server's own config model and validated at load time by
`get_typed`-style type checks (fail-fast load). No concrete values are duplicated here;
the TOML files remain the value authority. Restart behavior follows the rule above: a key
change takes effect only after a full server restart, never through `/reload`.

- `config/file_read_mcp_server.toml` — `FileReadConfig` (`scripts/mcp_servers/file/read_models.py`): `allowed_dirs` (empty means disabled), `max_read_bytes`, `max_tree_depth` (read into field `max_depth`), `max_search_results` (field `max_files_per_batch`), `max_tree_nodes`, `max_scanned_files`, `max_total_scan_bytes`, `traversal_deadline_sec`, `auth_token`. Startup posture enforcement: `server.max_read_bytes` plus the shared `server.allowed_dirs_configured` and `server.allowed_dirs_exist` checks.
- `config/file_write_mcp_server.toml` — `FileWriteConfig` (`scripts/mcp_servers/file/write_models.py`): `max_write_bytes`, `allowed_dirs`, `auth_token`. Startup posture enforcement: `server.max_write_bytes`, `server.write_dirs_writable`, plus the shared base checks.
- `config/file_delete_mcp_server.toml` — `FileDeleteConfig` (`scripts/mcp_servers/file/delete_models.py`): `allowed_dirs`, `auth_token`. Startup posture enforcement: `server.allowed_root_protected` plus the shared base checks; delete audit records go through the audit client and no audit path setting exists.

Bearer-token constraint: every HTTP MCP server carries its own server-side `auth_token`
as an `"${ENV:...}"` reference, and the agent presents the matching token from
`agent.toml`'s `[mcp_servers.*].auth_token`. Both sides must resolve to one shared-secret
value, so the agent and the server reference the same environment variable

### git-mcp key ownership

- `config/git_mcp_server.toml` — `GitConfig` (`scripts/mcp_servers/git/git_models.py`): `allowed_repo_paths`, `allowed_remote_urls`, `read_only`, `protected_branches`, `allow_detached_head`, `max_log_entries`, `pull_timeout`, `push_timeout`, `termination_grace_seconds`, `final_wait_seconds`, `auth_token`, plus the `dedup` and `control` tables the shared server layer reads.
- Window keys: `termination_grace_seconds` and `final_wait_seconds` are the two bounded windows of the write termination sequence (`SIGTERM` to the process group, the grace window, `SIGKILL` escalation, the bounded final wait), so each must be a positive number. Code default 3.0 each, shipped value 3.0 each. An absent key or an explicit `None` resolves to the documented default — these are optional-real fields, so `None` is the reading that means "not set", not a contract violation — while an explicit `0` or a negative value is refused at load, naming the field path and the rule, never the configured value. The reconciliation query bound `GitConfig.query_window()` computes from `pull_timeout`/`push_timeout` plus these two windows, so a remote that does not answer cannot hold the per-repository lock past the envelope the caller was given.
- Config load is the stage that reports the root-list rule, so the operator sees the violation before the server starts: each `allowed_repo_paths` entry must be absolute and already canonical, must not repeat an earlier entry, and must name a path that exists at load; a leading `~` is canonicalized at load. A relative entry, a duplicate, or a nonexistent path is refused at load. The failure names the field path and the rule it violated, never the configured value. The canonical form stored at load is what the posture, availability, and request-time stages read, so no later stage re-normalizes the list; the fail-closed rule itself is stated once in [mcp_05_01](mcp_05_01_access-control-and-allowlists.md).
- Remote list: `allowed_remote_urls` holds remote identities compared through the canonical identity form, not stored strings matched as written, and only the accepted forms can match (see [mcp_05_01](mcp_05_01_access-control-and-allowlists.md) for the accepted forms and their reason). A value in an unaccepted form is never matched, so the list stays fail closed.

### The `[dedup]` key contract

The `[dedup]` table in `config/<key>_mcp_server.toml` is read once per process at bootstrap by
`load_dedup_section()` (`scripts/shared/mcp_dedup_config.py`), the startup gate
`scripts/mcp_servers/server.py` runs. It covers the 10 servers that have a `[dedup]` table.

| Key | Code default | Shipped value | Meaning and accepted range |
|---|---|---|---|
| `db_path` | `/opt/llm/db/mcp_dedup.sqlite` | per server file | Dedup store path, pinned to the dedup database directory contract in [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md) |
| `retention_days` | 14 | 14 | Retention sweep window, range 1..365; sweep eligibility matrix in [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md) |
| `pending_timeout_minutes` | 10 | 10 | Pending-row timeout, range 1..1440 |
| `lease_seconds` | 30 | 30 | Acquisition lease, range 1..3600 |
| `max_attempts` | 3 | 3 | Attempt cap, range 1..10 |
| `max_dedup_rows` | unset | not set | Optional integer, range 1..10000000. Per-metric row-count status only |
| `max_dedup_growth_per_hour` | unset | not set | Optional integer, range 1..1000000. Per-metric growth status only |
| `max_dedup_wal_mb` | unset | not set | Optional integer, range 1..4096. Per-metric WAL status only |
| `legal_hold_states` | unset | not set | Optional list of stored state names (`pending`, `completed`, `failed`, `interrupted`) excluded from the retention sweep |

Rules: an absent optional key means unset, so no per-metric status is computed for it, and an absent or empty `legal_hold_states` means no hold. Out-of-range, non-integer, or unknown state-name values fail closed at startup (`ConfigParseError`). The threshold and hold keys are excluded from the store identity fingerprint (`_config_fingerprint`). The reported status never gates store or dispatcher behaviour. Sweep and hold semantics: [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md); the health `details.dedup` exposure: [mcp_02_02](mcp_02_02_startup-modes-and-health.md).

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

**Shell declared key set:** the shell section accepts only the keys named by `_SHELL_CONFIG_KEYS`
in `scripts/mcp_servers/shell/shell_models.py`, plus the `dedup` and `control` tables the shared
server layer reads. A key outside the declared set is rejected by name through `reject_unknown_keys()`
in `scripts/shared/config_field_types.py`; it is never dropped or silently defaulted. Defaults apply
only to an absent key, so a key present with a value that violates its contract is refused as a
contract violation at config load: an explicit `0`, a negative value, or `None` on the positive-number
contract (`max_timeout_sec`, `max_output_kb`, `max_memory_mb`, `kill_grace_sec`), and an empty value on
a field that requires one (`command_allowlist`, `shell_cwd_allowed_dirs`, `shell_path`). An empty value
is allowed only for `default_cwd`, `execution_user`, `env_allowlist`, `env_denylist`,
and `auth_token`; `auth_token` is resolved from the environment and on an empty result `require_auth_token()`
refuses to start the server, while the posture check `common.auth_token` reports a warning. A silent default is a policy bypass, which is what the
absent-key-only rule closes.

**Sandbox note:** `shell_sandbox_backend` in `config/shell_mcp_server.toml` is a plain config
parameter; no profile switches it automatically. The only accepted backend is
`"firejail"`: an empty, `"none"`, or unrecognized value is rejected, and if the binary is
not on `PATH` the server raises `RuntimeError` at init (`scripts/mcp_servers/shell/shell_service_static_helpers.py` `init_sandbox`).

## Keywords

- configuration
- defaults
