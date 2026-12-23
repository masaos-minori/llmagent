## Goal
- Create the direct implementation workflow with stale detection, validation, and archiving.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `skills/code-implementation/workflow-direct.md`.
- Out of scope: `workflow.md` (at its ceiling).

## Assumptions
- Docs-only row; byte ceilings checked with `tools/check_skill_size.py`.
- Record: the user decided on 2026-12-23 to skip the trial (former REQ-005) and to hold the per-file items in an optional `### Direct route details` section; the Plan was amended accordingly. This document was written after the change was applied, so it records what was done and why.

## Design decisions
- One small addition, outside the fenced skeleton where the file has one.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`skills/code-implementation/workflow-direct.md`

### Procedure
Write the new file: a gate map from the procedure route to steps D1-D8.

### Method
`Edit`/`Write` of instruction text.

### Details
D1 entry gate (structure, dependency order, overlaps); D2 read and stale detection (`detect_stale_references.py`, `audit_plan_target_paths.py`, `check_evidence_freshness.py`); D3 verification; D4 implement with the git baseline; D5 validation; D6 tests; D7 documentation; D8 `set-step-status` and `close-plan`.

## Compatibility considerations
N/A: instruction text only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Gates: no Fail; the gate map names every gate of `workflow.md` Steps 1-7 (AC-4 comparison).

## Completion criteria
- `AC-4`: each gate of the procedure route is named in the map.

## Out of Scope
- `workflow.md` (at its ceiling).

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
- **Related target files**: `skills/code-implementation/workflow-direct.md`
