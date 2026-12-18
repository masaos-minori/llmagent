## Goal
- Use `require_vocabulary` in `finish_attempt()` (`REQ-003`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the guard block of `finish_attempt()` and one import; the UPDATE, `_now()` and `db.commit()` stay.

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
`scripts/agent/workflow/attempt_ops.py`

### Procedure
1. Import the helper next to the vocabulary. 2. Replace the guard block. 3. Run the tests.

### Method
- Import `require_vocabulary` next to `ATTEMPT_STATUSES`; replace the block by `require_vocabulary(status, "attempts.status", ATTEMPT_STATUSES)`.

### Details
- Locate by symbol: the function sits in the final module shape after the flowrev002 move.
- Executed at HEAD after the flowrev002 move, located by symbol as the Plan prescribes: the guard block was at lines 55-58 at execution (the Plan cites 54-57 at the evidence revision) and the call is at line 56 now; the UPDATE and `db.commit()` are unchanged.
- The import moved from line 14 to 15 when the three names were added (the Plan cites line 13 at the evidence revision).
- The attempts message test at `test_workflow_status_vocabulary.py:127` (the Plan cited 128) and `test_workflow_state_store.py:174` (the Plan cited 172) pass unmodified.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow tests/db/test_create_schema.py -q`; `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The inline guard is gone and the message is produced by the helper (`REQ-003`, `REQ-005`).

## Out of Scope
- The UPDATE statement; the other writers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the inline guard with the helper call | Completed | 20261218-143347 | 20261218-143347 | Guard replaced by the helper call at line 56, located by symbol after the flowrev002 move; import extended at line 15. |
| 2 | Run the workflow tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-143347 | 20261218-143347 | 1023 workflow+db tests pass; message tests pass unmodified. |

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
- **Requirement ID**: `REQ-003`, `REQ-005`
- **Source issue**: issues/20261214-135103_flowrev003_single-status-write-guard.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-203144_flowrev003_single-status-write-guard.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192137
- **Related target files**: `scripts/agent/workflow/attempt_ops.py`
