## Goal
- Make the direct route discoverable at the plan stage.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `skills/issue-to-plan/SKILL.md`.
- Out of scope: The route section text (row 8).

## Assumptions
- Docs-only row; byte ceilings checked with `tools/check_skill_size.py`.
- Record: the user decided on 2026-12-23 to skip the trial (former REQ-005) and to hold the per-file items in an optional `### Direct route details` section; the Plan was amended accordingly. This document was written after the change was applied, so it records what was done and why.

## Design decisions
- One small addition, outside the fenced skeleton where the file has one.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`skills/issue-to-plan/SKILL.md`

### Procedure
Add a two-line pointer under Path A `Execution Path`.

### Method
`Edit`/`Write` of instruction text.

### Details
Points to the `Direct route` section of `workflow-edge.md`.

## Compatibility considerations
N/A: instruction text only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `check_skills_references.py`, `check_skill_size.py`, gates: no Fail.

## Completion criteria
- `AC-4`: the pointer exists.

## Out of Scope
- The route section text (row 8).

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261222-225611_wfflow001_skip-procedure-small-tasks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231318_wfflow001_skip-procedure-small-tasks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094607
- **Related target files**: `skills/issue-to-plan/SKILL.md`
