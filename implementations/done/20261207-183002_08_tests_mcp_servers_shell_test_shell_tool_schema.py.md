## Goal
Assert that `shell_run`'s published `inputSchema` equals the generated schema of its request model, including the declared bounds, required fields, and descriptions, and that tool metadata is not merged into the schema (REQ-006, REQ-008, REQ-014).

## Scope
**Release unit**: generated schema source

One new test file for the in-process contract: the tool entry compared with `build_input_schema(ShellRunRequest)`. The wire-boundary half of the same contract is plan row 10.

## Assumptions
- The equality pattern is `tests/mcp_servers/file/test_file_schema_consistency.py:118` (`tool["inputSchema"] == build_input_schema(model)`); shell has no such test today (plan Repository Evidence).
- `build_input_schema()` removes generated `title` keys only (`scripts/mcp_servers/request_contract.py:44-50`), so the expected shape is the model as declared: bounds present, optional fields as `anyOf` with `null`, no root `additionalProperties` because `ShellRunRequest` is a plain `BaseModel` (`scripts/mcp_servers/shell/shell_models.py:314`). Corrected citations, 2026-12-09.
- **Step 3a correction (2026-12-09)**: this file does not exist yet, so it is still a new-file creation. `tests/mcp_servers/shell` holds 12 test modules today and none asserts `shell_run`'s schema content, so the equality assertion is still missing. The `required` list the test asserts is `["argv"]`; `command` no longer exists (`shell_models.py:322`).
- The descriptions asserted are the ones plan row 3 declares on the model, so this file cannot pass before row 3 lands.
- The tool entry itself must still pass `scripts/shared/resource_scope.py::validate_tool_schema_v2()`, which requires a non-empty `inputSchema` object with a `properties` object; shell declares an empty `resource_scope_keys`, so no key mapping is asserted here (plan Background).
- `tests/mcp_servers/test_tool_schema.py` covers the file and git modules only (`_SCHEM_MODULES` at `tests/mcp_servers/test_tool_schema.py:21-26`), so this Plan adds nothing to that file and the shell entry's shape is asserted here (Step 3a correction, 2026-12-07).
- `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70`), so a marker is only checked for citation; this file carries `pytestmark = pytest.mark.contract` with the source issue named in the module docstring, as `tests/mcp_servers/shell/test_shell_mcp_service.py:56` does. Corrected citation, 2026-12-09.
- Baseline: `uv run pytest tests/mcp_servers/shell -q` = 147 passed (plan Tests). New cases add to that count. Re-baselined 2026-12-09: 262 passed; 286 with this file's 7 cases and plan row 7's 5.

## Design decisions
- Assert the schema as a whole against the generated value, not field by field against a hand-written expectation, so any description or bound added outside the model fails the test (plan Contract-drift risk).
- Assert bounds and the required list as present in the generated schema, because that is the difference the Plan removes: the hand-written dictionary omitted `minimum` and `maximum` (`scripts/mcp_servers/shell/shell_tools.py:21-54`). Corrected citation, 2026-12-09.
- Assert the absence of tool metadata keys inside the schema (`preview_capability`, `is_write`, `agent_safety_tier`, `side_effect_class`, `retry_policy`, `idempotency_required`, `policy_version`), which is what AC-4 states as a negative condition.
- Do not assert `additionalProperties: false`: the model is not the strict base, and the plan records that as a decision, not a defect (UNK-04, plan Risk).

## Alternatives considered
- Extend `tests/mcp_servers/test_tool_schema.py`'s parametrization with the shell module: rejected, because that file is a verified consumer in this Plan and no row targets it; adding shell there would change another plan's baseline count (AC-10).
- Assert the schema through the HTTP route instead: rejected for this file, because the wire-boundary assertion is plan row 10 and the in-process equality is what pins the source of the contract.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_tool_schema.py` (new at plan time; created 2026-12-09 by this procedure)
### Procedure
1. Compare the `shell_run` entry in `scripts/mcp_servers/shell/shell_tools.py` `TOOL_LIST` with `build_input_schema(ShellRunRequest)` (REQ-006, AC-4).
2. Assert the numeric bounds appear in the generated schema for `timeout_sec` (1..3600) and `max_output_kb` (1..65536), and that the `required` list matches the model (REQ-008, AC-4).
3. Assert the per-field descriptions are the model's `Field(description=...)` text for `timeout_sec`, `cwd`, `env`, and `max_output_kb`, and that the entry's own `description` stays the tool-level field (REQ-007, AC-4).
4. Assert no tool metadata key appears inside the schema, while the entry keeps those fields outside it (REQ-007, AC-4).
5. Assert the entry still passes `validate_tool_schema_v2()` with the generated schema present (AC-4).
6. Name the requirement ID in each case so the requirement-to-test mapping is readable from the file.

### Method
One new contract test module over the tool entry and the shared schema transformation; no new fixture, no HTTP boundary, no generator dependency.

### Details
- The assertion compares the schema root description as the model docstring, which is the plan's recorded decision, so the test names the source rather than the text (UNK-04). Applied 2026-12-09: the comparison is against `inspect.cleandoc(ShellRunRequest.__doc__)`, because `build_input_schema()` writes the cleaned docstring, and the case also asserts the entry's own `description` differs from it, which is the tool-level field the plan keeps outside the schema.
- Optional fields are asserted through the generated shape, not through a plain `type`, so the `anyOf` with `null` form is the expected one (plan Corrections).
- Applied 2026-12-09: the entry is read as `dict[str, Any]` through `getattr(shell_tools, "TOOL_LIST")`, because `TOOL_LIST` is `list[McpTool]` (a TypedDict at `scripts/mcp_servers/models.py:250`) while `validate_tool_schema_v2()` takes `dict[str, Any]`; reading `TOOL_LIST[0]` directly reports `no-any-return` under `warn_return_any` (`pyproject.toml:131`). The area is not taxonomy-classified (`tools/check_test_taxonomy.py:66-70`), so the marker is checked only as a citation, and the file carries `pytestmark = pytest.mark.contract` with the source issue in the module docstring.
- Post-implementation positions, 2026-12-09: `TestPublishedSchemaSource` at `tests/mcp_servers/shell/test_shell_tool_schema.py:64`; the seven cases are at `:67` (generated-schema equality), `:71` (bounds), `:82` (required list), `:86` (descriptions), `:95` (generated optional shape), `:103` (no metadata key inside the schema), `:109` (shared entry validator). The metadata key set is at `:28` and the entry, schema, and properties reads at `:42-44`.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row's path is named by plan rows 3 and 4 in their own Related Tests cells, so each of those rows carries its own document and this row carries no companion.

## Compatibility considerations
- `tests/mcp_servers/test_tool_schema.py`, `tests/mcp_servers/file/test_file_schema_consistency.py`, and `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` must keep passing unchanged (AC-10); this file adds assertions, it does not modify them.
- The file depends on plan rows 3 and 4 landing in plan order, because the descriptions and the generated source it compares are created there (plan Release units).

## Security considerations
- Bounds visible in the published schema are the bounds the Agent boundary enforces, so this file is the guard against a contract a client can read but the server does not state (AC-5 is asserted by plan row 11).

## Rollback considerations
N/A: delete the new test file; it has no production caller.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_tool_schema.py`, `uv run mypy tests/mcp_servers/shell/test_shell_tool_schema.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_tool_schema.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline, re-baselined 2026-12-09 to 262 passed (plan Validation plan).
- `uv run pytest tests/mcp_servers/test_tool_schema.py tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -q` for the unchanged consumers.
- `uv run python tools/check_test_taxonomy.py`; `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The `shell_run` entry's `inputSchema` equals `build_input_schema(ShellRunRequest)` with the declared bounds, required list, and descriptions, and no tool metadata key appears inside the schema (AC-4).

## Out of Scope
- The wire-boundary assertion through `GET /v1/tools`, which plan row 10 adds.
- The enforcement of bounds at the Agent boundary, which plan row 11 asserts.
- The descriptions themselves, which plan row 3 declares on the model.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-184400 | 20261209-184400 | New test file; depends on plan rows 3 and 4. Applied 2026-12-09. File: tests/mcp_servers/shell/test_shell_tool_schema.py (new, 7 cases), on the model's generated schema; rows 3 and 4 landed first. |
| 2 | Add or update tests per Validation plan | Completed | 20261209-184400 | 20261209-184400 | This row is the test row. 7 passed; tests/mcp_servers/shell 286 passed against the 262 baseline. Unchanged consumers tests/mcp_servers/test_tool_schema.py and tests/mcp_servers/cicd/test_tool_server_layer_consistency.py = 70 passed (AC-10). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-184400 | 20261209-195000 | No coverage obligation on the test module itself. ruff check/format, mypy, check_test_taxonomy, check_docstrings, check_module_size, check_workitem_structure, detect_stale_references, run_validation_gates pass. Coverage and the full-suite run are pending at end of batch (AC-11). Full-suite run at end of batch (2026-12-09): 18663 passed, 4 skipped, 0 failed with the plan marker filter; diff-cover 95 percent against the 90 threshold. The first run reported one failure in tests, and no target file of this batch is affected: the failing case tests/agent/test_agent_session.py TestSessionIdConcurrency test_concurrent_starts_all_persisted passes in isolation and on rerun, so it is a flaky parallel-execution failure unrelated to this batch. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is plan row 14. |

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
- **Requirement ID**: REQ-006, REQ-008, REQ-014
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `tests/mcp_servers/shell/test_shell_tool_schema.py`
