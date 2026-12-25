## Goal
Modify the operator runbook call.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- See the Plan Design section.

## Alternatives considered
N/A: small single-module change.

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`
### Procedure
State that the operator passes the server's loaded `DedupStoreConfig`.
### Method
Direct edit.
### Details
REQ-001: Signature change.

## Compatibility considerations
N/A: small single-module change.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py --base HEAD`

## Completion criteria
- REQ-001 holds and the validation passes.

## Out of Scope
- Other files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-220045 | 20261225-220045 | implemented and validated |
| 2 | Run the validation | Completed | 20261225-220045 | 20261225-220045 | implemented and validated |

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
- **Source issue**: issues/20261225-211413_dedupres001_resolve-dedup-with-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-215633_dedupres001_resolve-dedup-with-config.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-215640
- **Related target files**: `docs/41_db/db_08_active_databases.md`
