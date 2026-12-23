## Goal
- Modify: delete `close_now`.

## Scope
**Release unit**: change
- One target file: `scripts/db/write_gate.py`, with its companion tests.

## Assumptions
- `rg close_now` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/db/write_gate.py`
### Procedure
- Modify: delete `close_now`.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `SQLiteHelper.begin_exclusive` and `WriteGate.close_now` are removed.

### Companion test files
- `tests/db/test_write_gate.py`
  - Procedure: Modify: delete the `close_now` and exclusive cases and close the gate through a local two-step helper.
  - Validation: the file's tests pass, or the file is gone when deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg 'begin_exclusive|close_now' scripts` returns nothing and the DB tests pass.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-024307 | 20261224-024307 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-024307 | 20261224-024307 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-024307 | 20261224-024307 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261224-000127_db005_remove-unused-db-code.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003126_db005_remove-unused-db-code.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004519
- **Related target files**: `scripts/db/write_gate.py`, `tests/db/test_write_gate.py`
