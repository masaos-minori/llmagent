## Goal
- Name the new module.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/41_db/db_02_architecture_and_schema-schema-reference.md`.

## Assumptions
- The move is behavior-neutral: SQL, transaction boundaries, log messages and return values stay.

## Design decisions
- Operations take the `SQLiteHelper`; `StateStore` keeps the operation lock and the public methods.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/41_db/db_02_architecture_and_schema-schema-reference.md`
### Procedure
- Edit or regenerate the file.
### Method
- Keep only rows of the changed files.
### Details
- Name the recovery operations module as the implementation of the two startup prune paths.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- The new module is named and no drift is reported.

## Out of Scope
- Recovery and purge rules; `StateStore._scalar_count`; removing public `StateStore` methods.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261223-003113_wfref006_split-state-store-recovery.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-021614_wfref006_split-state-store-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-120433
- **Related target files**: `docs/41_db/db_02_architecture_and_schema-schema-reference.md`
