---
title: "MCP Tool Schema Export Policy"
area: mcp
tags:
  - mcp
  - tool-schema
  - export-policy
related:
  - mcp_00_document-guide.md
  - mcp_03_02_tool-registry.md
---
# MCP Tool Schema Export Policy

## Standard Export Name: `TOOL_LIST`

All MCP server tool schema modules (`scripts/mcp_servers/<dir>/<prefix>_tools.py`, or the server module when it declares the list itself) must export the standard tool list as `TOOL_LIST`. The path placeholders follow the naming rule in [mcp_06_12_new-mcp-server-addition-checklist.md](mcp_06_12_new-mcp-server-addition-checklist.md).

Related: [mcp_03_02_tool-registry.md](mcp_03_02_tool-registry.md) — describes the ownership and routing roles of `ToolRegistry` (different from the schema export role described in this document).

### Rationale

- `TOOL_LIST` is a prefix-less public name, clearly indicating it is the primary export.
- GitHub MCP already uses `TOOL_LIST` as its standard name (see `scripts/mcp_servers/github/github_server.py`, which combines the `tools_*.py` modules).

### Verification

`tests/mcp_servers/test_mcp_tool_schema_exports.py` mechanically verifies that every active MCP tool schema module exports `TOOL_LIST` as a non-empty list of dictionaries with a `"name"` key. `tests/mcp_servers/test_input_schema_source.py` scans the `*_tools.py` and `tools_*.py` modules and `shell_server.py` statically and fails an `inputSchema` that is not built through `build_input_schema()`. Per-server service tests, where present, are `tests/mcp_servers/<dir>/test_<name>_mcp_service.py`.

### Design Constraints

- Every `TOOL_LIST` entry satisfies the Tool Entry Contract below; discovery excludes a tool that does not (`agent/services/mcp_tool_discovery.py`).
- Each server assigns its `TOOL_LIST` to the `mcp_tools` attribute of its `MCPServer` subclass. `MCPServer.list_tools()` is an introspection helper with no production call site: each server's `/v1/tools` route annotates its own `TOOL_LIST` and returns it through `build_tools_response()`, and startup discovery reads those HTTP responses.
- LLM tool schemas (description, inputSchema) originate from each server's `TOOL_LIST`, not from `shared/tool_registry.py`; the `description` and `input_schema` fields of `ToolDefinition` there are reserved and unset.
- The shared-source rule applies to every server, shell included: each builds `inputSchema` from its request model through `build_input_schema()` (`scripts/mcp_servers/request_contract.py:44-52`), which removes generated `title` keys only and passes every validation keyword the model declares through unchanged. `tests/mcp_servers/file/test_file_schema_consistency.py` Group 1 is what keeps the rule true for the file tools. For File tools the same request model is also the validator for direct `POST /v1/call_tool` calls: a rejected call returns the handler-level error result (`is_error: true`, HTTP 200, `Validation error: {e}`); see `mcp_03_01_dispatch-and-routing.md` for the ordering.
- The bounds and the required list a model declares are what the published schema carries, so the contract a client reads is the contract the model enforces at the wire and at the Agent boundary (`agent/tool_arg_validator.py`).
- A request model that is not the strict base publishes a schema that reflects the model as declared, including the absence of `additionalProperties: false`. `ShellRunRequest` is such a model (`scripts/mcp_servers/shell/shell_models.py:445`), so its schema carries the bounds and required list it declares and no strictness it does not declare. Whether an extra field is accepted is decided by the request-model contract, not by this paragraph.
- No generated aggregate document carries a tool `inputSchema`, so the schema statement lives in source Markdown only and `tools/generate_reference_table.py --check` reports no drift.

## Tool Entry Contract

This section is the canonical definition of what a `TOOL_LIST` entry declares; other chapters reference it and do not restate the field list.

A server's `/v1/tools` response carries a `tools` list and the envelope key `schema_version` (`MCP_TOOL_SCHEMA_VERSION` in `scripts/mcp_servers/server.py`); discovery rejects a body that has no `schema_version` or a different value. Each entry of `tools` is validated against the tool field-set contract, whose version is `TOOL_FIELD_SET_VERSION` in `scripts/shared/tool_metadata.py` and which each entry echoes in `policy_version`. `shared/resource_scope.py::validate_tool_schema_v2()` is the single enforcement point, called by discovery: an entry that fails validation is excluded from `RuntimeToolRegistry`, and no value is defaulted or coerced.

| Group | Fields | Rule |
|---|---|---|
| Identity and schema | `name`, `inputSchema` | Required. `inputSchema` is a non-empty object with a `properties` object; the key `input_schema` is not accepted |
| Scheduling and scope | `is_write`, `requires_serial`, `resource_scope_kind`, `resource_scope_keys` | Required. `is_write` and `requires_serial` are booleans; `resource_scope_kind` is a known kind; `resource_scope_keys` maps each key to a known key kind, and every key exists in `inputSchema.properties`. Empty scope values are valid. An entry that carries the singular `resource_scope` key is rejected |
| Declared policy | `agent_safety_tier`, `side_effect_class`, `retry_policy`, `reconciliation_policy`, `idempotency_required`, `preview_capability`, `policy_version` | Required. Each vocabulary field takes a value from the closed sets in `shared/tool_metadata.py` (the tier from the known safety tiers); `idempotency_required` is a boolean; `policy_version` equals `TOOL_FIELD_SET_VERSION` |
| Optional | `description`, `status`, `enabled`, `disabled_reason`, `capabilities`, `config_dependent` | Validated only when present; the availability fields are defined in [mcp_03_06](mcp_03_06_tool-runtime-availability-metadata.md) |
| Injected | `server_key` | Added by `build_tools_response()` |

The declared policy fields are carried to `RuntimeTool` unchanged, and the Agent reads them there ([ADR-003](../10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md)); no configuration map supplies them.

## Keywords

- mcp
- tool-schema
- export
- policy
