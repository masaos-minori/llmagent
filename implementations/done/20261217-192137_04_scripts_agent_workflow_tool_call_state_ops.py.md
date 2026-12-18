## Goal
- Use `require_vocabulary` in `finalize_tool_call()` (`REQ-004`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the guard block of `finalize_tool_call()` and one import; the UPDATE, the `time.time()` stamp, `db.commit()` and the read-side fallback in `_resolved_target()` stay.

## Assumptions
- Execution preconditions: the flowrev002 procedures are executed first (`finish_attempt()` already lives in its final module shape); locate the guards by symbol. Execution order across this Plan's procedures: 01 first (the helper, with a characterization of the current messages run beforehand), then 02, 03, 04 (the three writers); one commit.
- Step 3a re-run at HEAD: the three guards and the read-side fallback are unchanged (the messages and column labels are as the Plan lists them). Overlap judgments (Step 2): the flowrev004 Plan edits another statement of the same attempt module, and the flowrev006, 008, 012 and 013 Plans edit other regions of the tool-call state module; compatible, locate by content.
- Behavior pin: the existing tests assert the message per table and the `commit=False` path; they run unmodified before and after.


## Design decisions
- Pass the same column label and the same frozenset; keep the UPDATE, the timestamp source and the commit behavior.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/tool_call_state_ops.py`

### Procedure
1. Import the helper next to the vocabulary. 2. Replace the guard block. 3. Run the tests.

### Method
- Import `require_vocabulary` next to `TOOL_CALL_STATES` (still used elsewhere); replace the block by `require_vocabulary(state, "tool_call_state.state", TOOL_CALL_STATES)`.

### Details
- `rg -n "not in TOOL_CALL_STATES" scripts/agent/workflow` still lists the read-side classifier only.
- Executed at HEAD, located by symbol: the guard block was at lines 113-116 as the Plan cites; the call is now at 113 and the UPDATE follows it.
- The read-side classifier in `_resolved_target()` is untouched and is at line 193 at execution (the Plan cites 196); `TOOL_CALL_STATES` is still used there and at 149, so the import stays.
- The tool-call message test at `test_workflow_status_vocabulary.py:144` (the Plan cited 145) and `test_workflow_state_store.py:943` (the Plan cited 929) pass unmodified.
- AC-2 confirmed at execution: the single `not in TOOL_CALL_STATES` match is the read-side fallback, and `invalid ` appears only inside `require_vocabulary()`.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow tests/db/test_create_schema.py -q`; `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The inline guard is gone and the message is produced by the helper (`REQ-004`, `REQ-005`).

## Out of Scope
- The UPDATE statement; the other writers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the inline guard with the helper call | Completed | 20261218-143347 | 20261218-143347 | Guard replaced by the helper call at line 113; import extended at line 23; read-side fallback at 193 untouched. |
| 2 | Run the workflow tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-143347 | 20261218-143347 | 1023 workflow+db tests pass; AC-2 rg confirms only the read-side membership remains. |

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
- **Requirement ID**: `REQ-004`, `REQ-005`
- **Source issue**: issues/20261214-135103_flowrev003_single-status-write-guard.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-203144_flowrev003_single-status-write-guard.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192137
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`
