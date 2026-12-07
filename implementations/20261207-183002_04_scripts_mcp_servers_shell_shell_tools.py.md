## Goal
Publish `shell_run`'s `inputSchema` as the generated schema of its request model, so the published contract and the runtime validator come from one source (REQ-006).

## Scope
**Release unit**: generated schema source

One substitution in the tool entry: the hand-written dictionary is removed and the entry calls `build_input_schema(ShellRunRequest)`. Tool metadata fields stay in the entry.

## Assumptions
- `build_input_schema()` is the only schema transformation in the repository and removes generated `title` keys only (`scripts/mcp_servers/request_contract.py:41-49`); every other MCP tool module already uses it (`scripts/mcp_servers/file/write_tools.py:33`, `scripts/mcp_servers/github/tools_file.py:88`, `scripts/mcp_servers/cicd/cicd_tools.py:62`), so shell becomes the last follower of the shared-source rule.
- The tool-entry contract requires `inputSchema` to be a non-empty object with a `properties` object (`scripts/shared/resource_scope.py::validate_tool_schema_v2()`), and shell declares an empty `resource_scope_keys`, so the generated schema satisfies the entry contract as it stands (plan Background).
- The field descriptions come from the model, so this row depends on plan row 3 landing first; the wording it publishes is row 3's text, and the entry's own `description` stays the `TOOL_LIST` field (REQ-007).
- Baseline: `scripts/mcp_servers/shell/shell_tools.py` is 100% covered and 2476 B against the 32768 B bound (plan Tests, Historical analysis).

## Design decisions
- Only the source of the schema changes. The published properties remain the frozen shellmcp001 Plan's decision, so this row publishes content it does not decide (plan Assumptions, overlap judgment).
- Runtime tool metadata stays outside the input schema: `preview_capability="dry_run"`, `is_write`, tier, scope, `retry_policy`, `idempotency_required`, and `policy_version` remain entry fields (`scripts/mcp_servers/shell/shell_tools.py:55-68`), which is what AC-4 asserts as the absence of metadata keys inside the schema.

## Alternatives considered
- Keep the hand-written dictionary and add a parity test between it and the model: rejected, because REQ-006 names the model as the single source, and a parity test would not prevent the drift the Plan is removing.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_tools.py`
### Procedure
1. Replace the hand-written `inputSchema` dictionary (`scripts/mcp_servers/shell/shell_tools.py:23-54`) with `build_input_schema(ShellRunRequest)`.
2. Keep every other entry field unchanged, including `description`, `status`, `config_dependent`, `is_write`, `agent_safety_tier`, `side_effect_class`, `retry_policy`, `reconciliation_policy`, `idempotency_required`, `preview_capability`, `policy_version`, `requires_serial`, `resource_scope_kind`, and `resource_scope_keys` (REQ-007, AC-4).
3. Add no merge step between the entry and the schema: the schema is the model's schema, and the entry keeps its own `description` (REQ-007).

### Method
One value substitution plus the import of `build_input_schema`; no new symbol, no change to the entry shape.

### Details
- The generated schema differs in shape from the dictionary it replaces: bounds appear, optional fields appear as `anyOf` with `null`, and the model docstring becomes the root `description`, while `additionalProperties` is absent because the model is not `StrictRequestModel` (`scripts/mcp_servers/shell/shell_models.py:131`). The documentation row records the difference rather than asserting strictness (plan Risks).
- `tests/mcp_servers/test_tool_schema.py` covers the file and git tool modules only (`_SCHEM_MODULES` at `tests/mcp_servers/test_tool_schema.py:21-26`), so this Plan adds nothing to that file; the shell entry's shape is asserted by plan row 8 (Step 3a correction, 2026-12-07).

### Companion test files
N/A: plan row 8 carries its own document for `tests/mcp_servers/shell/test_shell_tool_schema.py`, so this row has no companion.

## Compatibility considerations
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` builds the shell dispatch table and tool-name set and must keep passing unchanged (AC-10), so the tool name and entry shape do not change.
- Discovery reads the same field set through `RuntimeTool`; no field is added, so `RuntimeToolRegistry` behavior is unchanged.
- `uv run python tools/generate_reference_table.py --check` reports no generator drift, and no generated aggregate document carries a tool `inputSchema` (plan Corrections, AC-9).

## Security considerations
- Bounds become enforced at the Agent boundary as soon as the schema is generated, which closes the gap where a client could see a bound the server did not state (AC-5); the enforcement point is `scripts/agent/tool_arg_validator.py:202-210`.

## Rollback considerations
N/A: revert the commit; the entry returns to the hand-written dictionary.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_tools.py`, `uv run mypy scripts/mcp_servers/shell/shell_tools.py`.
- `uv run pytest tests/mcp_servers/cicd/test_tool_server_layer_consistency.py tests/mcp_servers/test_tool_schema.py -q` (plan Validation plan).
- `uv run pytest tests/mcp_servers/shell/test_shell_tool_schema.py -q` for the equality assertion, and `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The tool entry's `inputSchema` equals `build_input_schema(ShellRunRequest)`, carries the declared bounds and required list, and contains no tool metadata key (AC-4).
- The entry still passes `validate_tool_schema_v2()` and the shell tool-name set is unchanged (AC-10).

## Out of Scope
- The descriptions themselves, which plan row 3 declares.
- The wire-boundary assertion through `/v1/tools`, which plan row 10 adds.
- The documentation statement of the schema source, which plan row 14 records.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan row 3 for the description source. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Assertions are plan rows 8 and 10; this row writes no test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Module already 100% covered. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is plan row 14. |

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
- **Requirement ID**: REQ-006, REQ-007, REQ-008
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `scripts/mcp_servers/shell/shell_tools.py`
