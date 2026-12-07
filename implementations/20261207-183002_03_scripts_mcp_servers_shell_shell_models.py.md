## Goal
Put the field descriptions on `ShellRunRequest` so the request model is the single source of the published `shell_run` contract (REQ-006, REQ-007, REQ-008).

## Scope
**Release unit**: generated schema source

Four `Field(description=...)` additions on an existing model. Bounds, defaults, and field sets are not changed.

## Assumptions
- The descriptions exist only in the hand-written schema today (`scripts/mcp_servers/shell/shell_tools.py:26-52`); `command` and `argv` already carry model descriptions, while `timeout_sec`, `cwd`, `env`, and `max_output_kb` have none (`scripts/mcp_servers/shell/shell_models.py:144-147`).
- `build_input_schema()` carries a description only when the model declares one and removes generated `title` keys only (`scripts/mcp_servers/request_contract.py:41-49`), so a description added here is the only way it can appear in the published schema.
- The model is a plain `BaseModel`, not `StrictRequestModel` (`scripts/mcp_servers/shell/shell_models.py:131`), so the generated schema emits no root `additionalProperties` and emits the model docstring as the root `description`; that is recorded as a decision, not a defect (plan Corrections, UNK-04).
- Bounds stay on the model as validation keywords: `ge=1, le=3600` (`scripts/mcp_servers/shell/shell_models.py:144`) and `ge=1, le=65536` (`scripts/mcp_servers/shell/shell_models.py:147`), which is what the Agent boundary reads (`scripts/agent/tool_arg_validator.py:202-210`).
- The extra-field behavior of this model is owned by the frozen shellmcp001 Plan; this row does not change it (plan Out-of-Scope, Risks).
- Baseline: `scripts/mcp_servers/shell/shell_models.py` is 100% covered and 6759 B against the 32768 B bound (plan Tests, Historical analysis).

## Design decisions
- Descriptions are declared per field on the model, and the tool-level `description` remains the `TOOL_LIST` entry; the two are not merged, because they serve different consumers (REQ-007, plan Assumptions).
- The wording moves from the hand-written dictionary to the model without rephrasing the contract, so the published text for a field is unchanged in meaning while its source changes.

## Alternatives considered
- Keep the descriptions in the tool entry and merge them into the schema at generation time: rejected, because REQ-007 keeps runtime tool metadata outside the input schema, and merging would make the entry a second source of the contract.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_models.py`
### Procedure
1. Add `Field(description=...)` to `timeout_sec`, `cwd`, `env`, and `max_output_kb` (`scripts/mcp_servers/shell/shell_models.py:144-147`) with the wording the hand-written schema states today (REQ-007).
2. Keep `ge` and `le` on the same fields, so the bounds remain the model's validation keywords and reach the published schema unchanged (REQ-008, AC-4).
3. Do not change the class base, the defaults, or the field set, and do not add a root description on the model: the docstring at `scripts/mcp_servers/shell/shell_models.py:131` is the generated root `description` (plan Assumptions).

### Method
Four additive `Field` arguments in one class; no behavior change and no new symbol.

### Details
- `tools/TOOL_DESCRIPTIONS.md` needs no row: no tool is added (plan Predictable fallout).
- Optional fields keep the `anyOf` with `null` shape the model already declares, which `jsonschema` accepts (plan Corrections).

### Companion test files
N/A: plan row 8 carries its own document for `tests/mcp_servers/shell/test_shell_tool_schema.py`, so this row has no companion.

## Compatibility considerations
- The published schema gains per-field descriptions, bounds, and `anyOf` nulls, so a client that compares schema text can see a change (plan Risk); the equality and endpoint tests are the guard.
- `tests/mcp_servers/file/test_file_schema_consistency.py` keeps the shared-source rule true for the file tools and is unaffected by this row.
- The row is additive on a file shared with the frozen shellmcp001 and shellmcp002 Plans, which own the input form and the result record; the Step 8b judgment records it as compatible (plan Assumptions).

## Security considerations
- No new security surface beyond what the Plan records. The description text must not name a secret-bearing key; `env` keeps the neutral wording the existing schema states (plan Risk, UNK-03).

## Rollback considerations
N/A: revert the commit; the four description arguments are the whole change.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_models.py`, `uv run mypy scripts/mcp_servers/shell/shell_models.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_tool_schema.py -q` (plan Validation plan), then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Each field that had no description carries one, the bounds are unchanged, and the generated schema equals the tool entry with those descriptions present (AC-4, AC-5).

## Out of Scope
- The published schema source change (plan row 4).
- The tool-entry field set and the `description` entry field (plan row 4).
- Extra-field strictness, which the frozen shellmcp001 Plan owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Additive on a file shared with plans shellmcp001 and shellmcp002. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Assertions are plan row 8; this row writes no test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Module already 100% covered. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is plan rows 13 and 14. |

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
- **Related target files**: `scripts/mcp_servers/shell/shell_models.py`
