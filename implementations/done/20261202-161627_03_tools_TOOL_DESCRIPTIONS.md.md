## Goal
State in the six rows of `apply_phase4_cycle.py`, `close_phase4_cycles.py`, and `complete_doc_procedure.py` that the tool is not a step of any skill workflow and which wave used it (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: two rows per tool (the inventory table and the reference table).
- Not in scope: other rows, and the rows of the two batch-close tools, which stay accurate once the workflow names them.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 23 unchanged, 0 changed), so Step 3a re-verification was skipped.
- Row locations (found with `grep -n` in Step 3 of the Plan): `apply_phase4_cycle.py` at 137 and 334, `close_phase4_cycles.py` at 138 and 335, `complete_doc_procedure.py` at 145 and 346; locate each by its first cell when editing because the file changes often.
- Overlap judgment carried from the Plan: compatible — the other Plans of this batch edit rows of other tools in this file.
- The wording states only the evidence found: the mdq test-taxonomy wave (Plan mdqmcp010 and the done procedures for the mdq test modules cite the first two tools) and documentation-wave Plans (done Plans wftool002, wftoolfu002, wkitem002, wkitem003 cite the third); it claims no exhaustive list (Plan unknown UNK-01).

## Design decisions
- Append one sentence to each row's description; keep the row's other cells and text unchanged.

## Alternatives considered
Rejected: retiring or wiring the tools (the owner decided to record their status only).

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Append to both rows of `apply_phase4_cycle.py` and both rows of `close_phase4_cycles.py`, before the closing ` |`: `Not a step of any skill workflow; used by the mdq test-taxonomy wave (Plan mdqmcp010).`
2. Append to both rows of `complete_doc_procedure.py`: `Not a step of any skill workflow; used by documentation-wave Plans (for example wftool002, wftoolfu002, wkitem002, wkitem003).`

### Method
- One `Edit` call per row on its exact current text; confirm each first-cell match occurs the expected number of times (twice per tool).

### Details
- Check each cited Plan exists under `plans/done/` before writing its id (searched in Step 3 of the Plan).
- Do not alter the rows' existing sentences about behavior or exit codes.

## Compatibility considerations
N/A: description text.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` (passes).
- `uv run python tools/run_validation_gates.py` (no `Fail`).

## Completion criteria
- All six rows state the status and the wave, and the sync check passes.

## Out of Scope
- Other rows; deleting or wiring any tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-165447 | 20261202-165447 | Files: `tools/TOOL_DESCRIPTIONS.md`; stale check clean |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` "When to run which tool" | Completed | 20261202-165447 | 20261202-165447 | shared end-of-run full suite 17419 passed, 4 skipped, 0 failed (-n logical, repo_scan deselected); diff-cover N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-003`, `REQ-004` (wave tools' status recorded)
- **Source issue**: issues/20261202-153147_pipeaudit003_tool-reference-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154928_pipeaudit003_tool-reference-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-161627
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
