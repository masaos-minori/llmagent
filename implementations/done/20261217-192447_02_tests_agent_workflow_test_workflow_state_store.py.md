## Goal
- Pin the surviving filter with a constructed `outcome_unknown` row (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one new test next to the shared-constant gate test and one docstring sentence on that neighbour. The existing pins stay untouched.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 (the store seam), 02 (the constructed-row test and its mutation check), 03 (retire the patched engine test while the engine filter still exists), then 04 (delete the engine-side filter); one commit. The flowrev008 procedures land first (the function deletion and the test helpers); flowrev013 and flowrev019 edit other functions of the same module afterwards.
- Step 3a re-run at HEAD: the store filter, the engine filter, the shared vocabulary and the patched engine test are as the Plan describes. Overlap judgments (Step 2): flowrev002, 007, 008, 013, 017, 019 edit other regions of the engine, the store module and the two test files; compatible, locate by content.
- Verified discrepancy carried from the Plan: an `outcome_unknown` row never satisfies the SQL clause for `interrupted`, so the reachable input for the surviving filter is a row value handed to the pure seam, not a database row.


## Design decisions
- Build two `ToolCallState` rows (`outcome_unknown` and `interrupted`, both with `retry_class` `retryable`) and assert the filter drops the first and keeps the second; no vocabulary is patched.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/agent/workflow/test_workflow_state_store.py`

### Procedure
1. Add the test (red until document 01 exists). 2. Add the docstring sentence. 3. Run the mutation check.

### Method
- The test calls `tool_call_state_ops._without_no_auto_retry([...])`; the neighbour's docstring says the SQL clause alone already excludes such a row, so the pure-function test is the one that exercises the filter.
- Mutation check recorded as evidence: make the filter an identity function and the new test fails; revert.

### Details
- Fill `ToolCallState` fields by copying the construction used in neighbouring tests of the file.

#### Findings

- `test_filter_drops_a_constructed_no_auto_retry_row` added at the end of `TestToolCallStateOps`, immediately after
  `test_no_auto_retry_gate_is_read_from_the_shared_constant`, and the neighbour's docstring gained the sentence that the
  SQL clause alone already excludes an `outcome_unknown` row, so the constructed-row test is the one that exercises the
  filter.
- The file has no existing direct `ToolCallState(...)` construction to copy, so the rows are constructed through
  `tool_call_state_ops.ToolCallState` with the module import the file already has; no new import was added. The test
  takes no fixture because the seam is pure.
- Red-first: the test failed with `AttributeError` before document 01's seam existed, and passed after it.
- Mutation check recorded as evidence: with the filter body replaced by `return list(states)` the new test failed
  (`Left contains one more item: ToolCallState(...state='outcome_unknown'...)`); the mutation was reverted and the test
  is green again at HEAD.
- Validation: `tests/agent/workflow tests/agent/test_tool_loop_guard.py -q` green (339 passed, 1 deselected, same as the
  pre-change baseline); ruff clean; `mypy scripts/agent/workflow` clean; `tools/check_docstrings.py` OK;
  `tools/check_mock_patch_targets.py` no findings; reference check reports no drift.
- Batch F full validation sequence (`uv run python tools/run_validation_gates.py --full --base origin/master`): every
  gate passes, including the filtered full pytest run, `diff-cover` at 100% on the 10 changed `scripts/` lines,
  `pre-commit`, `check_workitem_structure.py --archived-status`, `check_docs_structure.py` link reachability, and
  `generate_reference_table.py --check` with no drift.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow tests/agent/test_tool_loop_guard.py -q`; `uv run ruff check`; `uv run mypy scripts/agent/workflow`; `uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The new test passes and fails under the identity mutation (`REQ-003`).

## Out of Scope
- Other tests of the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the constructed-row test and the docstring sentence | Completed | 20261218-170136 | 20261218-170136 | Test added next to the gate test plus the neighbour docstring sentence; red first (AttributeError) before the seam existed. |
| 2 | Run the mutation check and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-170136 | 20261218-170136 | Mutation check: identity filter makes the test fail, reverted, test green. Targeted validation green as in procedure 01. |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261214-135106_flowrev006_no-retry-rule-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-204511_flowrev006_no-retry-rule-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192447
- **Related target files**: `tests/agent/workflow/test_workflow_state_store.py`
