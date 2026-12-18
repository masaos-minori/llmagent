## Goal
- `REQ-007` (size baseline): set the `skills/plan-to-implementation-procedure/workflow.md` row to the size the Step 4 edit produced.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the one row at about line 31. Not in scope: any other row or comment.

## Assumptions
- Run after document 03. The row equals the live size: a shrink tightens it (`templates/plan.md` target-file rules), an unchanged size leaves the value as it is.
- Compatible with the wfimp006 and wfimp007 Plans, which set the same row from the live size when they land.

## Design decisions
- Follow the comment convention of the file: a changed value is accompanied by a short `# Re-recorded at {N} (2026-12-18, wfimp005)` note only when the size changed.

## Alternatives considered
- N/A: one value.

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
1. Read `wc -c skills/plan-to-implementation-procedure/workflow.md`.
2. If it is below 33891, set the row `skills/plan-to-implementation-procedure/workflow.md<TAB>33891` to the new value and add the note line above the row; if it is 33891, change nothing and report that no edit was needed.
3. Run `uv run python tools/check_skill_size.py`.

### Method
- Rows are tab-separated; keep the tab. Use `uv run python tools/check_skill_size.py --update-baseline` only if it rewrites nothing but this row; otherwise edit by hand.

### Details
- If document 03 reported `Blocked`, this document is not carried out.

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
- The other baseline rows; the workflow text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Set the row to the measured size | Completed | 20261218-124426 | 20261218-124426 | Files: tools/check_skill_size_baseline.txt; row 33890 (later re-recorded by wfimp006/007) |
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
- **Requirement ID**: `REQ-007`
- **Source issue**: issues/20261217-195116_wfimp005_step-mapping-proposal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-114701_wfimp005_step-mapping-proposal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120256
- **Related target files**: `tools/check_skill_size_baseline.txt`
