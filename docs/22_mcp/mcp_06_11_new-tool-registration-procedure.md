---
title: "New Tool Registration Procedure"
area: mcp
tags:
  - mcp
  - configuration
related:
  - mcp_00_document-guide.md
  - mcp_06_01_configuration-file-inventory.md
  - mcp_02_01_endpoints-and-transport.md
  - mcp_03_06_tool-runtime-availability-metadata.md
  - mcp_03_01_dispatch-and-routing.md
---

# New Tool Registration Procedure

## New Tool Registration Procedure

### /v1/tools Requirements

Before registering a new tool, ensure your MCP server responds to `/v1/tools` requests with the correct format. See [endpoints-and-transport.md](./mcp_02_01_endpoints-and-transport.md) for the complete field specification.

#### Required fields

The fields a `TOOL_LIST` entry must declare are defined once in the Tool Entry Contract of [mcp_07](./mcp_07_tool_schema_export_policy.md). A tool entry missing any of them, or failing validation, is rejected and excluded from the built `RuntimeToolRegistry`; it is never silently defaulted. Enforcement point: `shared/resource_scope.py::validate_tool_schema_v2()` via `agent/services/mcp_tool_discovery.py::McpToolDiscoveryService`. Optional fields and the `include_disabled` / `disabled_code` query parameters are specified in `mcp_03_06_tool-runtime-availability-metadata.md`.

When adding a new tool to an **existing** MCP server:

| Step | Action | Required? |
|---|---|---|
| 1 | Implement the `dispatch()` handler in the owner MCP server (`scripts/mcp_servers/<name>/server.py`) | **[Required]** |
| 2 | Expose the tool via the `/v1/tools` endpoint with a `TOOL_LIST` entry that satisfies the Tool Entry Contract, including the declared policy fields such as `agent_safety_tier` | **[Required]** — sole routing basis and LLM-facing schema source; a missing or invalid entry leaves the tool out of `RuntimeToolRegistry`, so it is not routable |
| 3 | Add the tool name to the corresponding `frozenset` in `shared/tool_constants.py` (e.g., add to `READ_TOOLS`, `WRITE_TOOLS`, or create a new `<SERVER>_TOOLS` frozenset and add it to `get_all_mcp_tool_names()`) | **[Required]** — static seed for drift detection and classification; not a routing input |
| 4 | The static `ToolRegistry` is built from these frozensets upon import — manual editing of the registry is not required | (Automatic) |

**Note**: Routing resolves only through `RuntimeToolRegistry` (built from live `/v1/tools` discovery); there is no fallback to the static `ToolRegistry` and no prefix-based routing (ADR-003).

### Verification

After registration is complete:

```bash
uv run pytest tests/shared/test_tool_constants.py tests/shared/test_route_resolver.py -v
```

**Expected results:** All routing tests pass. Restart the agent and verify that startup does not abort with a `Routing drift` or tool ownership drift finding; both are always FATAL with no toggle.

---

					

## Metadata update paths

A tool's `/v1/tools` entry (its `TOOL_LIST` entry in the owning MCP server) is the single source of tool metadata for runtime availability, DAG scheduling, and the LLM-facing schema:

- **LLM visibility and routing**: `RuntimeToolRegistry`, built by `McpToolDiscoveryService` from live `/v1/tools` discovery, is the sole routing authority.
- **DAG scheduling**: `agent/tool_runner.py::_execute_with_dag()` builds a per-call `ToolSpec` via `RuntimeToolRegistry.tool_spec_for_call()`, which reads the same entry's `is_write`, `requires_serial`, `resource_scope_kind`, and `resource_scope_keys`.

Changing the entry therefore changes both what the LLM sees and routes to and how the tool is scheduled. `config/agent.toml` carries no tool schema and no scheduling metadata.

See [dispatch-and-routing.md](./mcp_03_01_dispatch-and-routing.md#data-source-for-dag-scheduling) for details.

---

## Keywords

- configuration
