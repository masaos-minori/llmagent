# Implementation Procedure — scripts/mcp_servers/mdq/indexer.py

## Goal

Make the mdq indexer entry points the single owner of the connection and transaction for one
file operation, write `index_state` inside that transaction after the postcondition check, and
record state during forced refresh (REQ-001, REQ-002, REQ-004, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001, REQ-002, REQ-004, REQ-006. Acceptance criteria: AC-1, AC-2.

## Assumptions
- Full form: this row moves transaction ownership across the writer and delete helpers and adds a
  postcondition check that every write path depends on.
- Plan default for UNK-01: one transaction covers a single file only; directory deletion keeps the
  current structured partial success (`_delete_stale_entries()`, line 402). Confirm with the owner
  before widening it.
  (Corrected 20261129: the function is at lines 401-426; the per-file commit this row adds is at
  422.)
- Plan default for UNK-02: the existing indexer entry points own the connection; no new repository
  module is created.
- The canonical key string is the one `scripts/mcp_servers/mdq/indexer.py` already builds (line 507),
  so the state write and the exact-key delete use the same value.
  (Corrected 20261129: the incremental key is built at 499 in `_refresh_changed_file()`; forced mode
  derives the same pair at 161 in `_index_single_file()`.)
- The `chunks_ad` trigger fires inside the same transaction as the `chunks` statements, so the FTS5
  effect needs no separate handling.
- Overlap: `scripts/mcp_servers/mdq/indexer.py` is also targeted by plan 007 (`plans/20261127-173835_mdqmcp007_mdq-approval-dry-run.md`); compatible ordering overlap, this Plan executes first.
- `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` is this row's companion.

## Design decisions
- One owner per file operation: the entry point opens the connection, begins the transaction, runs
  the statement executors, checks postconditions, then commits.
- The postcondition check runs before the commit, so a failed operation never records state and
  never commits partial rows.
- Forced refresh records `index_state` for each file it indexes, using the same key and value form as
  incremental mode, so a forced run followed by an incremental run does not re-index.

## Alternatives considered
- Keep the writer's own transaction and make the state write part of it: rejected by the Plan,
  because the state write and the row writes currently sit on two connections.

## Implementation
### Target file
`scripts/mcp_servers/mdq/indexer.py`

### Procedure
- In `_index_single_file()` (lines 80-115): open the connection, begin the transaction, call
  `write_document_chunks()` as a statement executor, write `index_state`, check postconditions, then
  commit; keep `_rollback_quietly()` on the failure branch.
  (Corrected 20261129: the function is at 112-224; the state insert is at 204-207, the
  postcondition check at 208, the commit at 214, the rollback branch at 209-217.)
- Move the state insert and commit that are currently separate from the write (lines 364-368) into the
  same transaction.
  (Corrected 20261129: the cited lines were the separate commit in `_refresh_changed_file()`, now
  480-532 with no commit of its own; the state row is written by the transaction owner.)
- In `_reindex_forced()` (lines 317-333): record `index_state` for each indexable file it processes.
  (Corrected 20261129: the function is at 445-463 and passes `record_state=True` to the transaction
  owner at 459 and 460.)

### Method
- Postconditions are the row counts for the document, its chunks, the FTS5 rows, and the state row;
  the check is a small helper that keeps radon grade A.
  (Verified 20261129: `_postconditions_ok()` at 80-109, reading each count through `_row_count()` at
  75-77 so the counts are `int` rather than `Any` for mypy.)
- A failed postcondition check rolls back and reports failure to the caller, so the per-file outcome
  stays distinguishable (the boundary mdqmcp003's per-file DTO consumes).

### Details
- The connection is opened once per file operation and closed in the existing `finally` block
  (line 114); no connection is shared across files.
  (Corrected 20261129: the `finally` block is at 221-222.)
- Module-size deviation (owner decision, 20261129): the row's implementation put `indexer.py` at
  28222 B, past the 24576 B gate, so the counting nodes were split into
  `scripts/mcp_servers/mdq/index_counters.py` — `RefreshSummary`, `_PathTally`,
  `_tally_file_outcome()`, `_tally_path_level()`, `_tally_path_level_from_status()`,
  `_all_files_failed()`, `_all_files_failed_error()` — which is not in the Plan's target-file table.
  The counters read no database and write nothing; `indexer.py` re-imports them, so the test reads
  through `indexer._PathTally` are unchanged. `indexer.py` is 24416 B after the split.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`
  - Procedure: move the transaction-shape pin in `test_successful_write_brackets_its_row_statements`
    (lines 821-839) from the helper to the caller, and add the forced-then-incremental state case for
    REQ-004; keep the `_rollback_quietly` tests in
    `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` (methods at lines 793 and 654).
    (Corrected 20261129: the plan's lines 821-839 and 793/654 do not resolve to those tests.
    In the test module the transaction-shape pin is `TestCallerOwnsTheTransactionShape`
    (`tests/mcp_servers/mdq/test_mdq_incremental_refresh.py:921-955`, method 929), the added REQ-004
    case is `TestForcedRefreshRecordsState` (`tests/mcp_servers/mdq/test_mdq_incremental_refresh.py:958-987`),
    and the `_rollback_quietly` tests are methods at
    `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py:900` and 913 in
    `TestIndexSingleFileWriteFailure` (`tests/mcp_servers/mdq/test_mdq_incremental_refresh.py:864-918`).
    The transaction-shape test asserts the postcondition reads come before the commit,
    which is the REQ-006 side of the pin.)
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` — forced refresh
    leaves correct incremental state (AC-2).

## Compatibility considerations
- Call sites of `write_document_chunks()` are only this file (line 110), so the signature change is
  internal to the mdq module.
  (Corrected 20261129: the call site is at 202.)
- `_index_lock` serialization behavior is unchanged; the serialization test (this Plan's row 8) runs
  against the single caller-owned transaction.

## Security considerations
- N/A: transaction ownership only; path allowlist checks stay in the existing entry points.

## Rollback considerations
- N/A: revert the commit. This row and rows 1 and 2 must roll back together, since the statement
  executors only work under a caller that commits.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_incremental_refresh.py tests/mcp_servers/mdq/test_mdq_index_state_consistency.py tests/mcp_servers/mdq/test_mdq_transaction_atomicity.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.
- `uv run python tools/check_module_size.py` — `indexer.py` is under the gate after the split, and the
  new `index_counters.py` is well under it.

## Completion criteria
- One file operation commits once, `index_state` is written only after the postcondition check, and a
  forced refresh records state for the files it indexes (AC-1, AC-2).

## Out of Scope
- Directory-level transactions (UNK-01); the writer and delete helper bodies (rows 1, 2); the retry
  classification (rows 4, 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-083424 | 20261129-083424 | Citations verified against current source before implementing (see Procedure/Method/Details corrections). Counting nodes were split to scripts/mcp_servers/mdq/index_counters.py under an owner decision because the implementation put indexer.py at 28222 B, past the 24576 B gate; indexer.py is 24416 B after the split. |
| 2 | Add or update tests per Validation plan | Completed | 20261129-083424 | 20261129-083424 | Companion `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` Test classification (templates/execution-status.md has no section for it, so it is recorded here): new behavior - REQ-001 transaction shape moved from the helper to the caller, REQ-004 forced-mode state, REQ-006 commit after the postcondition check. Companion module carries the REQ citation; check_test_taxonomy reports no finding. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-100813 | 20261129-100813 | Fast gates pass (module size, docstrings, taxonomy, mock targets, ruff); mypy clean, lint-imports kept. Targeted tests 174 passed. The intermediate red recorded at seq 01 (80 failures in 15 files, baseline 142 passed) is resolved by this row's caller-owned transaction: those files run 245 passed. End of batch 20261129: run_validation_gates.py --full pass; full suite 16468 passed, 4 skipped; diff-cover 95% (gate 90%), the missing lines are the tally branches in `scripts/mcp_servers/mdq/index_counters.py` and the count-mismatch returns in `scripts/mcp_servers/mdq/indexer.py`. check_procedure_pass.py: pass for this document. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | `docs/22_mcp/mcp_04_04_mdq.md` (row 13) N/A: docs task-scope mapping handled by the plan's doc procedure (row 13, docs/22_mcp/mcp_04_04_mdq.md). |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-004, REQ-006
- **Source issue**: `issues/20261119-142127_mdqmcp005_mdq-transaction-atomicity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-171503_mdqmcp005_mdq-transaction-atomicity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-002340
- **Related target files**: `scripts/mcp_servers/mdq/indexer.py`, `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`
- **Note on target files**: the module-size split created one additional file. It is recorded in Implementation > Details and not in the Related target files field, because that field is checked against `### Target file` plus `### Companion test files`.