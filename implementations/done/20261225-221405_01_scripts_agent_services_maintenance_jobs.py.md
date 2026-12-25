## Goal
Modify `MaintenanceJobRegistry`, `MaintenanceJob` and `OPERATION_PROFILES`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- See the Plan Design section.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/agent/services/maintenance_jobs.py`
### Procedure
Modify `MaintenanceJobRegistry`, `MaintenanceJob` and `OPERATION_PROFILES`.
### Method
Direct edit.
### Details
REQ-001: Removal only narrows `register`: level, cancelability and write flag come from `profile_for`, so a caller can no longer lower an approval level. `_grants` (the decision `start` requires) stays. `record_grant` never approved a run, so no control is removed. `progress` stays for `/jobs status`. Owner decision: keep the `progress` line (recommended by the Issue).

### Companion test files
- `tests/agent/services/test_maintenance_jobs.py`
  - Procedure: update the cases for REQ-001.
  - Validation: `uv run pytest tests/agent/services/test_maintenance_jobs.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/services/test_maintenance_jobs.py tests/agent/commands -q`

## Completion criteria
- REQ-001 holds and the validation passes.

## Out of Scope
- The `progress` line of `/jobs status`, the `/jobs` commands.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-222515 | 20261225-222515 | implemented and validated |
| 2 | Run the validation | Completed | 20261225-222515 | 20261225-222515 | implemented and validated |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261225-210328_jobsurf001_remove-unused-job-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-221316_jobsurf001_remove-unused-job-surface.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-221405
- **Related target files**: `scripts/agent/services/maintenance_jobs.py`, `tests/agent/services/test_maintenance_jobs.py`
