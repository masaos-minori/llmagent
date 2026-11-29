# Implementation Procedure — tests/mcp_servers/mdq/test_mdq_index_serialization.py

## Goal

Run the serialization proof against the single caller-owned transaction and add the case that a
mid-operation failure in one call leaves no partial state for the other (REQ-001, AC-1).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001. Acceptance criterion: AC-1.

## Assumptions
- Full form: this row changes what the tests observe, not only fixture data, and it is the only
  coverage of the concurrency boundary.
- This row gets its own document because no other row names it in `Related Tests`, so it is not a
  companion under `SKILL.md`'s companion rule.
- The existing proof records start and end only inside the section protected by `_index_lock`
  (`test_concurrent_refresh_calls_are_serialized`, line 46); that mechanism is kept, not rewritten.
  (Corrected 20261129: the citation resolves to the pre-change file. After this row the three locks are
  at 49, 87 and 121, and the added case is `test_failed_first_call_leaves_no_partial_state_for_the_second_call`
  at 213-290.)

## Design decisions
- Keep the three serialization tests as behavior locks and add one failure case; the tests assert the
  observable order and row counts, not the internal commit call.

## Alternatives considered
- Move the failure case into `tests/mcp_servers/mdq/test_mdq_transaction_atomicity.py` instead:
  rejected, because the point here is what a second concurrent call observes, which only this file's
  fixtures can produce.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_index_serialization.py`

### Procedure
- Keep `test_concurrent_refresh_calls_are_serialized` (line 46),
  `test_concurrent_index_paths_calls_are_serialized` (line 84), and
  `test_index_paths_and_refresh_index_are_serialized` (line 118) passing against the caller-owned
  transaction.
  (Verified 20261129: all three pass unchanged; the citations are the pre-change positions, 49, 87 and
  121 after this row added the new case and its import lines.)
- Add one test that fails the first call inside its transaction and asserts the second call sees the
  pre-operation state (no partial document, chunk, FTS5, or `index_state` rows).
  (Applied 20261129 as `test_failed_first_call_leaves_no_partial_state_for_the_second_call`, 213-290:
  the failure is injected at the postcondition check, so the first call's rows are still uncommitted
  when it fails; the second call's view is read through a separate connection at its first pre-write
  read, and it indexes the file instead of reporting it unchanged. The first call's failure is what the
  service boundary reports for an all-failed run, `MdqServiceError` with
  "Indexing failed: 1 of 1 discovered files failed", so the test asserts that too.)

### Method
- The failure is injected through the existing monkeypatch pattern in this file; the assertion is on
  row counts read through a separate connection, so it does not depend on the transaction internals.

### Details
- `test_is_indexing_warning_visible_during_active_index` (line 177) is unaffected and stays as is.
  (Verified 20261129: unchanged; it sits at 293 after this row.)

## Compatibility considerations
- This file is also targeted by plans 008 and 010; compatible ordering overlap, this Plan executes
  first.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_index_serialization.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- The three serialization tests pass against the caller-owned transaction and the new failure case
  shows no partial state (AC-1).

## Out of Scope
- The transaction ownership change itself (row 3); the fault-injection suite (row 9).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-084701 | 20261129-084701 | Applied as test_failed_first_call_leaves_no_partial_state_for_the_second_call (214-290). Two deviations from the procedure wording: the first call's all-failed run surfaces as MdqServiceError at the service boundary, so the test asserts that message as the structured failure; and row counts alone cannot separate a leaked partial row from the second call's own row (same doc_id), so the second call's pre-operation view is captured at its first pre-write read (stored_document_snapshot) and read through a separate connection. |
| 2 | Add or update tests per Validation plan | Completed | 20261129-084701 | 20261129-084701 | This row is the test change Test classification (templates/execution-status.md has no section for it, so it is recorded here): new behavior - the failure-isolation case. The three serialization locks are characterization and pass unchanged against the caller-owned transaction. check_test_taxonomy reports no finding (tests/mcp_servers is not a classified area). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-100316 | 20261129-100316 | Fast gates pass (module size, mock patch targets, docstrings, taxonomy, ruff). Targeted run: 5 passed, and 5 passed again with -p no:randomly, so the concurrency case is not order-dependent. End of batch 20261129: run_validation_gates.py --full pass; full suite 16468 passed, 4 skipped; diff-cover 95% (gate 90%). check_procedure_pass.py: pass for this document. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: docs task-scope mapping handled by the plan's doc procedure (row 13, `docs/22_mcp/mcp_04_04_mdq.md`). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
|  | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001
- **Source issue**: `issues/20261119-142127_mdqmcp005_mdq-transaction-atomicity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-171503_mdqmcp005_mdq-transaction-atomicity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-002340
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_index_serialization.py`