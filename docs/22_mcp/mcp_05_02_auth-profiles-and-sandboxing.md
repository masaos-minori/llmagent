---
title: "MCP Security and Safety Model: Authentication, Security Profiles, Output Limits and Sandboxing"
area: mcp
tags:
  - mcp
  - security
  - authentication
related:
  - mcp_05_01_access-control-and-allowlists.md
  - mcp_05_03_fail-open-fail-closed-and-risk-tiers.md
  - mcp_05_05_mdq-enforcement-and-lockdown.md
  - agent_08_01_configuration-loading-agent-config.md
---
# MCP Security and Safety Model: Authentication, Security Profiles, Output Limits and Sandboxing

## `read_only` Flag (git-mcp)

Default `true`: write tools are disabled. When `true`: `git_add`, `git_commit`, `git_checkout`, `git_pull`, and `git_push` are reported as disabled (`disabled_reason` `read_only=true`) and `/v1/call_tool` rejects them with `Tool disabled: read_only=true`; the service-level guard returns `[DENIED] git-mcp is configured with read_only=true` as a second layer. To enable writes, you must explicitly set it to `false`.

---

## Authentication (`auth_token`)

A non-empty `auth_token` is mandatory for every enabled MCP server entry, including mdq-mcp; there is no environment or profile in which an empty token is accepted. The server requires an `Authorization: Bearer <token>` header; a missing or mismatched token returns HTTP 401. Each server verifies the token from its own server-side `auth_token`, resolved from the same environment variable the agent configuration uses. Use environment-variable injection (`"${ENV:VAR_NAME}"`) rather than a literal secret in the TOML file; setup steps are in [mcp_06_14](./mcp_06_14_mcp-authentication-setup.md). mdq-mcp applies its `allowed_dirs` path authorization only after authentication (see [mcp_05_05](./mcp_05_05_mdq-enforcement-and-lockdown.md)).

**Enforcement Point:** An empty token is rejected at three places: `McpServerConfig._validate_auth_token()` (`scripts/shared/mcp_config.py`) raises `ValueError` at config-load time (a disabled entry, `startup_mode="none"`, is exempt); every HTTP MCP server refuses to start when its own server-side value is empty; and Agent startup records a FATAL `mcp_auth` outcome for any enabled `[mcp_servers.*]` entry with an empty `auth_token`. Each server also reports `common.auth_token` in its own Security Posture as `warning` when the value is empty, so the gap stays visible on `/health`.

**Reload Boundary:** `/reload` does not re-run these checks nor apply `auth_token` changes to running MCP servers — token changes always require a restart (see [Configuration: Hot-reload eligibility](../23_agent/agent_08_01_configuration-loading-agent-config.md#configuration-file-ownership)). Production authentication validation is performed only at startup; there are no runtime paths to weaken or bypass this.

**Config Read Boundary:** The Agent layer does not read MCP server configuration files and imports no MCP server configuration models. Each server reads only its own config file and validates it at startup; the Agent consumes only the security posture each server publishes on `GET /health` (see [ADR-002](../10_adr/adr_02_01_002_platform-config-isolation.md)).

---

## Output and Resource Limits

Every limit below is set by the owning server; values are owned by the server config files and fixed code limits.

- shell-mcp: output (`max_output_kb`), memory (`max_memory_mb`, `RLIMIT_AS`), timeout (`max_timeout_sec`).
- file-read-mcp `max_read_bytes`; file-write-mcp `max_write_bytes`; github-mcp `max_per_page`; cicd-mcp `max_log_size_kb` plus a fixed job limit; git-mcp `git_show` fixed character limit.

---

## Sandbox Backend (shell-mcp)

| Backend | Use Case | Permitted? | Startup Behavior |
|---|---|---|---|
| `firejail` | Process isolation, restricted filesystem | Yes | `RuntimeError` if the binary is missing |
| `none` | No isolation | No | Rejected by shell-mcp itself: `init_sandbox()` raises `RuntimeError` and the `server.sandbox_backend` posture check reports `failed`, so shell-mcp refuses to bind and Agent startup aborts, regardless of environment |

- The code default and the checked-in `config/shell_mcp_server.toml` value are both `"firejail"`, which prepends `["firejail", "--private", "--net=none", "--noroot", "--"]` to `argv`. With `"none"` only `RLIMIT_*` resource limits would apply.
- An empty or unrecognized backend value is also rejected as unsupported by the same posture check. `init_sandbox()` is in `scripts/mcp_servers/shell/shell_security_checks.py`.
- ADR-022 is the decision owner of this refuse-on-missing behavior for target-repository execution: the coding profile may never run with the `none` backend in any environment, a missing binary, option, or required support refuses the run with a reported environment error, and the startup posture failure stays the enforcement point.

Installing firejail: `sudo apt-get install firejail` (Debian/Ubuntu) or `apk add firejail` (Alpine). Verify: `firejail --version`.

**Resource Limits** (applied to the child process before exec): CPU time, address space, open files, process count, and written file size

---

## Sandbox Argument Contract (shell-mcp)

The contract is declared in `scripts/mcp_servers/shell/shell_sandbox_contract.py`, and the runner builds the argument vector it executes from that declaration, so the arguments a command runs with are the contract itself rather than a second copy of it. The contract reads no configuration, no resource-limit value, and no host binary; the service passes the observed values in.

**Required isolation elements**: the sandbox must enforce a read-only root, keep the authorized working directory readable and writable, and isolate external network, loopback, DNS, Unix sockets, inherited file descriptors, and execution identity. One name per element, so each element has a real integration case behind it rather than a prose claim.

**Production enforcement record (2026-12-26)**: an executed probe on the production host, run through the argument vector the contract's own builder produces, confirmed these elements, recorded in ADR-022 `## Verification`: sandbox creation (the sandboxed run reported its own mount namespace), external network absence (a connect to the reserved documentation address `198.51.100.1` failed), DNS absence, closure of inherited file descriptors (a parent-passed pipe descriptor was not usable inside), host-path isolation (paths passed as `--blacklist=` values appeared inside as unreadable, unwritable zero-byte placeholders while the host-side files stayed intact), host-loopback unreachability (a host-side loopback listener was unreachable from inside the run), and in-sandbox loopback usability (a listener bound on `127.0.0.1` inside the run and accepted a connection from inside it). The probe found no enforcement mechanism for three elements: the read-only root (user-owned directories visible inside the run, and the private home, were writable) (Needs confirmation; see NC-024), Unix sockets (a host Unix socket under the operator's runtime directory was reachable from inside the run) (Needs confirmation; see NC-025), and the execution identity switch (`--noroot` drops privileges, but the run kept the caller's uid and gid) (Needs confirmation; see NC-026). The authorized working directory was observed writable and host-visible, yet the contract declares no mechanism group for it (Needs confirmation; see NC-027). Each item's enforcement mechanism is the scope of the `shellisolation001` follow-up issue.

**Target-repository execution design boundary (ADR-022)**: running tests and checks in a target repository is decided by ADR-022, not by this contract: a dedicated verification tool that executes only operator-declared commands, a separate coding profile that is off by default and grants the general-purpose profile no new right, per-declared-command approval, a dedicated operator-declared target-repository root outside the file servers' directory, and the `--net=none` network policy kept with in-sandbox loopback usable and host services unreachable. Until ADR-022's follow-up issues are implemented, the shipped contract gains no new right: no new allowlist entry, no new argument form, and no new working directory.

**Read-only root with the CWD-scoped write rule**: the root filesystem is read-only and the authorized working directory is the writable scope inside the sandbox. No contract argument may remove that directory's visibility or make it read-only, which is what keeps an authorized command able to write where it was authorized to write.

**Isolated host paths**: the audit writer store, the server configuration, and the index directory must not be visible inside the sandbox. The contract declares the confirmed mechanism as a code-owned `--blacklist=` argument form, and the builder emits one entry per configuration-passed path in the contract's declared order (binary, CWD group, contract arguments, isolation group, separator, command). The confirmed enforcement level: the real file is replaced inside the sandbox by a `nobody`-owned zero-byte placeholder whose content cannot be read or written through. Landlock runtime support is confirmed absent on the production kernel, and the mechanism does not depend on it. These values are configuration-owned, so no deployed path is stated here.

**Startup-validated option set**: at startup the installed backend is compared with the option set and the compile-time support set the contract declares, and a backend that does not satisfy them refuses to bind. That refusal is reported as a posture failure rather than a runtime degradation, which is what keeps a startup refusal distinct from a degraded-but-running server. A missing binary and an unrecognized backend value are refused by the same startup path.

**Version policy**: the maintainer confirmed no version policy applies, so the contract declares a minimum supported backend version with no value and the declared value stays `None`. A version observed on a host is not the policy, and no host version is copied into this document; with no policy the startup path reports the version check as not applicable.

**Operator privilege precondition**: the no-root and identity-switching behavior depends on Linux capabilities granted by the operator. The capabilities are a confirmed operator-provided precondition and no capability setting is repository-defined, so the requirement is stated as an operator precondition, and an integration test that cannot observe the privilege skips with a stated reason naming the missing requirement.

## Keywords

- mcp
- security
- safety-model
- auth-token
- production
- firejail
- sandbox-backend
- resource-limits
- output-limits
- sandbox-contract
