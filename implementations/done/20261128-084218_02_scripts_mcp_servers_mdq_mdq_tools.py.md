## Goal

Make each MDQ tool entry publish the schema generated from its request model, declare the store scope without path-derived keys, and stop advertising `with_neighbors` (`REQ-001` one source for the request contract, `REQ-002` stable store identity, `REQ-005` remove an unimplemented field).

## Scope
**Release unit**: N/A: not part of a release unit

- The 7 hand-written `inputSchema` blocks (lines 17, 85, 119, 155, 188, 225, 243 at HEAD `4f968131a`; the Step 3 citations 184, 217, 235 are drift from the evidence revision `4504b4fd6b2a`) are replaced by calls to the shared generator.
- `resource_scope_keys` for `index_paths` (183 at HEAD; citation 179 is drift) and `refresh_index` (220 at HEAD; citation 212 is drift) becomes an empty mapping.
- The `get_chunk` entry's description loses the `with_neighbors` sentence; the property itself disappears with the generated schema.

## Assumptions

- `RuntimeTool.resource_scope_keys` is a required mapping field (`scripts/shared/runtime_tool.py:92`), so "declares no keys" is written as `{}` rather than by omitting the key; `scripts/shared/resource_scope.py::_scope_keys_problems()` accepts an empty mapping, so `validate_tool_schema_v2()` keeps passing. Verified at HEAD: `validate_tool_schema_v2()` reports no problem for `resource_scope_keys = {}`, and the 7 entries pass.
- The tool count is unchanged (7 entries), so `tests/mcp_servers/mdq/test_mdq_routing.py` (which compares tool names at lines 165 and 241; the citation 209 is drift) and `docs/22_mcp/mcp_01_tool_ownership_matrix.md:95` are unaffected.
- `is_write`, `requires_serial: True` (181, 218 at HEAD; citations 177, 210 are drift), `side_effect_class`, and the other registry fields stay as they are; the guardrail test pins the write flags.
- The read tools keep `resource_scope_kind: ""` (79, 113, 149, 237, 288 at HEAD; citations 229 and 280 are drift): reads stay outside the conflict graph.
- The generated schema keeps the same advertised values because the bounds live as model constraints in row 01; this row does not restate them. Verified at HEAD against `config/mdq_mcp_server.toml`: 100 (`limit`, `max_results_limit`), 100000, 10000, 500, 200, 500, 6 are still published by the generated schemas.
- Two shapes differ from the retired blocks and are not value changes: `mode` publishes `{"const": "bm25"}` because the model declares a single-value `Literal`, and a constrained optional field publishes as `anyOf [constrained branch, {"type": "null"}]` because the field is optional with a default. `tests/mcp_servers/mdq/test_mdq_tool_schema.py` (row 06) reads the generated form. The generated schema also carries the model's `description` (its class docstring) at the schema root, which the hand-written blocks did not, and no `title` keys because the generator strips them.
- No test or docs file pins the retired `get_chunk` wording: `grep -rn "adjacent heading" docs/ tests/` returns nothing, so the description change is a one-line wording change.

## Design decisions

- Call `build_input_schema()` (`scripts/mcp_servers/request_contract.py:44`) per entry instead of writing the schema inline, so the published schema and the enforced model cannot drift.
- Keep the entry descriptions as they are except for the removed field, so LLM-visible wording stays reviewable as a one-line change.

## Alternatives considered

- Keep the hand-written blocks and add a drift test: rejected, `REQ-001` requires one source, and a test cannot fix a schema that is authored twice.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_tools.py`

### Procedure
1. Replace each `inputSchema` block with `build_input_schema(<request model>)` for that tool's model.
2. Set `resource_scope_keys` to `{}` for `index_paths` and `refresh_index`; keep `resource_scope_kind: "mdq_store"`.
3. Remove the `with_neighbors` wording from the `get_chunk` description.

### Method

- `TOOL_LIST` entries stay plain dicts with the same keys; only the `inputSchema` value changes from a literal to a generator call, so the registry path (`scripts/shared/runtime_tool_registry.py`) reads the entry unchanged.
- The generator strips presentation `title` keys, so the published schema is the model's validation-only shape; the values asserted by `tests/mcp_servers/mdq/test_mdq_tool_schema.py` come from the model's `Field` constraints.

### Details

- Model-to-tool mapping: `SearchDocsRequest`, `GetChunkRequest`, `OutlineRequest`, `IndexPathsRequest`, `RefreshIndexRequest`, `StatsRequest`, `GrepDocsRequest` (`scripts/mcp_servers/mdq/mdq_models.py`).
- The entry for `stats` currently publishes an empty properties object (line 225 at HEAD; citation 217 is drift); after the change it is `build_input_schema(StatsRequest)`, which publishes the model's fields (empty properties, since `StatsRequest` has none, plus `additionalProperties: false`).
- The `get_chunk` entry's description did not name `with_neighbors`; it advertised the field through the clause "with optional adjacent heading context", which is the wording removed here.

## Compatibility considerations

- Optional fields now render as `anyOf` in the published schema instead of a hand-written `type`; `tests/mcp_servers/mdq/test_mdq_tool_schema.py` (row 06) is updated to read the generated schema, and `tests/mcp_servers/mdq/test_mdq_tool_layer_consistency.py` (row 07) compares entry schemas with the generated ones.
- Clients that send `with_neighbors` start failing validation, which is the intended contract change (`REQ-005`).

## Security considerations

- Path authorization (`allowed_dirs`, `authorize_path()`) is not changed by this row; declaring no scope keys only changes the scope string the scheduler sees, not access control.

## Rollback considerations

- N/A: revert the commit; no persisted state depends on the entry shape.

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_mdq_tool_layer_consistency.py tests/mcp_servers/mdq/test_mdq_tool_schema.py`
- `uv run ruff check scripts/mcp_servers/mdq/mdq_tools.py && uv run mypy scripts/mcp_servers/mdq/mdq_tools.py`
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- Each entry's `inputSchema` is the model's generated schema (`AC-2`).
- The two write entries declare `mdq_store` with no keys, so the resolved scope does not depend on argument order or duplication (`AC-3`).
- `with_neighbors` is absent from the generated schema and the description (`REQ-005`).

## Out of Scope

- The scope-resolution rule itself (`scripts/shared/resource_scope.py`, row 05).
- Model field constraints (`scripts/mcp_servers/mdq/mdq_models.py`, row 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-194359 | 20261129-194924 | Plan Phase 2 and Phase 3 Verified at HEAD: the model-to-tool mapping and the field-constraint values are unchanged by this row; only the schema source and the two write scope-key declarations changed. get_chunk's advertised wording was the clause 'with optional adjacent heading context', not a literal with_neighbors sentence. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261130-073844 | Assertions live in rows 06, 07 No test change belongs to this row: the schema assertions are row 06's and the entry-vs-model guardrail is row 07's. Per-cycle Step 5 test gate is N/A in Batch mode (plan batch). Follow-up finding at batch end (owner decision 2026-11-30): removing the path-kind key makes approval path-escalation unreachable for the two write tools, because agent/tool_policy.py::_resolve_path_keys() reads only declared path-kind keys (REQ-008). tests/agent/test_tool_approval_risk.py::test_mdq_write_on_protected_in_jail_path_escalates_to_high was renamed to test_mdq_write_tools_without_declared_path_key_are_not_escalated and now asserts medium. Two docs that stated the old behavior were updated outside the plan target table: docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md:91 (tool list now names the tools that declare a path key) and docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md:87 (escalation qualified by declared path-kind key). The force special case is unaffected: test_forced_refresh_escalates_to_high still passes. End-of-batch run: full suite 16764 passed, 4 skipped, no failures (224s); diff-cover 94% against master, above the 90 gate. Uncovered diff lines: scripts/mcp_servers/mdq/mdq_server.py 231-232,236,266-267 (validation-error branch, outline handler body), recorded in the Final Report. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-194924 | 20261130-073844 | ruff format --check, ruff check, mypy pass for this file. Targeted run tests/mcp_servers/mdq (4087 passed / 10 failed): the 7 failures in test_mdq_tool_schema.py read the retired hand-written shape (enum instead of const, maximum inside the anyOf branch) and are row 06's assertions; the other 3 are rows 03, 08, 09 known-reds. Recorded per the owner decision 2026-11-29. End-of-batch run: full suite 16764 passed, 4 skipped, no failures (224s); diff-cover 94% against master, above the 90 gate. Uncovered diff lines: scripts/mcp_servers/mdq/mdq_server.py 231-232,236,266-267 (validation-error branch, outline handler body), recorded in the Final Report. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Row 14 states the contract in the mdq doc Docs edit is row 14's target; no docs/ or tools/ file changed by this row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001 (one source for the request contract), REQ-002 (stable store scope identity), REQ-005 (remove `with_neighbors`)
- **Source issue**: `issues/20261119-142130_mdqmcp008_mdq-schema-scope-consistency.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-184702_mdqmcp008_mdq-schema-scope-consistency.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-084218
- **Related target files**: `scripts/mcp_servers/mdq/mdq_tools.py`