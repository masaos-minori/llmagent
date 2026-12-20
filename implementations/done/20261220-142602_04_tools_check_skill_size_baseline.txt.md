# Procedure: tools/check_skill_size_baseline.txt

## Goal

Re-record the `skills/issue-to-plan/workflow.md` ceiling row at the post-edit size with the file's dated comment form, closing the shrink advisory the row 1 edit opens (Plan REQ-005).

## Scope
**Release unit**: baseline-removal
- In scope: row 41 of `tools/check_skill_size_baseline.txt` and the comment line above it.
- Out of this document: the three instruction-file edits that change the measured size (Plan rows 1-3).

## Assumptions

- Row 41 currently reads `skills/issue-to-plan/workflow.md\t39907` (re-verified 2026-12-20): the wfopt008 trim commits moved it 39956 -> 39949 -> 39907 without adding dated comment lines, while the last comment in its block still names 39956. This row's edit therefore restores the file's convention (`# Re-recorded at {size} ({date}, {plan id}): {cause}. The ceiling equals the accepted size.`) at the new value.
- The new value is unknown until the row 1-3 edits land: measure it after they are applied (Plan UNK-03). This document cannot be executed before rows 1-3 in the same unit are implemented.
- `tools/check_skill_size.py --update-baseline` rewrites row values but writes no comment (its `--headroom` mode is report-only), so the comment line is added by hand.

## Design decisions

- Measure with `uv run python tools/check_skill_size.py --headroom skills/issue-to-plan/workflow.md` after the edits, rather than computing the size from the diff: the gate's own measurement is what the ceiling must equal (the file's "The ceiling equals the accepted size." convention).

## Alternatives considered

N/A: the ceiling-value mechanism is fixed by `templates/plan.md`'s checker-baseline rule the Plan cites (a shrink must tighten the row in the same change).

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
1. After Plan rows 1-3 have landed, run `uv run python tools/check_skill_size.py --headroom skills/issue-to-plan/workflow.md` and take the reported size.
2. Set row 41's ceiling value to that measured size, keeping the tab-separated `path\tvalue` form and the row's position in the block.
3. Insert one comment line directly above row 41, in the block's existing comment style: `# Re-recorded at {measured size} (2026-12-20, wfopt004): Step 5 keeps only the diff-cover baseline recording. The ceiling equals the accepted size.`

### Method
One value edit and one added comment line in a baseline data file.

### Details
- Touch no other row: `tools/check_skill_size.py` compares each recorded row against its live file, so editing unrelated rows in this commit would widen the gate surface for no reason (`tests/tools/test_check_skill_size.py`'s live `repo_scan` check reads this file).
- The measured size only decreases in this unit (row 1 removes text, rows 2-3 shrink their files, and only `workflow.md` is baselined), so the new ceiling is below 39907 B and headroom starts at the difference.

## Compatibility considerations

- Rows 1-3 must land in the same commit: before the re-record, `tools/check_skill_size.py` reports the shrink advisory; after it, the gate is clean. Landing this row alone (before the edits) would record a ceiling above the live size and re-open the advisory in reverse.

## Security considerations

N/A: baseline data file edit.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/check_skill_size_baseline.txt` | Live gate | `uv run python tools/check_skill_size.py` | No shrink advisory or stale-entry finding for `skills/issue-to-plan/workflow.md` (REQ-005, AC-3) |
| `tools/check_skill_size_baseline.txt` | Unit | `uv run pytest tests/tools/test_check_skill_size.py` | Green, including its live `repo_scan` check of this file (AC-3) |

## Completion criteria

- Row 41 equals the measured post-edit size of `skills/issue-to-plan/workflow.md` with a dated comment line naming the cause, and both commands above pass (AC-3).

## Out of Scope

- `skills/issue-to-plan/workflow.md`, `skills/issue-to-plan/quickref.md`, `skills/issue-to-plan/SKILL.md` (rows 1-3), `tools/check_skill_size.py` itself, and every other baseline row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-153016 | 20261220-153016 | Row 41 set to 39583 with the dated comment line above it; measured via `check_skill_size.py --headroom` after rows 1-3 edits (Plan UNK-03) |
| 2 | Add or update tests per Validation plan | N/A | — | — | `tests/tools/test_check_skill_size.py` already reads this file live; no test change (REQ-005) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-153016 | 20261220-153016 | `check_skill_size.py`: OK, no shrink advisory (12 baselined files at or below ceiling); `tests/tools/test_check_skill_size.py` 27 passed incl. the live repo_scan check |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | No `docs/` file in scope (Plan Documentation Impact) |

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
- **Requirement ID**: `REQ-005`, `REQ-006`
- **Source issue**: issues/20261219-180137_wfopt004_plan-baseline-purpose.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-100426_wfopt004_plan-baseline-purpose.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-142602
- **Related target files**: `tools/check_skill_size_baseline.txt`
