## Goal
Put the field descriptions on `ShellRunRequest` so the request model is the single source of the published `shell_run` contract (REQ-006, REQ-007, REQ-008).

## Scope
**Release unit**: generated schema source

Four `Field(description=...)` additions on an existing model, plus the plan-record fields plan row 1 returns and the effective-limits record plan row 2 returns. Bounds, defaults, and field sets are not changed.

**Amendment (Scope class, owner-approved 2026-12-09)**: the plan record cannot be declared in plan row 1's file, because `shell_service_static_helpers.py` already imports `shell_models.py` (`:39`) and cannot be imported back without an import cycle. `NormalizedExecutionPlan` already exists here (`:336-351`), so this row extends it with the three fields plan row 1 needs (environment key names, effective limits, sandbox backend) and declares the effective-limits record. The plan's `Implementation Target Files` row 3 Change Responsibility is amended to carry this, and the approval is recorded there.

## Assumptions
- The descriptions exist only in the hand-written schema today (`scripts/mcp_servers/shell/shell_tools.py:21-54`); `argv` and `dry_run` already carry model descriptions, while `timeout_sec`, `cwd`, `env`, and `max_output_kb` have none (`scripts/mcp_servers/shell/shell_models.py:326-329`). Corrected 2026-12-09: `command` is no longer a model field — it was removed by the frozen shellmcp001 Plan, so `argv` is the only input form (`shell_models.py:322`) and the required list is `["argv"]`.
- `build_input_schema()` carries a description only when the model declares one and removes generated `title` keys only (`scripts/mcp_servers/request_contract.py:44-50`), so a description added here is the only way it can appear in the published schema.
- The model is a plain `BaseModel`, not `StrictRequestModel` (`scripts/mcp_servers/shell/shell_models.py:314`), so the generated schema emits no root `additionalProperties` and emits the model docstring as the root `description`; that is recorded as a decision, not a defect (plan Corrections, UNK-04).
- Bounds stay on the model as validation keywords: `ge=1, le=3600` (`scripts/mcp_servers/shell/shell_models.py:326`) and `ge=1, le=65536` (`scripts/mcp_servers/shell/shell_models.py:329`), which is what the Agent boundary reads (`scripts/agent/tool_arg_validator.py:199-210`).
- The extra-field behavior of this model is owned by the frozen shellmcp001 Plan; this row does not change it (plan Out-of-Scope, Risks).
- Baseline: `scripts/mcp_servers/shell/shell_models.py` is 100% covered and 6759 B against the 32768 B bound (plan Tests, Historical analysis). Re-baselined 2026-12-09: 96% covered (missing 92, 98, 102, 107, 112, 116) and 17451 B against the 32768 B bound.

## Design decisions
- Descriptions are declared per field on the model, and the tool-level `description` remains the `TOOL_LIST` entry; the two are not merged, because they serve different consumers (REQ-007, plan Assumptions).
- The wording moves from the hand-written dictionary to the model without rephrasing the contract, so the published text for a field is unchanged in meaning while its source changes.

## Alternatives considered
- Keep the descriptions in the tool entry and merge them into the schema at generation time: rejected, because REQ-007 keeps runtime tool metadata outside the input schema, and merging would make the entry a second source of the contract.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_models.py`
### Procedure
1. Add `Field(description=...)` to `timeout_sec`, `cwd`, `env`, and `max_output_kb` (`scripts/mcp_servers/shell/shell_models.py:326-329`) with the wording the hand-written schema states today (REQ-007).
2. Keep `ge` and `le` on the same fields, so the bounds remain the model's validation keywords and reach the published schema unchanged (REQ-008, AC-4).
3. Do not change the class base, the defaults, or the field set, and do not add a root description on the model: the docstring at `scripts/mcp_servers/shell/shell_models.py:314-320` is the generated root `description` (plan Assumptions).
4. Extend `NormalizedExecutionPlan` (`scripts/mcp_servers/shell/shell_models.py:336-351`) with the environment key names, effective limits, and sandbox backend fields plan row 1 needs, and declare the effective-limits frozen record plan row 2 returns (amendment, approved 2026-12-09). Add no description to these fields: they are not request fields, so they do not enter the published schema.

### Method
Four additive `Field` arguments in one class, plus the record fields on the plan record and one new frozen record declaration (`EffectiveLimits` (new), new) required by the 2026-12-09 amendment; no behavior change beyond the added fields. `EffectiveLimits` (new) is a new symbol and must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Details
- `tools/TOOL_DESCRIPTIONS.md` needs no row: no tool is added (plan Predictable fallout).
- Optional fields keep the `anyOf` with `null` shape the model already declares, which `jsonschema` accepts (plan Corrections).
- Moving the contract block here required one import change in `scripts/mcp_servers/shell/shell_server.py` (line 34 as cited, out of scope for this row and not covered by any other row of the frozen plan). Recorded as work item WI-20261209-03-A per the user decision of 2026-12-09, because `tools/amend_plan.py` refuses an archived Plan; the import change is implemented in this batch and tracked by that row.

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
- `uv run pytest tests/mcp_servers/shell/test_shell_tool_schema.py -q` (plan Validation plan), then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline, re-baselined 2026-12-09 to 262 passed.
- `uv run lint-imports`: the plan record lives in `shell_models.py` under the amendment, so `shell_execution_plan.py` keeps importing models from here; the `agent-mcp-config-models` contract must stay kept.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-162029 | 20261209-181339 | Additive on a file shared with plans shellmcp001 and shellmcp002. Scope-class amendment approved 2026-12-09: this row also declares the plan-record fields and `EffectiveLimits` (new). Applied 2026-12-09. Files: scripts/mcp_servers/shell/shell_models.py (Field descriptions, contract block moved in, EffectiveLimits new, plan-record fields added), scripts/mcp_servers/shell/shell_server.py (import moved to the shell_models block; Work Item WI-20261209-03-A). |
| 2 | Add or update tests per Validation plan | N/A | — | — | Assertions are plan row 8; this row writes no test. No test change by this row; assertions are plan row 8. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261209-195000 | Module already 100% covered. ruff check/format, mypy, check_docstrings, check_module_size, generate_reference_table --check, run_validation_gates pass. Full-suite run pending at end of batch. Full-suite run at end of batch (2026-12-09): 18663 passed, 4 skipped, 0 failed with the plan marker filter; diff-cover 95 percent against the 90 threshold. The first run reported one failure in tests, and no target file of this batch is affected: the failing case tests/agent/test_agent_session.py TestSessionIdConcurrency test_concurrent_starts_all_persisted passes in isolation and on rerun, so it is a flaky parallel-execution failure unrelated to this batch. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is plan rows 13 and 14. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| WI-20261209-03-A | 1 | Follow-up: out-of-scope fallout | Open | unassigned | 2026-12-09 |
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
