## Goal
- Modify: remove the sentence that the report keeps the historical counts.

## Scope
**Release unit**: change
- One target file: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.

## Assumptions
- `scripts/db/models.py` citation (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`
### Procedure
- Modify: remove the sentence that the report keeps the historical counts.
### Method
- Direct edit of the file.
### Details
- `REQ-002`: The governance record no longer says the report keeps them.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `governance_03` matches the code.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-024307 | 20261224-024307 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-024307 | 20261224-024307 |  |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/done/20261224-000124_db002_remove-legacy-report-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003107_db002_remove-legacy-report-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004418
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
