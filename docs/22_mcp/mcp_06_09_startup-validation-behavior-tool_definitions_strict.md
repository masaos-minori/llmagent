---
title: "Startup Validation Behavior"
area: mcp
tags:
  - mcp
  - startup
  - validation
related:
  - mcp_06_01_configuration-file-inventory.md
  - mcp_03_02_tool-registry.md
---
# Startup Validation Behavior

> **Canonical specification.** This section describes the startup tool ownership check owned by `McpToolDiscoveryService._build_drift_findings()` in `agent/services/mcp_tool_discovery.py`, fed by the single per-server `/v1/tools` fetch in `agent/services/mcp_tool_discovery_fetch.py`.
> The check delegates the comparison to `validate_routing_against_live` in `shared/tool_routing_validation.py`; the drift definition is in [mcp_03 Drift validation](./mcp_03_02_tool-registry.md#drift-validation).

The tool ownership check is executed at agent startup as part of discovery, with no second fetch: each enabled HTTP server is probed once, and the fetch layer also returns the names found in a readable response body — all-or-nothing per server, so a rejected response or a body with any entry that is not an object with a non-blank string name yields no names. Discovery then runs two comparisons on that one response: the accepted entries (only servers with at least one accepted entry) and the readable body names (including an empty list), each against the static ownership registry (the `shared/tool_constants.py` frozensets); `config/agent.toml` supplies no tool schema or scheduling metadata to it. Per server, both message lists are merged without duplicates into one finding. The check is strict-only: there is no setting that downgrades its outcome.

| Scenario | Startup outcome |
|---|---|
| **Partial Reachability** — Some servers return readable body names | Both comparisons cover only the servers with readable names; a server with an unreadable body keeps its fetch-level `WARNING`/`FATAL` finding. Any mismatch is a `FATAL` finding and blocks startup |
| **Total Unreachability** — At least one server was fetched and none returned readable body names | `FATAL` finding: `"Strict mode: all MCP servers unreachable — cannot validate tool ownership. Unreachable servers: [...]."` and startup is blocked. Only the case with no server fetched at all produces no finding |
| **Tool Mismatch** — Reachable but names differ from the registry | One merged `FATAL` finding per drifting server, `Live routing drift [{server}]: {messages}`, and startup is blocked |

### Startup validation statuses

#### WARNING
A non-critical issue. The system continues operating but the operator should be aware.
Example: optional server discovery failed.
Displayed via `write_warning()` with `[warn]` prefix.

#### FATAL
A condition that prevents startup: startup is aborted after the checks of the failing stage complete (ADR-004).
Displayed via `write_fatal()` with `[fatal]` prefix for visual distinction.
Example: required server discovery failed.

#### SKIPPED
A check that could not be performed. Displayed via `write_warning()` with the `[skipped]` prefix. No startup check records this status in the current implementation (Explicit in code — `scripts/agent/startup_validation.py`).

### Discovery failure handling (per-server `required` flag)

MCP discovery follows the ADR-004 rule: an unavailable required server aborts startup; an unavailable non-required server is disabled and startup continues. The outcome depends on `McpServerConfig.required`, not on any environment name (Explicit in code — scripts/agent/services/mcp_tool_discovery.py `McpToolDiscoveryService.discover_all()`, `_escalate_unreachable_findings()`).

Severity by startup check:

| Check | `required = true` | `required = false` |
|---|---|---|
| Server unreachable at discovery | FATAL | WARNING; the server's tools are excluded from the `RuntimeToolRegistry` |
| Invalid `/v1/tools` response or entry | FATAL | WARNING; the server's tools are excluded |
| Required capability not proven by the `/health` report | FATAL | not checked |
| Duplicate tool ownership | FATAL (independent of `required`; safety/integrity failure, ADR-004 Decision Group 2) | FATAL |
| Routing drift (tool ownership mismatch) | FATAL, no toggle | FATAL, no toggle |
| Malformed capabilities | FATAL, no toggle | FATAL, no toggle |
| Unexpected failure of the routing-drift check itself | FATAL | FATAL |
| Security posture `FAILED`, or a posture probe that cannot confirm it | FATAL | FATAL |
| Component mandatoriness contradicting the registry, or a configured server absent from the registry | FATAL | FATAL |

An empty cicd-mcp `workflow_allowlist` is a posture failure (`server.workflow_allowlist`): the server refuses to bind, so the row for a failed posture applies and Agent startup is aborted.

### Pre-bind security-posture gate

Before an MCP server binds, its published security posture is positively confirmed. ADR-004 is the single normative authority for the pre-bind posture gate: a `FAILED` posture is a safety/integrity failure that aborts Agent startup regardless of the server's `required` value (fail-closed), and a `required = false` server does not permit startup to continue. A probe that cannot confirm the posture is treated as `FAILED`. The gate runs before Tool registration and is enforced in code; it is referenced here by authority (ADR-004), not by code path.

---


## Keywords

- configuration
