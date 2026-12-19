## Goal
Re-record the three workflow ceiling rows to their measured post-edit sizes (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the three rows and one dated comment line above each. Out of scope: every other row; `--update-baseline`.

## Assumptions
- Run after procedures 4 to 6 of this Plan are complete.
- Plan Step 8b overlap judgment: the earlier Plan on ambiguous instructions re-records two of these rows first; read the current rows and sizes before editing, and set each row to the size measured now.
- The sibling Plans re-record the same rows later from their own sizes.

## Design decisions
- One comment line per row: `# Re-recorded at {size} ({date}, wfopt001): the usage and edge pointers name a targeted read. The ceiling equals the accepted size.`

## Alternatives considered
N/A: `--update-baseline`; rejected because it rewrites unrelated rows.

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
Measure the three workflows, edit the three rows, add the three comment lines.

### Method
`wc -c` on the three files; exact-text row replacement keeping the tab separator; `uv run python tools/check_skill_size.py`.

### Details
Rows: `skills/code-implementation/workflow.md`, `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`. Use today's date in `YYYY-MM-DD` form.

## Compatibility considerations
N/A: the checker reads only the size column.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py` exits 0 and reports no advisory naming the three rows.
- `git diff` of the file touches only the three rows and their comment lines.
- `uv run python tools/run_validation_gates.py` exits 0.

## Completion criteria
- The three rows equal the measured sizes with dated comments.
- No other row changed.

## Out of Scope
- `--update-baseline`.
- Rows of other files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure the three workflows and re-record their rows with dated comments | Completed | 20261219-191656 | 20261219-191656 | Edited in the 2026-12-19 batch run (uncommitted); see the commit for the file list. |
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
- **Requirement ID**: `REQ-004` (re-record the three workflow ceilings)
- **Source issue**: issues/20261219-180134_wfopt001_pointer-lookups.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-184425_wfopt001_pointer-lookups.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-190205
- **Related target files**: `tools/check_skill_size_baseline.txt`
