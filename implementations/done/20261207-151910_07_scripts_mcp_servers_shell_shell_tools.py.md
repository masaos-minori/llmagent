## Goal
Publish the single input form in the tool schema: `argv` required, no `command` (REQ-001).

## Scope
**Release unit**: normalized input form
One module, the published contract. The endpoint test that reads the published schema is row 21, so this document has no companion.

## Assumptions
- No transformation beyond `build_input_schema()` is needed; it strips `title` keys, and `anyOf` with `null` for optional fields is accepted by `jsonschema` (recorded in `shellmcp004`'s corrections, which is the Plan that makes the schema generated). This row changes the declared fields only, not the generation path.
- `tests/mcp_servers/test_tool_schema.py` covers the file and git tool modules only (`tests/mcp_servers/test_tool_schema.py:21-26`), so it does not pin the shell entry and is not affected by this row.
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- The schema declares `argv` as the only input property and lists it in `required`, matching the request model in row 3, so the public contract and the parsed model cannot diverge (REQ-001).

## Alternatives considered
N/A: the Plan defines one input form; keeping `command` in `properties` would leave a published field the model rejects.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_tools.py`
### Procedure
1. In `TOOL_LIST` (`scripts/mcp_servers/shell/shell_tools.py:23-54`) remove `command` from `properties` and from `required`, and declare `argv` as an array of strings in `required`.
2. Keep the tool name, the description, and the annotation fields unchanged, since `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` pins the shell tool-name sets.

### Method
Field-list edit in one declaration block; the module stays a static declaration, which is what `shellmcp004` changes later.

### Details
- The dispatch payloads that send `{"command": ...}` are updated in row 21, in the same phase, because the endpoint test asserts the published shape through the real application.
- The module is a static declaration of 2,476 B; `radon cc` reports no function complexity for it, so no split or restructuring applies.
- Executed 2026-12-08: `TOOL_LIST` declares `argv` as an array of strings and `required: ["argv"]`, with no `command` property, and the tool name, description, and annotation fields are unchanged. `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` (62 tests) passes, `tools/generate_reference_table.py --check` reports no drift, and the row 21 payloads assert the shape through the real application.

## Compatibility considerations
- Callers that send `command` break at the wire boundary; this is the intended breaking change of the release unit and lands with rows 3, 5, 21, 22, 23, 24 and the shipped configuration.
- No generated aggregate document carries a tool `inputSchema` (`docs/22_mcp/mcp_01_tool_ownership_matrix.md:97` records Server, Port, Tool Count, and Tool Names only), so no generated block drifts.

## Security considerations
- The published schema is what an Agent uses to build the request; a schema that still advertises `command` would recreate the shlex path the Plan removes (REQ-001, AC-1).

## Rollback considerations
N/A: revert the commit, together with the release unit that removes the `command` field from the model and the tests.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_tools.py`, `uv run mypy scripts/mcp_servers/shell/shell_tools.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q` (row 21) and `uv run pytest tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -q`.
- `uv run python tools/generate_reference_table.py --check` for the MCP domain, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The published schema declares `argv` as the only required input and no `command` property (REQ-001, AC-1).
- The tool-name sets and the tool count are unchanged.

## Out of Scope
- Making the schema generated from the request model (`shellmcp004`, row 7 there).
- The request-model change (row 3) and the dispatch payloads (row 21).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: TOOL_LIST declares argv as the required array of strings with no command property; reference-table and layer-consistency gates pass; full suite and diff-cover pass. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; the endpoint test is row 21. Executed 2026-12-08: TOOL_LIST declares argv as the required array of strings with no command property; reference-table and layer-consistency gates pass; full suite and diff-cover pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: TOOL_LIST declares argv as the required array of strings with no command property; reference-table and layer-consistency gates pass; full suite and diff-cover pass. |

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
- **Requirement ID**: REQ-001 (argv-only public input form, published in the tool schema)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `scripts/mcp_servers/shell/shell_tools.py`
