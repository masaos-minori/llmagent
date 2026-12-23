## Goal
Item 3c of the card lists the traceability check (REQ-003: card agrees with `workflow.md`).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `skills/plan-to-implementation-procedure/quickref.md`.
- Out of scope: `workflow.md` (row 5).

## Assumptions
- The card must agree with `workflow.md`, which wins on any difference.
- Overlap judgment (Step 8b of the Plan): `tools/TOOL_DESCRIPTIONS.md` is shared with the wf002 and wf004 Plans; compatible (different rows), and the three are implemented one after another.

## Design decisions
- One added command in item 3c.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/quickref.md`

### Procedure
In item `3c.` add `uv run python tools/check_workitem_traceability.py --file {procedure_path}` between the stale-reference and structure checks.

### Method
`Edit` of instruction text.

### Details
Item 3c currently reads `Then detect_stale_references.py {procedure_path} and check_workitem_structure.py --file {procedure_path}`.

## Compatibility considerations
N/A: instruction text only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py`: within ceiling.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3`: Step 3c names the traceability check in `workflow.md` and `quickref.md`.

## Out of Scope
- `workflow.md` (row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-101340 | 20261223-101340 | Implemented; gates pass |
| 2 | Run the documentation gates (`tools/run_validation_gates.py`) | Completed | 20261223-101340 | 20261223-101340 | Implemented; gates pass |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261223-092803_wf001_traceability-citation-exact-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-100107_wf001_traceability-citation-exact-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-100921
- **Related target files**: `skills/plan-to-implementation-procedure/quickref.md`
