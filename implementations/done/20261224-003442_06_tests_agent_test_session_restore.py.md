## Goal
- Modify: replace the two counter assertions with the existing log-record check.

## Scope
**Release unit**: change
- One target file: `tests/agent/test_session_restore.py`.

## Assumptions
- skipped_no_session_count assertions (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/agent/test_session_restore.py`
### Procedure
- Modify: replace the two counter assertions with the existing log-record check.
### Method
- Direct edit of the file.
### Details
- `REQ-002`: `strict_mode`, `roles_source` and the skipped-row counters are removed from the session and the repository.
- `REQ-003`: A skipped write still logs a warning.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg -e 'strict_mode' -e 'roles_source' -e 'skipped_no_session' -e 'skipped_invalid_role' scripts/agent/session.py scripts/agent/session_message_repo.py tests/agent` finds nothing that refers to the session or message repository.
- Tests assert the warning for a missing session id and for an invalid role.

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: issues/done/20261223-234642_session001_remove-unused-session-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001139_session001_remove-unused-session-members.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003442
- **Related target files**: `tests/agent/test_session_restore.py`
