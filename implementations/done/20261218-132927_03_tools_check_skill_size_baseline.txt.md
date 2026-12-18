## Goal
- `REQ-005`: re-record the ceiling row of `skills/plan-to-implementation-procedure/workflow.md` after document 01 changed its size.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the row `skills/plan-to-implementation-procedure/workflow.md<TAB>30824` (line 37) and one note line above the rows. No other row changes.

## Assumptions
- This document must be applied after document 01 (the size is only known then).
- Step 3a (2026-12-18): `tools/check_evidence_freshness.py check` reports nothing cited changed since the recorded revision; the line citations of the Plan carry no symbol, so `check_plan_citations.py --drift` reports them `unchecked` and they were read by hand.

- Overlap judgment (Step 2, `check_plan_target_overlaps.py`): the Plans for wfimp011, wfimp012, wfimp013, and wfimp014 also target `skills/plan-to-implementation-procedure/workflow.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `tools/TOOL_DESCRIPTIONS.md`, or `tools/check_skill_size_baseline.txt`; they edit other lines or rows, so they are compatible. A later cycle re-reads the baseline row before recording.

## Design decisions
- Set the row to the measured size, not to a rounded value, so the ceiling stays a record of the current size.

## Alternatives considered
N/A: the Plan's Design records the alternatives (a `--preset` option, column cuts, offset reads) and why they were not chosen.

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
1. After document 01 is applied, measure `wc -c skills/plan-to-implementation-procedure/workflow.md`.
2. Set the row's value to that number (the TAB-separated format of the file).
3. Add one comment line above the table in the file's existing note style: `# wfimp009 (2026-12-18): plan-to-implementation-procedure workflow.md 30824 -> {new} B; Step 2 reads the Plan by sections.`
4. Run `uv run python tools/check_skill_size.py`.

### Method
Use `tools/check_skill_size.py --update-baseline` only if it rewrites nothing but this row; otherwise edit the row by hand. Re-read the row first: the wfimp013 Plan (restatement audit) may have lowered it already, in which case set the row to the size measured after both edits.

### Details
- The file's header notes say a ceiling is not a license and is lowered with `--update-baseline`; this change raises it by the bytes document 01 adds, which is the documented exception (a Plan decision recorded in the note).
- The row at line 37 equals the file size at planning time (30824 B).

## Compatibility considerations
N/A: documentation text only; no tool, test, or CLI changes.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py` exits 0 and reports no stale or exceeded ceiling for the workflow file.

## Completion criteria
- The row equals the measured size; the note line exists; the checker is clean.

## Out of Scope
- Every file other than the target; the other Plans that edit the same files (see Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure the file and set the row and note | Completed | 20261218-141557 | 20261218-141557 | Files: tools/check_skill_size_baseline.txt; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Run `check_skill_size.py` and the gates | Completed | 20261218-141557 | 20261218-141557 | Validation: run_validation_gates.py 0 Fail; check_skills_references, check_tool_descriptions_sync, check_skill_size ok; Step 4: N/A no Python change, full suite 20042 passed 1 skipped; Step 5: N/A no docs/00_index.md mapping other than the changed file itself |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261217-195120_wfimp009_plan-section-read.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-130644_wfimp009_plan-section-read.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-132927
- **Related target files**: `tools/check_skill_size_baseline.txt`
