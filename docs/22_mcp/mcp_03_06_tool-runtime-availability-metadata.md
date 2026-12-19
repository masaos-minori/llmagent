---
title: "Tool Runtime Availability Metadata: config_dependent, enabled, disabled_reason"
area: mcp
tags:
  - mcp
  - routing
  - tool-registry
  - runtime-tool-registry
related:
  - mcp_00_document-guide.md
  - mcp_03_02_tool-registry.md
  - mcp_04_01_web-search-file-read-github.md
  - mcp_04_02_file-write-file-delete-shell.md
  - mcp_04_03_rag-pipeline-and-cicd.md
  - mcp_04_05_git.md
  - mcp_04_04_mdq.md
  - agent_08_04_configuration-mcp-approval-obs.md
  - governance_03_issue-and-uncertainty-management.md
  - mcp_03_01_dispatch-and-routing.md
  - adr_02_02_003_agent-runtime-tool-registry-routing-authority.md
  - agent_07_07_cli-and-commands-slash-commands-session-mcp.md
---

# Tool Runtime Availability Metadata: `config_dependent`, `enabled`, `disabled_reason`

> `config_dependent` is the value the producer declares on the tool entry and is carried to `RuntimeTool` unchanged; it is never derived from `status`. It is `true` for every tool of `git`, `github`, `cicd`, `shell`, and `mdq`, and for `browser_fetch` of `web_search`; it is `false` for the file servers and `rag_pipeline` tools. `enabled`/`disabled_reason` are carried into `RuntimeToolRegistry` by `_dedupe_and_build()` in `mcp_tool_discovery_registry.py`. See `mcp_03_01_dispatch-and-routing.md` for details.

## 1. `config_dependent` (static)

Each server's `TOOL_LIST` includes a per-tool boolean field `config_dependent` (a boolean flag marking tools whose availability depends on configuration). `web_search-mcp`'s `browser_fetch` tool sets `config_dependent: True`.

The value is carried, not inferred: the fetch layer rejects an entry that omits the field, or declares a value that is not an actual boolean, with a warning that the discovery service escalates to FATAL for a required server. A `capabilities` list that holds a non-string element is rejected the same way. A server with no declared required capability in the tool catalog is read through the `ready` flag of its health body (the legacy fallback): the readiness path fails open when the catalog is unreadable, while tool discovery stays the fail-closed point, and the shipped catalog declares the capability for every server. The diagnostics row reads the explicit `RuntimeTool` field, so a truthy string such as `"true"` never becomes `True`.

## 2. `enabled` / `disabled_reason` (runtime, request-time-computed)

Added to each tool dict in the live `/v1/tools` response body, computed per-request from the owning server's current config state (`_cfg`). Invariant: `enabled=True` <-> `disabled_reason == ""`; `enabled=False` <-> `disabled_reason` is a non-empty standard string (enumerated in section 3).

## 3. Standard `disabled_reason` values

| `disabled_reason` value | Applies to |
|---|---|
| `"allowed_dirs is empty"` | file read/write/delete servers, mdq |
| `"allowed_repo_paths is empty"` | git (takes precedence over `read_only`) |
| `"read_only=true"` | git write tools only, when allowlist is non-empty |
| `"command_allowlist is empty"` | shell |
| `"repo_allowlist is empty"` | cicd (all tools) |
| `"workflow_allowlist is empty"` | cicd (`trigger_workflow` only) |
| `"browser_allowed_domains is empty"` | web_search (`browser_fetch` only) |
| `"GITHUB_TOKEN is not set"` | github |
| `"embed_url is not configured"` | rag_pipeline (`rag_run_pipeline`, `rag_debug_pipeline`) |
| `contract_version_unsupported` | shell (`sandbox_contract`) |
| `sandbox_option_unsupported` | shell (`sandbox_contract`) |
| `sandbox_version_below_policy` | shell (`sandbox_contract`) |
| `capability_unavailable` | shell (`sandbox_contract` capability support and `audit_writer_readiness`) |
| `cwd_policy_mismatch` | shell (`cwd_policy`) |
| `contract_coverage_gap` | shell (`command_contract_coverage`) |
| `identity_unavailable` | shell (`execution_identity`) |
| `limits_not_appliable` | shell (`resource_limits`) |
| `readiness_scope_mismatch` | shell (`dedup_readiness`) |

The prerequisite rows are the codes the readiness derivation reports for the state in parentheses; a prerequisite result carries the code its owning rule decided, and the derivation reports that code unchanged. For `executable_resolution` the reason is the rule code the resolution rule decided, from the same vocabulary. The codes are enumerated in [mcp_06_10_health-reasons-and-error-kinds.md](mcp_06_10_health-reasons-and-error-kinds.md), and the operator recovery action per state is in [mcp_06_13_pre-production-fail-open-checklist.md](mcp_06_13_pre-production-fail-open-checklist.md); this document names the codes without restating either.

The table lists the policy reasons a server computes. `status` and availability are separate concepts: `status` is the tool's maturity label declared in its `TOOL_LIST` entry (every current entry declares `production`), while availability is `enabled`/`disabled_reason`, which a server derives from configuration and from the readiness derivation over the static prerequisites. A `status` value is never a disabled reason, and `enabled=False` is equivalent to a non-empty `disabled_reason`.

Known implementation deviation: `RuntimeToolRegistry.diagnostics()` (`scripts/shared/runtime_tool_registry.py`) takes a server-sent `disabled_reason` when one is present, and otherwise treats any `status` other than `active` as the reason. A tool whose entry carries no `disabled_reason` and whose status is `production` therefore appears in `/mcp tools` with `enabled=False` and `disabled_reason="production"` although no configuration condition failed. This row is a diagnostics display artifact; it is not the server's availability decision, and LLM exposure (`enabled_for_llm`) is taken from the entry's `enabled` field, not from `status`. The registry tests (`tests/shared/test_runtime_tool_registry.py`) pin the fallback only for the `active` and `inactive` statuses. The deviation is an implementation defect to be tracked as its own issue, not a contract this document approves.

Every server computes `enabled`/`disabled_reason` per tool in its own `/v1/tools` handler. See [git-mcp availability metadata](./mcp_04_05_git.md#availability-metadata) for git's precedence rules.

## Production status criteria

A criterion is a measurable condition that is either satisfied by named evidence or recorded as unmeasured with the reason, and a status claim rests on that outcome. The dimensions are the five the criteria below name; the modules that satisfy each area are recorded in [mcp_04_04_mdq.md](./mcp_04_04_mdq.md), so they are not listed twice here.

- **Integrity** — the stored rows agree with the schema contract on the connection the service opens. Satisfied by the contract module named in the per-server section.
- **Security** — path authorization is fail-closed and authentication is required for every tool. Satisfied by the contract modules named in the per-server section.
- **Observability** — health and posture report state and reason codes from the closed vocabularies. Satisfied by the contract module named in the per-server section.
- **Performance** — unmeasured: no p50, p95, or p99 threshold is agreed, so no measurement can satisfy the criterion yet.
- **Recovery** — unmeasured: mdq is not a recovery-drill domain, so no drill result exists to satisfy it.

## Status change process

A status change is decided by the contract owner. It requires a criterion that is satisfied plus the measurement that justifies it, is recorded in the per-server catalog section for the tool, and is reported as a documentation change rather than as a runtime flag. A status value does not change until the performance thresholds are agreed, because performance is one of the criteria a change must satisfy. The owner confirms the process before any tool's status changes, so this section states the process and does not approve any change.

## 4. `/v1/tools` behavioral rules

By default (`include_disabled=false`) disabled tools (`enabled=False`) are omitted from the response; pass `include_disabled=true` to receive them. Each returned tool entry carries `config_dependent`, `enabled`, and `disabled_reason` alongside its other fields — see each server's own `/v1/tools` handler (named in section 3 above) for the exact response shape.

## Field Mapping: /v1/tools ↔ RuntimeTool

`enabled` maps to `RuntimeTool.enabled_for_llm` (both indicate LLM visibility; values should match). `disabled_reason` is **not** a first-class `RuntimeTool` field: the reason a tool is disabled is determined by the source of truth (config, health status, etc.) rather than carried forward.

`config_dependent` **is** a first-class `RuntimeTool` field carrying the producer-declared value, and `diagnostics()` reads that field rather than deriving it from `status`. `capabilities` carries the capability names the entry declared, which is what makes a tool dependent on a capability.

## Exclusion Reasons and Capability Dependency

`RuntimeToolRegistry` decides exclusions once, at construction, and records the reason for each dropped tool. The reasons are `unavailable` (the server is unreachable), `disabled` (`startup_mode=none`), `posture` (the server is absent from the Security Posture gate), and `capability` (the tool depends on a capability reported `degraded` or `unavailable`). `exclusion_reason()` returns the reason for a dropped tool and `None` for a registered or unknown name.

- A capability exclusion drops only the tools that depend on the lost capability. A tool whose entry declares `capabilities` depends on those names; a tool that declares none depends on the owning server's catalog capabilities, so it is excluded when its server has a degraded capability. A server with a degraded capability that no tool depends on keeps every tool it has.
- Server-level reasons take precedence: a tool from a server already excluded for availability, disabled state, or posture keeps that reason.
- A capability-excluded tool has no `diagnostics()` row, because that method lists registered tools only. Its state is read through `exclusion_reason()`, and `/mcp status` lists the excluded tools with their reason.

## Registry Immutability and Restart Requirement

Availability is decided once at construction. Apart from `apply_policy()`, the single rebinding of the tool mapping, the registry is immutable, so a reader sees either the complete old mapping or the complete new mapping, never a mixed state. A change in tool availability therefore requires a restart; there is no live swap. `/mcp status` prints the restart-required notice when a tool was excluded for a capability.

The degraded-capability map and the posture gate reach this module as plain names and keys, because `shared` is a leaf and cannot read the Agent's posture DTOs; the decision that a capability is degraded is made from the health report upstream.

## 5. Dispatch rule

Every server rejects disabled tools at `/v1/call_tool` before reaching the dispatch table (server-side gate). The response shape is `CallToolResponse(result="Tool disabled: <reason>", is_error=True)`. `mdq` evaluates the same availability rule at call time inside its dispatch boundary, so the HTTP endpoint and the programmatic entry share one decision, and a refusal is recorded with `error_type` `tool_disabled`.

## Design decisions

For the concept distinctions (static availability vs. dynamic health, approval vs. disabled state), `/v1/tools` as the sole source of `RuntimeToolRegistry`, and reload not rediscovering tools, see [ADR-003](../10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md).

## Wiring reference

For end-to-end tracing of how `disabled_reason` flows into `/mcp status`, see also:
- `docs/22_mcp/mcp_03_02_tool-registry.md` — `RuntimeToolRegistry` module overview and discovery wiring.
- `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` — `/mcp status` (health view) and `/mcp tools` (the `RuntimeToolRegistry` diagnostics table) command reference.

## `include_disabled` and `disabled_code`

**Note:** Top-level `capabilities` (on the response body, not per-tool) is not returned by `build_tools_response()`, which returns only `schema_version` and `tools`.

All MCP servers' `list_tools()` handlers accept `include_disabled` and `disabled_code` and pass them through to `mcp_servers/server.py::build_tools_response()`. `include_disabled` is opt-in: `GET /v1/tools` omits tools with `enabled=False` unless `include_disabled=true` is passed.

`disabled_code`, when provided, is compared against each tool's `disabled_reason` string (the values in section 3); no separate machine-readable enum exists. Because disabled tools are already omitted by default, `disabled_code` is only meaningful together with `include_disabled=true`. `disabled_reason` strings are therefore effectively part of the programmatic contract for this filter. The default applies to a prerequisite state the same way as to a configuration reason: a tool excluded by the readiness derivation is not returned by `/v1/tools` unless `include_disabled=true` is passed, so a prerequisite code from section 3 is filterable only with `include_disabled=true`.

## Keywords

- mcp
- routing
- tool-registry
- runtime-tool-registry
- config_dependent
- capability dependency
- exclusion reason
