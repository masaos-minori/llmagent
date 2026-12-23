## Goal
- Modify: send the reconcile POST directly with the control token.

## Scope
**Release unit**: change
- One target file: `tests/integration/test_call_state_crash_injection_across_processes.py`.

## Assumptions
- `request_reconcile(key)` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/integration/test_call_state_crash_injection_across_processes.py`
### Procedure
- Modify: send the reconcile POST directly with the control token.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `Logger.set_context` and `clear_context`, `_ContextFilter`, `_CONTEXT_KEYS`, `ControlClient.request_reconcile`, `POSTURE_STATUS_OK`, and `CAPABILITY_STATES` are removed.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg 'set_context|clear_context|_CONTEXT_KEYS|request_reconcile|POSTURE_STATUS_OK|CAPABILITY_STATES' scripts tests` returns nothing and the `/reconcile` route tests pass.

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
- **Source issue**: issues/done/20261224-000308_shared004_remove-unused-shared-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003152_shared004_remove-unused-shared-members.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004642
- **Related target files**: `tests/integration/test_call_state_crash_injection_across_processes.py`
