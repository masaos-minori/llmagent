## Goal
- `REQ-006` (size baseline): set the `skills/plan-to-implementation-procedure/workflow.md` row to the size after the Step 3a edit.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the one row (about line 31). Not in scope: other rows.

## Assumptions
- Run after document 04, and after any of the wfimp005 and wfimp006 procedures that landed: the value is the live `wc -c`, so the order of landing does not matter. A shrink tightens the row; an unchanged size needs no edit.

## Design decisions
- Add a short `# Re-recorded at {N} (2026-12-18, wfimp007)` note only when the value changes.

## Alternatives considered
- N/A: one value.

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
1. Read `wc -c skills/plan-to-implementation-procedure/workflow.md`.
2. If the row differs, set it (tab-separated) and add the note; otherwise report that no edit was needed.
3. Run `uv run python tools/check_skill_size.py`.

### Method
- Keep the tab; edit by hand unless `--update-baseline` changes only this row.

### Details
- If document 04 reported `Blocked`, this document is not carried out.

## Compatibility considerations
- N/A: checker data only.

## Security considerations
- N/A: no runtime behavior.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py` reports no violation and no advisory for this file.

## Completion criteria
- `AC-7` of the Plan: the row equals the file size.

## Out of Scope
- Other rows; the workflow text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Set the row to the measured size | Completed | 20261218-124426 | 20261218-124426 | Files: tools/check_skill_size_baseline.txt; row 30824 |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-124426 | 20261218-124426 |  |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261217-195118_wfimp007_plan-evidence-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-115044_wfimp007_plan-evidence-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120858
- **Related target files**: `tools/check_skill_size_baseline.txt`
