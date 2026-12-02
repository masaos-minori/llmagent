---
title: "Pre-Production Fail-Open Checklist"
area: mcp
tags:
  - mcp
  - configuration
related:
  - mcp_00_document-guide.md
  - mcp_06_01_configuration-file-inventory.md
  - agent_08_03_configuration-tools-memory.md
  - mcp_05_02_auth-profiles-and-sandboxing.md
  - mcp_05_01_access-control-and-allowlists.md
---

# Pre-Production Fail-Open Checklist

Before deploying to production, verify the following:

- [ ] `serial_tool_calls = false` (Default; DAG scheduling is always used. Setting to `true` forces every call into its own serial phase — see [agent_08_03](../23_agent/agent_08_03_configuration-tools-memory.md))
- [ ] `allowed_tools` is not an empty list when `tool_policy_mode = "explicit_allowlist"` (an empty list denies every tool at runtime, including after `/reload` under `explicit_allowlist`; under `discovered` an empty list is valid and base visibility applies)
- [ ] `allowed_root` is not empty (an empty or absent value is a config load error — see [agent_08_01](../23_agent/agent_08_01_configuration-loading-agent-config.md))
- [ ] `protected_branches` is not empty in `config/git_mcp_server.toml` and `config/github_mcp_server.toml` (an empty or absent value is a config load error for that server; the server does not start)
- [ ] Every registered tool declares its `agent_safety_tier` in its tool definition under `scripts/mcp_servers/` (Undeclared tier → rejected at registration, fail closed)
- [ ] The removed `tool_safety_tiers` key is rejected as an unknown key at config validation (naming it → Fatal error in production); no live map audit is required
- [ ] shell-mcp: `shell_sandbox_backend = "firejail"` (`"none"` is NOT allowed) and the `firejail` binary is installed
- [ ] cicd-mcp: `workflow_allowlist` is explicitly configured (Empty = the server starts and denies all workflow triggers with `CicdAuthorizationError` (fail-closed), and its posture check `server.workflow_allowlist` reports `failed`, which blocks Agent startup — see [mcp_05_03](./mcp_05_03_fail-open-fail-closed-and-risk-tiers.md))
- [ ] Health check thresholds (`startup_timeout_sec`, `McpServerHealthRegistry.failure_threshold`) have been reviewed
- [ ] Note: There is no MCP watchdog (automatic health polling or restart loop). Recovery for crashed subprocess-mode MCP servers is limited to retry attempts via `ensure_ready()` during the next tool dispatch or manual restart of the agent process itself. Ensure external process monitoring (e.g., systemd) is set up for liveness monitoring and restarts.
- [ ] Audit log path is configured and writable
- [ ] API keys (`github_token`, `auth_token`) are set via environment variables and not hardcoded in configuration files
- [ ] `repo_allowlist` in `cicd_mcp_server.toml` is not empty (Empty = reject all repositories)
- [ ] `allowed_repos` in `github_mcp_server.toml` is not empty (Empty = reject all GitHub write operations)

### Firejail Installation and Configuration

For instructions on installing `firejail` and configuring the sandbox backend, please refer to the "Sandbox Backend (shell-mcp)" section in [mcp_05_02_auth-profiles-and-sandboxing.md](mcp_05_02_auth-profiles-and-sandboxing.md).

Refer to `mcp_05_01_access-control-and-allowlists.md` for the complete table of fail-open/fail-closed policies.

---


## Keywords

- configuration
