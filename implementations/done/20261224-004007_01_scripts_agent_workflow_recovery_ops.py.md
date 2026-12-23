## Goal
- Modify: remove the missing-lease branch, type `lease_expires_at` as `str`, and drop the lease-less docstring text.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/workflow/recovery_ops.py`, with its companion tests.

## Assumptions
- _classify_running_attempts; schema_sql attempts.lease_expires_at NOT NULL (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/workflow/recovery_ops.py`
### Procedure
- Modify: remove the missing-lease branch, type `lease_expires_at` as `str`, and drop the lease-less docstring text.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: Classification always parses `lease_expires_at`, typed `str`, with unchanged stale, live, and unparseable results.
- `REQ-002`: No lease-less wording remains in the workflow sources or recovery tests.

### Companion test files
- `tests/agent/workflow/test_stale_recovery_lease.py`
  - Procedure: Modify: make the seed lease and owner required and remove the legacy no-lease comments and docstrings.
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
- Recovery tests pass with the same counts.
- `rg -ni -e lease-less -e no-lease scripts/agent/workflow tests/agent/workflow` finds nothing.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-015620 | 20261224-015620 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-015620 | 20261224-015620 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-015620 | 20261224-015620 |  |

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
- **Source issue**: issues/done/20261223-235210_workflow001_remove-leaseless-recovery-branch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002403_workflow001_remove-leaseless-recovery-branch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004007
- **Related target files**: `scripts/agent/workflow/recovery_ops.py`, `tests/agent/workflow/test_stale_recovery_lease.py`
