## Goal
- Remove the baseline entries whose tests now pass with `compare_test_baseline.py --update`, after one full run (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/known_test_failures_baseline.txt` only.

## Assumptions
- Rows 1 and 2 are implemented first; this row runs after the one full suite run of the plan batch (`code-implementation` Step 4).
- `--update` removes every entry whose test passes, so the two stat-race `test_read_service` tests and the author test go as well (they already pass, by the baseline rule; the Plan's Assumptions record it).
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 7 unchanged, 0 changed); the Plan's citation of the conflict test was corrected in Step 3a to `:1160-1190`.
- Overlap judgment (Step 2): `check_plan_target_overlaps.py` lists no overlap for this Plan.

## Design decisions
- Use the tool, not a manual edit, so the removal follows the file's rule and is reproducible.

## Alternatives considered
Edit the three lines by hand, rejected: the tool states what it removed and refuses to hide a failure.

## Implementation
### Target file
`tools/known_test_failures_baseline.txt`

### Procedure
Run `uv run python tools/compare_test_baseline.py <full-run junit xml> --update --dry-run`, read the diff, then run it without `--dry-run`.

### Method
Use the JUnit file of the plan batch's single full-suite run (`pytest -n logical -m "not integration and not production_paths_allowed and not repo_scan" --junitxml=...`).

### Details
After the run, `tools/known_test_failures_baseline.txt` holds the comment header and no entry whose test passes. Expected removals: the three `test_git_service_dispatch` and `test_repository_state` tests of this Plan, the two `test_read_service` stat-race tests, and `test_commit_postcondition_fails_when_the_author_is_not_the_configured_one`; if a fourth entry of another test remains and fails, it stays.

## Compatibility considerations
N/A: the file is read only by `tools/compare_test_baseline.py`.

## Security considerations
N/A: data file.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/compare_test_baseline.py <xml>` exits 0 and lists no entry to remove.
- `git diff` on the file shows only removed entry lines.

## Completion criteria
No entry for a passing test remains, the header comment is intact, and `compare_test_baseline.py` exits 0.

## Out of Scope
- Adding entries (`--add`); the testbase001 Issue itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run `--update --dry-run`, check the diff, then apply it | Completed | 20261129-110500 | 20261129-110500 | compare_test_baseline.py --update removed 6 entries (the 3 of this Plan and 3 that already passed); baseline now empty |
| 2 | N/A: no test to add | Completed | 20261129-110500 | 20261129-110500 | N/A: data file |
| 3 | Run `compare_test_baseline.py` on the same XML and check `git diff` | Completed | 20261129-110500 | 20261129-110500 | compare_test_baseline.py exits 0 with 0 known failures |
| 4 | N/A: no documentation | Completed | 20261129-110500 | 20261129-110500 | N/A: no documentation |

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
- **Requirement ID**: `REQ-003` (remove passing entries)
- **Source issue**: issues/20261127-120103_flowopt005_git-mcp-failing-tests.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-104915_flowopt005_git-mcp-failing-tests.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-105302
- **Related target files**: `tools/known_test_failures_baseline.txt`
