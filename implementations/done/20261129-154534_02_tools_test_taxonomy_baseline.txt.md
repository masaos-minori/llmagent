# adrr007 procedure 02: remove the taxonomy baseline entry this plan classifies

## Goal

Remove `tests/agent/test_security_audit_config_isolation.py` from `tools/test_taxonomy_baseline.txt`
so the baseline shrinks by one, as `REQ-003` requires once procedure 01 gives the module a
`contract` marker (`tools/check_test_taxonomy.py` finding 4: baseline-entry-classified).

## Scope
**Release unit**: N/A: not part of a release unit

One-line deletion in the same commit as `20261129-154534_01_tests_agent_test_security_audit_config_isolation.py.md`.
Neither step passes the taxonomy gate alone: the marker without the deletion reports finding 4,
and the deletion without the marker leaves the module unclassified.

## Assumptions

- The entry exists at `tools/test_taxonomy_baseline.txt:127` (re-verified 2026-11-29) with the
  reason field `issues/done/20261119-145310_cliplc012_characterization-test-split.md`.
- Baseline grammar (`tools/check_test_taxonomy.py:301-316`): module path, one tab, then a reason
  that names an issue path; `#` and blank lines are ignored, so the file is 247 lines and 240
  entries today, and 246 lines and 239 entries after this deletion.
- Overlap note (plan Assumptions): no other plan in this batch targets this file, so no
  sequencing conflict exists (adrr004, adrr005, and adrr008 are judged compatible).
- No other line moves: the deletion happens in the middle of the file, so later entry line
  numbers shift by one. Nothing in this plan cites a baseline line below `:127`.

## Design decisions

- Delete the line rather than rewrite the reason: an entry that is no longer needed stays in
  the baseline only as debt, and finding 4 exists to force its removal.

## Alternatives considered

- Keep the entry and mark the module in the baseline comment as an exception: rejected, the
  checker has no exception mechanism, and the finding is a rule violation, not advisory.

## Implementation
### Target file
`tools/test_taxonomy_baseline.txt`

### Procedure

1. Delete the single line whose module path is `tests/agent/test_security_audit_config_isolation.py`.
2. Leave every other line, including its comment header lines, byte-for-byte unchanged.

### Method

- Match on the module path, not on the line number: re-locate the line at implementation time
  in case an earlier plan in this batch re-ordered the file.
- Keep the tab separator for every remaining line; a line without a tab raises `BaselineError`
  and turns the gate into exit 2.

### Details

- No comment may be added to this file: comments are ignored by the parser and would add lines
  without adding entries, which the plan does not call for.

## Compatibility considerations

- `-m contract` selection gains the module through its marker, not through the baseline, so no
  test moves between the two CI report sections.

## Security considerations

`N/A: baseline bookkeeping; no credential or path-handling behavior changes.`

## Rollback considerations

`N/A: revert the commit`, which restores both the marker and the baseline entry.

## Validation plan

1. `uv run python tools/check_test_taxonomy.py` -> exit 0, no findings, with procedure 01 applied.
2. Entry count check: 239 entries in 246 lines after the deletion.
3. `uv run pytest tests/tools/test_check_test_taxonomy.py -q` -> passes unchanged.
4. `uv run python tools/run_validation_gates.py` for the two-file Phase 1 diff.

## Completion criteria

- The module is absent from the baseline and present in the gate as a `contract` module.
- The gate exits 0 with no `baseline-entry-classified` finding.

## Out of Scope

- The test module itself (procedure 01).
- Any other baseline entry, including the two ADR-017-cited startup test modules.
- Matrix, ceiling, and manifest rows (procedures 03, 04, 05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the baseline line named in Procedure/Method | Completed | 20261129-163817 | 20261129-164113 | Files: tools/test_taxonomy_baseline.txt baseline line deleted; 246 lines / 239 entries line removed by module-path match; 246 lines / 239 entries confirmed line removed by module-path match; 246 lines / 239 entries confirmed |
| 2 | Run the documentation and gate checks named in Validation plan | Completed | 20261129-164113 | 20261129-164910 | check_test_taxonomy exit 0 (procedure 01 finding 4 closed); 246 lines / 239 entries; tests/tools/test_check_test_taxonomy.py 22 passed; run_validation_gates fast all Pass; testmon N/A for a .txt data change (test named in validation plan); step5/6 N/A: no docs/00_index.md task-scope mapping for tools/test_taxonomy_baseline.txt; row stays In Progress until end-of-batch run end-of-batch run passed: 16683 passed / 4 skipped, 0 new failures vs baseline (compare_test_baseline), diff-cover >=90 pass |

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
- **Requirement ID**: `REQ-003` (the taxonomy baseline must shrink once the module is classified)
- **Source issue**: issues/20261125-103313_adrr007_adr002-inv04-coverage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-200358_adrr007_adr002-inv04-coverage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-154534
- **Related target files**: `tools/test_taxonomy_baseline.txt`