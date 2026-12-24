## Goal
- Modify: log in the worker `except` and on maintenance timeout.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/audit_store/writer_server.py`, with its companion tests.

## Assumptions
- `item.future.set_exception(exc)` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/audit_store/writer_server.py`
### Procedure
- Modify: log in the worker `except` and on maintenance timeout.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: A failed append or maintenance job produces one error record naming the exception type, including after the request timed out.
- `REQ-002`: Replies are unchanged and no event content is logged.
- Design (from the Plan): In the worker loop's `except`, log at error level the job kind and exception type; add the message only for `AuditStoreError`, whose text names no event content. `AuditPersistedDuplicateError` is a successful resend and is not logged as an error. Logging in the worker also records a failure that happens after the requester timed out. `_maintenance_dispatch` logs a warning on timeout. Replies are unchanged.

### Companion test files
- `tests/audit_store/test_writer_server.py`
  - Procedure: Modify: add the logging cases.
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
- Forced-failure tests assert one record for append, maintenance, and late failure.
- The same tests assert the reply code and that payload values are absent from the log.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-125951 | 20261224-125951 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-125951 | 20261224-125951 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-125951 | 20261224-125951 |  |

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
- **Source issue**: issues/20261224-115023_auditlog001_log-writer-store-failures.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-120205_auditlog001_log-writer-store-failures.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-121347
- **Related target files**: `scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`
