## Goal
- Modify: note in section 7 that older sidecar copies must be removed by hand.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`.

## Assumptions
- section 7 DB Rotation (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
### Procedure
- Modify: note in section 7 that older sidecar copies must be removed by hand.
### Method
- Direct edit of the file.
### Details
- `REQ-002`: The DB maintenance document says older sidecar copies need manual removal.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `db_06` names the `session_<timestamp>-wal` and `-shm` files and states that no sweep removes them.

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
- **Source issue**: issues/done/20261224-000123_db001_remove-unusable-sidecar-copies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003100_db001_remove-unusable-sidecar-copies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004400
- **Related target files**: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
