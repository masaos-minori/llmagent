## Goal
- Modify: delete `SIDECAR_SUFFIXES`, both sidecar helpers, the session branch, unused imports, and the docstring paragraph.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/db/rotation.py`, with its companion tests.

## Assumptions
- `_archive_sidecars`; `_sweep_rotation_archives` matches `.sqlite` only (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/db/rotation.py`
### Procedure
- Modify: delete `SIDECAR_SUFFIXES`, both sidecar helpers, the session branch, unused imports, and the docstring paragraph.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: Rotation copies no `-wal` or `-shm` files.

### Companion test files
- `tests/db/test_db_maintenance.py`
  - Procedure: Modify: delete the sidecar helper tests and turn the live-WAL flow test into a one-file assertion, keeping the archive content test.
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
- Rotating a session database with a live WAL leaves only the `.sqlite` copy in the archive directory.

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
- **Source issue**: issues/done/20261224-000123_db001_remove-unusable-sidecar-copies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003100_db001_remove-unusable-sidecar-copies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004400
- **Related target files**: `scripts/db/rotation.py`, `tests/db/test_db_maintenance.py`
