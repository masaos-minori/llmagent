## Goal
- Delete the duplicate engine-side filter and say the store owns the rule (`REQ-001`, `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `if row.state not in NO_AUTO_RETRY_OUTCOMES` clause and the docstring of `_build_replay_directives()`. `build_turn_control_message()` and the `NO_AUTO_RETRY_OUTCOMES` import (still used there) stay.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 (the store seam), 02 (the constructed-row test and its mutation check), 03 (retire the patched engine test while the engine filter still exists), then 04 (delete the engine-side filter); one commit. The flowrev008 procedures land first (the function deletion and the test helpers); flowrev013 and flowrev019 edit other functions of the same module afterwards.
- Step 3a re-run at HEAD: the store filter, the engine filter, the shared vocabulary and the patched engine test are as the Plan describes. Overlap judgments (Step 2): flowrev002, 007, 008, 013, 017, 019 edit other regions of the engine, the store module and the two test files; compatible, locate by content.
- Verified discrepancy carried from the Plan: an `outcome_unknown` row never satisfies the SQL clause for `interrupted`, so the reachable input for the surviving filter is a row value handed to the pure seam, not a database row.


## Design decisions
- The method builds one directive per row the store lists; its docstring states the store owns the no-auto-replay rule and keeps the note about the open audit read interface.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/workflow_engine.py`

### Procedure
1. Remove the clause. 2. Rewrite the docstring. 3. Run the engine, store and guard tests.

### Method
- Drop the trailing `if` of the list comprehension in `_build_replay_directives()`.

### Details
- `rg -n "NO_AUTO_RETRY_OUTCOMES" scripts/agent/workflow/workflow_engine.py` shows the import and the
  `build_turn_control_message()` use only.

#### Findings

- Confirmed after the clause was dropped: the file reports the import at line 20 and the `build_turn_control_message()`
  `unreplayable` selection at line 181 only, so the import stays as the procedure states.
- The docstring now states that the store owns the no-auto-replay rule and that this method builds one directive per row
  the store lists; the `NC-004` note about the open audit read interface (Plan `auditsql005`) is kept.
- Engine, store and guard tests green: `tests/agent/workflow tests/agent/test_tool_loop_guard.py -q` 339 passed
  (1 deselected), the same as the pre-change baseline, so turn-control output is unchanged; ruff clean,
  `mypy scripts/agent/workflow` clean, `tools/check_docstrings.py` OK, `tools/check_mock_patch_targets.py` no findings,
  reference check no drift.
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
- One owner of the rule remains and turn-control output is unchanged (`REQ-001`, `REQ-004`).

## Out of Scope
- `build_turn_control_message()` and its `unreplayable` selection.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the clause and rewrite the docstring | Completed | 20261218-170136 | 20261218-170136 | Trailing if deleted, docstring rewritten keeping the NC-004 note; import still used by build_turn_control_message(). |
| 2 | Run the engine, store and guard tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-170136 | 20261218-170136 | Engine, store and guard tests green at the baseline count; turn-control output unchanged. Targeted validation green as in procedure 01. |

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
- **Requirement ID**: `REQ-001`, `REQ-004`
- **Source issue**: issues/20261214-135106_flowrev006_no-retry-rule-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-204511_flowrev006_no-retry-rule-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192447
- **Related target files**: `scripts/agent/workflow/workflow_engine.py`
