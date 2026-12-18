## Goal
- `REQ-006` (size baseline): tighten the `skills/plan-to-implementation-procedure/workflow.md` row to the smaller size after the Step 4 rewrite.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the one row (about line 31) and its note. Not in scope: other rows.

## Assumptions
- Run after document 03. The value equals the live `wc -c`; a shrink MUST tighten the row (`templates/plan.md` target-file rules).
- Compatible with the wfimp005 and wfimp007 Plans, which set the same row from the live size when they land.

## Design decisions
- Add a short `# Re-recorded at {N} (2026-12-18, wfimp006)` note above the row, following the comment convention of the file.

## Alternatives considered
- N/A: one value.

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
1. Read `wc -c skills/plan-to-implementation-procedure/workflow.md`.
2. Set the tab-separated row to that value and add the note line.
3. Run `uv run python tools/check_skill_size.py`.

### Method
- Keep the tab. `--update-baseline` may be used only if it changes nothing but this row; otherwise edit by hand.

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
- `AC-7` of the Plan: the row equals the smaller size.

## Out of Scope
- Other rows; the workflow text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Set the row to the measured size | Pending | — | — | Gated: plans/done/20261218-114701_wfimp005_step-mapping-proposal.md phase all - the --proposal option imports propose from tools/propose_step_mapping.py, which that Plan creates |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Gated: plans/done/20261218-114701_wfimp005_step-mapping-proposal.md phase all - the --proposal option imports propose from tools/propose_step_mapping.py, which that Plan creates |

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
- **Source issue**: issues/20261217-195117_wfimp006_single-finish-command.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-114913_wfimp006_single-finish-command.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120651
- **Related target files**: `tools/check_skill_size_baseline.txt`
