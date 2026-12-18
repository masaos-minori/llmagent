## Goal
- Give the store's no-auto-replay filter a pure seam and make this module the one stated owner of the rule (`REQ-002`, `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one new private function, the return expression of `reconstruct_replay_directives()` and the docstrings of `reconstruct_replay_directives()` and `_is_no_auto_retry()`. The SQL, the derived state set and every other function stay.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 (the store seam), 02 (the constructed-row test and its mutation check), 03 (retire the patched engine test while the engine filter still exists), then 04 (delete the engine-side filter); one commit. The flowrev008 procedures land first (the function deletion and the test helpers); flowrev013 and flowrev019 edit other functions of the same module afterwards.
- Step 3a re-run at HEAD: the store filter, the engine filter, the shared vocabulary and the patched engine test are as the Plan describes. Overlap judgments (Step 2): flowrev002, 007, 008, 013, 017, 019 edit other regions of the engine, the store module and the two test files; compatible, locate by content.
- Verified discrepancy carried from the Plan: an `outcome_unknown` row never satisfies the SQL clause for `interrupted`, so the reachable input for the surviving filter is a row value handed to the pure seam, not a database row.


## Design decisions
- `_without_no_auto_retry(states)` (new) returns the rows whose state is not a no-auto-retry outcome and reads `_is_no_auto_retry`; keep the first docstring line of `reconstruct_replay_directives()` unchanged.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/tool_call_state_ops.py`

### Procedure
1. Add the function. 2. Use it in `reconstruct_replay_directives()`. 3. Rewrite the two docstrings. 4. Run the store tests.

### Method
- `def _without_no_auto_retry(states: list[ToolCallState]) -> list[ToolCallState]` (new): `return [s for s in states if not _is_no_auto_retry(s.state)]`.
- `reconstruct_replay_directives()` returns `_without_no_auto_retry(list(map(_row_to_state, rows)))`.
- Docstrings: claim ownership once (this module) and state that the engine relies on it.

### Details
- Behavior is unchanged for every reachable input.

#### Findings

- Executed in the red-first order the companion procedure prescribes: the constructed-row test was written first and
  failed with `AttributeError: module 'agent.workflow.tool_call_state_ops' has no attribute '_without_no_auto_retry'`,
  then the seam was added and the test turned green. The stated execution order (01 before 02) is the same work, only
  observed from the test side.
- The seam is placed directly after `_is_no_auto_retry`; `reconstruct_replay_directives()` returns
  `_without_no_auto_retry(list(map(_row_to_state, rows)))` and the existing pins in
  `tests/agent/workflow/test_workflow_state_store.py` pass unmodified.
- Docstrings: `reconstruct_replay_directives()` keeps its first line and claims ownership once, naming
  `_without_no_auto_retry` as the only filter and stating that the engine relies on it; `_is_no_auto_retry()` states
  that membership is read from the shared vocabulary and that `_without_no_auto_retry` is the only place the rule is
  applied to rows.
- Validation: `tests/agent/workflow tests/agent/test_tool_loop_guard.py -q` green (339 passed, 1 deselected, the same
  count as the pre-change baseline); `uv run ruff check` clean; `uv run mypy scripts/agent/workflow` clean;
  `tools/check_docstrings.py` OK; `tools/check_mock_patch_targets.py` no findings;
  `uv run python tools/generate_reference_table.py --check` no drift.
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
- The seam exists, the module is the single owner and the existing pins pass unmodified (`REQ-002`, `REQ-004`).

## Out of Scope
- The vocabulary and the DDL; the audit read interface.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the pure filter and use it | Completed | 20261218-170136 | 20261218-170136 | Seam added after _is_no_auto_retry and used by reconstruct_replay_directives(); existing pins pass unmodified. |
| 2 | Rewrite the two docstrings | Completed | 20261218-170136 | 20261218-170136 | Both docstrings rewritten: ownership claimed once at the store site, engine relies on it. |
| 3 | Run the store tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-170136 | 20261218-170136 | Targeted validation green: 339 passed (1 deselected, same as baseline), ruff, mypy, check_docstrings, check_mock_patch_targets, reference check. Full sequence run once for Batch F before commit. |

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
- **Requirement ID**: `REQ-002`, `REQ-004`
- **Source issue**: issues/20261214-135106_flowrev006_no-retry-rule-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-204511_flowrev006_no-retry-rule-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192447
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`
