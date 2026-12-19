## Goal
Re-record the ceiling row of `skills/code-implementation/workflow.md` to its measured post-edit size (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit
In scope: that one row and one dated comment line above it. Out of scope: every other row; `--update-baseline`.

## Assumptions
- Run after procedure 1 of this Plan; read the current row first, because the earlier Plans re-record it too.
- Plan Step 8b overlap judgment: the restatement Plan re-records the same row later from its own measured size.

## Design decisions
- Comment form: `# Re-recorded at {size} ({date}, wfopt002): Step 0 loads coding and toolchain only for a code change and the lifecycle rules by section. The ceiling equals the accepted size.`

## Alternatives considered
N/A: `--update-baseline`; rejected because it rewrites unrelated rows.

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
Measure the workflow, edit the row, add the comment.

### Method
`wc -c skills/code-implementation/workflow.md`; exact-text row replacement keeping the tab; `uv run python tools/check_skill_size.py`.

### Details
Row: `skills/code-implementation/workflow.md`. Use today's date in `YYYY-MM-DD` form.

## Compatibility considerations
N/A: the checker reads only the size column.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py` exits 0 with no advisory naming the row.
- `git diff` of the file touches only that row and its comment.
- `uv run python tools/run_validation_gates.py` exits 0.

## Completion criteria
- The row equals the measured size with a dated comment.
- No other row changed.

## Out of Scope
- `--update-baseline`.
- Rows of other files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure the workflow and re-record its row with a dated comment | Completed | 20261219-191656 | 20261219-191656 | Edited in the 2026-12-19 batch run (uncommitted); see the commit for the file list. |
| 2 | Run `check_skill_size.py` and `run_validation_gates.py` | Completed | 20261219-191656 | 20261219-191656 | full suite 20169 passed 1 skipped (select_cycle_tests, filtered, -n logical); diff-cover N/A: no scripts/ file changed; run_validation_gates.py Pass |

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
- **Requirement ID**: `REQ-004` (re-record the workflow ceiling)
- **Source issue**: issues/20261219-180135_wfopt002_step0-load-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-184618_wfopt002_step0-load-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-190335
- **Related target files**: `tools/check_skill_size_baseline.txt`
