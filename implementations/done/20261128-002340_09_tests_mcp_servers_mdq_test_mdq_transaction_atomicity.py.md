# Implementation Procedure — tests/mcp_servers/mdq/test_mdq_transaction_atomicity.py

## Goal

Create the fault-injection suite that proves a failed file operation leaves no partial state and that
postconditions are checked before success (REQ-001, REQ-002, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001, REQ-002, REQ-006. Acceptance criteria: AC-1, AC-4.

## Assumptions
- Full form: this is a new file and the only proof of the atomicity contract, so the injection points
  have to be defined here.
- The file does not exist; `tests/mcp_servers/mdq/` holds 35 test files and none injects a failure
  inside a transaction (`side_effect` appears only in `test_db_schema.py`, `test_mdq_config.py`,
  `test_mdq_config_error_degradation.py`, `test_mdq_error_taxonomy.py`,
  `test_mdq_exception_handlers.py`, at schema-creation or handler boundaries, not mid-transaction).
- This row gets its own document although it is named in `Related Tests` by rows 1 and 3, because a
  companion may be named by exactly one row (`SKILL.md` companion rule).
- Phase 1 runs before any behavior change: the first tests characterize partial state on the current
  code, then the same assertions are flipped after rows 1 and 3 land.
  (Deviation 20261129: the batch executes in the Plan's `seq` order, so rows 1 and 3 landed before this
  row and Phase 1 could not characterize the pre-change code. The file asserts the intended behavior;
  all four tests are new behavior rather than characterization.)

## Design decisions
- Inject at three points: the commit, the `chunks_ad` trigger, and the `index_state` write, so each
  boundary that could leave partial rows is covered independently.
  (Applied 20261129: `chunks_ad` fires on DELETE, which the per-file write path does not execute, so the
  trigger boundary is covered at the statement that fires the FTS5 sync trigger on the write path,
  `INSERT INTO chunks` (`chunks_ad`, `chunks_ai`, `chunks_au` in `scripts/mcp_servers/mdq/db_schema.py`
  lines 76-95). The three points are the commit, the chunk insert, and the `index_state` write.)
- Assert observable row counts for `documents`, `chunks`, the FTS5 table, and `index_state` rather
  than the transaction state, so the proof does not depend on which module commits.

## Alternatives considered
- Inject only at the commit: rejected, because a trigger or state-write failure can leave rows behind
  even when the commit path is clean.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_transaction_atomicity.py` (new)

### Procedure
- New file with the shared fixture pattern used by the other mdq tests (`tmp_path` service fixture).
- Characterization tests first: show that the current code leaves partial state when the commit, the
  trigger, or the state write fails.
- After rows 1 and 3 land, the same cases assert zero rows in all four stores and no success reported.

### Method
- Failure is injected through `monkeypatch` on the connection's execute path at the named statement,
  and the postcondition helper is asserted to run before the commit by recording statement order.
  (Applied 20261129 as `_InjectedConnection` (39-71): `service._get_db_connection` is patched to return a
  wrapper that records each statement and raises `sqlite3.OperationalError` at one named statement, so the
  failure happens while the transaction is open. The postcondition test records the statement order through
  the wrapper and makes the real `_postconditions_ok()` fail by returning 0 for the chunk count.)

### Details
- One test per injection point plus one that a failed postcondition check prevents the state write.
  (Applied 20261129: `test_commit_failure_leaves_no_partial_rows` (122),
  `test_trigger_path_failure_leaves_no_partial_rows` (133), and
  `test_state_write_failure_leaves_no_partial_rows` (145) in
  `TestInjectedFailureLeavesNoPartialState` (100-155), plus
  `test_failed_check_prevents_the_state_row_from_committing` (161) in
  `TestPostconditionCheckRunsBeforeSuccessIsReported` (157-212). The state row is written before the check
  runs, so what a failed check prevents is that row committing, which is what the test name says.)

## Compatibility considerations
- `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py` pins the transaction shape through a
  recording connection; that pin moves with rows 1 and 3 (row 7's companion document).

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: delete the new file (single file, no confirmation needed).

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_transaction_atomicity.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- A failed file operation leaves no partial state at all three injection points, and postconditions
  are checked before success is reported (AC-1, AC-4).

## Out of Scope
- The exact-key delete cases (row 10); the transaction ownership implementation (rows 1, 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-100316 | 20261129-100316 | New file created (1-212). Phase 1 characterization could not run because rows 1 and 3 landed earlier in the batch's seq order (see Blocker Log); the trigger boundary is covered at the chunk INSERT, because chunks_ad fires on DELETE while the per-file write path fires chunks_ai (`scripts/mcp_servers/mdq/db_schema.py` 76-95). Injection is through _InjectedConnection (39-71) with service._get_db_connection patched; the postcondition case (161-212) makes the real check fail by returning 0 for the chunk count and records statement order through the wrapper, so the order checked is state write, reads, ROLLBACK with no COMMIT. Row-count assertions read through _row_counts (73) on a separate connection. |
| 2 | Add or update tests per Validation plan | Completed | 20261129-085615 | 20261129-085615 | This row is the test change Test classification (templates/execution-status.md has no section for it, so it is recorded here): new behavior for all four tests, since Phase 1 characterization was not possible. check_test_taxonomy reports no finding. The row-count assertions use a separate connection, so they do not depend on which module owns the transaction. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-100316 | 20261129-100316 | Fast gates pass (module size, mock patch targets, docstrings, taxonomy, ruff). Targeted run: 4 passed. End of batch 20261129: run_validation_gates.py --full pass; full suite 16468 passed, 4 skipped; diff-cover 95% (gate 90%). check_procedure_pass.py reports new_target_exists for this document, which is the post-execution state of a Create row: the target file was created by this procedure and the frozen plan row keeps the Create responsibility. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | `docs/22_mcp/mcp_04_04_mdq.md` (row 13) N/A: docs task-scope mapping handled by the plan's doc procedure (row 13, docs/22_mcp/mcp_04_04_mdq.md). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Phase 1 as written (characterize partial state on the current code first) could not run: rows 1 and 3 landed earlier in the batch's `seq` order. Recorded as a deviation; the file asserts intended behavior. | Yes | 20261129 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
|  | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001, REQ-002, REQ-006
- **Source issue**: `issues/20261119-142127_mdqmcp005_mdq-transaction-atomicity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-171503_mdqmcp005_mdq-transaction-atomicity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-002340
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_transaction_atomicity.py`