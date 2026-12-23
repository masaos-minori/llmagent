## Goal
- Modify: delete `PROTECTED_REASONS` and the comment saying tests pin the set.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/audit_store/retention.py`.

## Assumptions
- `rg PROTECTED_REASONS` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/audit_store/retention.py`
### Procedure
- Modify: delete `PROTECTED_REASONS` and the comment saying tests pin the set.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `PROTECTED_REASONS`, `sample(data_dir=)`, `StoreIdentity.marker_name`, `ResolveResult.run_id` and `operation_id`, `run_resolve(run_id=)`, and `client.UnavailableWriter` are removed.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg 'PROTECTED_REASONS|data_dir|marker_name|UnavailableWriter' scripts/audit_store` returns nothing and the audit tests pass.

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261223-235647_audit005_remove-unused-audit-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003054_audit005_remove-unused-audit-members.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004332
- **Related target files**: `scripts/audit_store/retention.py`
