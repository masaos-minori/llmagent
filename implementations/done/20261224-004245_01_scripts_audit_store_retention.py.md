## Goal
- Modify: replace `_covered_by_hold` with a public `scope_covers(scopes, stream_id)` and use it in `run_purge`.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/audit_store/retention.py`.

## Assumptions
- `_covered_by_hold`, `covered_by_hold` parameter of `protected_row` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/audit_store/retention.py`
### Procedure
- Modify: replace `_covered_by_hold` with a public `scope_covers(scopes, stream_id)` and use it in `run_purge`.
### Method
- Direct edit of the file.
### Details
- `REQ-002`: One hold-coverage function exists, shared by purge and verification.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg 'def .*covered_by_hold' scripts/audit_store` returns no duplicate definition.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-021721 | 20261224-021721 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-021721 | 20261224-021721 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-021721 | 20261224-021721 |  |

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
- **Source issue**: issues/done/20261223-235643_audit001_honor-holds-in-verify.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003028_audit001_honor-holds-in-verify.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004245
- **Related target files**: `scripts/audit_store/retention.py`
