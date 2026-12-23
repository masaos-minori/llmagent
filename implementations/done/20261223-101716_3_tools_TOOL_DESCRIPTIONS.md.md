## Goal
The `view_workitem.py` catalog rows describe `--rows` and `--work-list` (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `tools/TOOL_DESCRIPTIONS.md`.
- Out of scope: Rows of other tools.

## Assumptions
- Two rows describe `view_workitem.py`.
- Process note: this document was written after the change was applied, so it records what was done.
- Overlap judgment (Step 8b of the Plan): `tools/TOOL_DESCRIPTIONS.md` is shared with the wf001 and wf002 Plans; compatible (different rows).

## Design decisions
- Edit only the `order` sentence and the input row.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
Add the two options to the `order` sentence of both `view_workitem.py` rows.

### Method
`Edit` of table rows.

### Details
Locate with `rg -n "view_workitem.py" tools/TOOL_DESCRIPTIONS.md`.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-4`: the rows describe both options.

## Out of Scope
- Rows of other tools.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-101909 | 20261223-101909 | Implemented; gates pass |
| 2 | Run the documentation gates (`tools/run_validation_gates.py`) | Completed | 20261223-101909 | 20261223-101909 | Implemented; gates pass |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261223-093124_wf004_plan-row-mapping-order.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-100301_wf004_plan-row-mapping-order.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-101716
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
