## Goal
- Modify: delete `covered_by_hold` and the `covered` parameter, and have `verify_stream` and `verify_recent` call `retention.scope_covers` on the hold rows.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/audit_store/integrity.py`, with its companion tests.

## Assumptions
- `rg 'verify_stream' scripts tests` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/audit_store/integrity.py`
### Procedure
- Modify: delete `covered_by_hold` and the `covered` parameter, and have `verify_stream` and `verify_recent` call `retention.scope_covers` on the hold rows.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `verify_stream` determines hold coverage itself and has no `covered` parameter.
- `REQ-002`: One hold-coverage function exists, shared by purge and verification.

### Companion test files
- `tests/audit_store/test_integrity.py`
  - Procedure: Modify: add a held-stream gap case that goes through `verify_stream`.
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
- A held stream with a gap reports `protected_gap` from both `verify_stream` and `verify_all`.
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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/done/20261223-235643_audit001_honor-holds-in-verify.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003028_audit001_honor-holds-in-verify.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004245
- **Related target files**: `scripts/audit_store/integrity.py`, `tests/audit_store/test_integrity.py`
