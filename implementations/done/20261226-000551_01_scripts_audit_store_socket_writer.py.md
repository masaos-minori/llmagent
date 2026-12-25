## Goal
Modify `_exchange` and `_open` to drop a broken connection.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/audit_store/socket_writer.py`.

## Assumptions
- None beyond the Plan.

## Design decisions
- `_exchange()` owns the sent flag; `_sent_receive` and `_send_receive` are removed.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/audit_store/socket_writer.py`
### Procedure
Move the send and receive into `_exchange` with a sent flag; drop on failure; remove the two helpers.
### Method
Direct edit.
### Details
REQ-001: Any send or receive failure or interrupt drops the connection, so a later request reads only its own reply.
REQ-002: A request not sent on a reused connection is retried once on a new one; a sent request is never resent and still raises AuditAppendUnknownError.

### Companion test files
- `tests/audit_store/test_socket_writer.py`
  - Procedure: Add late-reply, no-resend and interrupt cases; make the stub's stop() close accepted connections.
  - Validation: `uv run pytest tests/audit_store/test_socket_writer.py -q`

## Compatibility considerations
N/A: no signature, schema or setting changes.

## Security considerations
Only tightens a control; no new input or trust boundary.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store -q`

## Completion criteria
- The requirements hold and the validation passes.

## Out of Scope
- Frame protocol, reply codes, Writer server, pipelining.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261226-000624 | 20261226-000624 | Implemented and validated |
| 2 | Run the validation | Completed | 20261226-000624 | 20261226-000624 | Implemented and validated |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261226-000011_auditsock001_drop-broken-writer-connection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-000545_auditsock001_drop-broken-writer-connection.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-000551
- **Related target files**: `scripts/audit_store/socket_writer.py`, `tests/audit_store/test_socket_writer.py`
