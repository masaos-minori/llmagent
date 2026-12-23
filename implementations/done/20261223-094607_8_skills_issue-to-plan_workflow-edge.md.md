## Goal
- Add the `### Direct route` section: entry condition, fields, details format, progress record, next phase.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `skills/issue-to-plan/workflow-edge.md`.
- Out of scope: `workflow.md` (0 B headroom).

## Assumptions
- Docs-only row; byte ceilings checked with `tools/check_skill_size.py`.
- Record: the user decided on 2026-12-23 to skip the trial (former REQ-005) and to hold the per-file items in an optional `### Direct route details` section; the Plan was amended accordingly. This document was written after the change was applied, so it records what was done and why.

## Design decisions
- One small addition, outside the fenced skeleton where the file has one.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`skills/issue-to-plan/workflow-edge.md`

### Procedure
Append the section at the end of the file.

### Method
`Edit`/`Write` of instruction text.

### Details
States the five entry conditions, the two single-line fields, the details bullet format, that Execution Status rows are the only progress record and `close-plan` refuses unfinished rows, and that `workflow-direct.md` is the next phase.

## Compatibility considerations
N/A: instruction text only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Gates: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: the section states the conditions and the items.

## Out of Scope
- `workflow.md` (0 B headroom).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the documentation gates (`tools/run_validation_gates.py`) | Completed | — | — | Docs-only row: no test step |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261222-225611_wfflow001_skip-procedure-small-tasks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231318_wfflow001_skip-procedure-small-tasks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094607
- **Related target files**: `skills/issue-to-plan/workflow-edge.md`
