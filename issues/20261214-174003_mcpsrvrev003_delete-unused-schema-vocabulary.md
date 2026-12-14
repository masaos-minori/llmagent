# Delete the unused tool-schema vocabulary in server.py and models.py

## Priority
Medium

## Summary
`TOOL_SCHEMA_V2_FIELDS` in `scripts/mcp_servers/server.py` and `McpToolProperty` in `scripts/mcp_servers/models.py` are two declarations of the per-tool schema vocabulary that nothing reads. The live contract is `TOOL_FIELD_SET_VERSION` in `scripts/shared/tool_metadata.py` enforced by `validate_tool_schema_v2()` in `scripts/shared/resource_scope.py`. Delete the two unused declarations so the vocabulary has one owner.

## Background
`scripts/mcp_servers/server.py:52-75`:

```python
# Schema version advertised in each server's /v1/tools response; ...
# See TOOL_SCHEMA_V2_FIELDS below for the separate per-tool field set.
MCP_TOOL_SCHEMA_VERSION: str = "1.0"

# Per-tool metadata field names (distinct from the envelope version above):
# every TOOL_LIST entry across all 13 producer modules must declare these fields. ...
TOOL_SCHEMA_V2_FIELDS: tuple[str, ...] = (
    "is_write", "requires_serial", "resource_scope_kind", "resource_scope_keys",
    "agent_safety_tier", "side_effect_class", "retry_policy", "reconciliation_policy",
    "idempotency_required", "preview_capability", "policy_version",
)
```

`rg -n "TOOL_SCHEMA_V2_FIELDS" scripts tests docs` returns two matches, both in `server.py`: the comment at `:54` and the definition at `:64`. Zero importers, zero test references.

`scripts/mcp_servers/models.py:278` `class McpToolProperty(TypedDict)` (`type`, `description`, `minItems`, ...). `rg -n "McpToolProperty" scripts tests docs` returns exactly one match: the class definition itself. No importer, no `__all__` entry, no docs row, no manifest entry.

The live version of the same vocabulary:
- `scripts/shared/tool_metadata.py:75` `TOOL_FIELD_SET_VERSION = "2.1"`, documented at `scripts/shared/tool_metadata.py:13` as "the single place the field-set version value is written".
- `scripts/shared/resource_scope.py:236-270` `_policy_problems()`, which enforces `side_effect_class`, `retry_policy`, `reconciliation_policy`, `preview_capability`, `agent_safety_tier` against closed sets, plus `idempotency_required` as a bool and `policy_version` equal to `TOOL_FIELD_SET_VERSION` (`:258-259`). Scope fields are checked by `_scope_keys_problems` (`:232`).
- `scripts/agent/services/mcp_tool_discovery_fetch.py:29,168-178` enforces the envelope version `MCP_TOOL_SCHEMA_VERSION` (`server.py:55`), which is live and must stay.
- `docs/22_mcp/mcp_07_tool_schema_export_policy.md:43` describes the contract exactly this way: the envelope key `schema_version` (`MCP_TOOL_SCHEMA_VERSION`), the field-set version `TOOL_FIELD_SET_VERSION` in `scripts/shared/tool_metadata.py`, and `shared/resource_scope.py::validate_tool_schema_v2()` as "the single enforcement point". That document does not mention `TOOL_SCHEMA_V2_FIELDS` or `McpToolProperty`.
(Explicit in code, Confidence: High.)

## Problem
Two unused declarations of a live vocabulary are a drift hazard rather than inert code. `TOOL_SCHEMA_V2_FIELDS` lists the eleven required field names, but the validator that actually rejects a non-compliant `TOOL_LIST` entry restates those names independently (`resource_scope.py:236-270` plus `_scope_keys_problems`). Adding or renaming a policy field therefore requires editing both lists, and the copy that nobody reads is the one a contributor is most likely to update first, because it is documented in `server.py` right next to the schema-version constant and looks authoritative - `:60-61` even asserts "every TOOL_LIST entry across all 13 producer modules must declare these fields", a rule the code never enforces through that tuple.

`McpToolProperty` has the same shape in the type layer: it is the natural place a new contributor assumes tool properties are typed, and if they annotate with it, they get a TypedDict (`type`, `description`, `minItems`) that does not match the JSON Schema fragments the servers actually emit in `inputSchema`, and nothing checks it. Both names also carry stale-version prose: `:58-59` says "Schema 2.1 (agentcfg003)" while the version value lives in `shared/tool_metadata.py`, so the comment duplicates a value that another module owns.

## Reason for Change
The repository already states the single-owner rule for this vocabulary in the document (`mcp_07:43`) and in the module docstring (`tool_metadata.py:13`). Keeping two unread declarations contradicts the documented single enforcement point and makes the field set look like it has three owners (`server.py`, `models.py`, `shared/`). This is a deletion of dead code, so the change carries no behavior risk, and it removes the misleading "must declare these fields" comment.

## Implementation Intent
- Delete `TOOL_SCHEMA_V2_FIELDS` (`server.py:56-75`, including the comment block) and reword the surviving `MCP_TOOL_SCHEMA_VERSION` comment so the pointer at `:54` names `shared/tool_metadata.TOOL_FIELD_SET_VERSION` and `shared/resource_scope.validate_tool_schema_v2()` instead of a local tuple.
- Delete `McpToolProperty` from `scripts/mcp_servers/models.py`.
- Keep `MCP_TOOL_SCHEMA_VERSION` unchanged in name, value, and location: it is imported by agent-side discovery.

## Target Files or Areas
- `scripts/mcp_servers/server.py` (`:52-75`)
- `scripts/mcp_servers/models.py` (`:278` class and its fields)

## Required Changes
- `TOOL_SCHEMA_V2_FIELDS` and `McpToolProperty` no longer exist in the repository.
- The comment above `MCP_TOOL_SCHEMA_VERSION` points at the real contract owner instead of a deleted local constant.
- The eleven field names remain documented in `docs/22_mcp/mcp_07_tool_schema_export_policy.md:43-48` and enforced in `scripts/shared/resource_scope.py`.

## Constraints
- Do not delete or move `MCP_TOOL_SCHEMA_VERSION` (`server.py:55`): `scripts/agent/services/mcp_tool_discovery_fetch.py:29` imports it and `:168-178` compares against it, and `tests/agent/services/test_mcp_tool_discovery.py:1337,1349` asserts responses carry it.
- Do not change any `TOOL_LIST` entry in the 13 producer modules (`rg -c "agent_safety_tier" scripts/mcp_servers` shows producers in `mdq/mdq_tools.py` 7, `git/git_tools.py` 10, `github/tools_file.py` 4, `github/tools_repository.py` 6, `github/tools_pull_requests.py` 6, `shell/shell_tools.py` 1, and others): this issue removes a description of the shape, not the shape.
- Do not weaken `validate_tool_schema_v2()` or `_policy_problems()`: they are the enforcement point and stay byte-for-byte unchanged.
- `models.py` is the shared response-model module for every server; confirm no `__all__` or re-export names `McpToolProperty` before deleting (`rg -n "McpToolProperty" scripts` currently returns only the class definition).
- `tools/check_docstrings_baseline.txt` has no entry for either name, so no baseline line changes; `tools/check_module_size.py` (`DEFAULT_LIMIT = 32768`) only shrinks.

## Acceptance Criteria
- `rg -n "TOOL_SCHEMA_V2_FIELDS|McpToolProperty" scripts tests docs registry` returns no match.
- `rg -n "MCP_TOOL_SCHEMA_VERSION" scripts` still matches `server.py` (definition) plus `scripts/agent/services/mcp_tool_discovery_fetch.py` (import and two comparison sites).
- `docs/22_mcp/mcp_07_tool_schema_export_policy.md` remains the only place that lists the required field names, and its `:43` pointer to `TOOL_FIELD_SET_VERSION` / `validate_tool_schema_v2()` is unchanged.
- `uv run mypy scripts`, `uv run ruff check scripts` clean, no new suppression, and `PYTHONPATH=scripts uv run lint-imports` still 10 contracts kept / 0 broken.

## Testing Expectations
- `uv run pytest tests/agent/services/test_mcp_tool_discovery.py` (the schema-version contract) and `uv run pytest tests/shared -k "resource_scope or tool_schema"` (the field-set validator).
- `uv run pytest tests/mcp_servers` to confirm no server module referenced the deleted names.
- Full `uv run pytest` at the end; no new tests are required because no behavior changes.

## Documentation Impact
`docs/22_mcp/mcp_07_tool_schema_export_policy.md` already names the surviving contract and needs no edit (`rg -n "TOOL_SCHEMA_V2_FIELDS" docs` is empty today). If any generated reference table row names `McpToolProperty` or `TOOL_SCHEMA_V2_FIELDS`, regenerate with `uv run python tools/generate_reference_table.py --manifests --type agent` and then `--check`; the current `rg` over `docs/` finds no such row, so no regeneration is expected. Run the `rules/tool-gates.md` doc gates only if a document is actually edited.

## Out of Scope
- Consolidating `MCP_TOOL_SCHEMA_VERSION` and `TOOL_FIELD_SET_VERSION` into one version value: they are two separate contract fields (envelope version versus per-entry `policy_version`) and `mcp_07:43` documents them as separate on purpose.
- Typing the `TOOL_LIST` entries with a TypedDict or model (a separate design decision; this issue only removes the one nobody uses).
- The `_FastAPIApp` protocol in the same file (`issues/20261214-174011_mcpsrvrev011_remove-fastapiapp-cast-shim.md`).
- Response-size truncation in the same file (`issues/20261214-174002_mcpsrvrev002_resolve-response-truncation.md`).

## Dependencies
- Independent, but it edits `scripts/mcp_servers/server.py:52-75`, so it should not share a commit with `mcpsrvrev002` (same file, adjacent region) or `mcpsrvrev011` (same file, `_FastAPIApp`).

## Unresolved Questions
- Needs confirmation: whether `TOOL_SCHEMA_V2_FIELDS` is reserved for a planned agent-side validation pass. Nothing imports it today, and `mcp_07:43` describes enforcement as living in `resource_scope.validate_tool_schema_v2()` (`不明` whether a consumer is planned).
- Needs confirmation: whether `McpToolProperty` is intended as public API for external tool producers. It is not exported, documented, or referenced (`不明` intended status).

## AI Implementation Instruction
Delete the two declarations, rewrite the surviving comment to point at `shared/tool_metadata.TOOL_FIELD_SET_VERSION` and `shared/resource_scope.validate_tool_schema_v2()`, and verify with the discovery and resource_scope tests. Do not touch the field names themselves.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174003
- **Related target files**: `scripts/mcp_servers/server.py`, `scripts/mcp_servers/models.py`, `scripts/shared/tool_metadata.py`, `scripts/shared/resource_scope.py`, `scripts/agent/services/mcp_tool_discovery_fetch.py`, `docs/22_mcp/mcp_07_tool_schema_export_policy.md`
