## Goal
Re-record the three workflow ceiling rows to their measured post-edit sizes; a shrink tightens the row (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the rows of `skills/code-implementation/workflow.md`, `skills/issue-to-plan/workflow.md`, and `skills/plan-to-implementation-procedure/workflow.md` and one dated comment line above each. Out of scope: other rows; `--update-baseline`.

## Assumptions
- Run after procedures 2 to 4 of this Plan and after the earlier Plans' procedures; read the current rows first.
- Plan Step 8b overlap judgment: this Plan edits last.

## Design decisions
- Comment form: `# Re-recorded at {size} ({date}, wfopt005): the freshness exit codes and the issue-archive prohibition are stated once in the shared rules. The ceiling equals the accepted size.`

## Alternatives considered
N/A: `--update-baseline`; rejected because it rewrites unrelated rows.

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
Measure the three workflows, edit the three rows, add the three comment lines.

### Method
`wc -c` on the three files; exact-text row replacement keeping the tab; `uv run python tools/check_skill_size.py`.

### Details
Rows: the three workflow paths named in Scope. Use today's date in `YYYY-MM-DD` form.

## Compatibility considerations
N/A: the checker reads only the size column.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py` exits 0 with no advisory naming the three rows.
- `git diff` of the file touches only the three rows and their comments.
- `uv run python tools/run_validation_gates.py` exits 0.

## Completion criteria
- The three rows equal the measured sizes with dated comments.
- No other row changed.

## Out of Scope
- `--update-baseline`.
- Other rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure the three workflows and re-record their rows | Completed | 20261219-191656 | 20261219-191656 | Edited in the 2026-12-19 batch run (uncommitted); see the commit for the file list. |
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
- **Requirement ID**: `REQ-005` (re-record the three workflow ceilings)
- **Source issue**: issues/20261219-180138_wfopt005_restatement-close-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-184744_wfopt005_restatement-close-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-190427
- **Related target files**: `tools/check_skill_size_baseline.txt`
