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
- [ ] shell-mcp: `shell_sandbox_backend = "firejail"` (`"none"` is NOT allowed) and the `firejail` binary is installed
- [ ] cicd-mcp: `workflow_allowlist` is explicitly configured (Empty = the posture check `server.workflow_allowlist` reports `failed`, so cicd-mcp refuses to bind and Agent startup is aborted — see [mcp_05_01](./mcp_05_01_access-control-and-allowlists.md#workflow-allowlist-cicd-mcp))
- [ ] Health check thresholds (`startup_timeout_sec`, `McpServerHealthRegistry.failure_threshold`) have been reviewed
- [ ] Note: There is no MCP watchdog (automatic health polling or restart loop). Recovery for crashed subprocess-mode MCP servers is limited to retry attempts via `ensure_ready()` during the next tool dispatch or manual restart of the agent process itself. Ensure external process monitoring (e.g., systemd) is set up for liveness monitoring and restarts.
- [ ] Audit Writer is running and reachable (the audit client can reach `audit.sqlite`; an audit-required operation is refused while it cannot be — see [mcp_06_10](mcp_06_10_health-reasons-and-error-kinds.md#audit-boundary-and-query-delegation))
- [ ] API keys (`github_token`, `auth_token`) are set via environment variables and not hardcoded in configuration files
- [ ] `repo_allowlist` in `cicd_mcp_server.toml` is not empty (Empty = reject all repositories)
- [ ] `allowed_repos` in `github_mcp_server.toml` is not empty (Empty = reject all GitHub read and write operations)

### Firejail Installation and Configuration

For instructions on installing `firejail` and configuring the sandbox backend, please refer to the "Sandbox Backend (shell-mcp)" section in [mcp_05_02_auth-profiles-and-sandboxing.md](mcp_05_02_auth-profiles-and-sandboxing.md), where the argument contract that the contract module `scripts/mcp_servers/shell/shell_sandbox_contract.py` declares is stated.

Refer to `mcp_05_01_access-control-and-allowlists.md` for the complete table of fail-open/fail-closed policies.

### Shell Readiness Recovery

One item per static-prerequisite state the readiness derivation reports for shell-mcp. Each item names the state, the condition the operator must confirm first, and the recovery action. The states and their codes are enumerated in [mcp_06_10_health-reasons-and-error-kinds.md](mcp_06_10_health-reasons-and-error-kinds.md); the disabled reason a client reports for an unavailable state is owned by [mcp_03_06_tool-runtime-availability-metadata.md](mcp_03_06_tool-runtime-availability-metadata.md). This section states recovery actions only and restates neither the contract nor the disabled reasons.

- [ ] `sandbox_contract`: confirm the installed backend provides the declared option set and compile-time support set. Recovery: install or configure a backend that satisfies the contract; the maintainer confirmed no version policy applies, so the version condition is reported as not applicable.
- [ ] `executable_resolution`: confirm the backend binary is found in the server search path and resolves to one location. Recovery: install the binary or correct the search path, and remove any base name found in more than one search directory, because an ambiguous resolution has no validated answer.
- [ ] `cwd_policy`: confirm the policy names one allowed directory and the effective working directory matches it. Recovery: set an allowed directory in the server configuration; the check re-runs at startup.
- [ ] `command_contract_coverage`: confirm every command allowlist entry has an argument-shape contract entry. Recovery: add the missing contract entry; startup refuses bind until coverage is complete.
- [ ] `execution_identity`: confirm the configured identity can be applied and resolves to a non-root user. Recovery: correct the configured identity. The identity switch depends on Linux capabilities the operator provides as a confirmed precondition, which no repository artifact records.
- [ ] `resource_limits`: confirm every declared limit constant is positive. Recovery: correct the configuration values; the check reads the constants at the call boundary.
- [ ] `dedup_readiness`: confirm the dedup component is ready for the scope the server declares. Recovery: bring the component up; readiness is proven by its health details, and an unprovable readiness reports no state entry.
- [ ] `audit_writer_readiness`: confirm the Audit Writer process is running and its store is writable. Recovery: restart the writer; the health field reports only the state, so recovery is confirmed by the writer's own classification.
- [ ] Shell service unit location (confirmed): no unit file manages the shell service; it runs as an agent-managed subprocess (`startup_mode = "subprocess"` in `config/agent.toml`), and the managing mechanism is operator-owned outside the repository. The operator must still confirm the host that runs the agent process; external process monitoring is the liveness mechanism named in the watchdog note above.
- [ ] Host-path isolation mechanism (confirmed): the isolated host paths must not be visible inside the sandbox. The mechanism is confirmed and recorded in [mcp_05_02_auth-profiles-and-sandboxing.md](mcp_05_02_auth-profiles-and-sandboxing.md), which also states the enforcement level; Landlock runtime support is confirmed absent on the production kernel, so no mechanism depends on it. Recovery: the deployed `mcp_shell` predates the contract, so the confirmed mechanism is enforced from the next deploy, after the configuration path wiring is filed separately.

---


## Keywords

- configuration
- recovery
- readiness
