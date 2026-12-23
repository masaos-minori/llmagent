## Goal
- Modify: delete the `rotate_db()` clause from the rotation paragraph of section 7.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`.

## Assumptions
- The two ordering dependencies land first, so no re-export of `rotate_db` remains when this Plan is implemented.
- Overlap judgment: the dbref004 Plan targets `scripts/db/rotation.py` and `db_06`, so it is a sequencing dependency; the dbref011 Plan targets another section of `db_06` and is compatible.

## Design decisions
- Path A: one function and one document clause; the function is uncalled and belongs to no `__all__` once the dbref009 Plan lands. Consumer scan (`rg -nw`, checked in Step 2): the definition, the re-export (dbref009 Plan) and `db_06`; older Plans mention it only as history.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
### Procedure
- Delete the `rotate_db()` clause in `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` and repair the sentence (REQ-002).
### Method
- It would name a removed function.
### Details
- It would name a removed function.
- `REQ-002`: `db_06` no longer mentions `rotate_db`.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-1` (REQ-001, REQ-002): `rg -nw rotate_db scripts tests deploy tools docs init.d` returns nothing.

## Out of Scope
- `rotate_all_dbs`, `rotate_session_db`, `rotate_workflow_db`, archive naming and retention.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-170341 | 20261223-170341 | Implemented; validation gates and tests passed |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-170341 | 20261223-170341 | Implemented; validation gates and tests passed |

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
- **Source issue**: issues/20261223-004407_dbref008_unused-rotate-db.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024417_dbref008_unused-rotate-db.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-164129
- **Related target files**: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
