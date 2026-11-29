# Implementation Procedure — tests/mcp_servers/mdq/test_mdq_index_state_consistency.py

## Goal

Create the coverage that filenames sharing a prefix or containing `LIKE` wildcards resolve to one
exact `index_state` key, and that a forced refresh followed by an incremental refresh leaves correct
state (REQ-003, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-003, REQ-004. Acceptance criterion: AC-2.

## Assumptions
- Full form: this is a new file and the only coverage of key identity, so the cases have to be defined
  here.
- The file does not exist; the only shared-prefix coverage today is the characterization test in
  `tests/mcp_servers/mdq/test_index_delete.py` (`TestIndexStateWildcardMatchIsCharacterizedAsIs`,
  lines 181-206), which pins the current over-match.
  (Corrected 20261129: that class no longer exists — row 2 landed earlier in the batch and flipped the
  characterization, so the delete-side coverage is now `TestIndexStateUsesTheExactCanonicalKey` (185-245)
  with `test_deleting_a_file_leaves_a_longer_shared_prefix_key` (190),
  `test_percent_in_a_path_is_not_a_wildcard` (210), and
  `test_underscore_in_a_path_is_not_a_single_character_wildcard` (227). This file is the state-side
  coverage of the same boundary.)
- This row gets its own document because no other row names it in `Related Tests`.
- The key form under test is the canonical `mtime:{path}` string produced by
  `scripts/mcp_servers/mdq/indexer.py` (line 507); no key-format change is introduced.
  (Corrected 20261129: the key is built at `indexer.py:499` in `_index_single_file` and compared at 161 in
  `refresh_paths`.)

## Design decisions
- Test the delete boundary through the helper with an exact key, so the cases prove identity rather
  than pattern escaping.
- Keep the wildcard characters as data (`a.md%`, `a.md_bak`) so a future change back to a pattern
  match fails here.
  (Applied 20261129 with indexable names instead: only `.md` files reach `index_state`
  (`scripts/mcp_servers/mdq/indexer.py` 307), so a name like `a.md.bak` or `a.md%` produces no state row and
  the case would be vacuous. The wildcard characters are kept in the part of the filename that is indexed:
  `a%.md` and `a_b.md`.)

## Alternatives considered
- Extend `tests/mcp_servers/mdq/test_index_delete.py` instead of creating a new file: rejected,
  because that file is the characterization companion of row 2 and the state-consistency cases span
  the forced-refresh path as well, which is row 3's boundary.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_index_state_consistency.py` (new)

### Procedure
- New file with the shared `tmp_path` service fixture used by the other mdq tests.
- Cases: `a.md` and `a.md.bak`; `a.md%` and `a.md_bak`; a path whose key is a literal prefix of
  another path's key.
  (Applied 20261129 as indexable names, with the wildcard-bearing key being the file whose delete runs,
  because under `LIKE` the pattern comes from the deleted key: `ab.md` and `abc.md` (literal prefix),
  `a%.md` and `aZ.md`, `a_b.md` and `axb.md`.)
- Case: forced refresh records state for each indexed file, then an incremental refresh reports no
  change.

### Method
- Assertions read `index_state` rows by exact key, so they do not depend on the delete statement form.

### Details
- One case per filename shape plus the forced-then-incremental sequence.
  (Applied 20261129: `TestSharedPrefixKeysStayIndependent` (65-118) —
  `test_literal_prefix_file_keeps_its_own_key` (69), `test_percent_in_a_key_is_data_not_a_wildcard` (85),
  `test_underscore_in_a_key_is_data_not_a_wildcard` (102) — plus
  `TestForcedRefreshLeavesIncrementalState` (120-147) with
  `test_forced_then_incremental_reports_no_change` (124).)

## Compatibility considerations
- `tests/mcp_servers/mdq/test_index_delete.py` keeps the shared-prefix case as the flip of its
  characterization (row 2's companion); this file covers the same boundary from the state side.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: delete the new file (single file, no confirmation needed).

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_index_state_consistency.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- Deleting `a.md` cannot delete `a.md.bak` state, and forced refresh leaves correct incremental state
  (AC-2).

## Out of Scope
- The exact-key implementation (row 2); the transaction shape (rows 1, 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-100316 | 20261129-100316 | New file created (1-147): TestSharedPrefixKeysStayIndependent (65-118) and TestForcedRefreshLeavesIncrementalState (120-147). Citation corrected: the referenced characterization class in `tests/mcp_servers/mdq/test_index_delete.py` no longer exists because row 2 flipped it, and the canonical key is built at `scripts/mcp_servers/mdq/indexer.py` (499, was 496 at planning time). Deviation: cases use indexable .md names because only .md files reach index_state (305-307), so the wildcard characters sit in the indexed part of the filename. |
| 2 | Add or update tests per Validation plan | Completed | 20261129-090148 | 20261129-090148 | This row is the test change Test classification (recorded in Execution Status because templates/execution-status.md has no section for it): new behavior, since the characterization in test_index_delete.py was flipped by row 2 earlier in the batch. check_test_taxonomy reports no finding. 4 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-100316 | 20261129-100316 | Fast gates pass (module size, mock patch targets, docstrings, taxonomy, ruff). Targeted run: 4 passed. End of batch 20261129: run_validation_gates.py --full pass; full suite 16468 passed, 4 skipped; diff-cover 95% (gate 90%). check_procedure_pass.py reports new_target_exists for this document, which is the post-execution state of a Create row: the target file was created by this procedure and the frozen plan row keeps the Create responsibility. |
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
- **Requirement ID**: REQ-003, REQ-004
- **Source issue**: `issues/20261119-142127_mdqmcp005_mdq-transaction-atomicity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-171503_mdqmcp005_mdq-transaction-atomicity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-002340
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_index_state_consistency.py`