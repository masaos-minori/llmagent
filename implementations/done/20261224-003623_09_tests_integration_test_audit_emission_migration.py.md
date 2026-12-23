## Goal
- Modify: submit _append_core to append_executor in the cross-thread ordering test.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `tests/integration/test_audit_emission_migration.py`.

## Assumptions
- asyncio.gather of append_event_async (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/integration/test_audit_emission_migration.py`
### Procedure
- Modify: submit _append_core to append_executor in the cross-thread ordering test.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: check_approval and append_event_async are removed and no test or document refers to them.
- `REQ-002`: Append ordering and single-worker coverage remain.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- rg -n -e '\bcheck_approval\b' -e 'append_event_async' scripts tests docs registry finds nothing.
- The ordering tests still assert submission order on the audit-append worker.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-013258 | 20261224-013258 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-013258 | 20261224-013258 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-013258 | 20261224-013258 |  |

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
- **Source issue**: issues/done/20261223-234829_mcpcall006_remove-test-only-wrappers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001650_mcpcall006_remove-test-only-wrappers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003623
- **Related target files**: `tests/integration/test_audit_emission_migration.py`
