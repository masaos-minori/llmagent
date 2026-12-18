## Goal
- Use `require_vocabulary` in `update_task_status()` (`REQ-002`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the guard block of `update_task_status()` and one import; the UPDATE, `_now()`, `commit=` handling and the docstring `Raises` section stay.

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
`scripts/agent/workflow/task_ops.py`

### Procedure
1. Import the helper next to the vocabulary. 2. Replace the guard block. 3. Run the tests.

### Method
- Import `require_vocabulary` from `agent.workflow.models` next to `TASK_STATUSES` (keep that import: it is passed to the helper); replace the block by `require_vocabulary(status, "tasks.status", TASK_STATUSES)`.

### Details
- The `commit=False` recovery path is unchanged.
- Executed at HEAD, located by symbol: the guard block was at lines 118-121 before the edit, as the Plan cites, and the call is at line 118 now; the UPDATE and the `commit` branch moved up by two lines only.
- The import at line 12 is the three-name form `TASK_STATUSES, TaskRecord, require_vocabulary` in isort order; `TASK_STATUSES` is still passed to the helper so the import stays.
- The message tests at `test_workflow_status_vocabulary.py:114` (the Plan cited 115) and 188, and `test_workflow_state_store.py:130` (the Plan cited 128), pass unmodified.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow tests/db/test_create_schema.py -q`; `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The inline guard is gone and the message is produced by the helper (`REQ-002`, `REQ-005`).

## Out of Scope
- The UPDATE statement; the other writers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the inline guard with the helper call | Completed | 20261218-143347 | 20261218-143347 | Guard replaced by the helper call at line 118; import extended at line 12. |
| 2 | Run the workflow tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-143347 | 20261218-143347 | 1023 workflow+db tests pass; message tests pass unmodified; mutation check (helper skips membership) fails the four rejection tests. |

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
- **Requirement ID**: `REQ-002`, `REQ-005`
- **Source issue**: issues/20261214-135103_flowrev003_single-status-write-guard.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-203144_flowrev003_single-status-write-guard.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192137
- **Related target files**: `scripts/agent/workflow/task_ops.py`
