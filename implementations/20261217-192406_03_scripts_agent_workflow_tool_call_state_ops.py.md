## Goal
- Delete the test-only `pending_tool_calls()` after its 17 test call sites are retargeted onto test-local helpers (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`).

## Scope
**Release unit**: delete-and-regenerate

- In scope: the function and its docstring only. `get_tool_call_state()`, `classify_stale_pending()`, `reconstruct_replay_directives()`, `record_tool_call()`, `finalize_tool_call()`, `_row_to_state()` and the `idx_tool_call_state_task_state` index stay.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order; the test rows are companions of document 03): 03 first with its companion tests (the helpers are added and the call sites retargeted while the function still exists, so each step stays green), then the function deletion in the same document, then 04 and 05 (one regeneration); one commit. This Plan lands first of the group that also edits the tool-call state module (flowrev006, flowrev013, flowrev019).
- Step 3a re-run at HEAD: `rg pending_tool_calls` finds the definition, 16 call sites in the state-store tests, 1 in the engine test and the two generated entries, exactly as the Plan recorded. Overlap judgments (Step 2): flowrev006, 013 and 019 edit other functions of the same module and the same two test files; compatible, locate by content. The generated files are regenerated last in the batch.


## Design decisions
- Delete the function; add no replacement production read. Each test file gets its own helper reading the task's `pending` keys oldest first through the store's connection and mapping each key with the production reader.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/tool_call_state_ops.py`

### Procedure
1. Add the helper to each companion test file and retarget the call sites (green with the function present). 2. Delete the function. 3. Run the workflow suite.

### Method
- Delete the definition and its docstring (the test-only note and the index rationale).
- Nothing else in the module changes (the flowrev006, 013 and 019 procedures edit other functions).

### Details
- `rg "pending_tool_calls" scripts` returns nothing afterwards.

### Companion test files
- `tests/agent/workflow/test_workflow_state_store.py`
  - Procedure: add the module-level helper `_pending_rows(store, task_id)` (new) that selects the task's pending idempotency keys oldest first through `store.get_connection()` and maps each through the production reader, and replace the 16 call sites in `TestToolCallStateOps`, one test at a time, keeping every assertion.
  - Validation: `uv run pytest tests/agent/workflow/test_workflow_state_store.py -q` green before and after the deletion.
- `tests/agent/workflow/test_workflow_engine.py`
  - Procedure: add an equivalent file-local helper and replace the single call in `test_fresh_pending_is_not_listed`, keeping its `== 1` assertion; do not import the helper from the other file.
  - Validation: `uv run pytest tests/agent/workflow/test_workflow_engine.py -q` green.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow -q`; `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/generate_reference_table.py --check`; `rg "pending_tool_calls" scripts tests docs registry`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The function is gone, no test passes the private store connection to it and every retargeted assertion is unchanged (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`).

## Out of Scope
- A production list-pending read; the facade; schema changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the helpers and retarget the 17 call sites in the companion tests | Pending | — | — | |
| 2 | Delete the function | Pending | — | — | |
| 3 | Run the workflow suite and the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`
- **Source issue**: issues/20261214-135108_flowrev008_delete-test-only-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-204118_flowrev008_delete-test-only-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192406
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`, `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_engine.py`