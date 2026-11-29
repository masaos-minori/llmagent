## Goal

Separate the per-file decision from the write in the refresh and index paths, so a preview call
runs discovery, authorization, and the decision and reports planned counts without mutating the
database.

## Scope
**Release unit**: preview path

- The decision functions in `scripts/mcp_servers/mdq/indexer.py` and the two write paths that
  currently decide and mutate in the same call.
- The planned-count tally for a preview run, using the existing tally shape.

## Assumptions

- The preview path reads `index_state` for the comparison, which is a read-only operation and
  does not need the mdqmcp005 transaction owner; it never opens a write transaction.
- Add and update are action labels derived from the decision (file absent from `index_state`
  versus present with a changed mtime), not new DTO statuses.
- Discovery is reused from `scripts/mcp_servers/mdq/index_scan.py` `iter_indexable_files()`, which
  holds no database access, so no change is needed there.

## Design decisions

- Decision and write become two calls with the decision as the only shared part: the write path
  calls the decision then mutates, the preview path calls the decision only. Alternative
  considered — run the writer with a rollback; rejected, a rollback is still a write transaction
  and the mdqmcp005 design makes transaction ownership explicit.
- The planned counts come from the same tally the execution path uses, so parity is a property of
  the shared decision, not of a second counting implementation.

## Alternatives considered

- A separate preview module that re-implements the scan and comparison: rejected, it would create
  a second decision source that can diverge from execution.

## Implementation
### Target file
`scripts/mcp_servers/mdq/indexer.py`

### Procedure
1. Extract the per-file decision from `_refresh_changed_file()` (line 480) into a decision
   function that returns the action label for one file from `index_state` and the file's current
   mtime, and performs no write. (Step 3b: the anchor was 491; it is 480 in the current source.)
2. Keep the write side as a separate call that runs only when the caller is executing, and have
   `_refresh_changed_file()` call the decision then the write.
3. Split `_detect_deleted_files()` (line 429): compute the planned delete set from the current
   state and the discovered files, and delete rows only in the execution branch. (Step 3b: the
   anchor was 428; it is 429 in the current source.)
4. Add the preview entry point that runs discovery, `authorize_path()`, and the decision for each
   path and fills the planned counts.

Step 3b target-file deviation (user decision, 20261129): the decision and the preview entry points
were approved as a new module, `scripts/mcp_servers/mdq/index_decision.py`, not as edits inside this
row's Plan-table target file. `indexer.py` is 24416 B against the 24576 B size gate in
`tools/check_module_size.py`, with 160 B of headroom, so adding the decision plus the preview path
to the same file would have broken the gate. `indexer.py` keeps the connection, tally, and
transaction ownership and the deletion scan call sites the test pins read.

### Method

- The decision function is the single source of the action label for both modes; the write
  functions keep their current transaction behavior from the mdqmcp005 pass.
- The preview entry point takes the same service and connection the execution path uses but does
  not commit; it must not call the writer.

### Details

- Action labels: `add` when the file is absent from `index_state`, `update` when present with a
  changed mtime, `skip` when the recorded mtime matches, `delete` when a recorded file is no
  longer discovered, `failure` for a per-file failure. `warning` is the label vocabulary's overlay
  count rather than a primary action label and not a member of the closed `FILE_OUTCOME_STATUSES`
  set: a file the parser produced a warning record for keeps the count its status names
  (`indexed` or `skipped_no_content`) and is counted again as a warning, so planned add/update
  counts stay comparable with executed counts (Step 3b correction to this bullet).
- The preview path must not acquire a dedup row: the dispatcher preview branch
  (`scripts/mcp_servers/dispatch.py`, 432-449) already skips dedup for a preview, so the mdq path
  must not create durable state on its own.
- Authorization runs in preview exactly as in execution (`scripts/mcp_servers/mdq/auth.py`
  `authorize_path()`); a denial stops the run before any decision output.
- The tests this change must keep passing (`tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`
  and `tests/mcp_servers/mdq/test_index_delete.py`) are not Plan rows, so they are not companions; they
  are regression guards run by the Validation plan.
- Test pins read through module namespaces, so the split moves three patch targets to the decision
  module while their behavior is unchanged: `monkeypatch.setattr(index_decision, "authorize_path", ...)`
  (`tests/mcp_servers/mdq/test_mdq_index_internal_failures.py`, 191) and `stored_document_snapshot`
  (`tests/mcp_servers/mdq/test_mdq_index_serialization.py`, 228 and 274). `_index_single_file`,
  `_row_count`, `_postconditions_ok`, `iter_indexable_files`, and `delete_file_from_index` stay
  patchable on `indexer` because the transaction owner, the scan, and the deletion write remain there.
- The representative sample size is `REPRESENTATIVE_PATH_LIMIT = 10`, a value the procedures do not
  name: it is chosen so the display string stays inside the display layer's 300-character ceiling.
- The planned record carries the file-level counters (the unit row 2's model names). The path-level
  counters exist on the planned tally for the shared path validation, but `PlannedOutcomeMetadata`
  has no path-level field, so a requested path that produced no file is counted at the path level
  only and is not reported in the record. User decision, 20261129.

## Compatibility considerations

- `RefreshSummary` and the executed metadata keep their meanings; the planned counts are reported
  through the new metadata model (row 2), so existing consumers of executed counters are
  unaffected.
- Cross-plan overlap: this file is also a target of mdqmcp003, mdqmcp004, and mdqmcp005; this
  document changes only the decision/write split and consumes the vocabularies those plans define.

## Security considerations

- Preview performs no mutation, so an unauthorized path cannot change indexed state; the denial
  path is the same one execution uses.

## Rollback considerations

- Revert the commit; the split is internal to the module and no persisted state depends on it.

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_mdq_dry_run.py tests/mcp_servers/mdq/test_mdq_incremental_refresh.py tests/mcp_servers/mdq/test_index_delete.py`
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- A preview run performs no write, no `index_state` change, and no row deletion, and its planned
  counts equal the executed counts under an unchanged filesystem and index state (AC-2, AC-3).

## Out of Scope

- The request model field and the metadata model: rows 2.
- The handler pass-through: row 5.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261129-165904 | Step 3b anchors corrected to 480/429; decision and preview entry points landed in the new module scripts/mcp_servers/mdq/index_decision.py per the approved row-3 target-file decision Step 3b anchors corrected to 480/429. Decision and preview entry points landed in the new module scripts/mcp_servers/mdq/index_decision.py (approved row-3 target-file decision, size gate); REPRESENTATIVE_PATH_LIMIT=10 and the file-level counter mapping recorded in Details |
| 2 | Add or update tests per Validation plan | Completed | 20261129-164740 | 20261129-173528 | New dry-run tests are row 10 Regression guard tests pass; three patch targets moved to index_decision (see Details). Dry-run tests are row 10, not yet written Row 10 created tests/mcp_servers/mdq/test_mdq_dry_run.py; the decision-only path is asserted there against a scratch store with no write transaction (16 cases pass). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-164740 | 20261129-165904 | run_validation_gates.py fast mode: Pass. mypy 648 files Success, lint-imports 6 kept, ast-grep no bare except, bandit 0 findings, check_module_size no findings, check_test_taxonomy no findings. Targeted tests: tests/mcp_servers/mdq 592 passed / 1 failed (the tier pin in test_mdq_routing.py, attributable to the same release unit's later member row 11); test_mdq_metadata_consistency.py 5 passed run_validation_gates.py fast mode Pass; mypy Success 648 files; lint-imports 6 kept; ast-grep no bare except; bandit 0 findings; check_module_size no findings; check_mock_patch_targets no findings; check_test_taxonomy no findings. Regression guard tests pass after moving three patch targets to the decision module. The tier pin failure in test_mdq_routing.py is attributable to the same release unit's member row 7, which now resolves it |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs row 16 records the contract N/A: no task-scope doc change for this file; the dry-run contract is recorded by docs row 16. |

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
- **Requirement ID**: REQ-004, REQ-005
- **Source issue**: `issues/20261119-142129_mdqmcp007_mdq-approval-dry-run.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-173835_mdqmcp007_mdq-approval-dry-run.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-043728
- **Related target files**: `scripts/mcp_servers/mdq/indexer.py`