## Goal
Re-record the ceiling rows of `skills/code-implementation/workflow.md` and `skills/issue-to-plan/workflow.md` to their measured post-edit sizes (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the two rows and one new dated comment line above each. Out of scope: every other row and comment; `--update-baseline` is not run because it would also tighten unrelated shrunk entries.

## Assumptions
- Run this procedure after the two workflow procedures of this Plan are complete, so the sizes are final (Plan Phase 4 follows Phases 2 and 3).
- Plan Step 8b overlap judgment: the sibling Plans re-record the same rows later from their own measured sizes; this procedure records the values at its own execution time.
- The baseline header's "A ceiling, not a license" is accepted for a clarity change following the file's precedent (Plan `UNK-02`).

## Design decisions
- Set each row to the exact `wc -c` size, with a comment in the file's form `# Re-recorded at {size} ({date}, wfopt003): {cause}. The ceiling equals the accepted size.`

## Alternatives considered
N/A: `--update-baseline`; rejected because it rewrites unrelated rows.

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
Measure both workflows, then edit the two rows and add the two comment lines.

### Method
Run `wc -c skills/code-implementation/workflow.md skills/issue-to-plan/workflow.md`; edit the rows by exact replacement; run `uv run python tools/check_skill_size.py`.

### Details
Add above the row `skills/code-implementation/workflow.md` a line `# Re-recorded at {size} ({date}, wfopt003): Step 6 names the docs link checker instead of `where practical`. The ceiling equals the accepted size.`, and set the row to the measured size (40719 at plan time). Do the same above `skills/issue-to-plan/workflow.md` with the cause `Step 6 states the criterion for an open ordering dependency` (39741 at plan time). Use today's date in `YYYY-MM-DD` form. Keep the tab separator of the rows.

## Compatibility considerations
N/A: the checker reads only the size column.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py` exits 0 with no `grew from` regression and no advisory naming the two rows.
- `git diff` of the file touches only the two rows and their two comment lines.
- `uv run python tools/run_validation_gates.py` exits 0.

## Completion criteria
- Both rows equal the measured sizes and carry dated comments.
- No other row changed.

## Out of Scope
- `--update-baseline`.
- Rows of other files, including the unrelated shrunk entries.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure the two workflows and re-record their rows with dated comments | Completed | 20261219-191656 | 20261219-191656 | Edited in the 2026-12-19 batch run (uncommitted); see the commit for the file list. |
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
- **Requirement ID**: `REQ-004` (re-record the two workflow ceilings)
- **Source issue**: issues/20261219-180136_wfopt003_ambiguous-instructions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-183938_wfopt003_ambiguous-instructions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-190026
- **Related target files**: `tools/check_skill_size_baseline.txt`
