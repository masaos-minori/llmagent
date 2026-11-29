# Implementation Procedure — scripts/mcp_servers/mdq/index_write.py

## Goal

Make the writer a statement executor on a connection it does not own, so one file operation
commits once under its caller (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001, REQ-002, REQ-006. Acceptance criterion: AC-1.

## Assumptions
- Full form: this row changes the writer's transaction contract, which every call site depends on.
- The caller that owns the transaction is `scripts/mcp_servers/mdq/indexer.py` (this Plan's row 3);
  this document does not define its commit point.
- The writer already propagates `sqlite3.Error`; the failure handling is the caller's
  (`indexer.py` lines 226-231), so no error handling is added here. Verified 20261129: the caller
  rolls back and returns a `failed` outcome, so a failed write is no longer counted as indexed —
  the remaining gap is the postcondition check, not the swallowing.
- The insert column list is the shape plan 004 defines: `source_content_hash` (new), the renamed
  fingerprint, and the chunk truncation fields. That plan executes first per the dependency bullet, so
  this row changes only transaction ownership, not the columns.
- `tests/mcp_servers/mdq/test_mdq_transaction_atomicity.py` is this row's companion test but keeps
  its own document because two rows name it in `Related Tests`.

## Design decisions
- The writer executes statements and returns; it never begins or commits a transaction. The single
  commit is the caller's, after the postcondition check.
- Failure stays an exception: the caller must be able to distinguish a failed operation from a
  successful one, so the writer does not log-and-return.

## Alternatives considered
- Keep the writer's own transaction and make the `index_state` write part of it: rejected by the
  Plan, because the state write and the row writes sit on two connections, so a failure between
  them still leaves partial state.

## Implementation
### Target file
`scripts/mcp_servers/mdq/index_write.py`

### Procedure
- Remove `conn.execute("BEGIN IMMEDIATE")` (line 83) and `conn.execute("COMMIT")` (line 146).
  (Corrected 20261129: the plan cites lines 71 and 123; current source has them at 83 and 146.)
- Keep the statement sequence unchanged: delete the old chunks, upsert the document, insert the
  chunks.

### Method
- The caller's transaction is already open when the writer runs, so the statements join it without
  an explicit begin; the caller commits after the postcondition check.

### Details
- The docstring must state that the caller owns the transaction and the commit, since the current
  docstring says the writer runs a `BEGIN IMMEDIATE` transaction.

## Compatibility considerations
- Every call site is `scripts/mcp_servers/mdq/indexer.py` (line 225), a row of this Plan; no other
  caller exists. Verified 20261129: the other readers are `tests/mcp_servers/mdq/test_mdq_foreign_keys.py`
  (line 61, already commits itself after the call) and
  `tests/mcp_servers/mdq/test_mdq_content_hash_semantics.py` (line 128, which asserts a raise before any
  statement runs), so neither depends on the writer owning the transaction.
- `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` pins the transaction shape through a
  recording connection; that pin moves with the change (this Plan's row 7).

## Security considerations
- N/A: transaction ownership only; no path or permission handling changes.

## Rollback considerations
- N/A: revert the commit; a writer without its own transaction only works with the caller that
  commits, so rollback is together with this Plan's row 3.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_transaction_atomicity.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- The writer contains no `BEGIN IMMEDIATE` or `COMMIT`, and a failed operation leaves no partial
  state (AC-1).

## Out of Scope
- The caller's transaction ownership and postcondition check (row 3); the persisted columns (plan
  004); the retry classification (rows 4, 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-074316 | 20261129-074316 | Completed 20261129: `BEGIN IMMEDIATE` (was at 83) and `COMMIT` (was at 146) removed; the docstring records the caller-owned transaction and the postcondition check before the commit. Citations corrected as recorded in Procedure: the plan's 71 and 123 are 83 and 146 in the pre-change file. No except clause catches `sqlite3.Error` in this file. |
| 2 | Add or update tests per Validation plan | Completed | 20261129-100316 | 20261129-100316 | No test change in this row: the companion test file has its own document (row 9, executed at seq 09). The pins the helper-commit removal broke (80 failures in 15 files, baseline 142 passed) were resolved by the caller-owned transaction at seq 03 (245 passed). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-100316 | 20261129-100316 | uv run python tools/run_validation_gates.py: all changed-file gates Pass 20261129. Full suite deferred to the end-of-batch run (plan batch). Fast gates pass 20261129. End of batch 20261129: run_validation_gates.py --full pass; full suite 16468 passed, 4 skipped; diff-cover 95% (gate 90%). check_procedure_pass.py 20261128-002340: pass for this document. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | `docs/22_mcp/mcp_04_04_mdq.md` (row 13) N/A: docs task-scope mapping handled by the plan's doc procedure (seq 13, docs/22_mcp/mcp_04_04_mdq.md). |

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
- **Requirement ID**: REQ-001 (caller-owned transaction), REQ-002 (one transaction per file), REQ-006 (postconditions before success)
- **Source issue**: `issues/20261119-142127_mdqmcp005_mdq-transaction-atomicity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-171503_mdqmcp005_mdq-transaction-atomicity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-002340
- **Related target files**: `scripts/mcp_servers/mdq/index_write.py`