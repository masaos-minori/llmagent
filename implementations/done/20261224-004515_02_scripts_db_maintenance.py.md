## Goal
- Modify: add `retention_guard`, `delete_by_age`, and `delete_beyond_limit` with their imports and drop the `db.retention` import.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/db/maintenance.py`.

## Assumptions
- `from db.retention import` line (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/db/maintenance.py`
### Procedure
- Modify: add `retention_guard`, `delete_by_age`, and `delete_beyond_limit` with their imports and drop the `db.retention` import.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The three functions live in `db.maintenance` and `db/retention.py` is deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg 'db\.retention' scripts tests` returns nothing, `maintenance.py` stays under 32768 bytes, and retention tests pass.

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
- **Source issue**: issues/done/20261224-000126_db004_merge-db-retention-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003120_db004_merge-db-retention-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004515
- **Related target files**: `scripts/db/maintenance.py`
