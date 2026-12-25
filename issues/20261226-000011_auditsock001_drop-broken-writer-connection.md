# Drop a broken Writer connection instead of reusing it

## Priority
High

## Summary
`SocketWriter` keeps its socket after a send or receive failure. Drop the connection on every transport failure, so that a later request neither reads an earlier request's reply nor stays bound to a dead socket.

## Background
The socket client is the only append path of the Agent and of every MCP process (ADR-018). Commit `c6e9b0507` added `SocketWriter._sent_receive()` to report whether the frame had been sent.

## Problem
`Explicit in code` (`scripts/audit_store/socket_writer.py`): `_sent_receive()` catches `OSError` and `ProtocolError` and returns an empty reply. `_exchange()` calls `_drop()` and retries only when an exception reaches it, so neither happens for a failed send or receive.

`Confirmed` by a reproduction against a stub Writer:

- Reply later than the client timeout: the first append raises `AuditAppendUnknownError`. The next append returns the first append's `record_hash` as its own success, and every later append returns the previous one's. A request that the Writer refuses can therefore read as persisted.
- Writer closes the connection (restart): every later append raises `AuditUnavailableError` and `is_available()` stays false. The client never reconnects.

The client timeout and `request_timeout_seconds` in `config/audit_writer.toml` are both 5 seconds, so a slow commit can produce the first case.

## Reason for Change
The first case breaks the fail-closed rule: an audit-required operation can proceed although its own record was not written. The second stops all audit-required operations in a process until that process is restarted.

## Implementation Intent
A connection with a failed or incomplete exchange is never reused. Keep the sent/not-sent distinction. A request that was never sent on a reused connection is retried once on a new one; a request that was sent is not resent.

## Target Files or Areas
- `scripts/audit_store/socket_writer.py`
- `tests/audit_store/test_socket_writer.py`

## Required Changes
- Close the socket on every send or receive failure, including a timeout.
- Retry once when the send failed on a reused connection, as the `_exchange()` docstring states.
- Remove `_send_receive()` duplication if `_open()` can share the same frame exchange.
- Fix `test_a_restarted_writer_is_reconnected_once`: the stub's `stop()` leaves the accepted connection open, so the test passes without a reconnect.

## Constraints
Do not resend a frame that may have reached the Writer. Keep `AuditAppendUnknownError` for that case. Keep the error types that callers catch.

## Acceptance Criteria
- After a timed-out append, the next append returns its own reply.
- After the Writer closes the connection, a later append succeeds against the restarted Writer in the same process.
- A sent request with no reply is not sent a second time.

## Testing Expectations
Regression tests with a stub that replies late and a stub that closes accepted connections. Run `tests/audit_store` and the audit roundtrip integration tests.

## Documentation Impact
None expected: the change restores the documented behavior. Check the append outcome text in `docs/41_db/db_10_audit_store.md`.

## Out of Scope
Frame protocol, reply codes, Writer server, request pipelining.

## Dependencies
`issues/20261226-000044_auditmaint001_wait-for-maintenance-results.md`: related timeout behavior, no required order.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Change only the client connection lifecycle and its tests. Write the two failing regression tests first. Do not weaken any refusal path.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-000011
- **Related target files**: `scripts/audit_store/socket_writer.py`, `tests/audit_store/test_socket_writer.py`
