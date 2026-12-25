# Report an unknown outcome for a maintenance command that is still running

## Priority
Medium

## Summary
A maintenance command that runs longer than 5 seconds is reported as unreachable or refused while the Writer completes it. Report it as an unknown outcome, and let the CLI wait at least as long as the Writer does.

## Background
`AuditWriterServer._append()` already separates the two timeout cases with `_timeout_code()`: a cancelled job is `store_refused`, a running job is `append_unknown`.

## Problem
`Explicit in code`:

- `AuditWriterServer._maintenance_dispatch()` answers every timeout with `store_refused`. A job that had started keeps running, so a purge deletes rows, or a backup is published, after the operator was told it was refused.
- `maintenance_cli.run_command()` defaults its socket timeout to the constant `DEFAULT_REQUEST_TIMEOUT_SECONDS`, and `main()` passes no other value. It ignores the configured `request_timeout_seconds`, and prints that the maintenance socket cannot be reached when only the reply was slow.

## Reason for Change
`purge`, `verify`, `backup` and `export` grow with the store. An operator who is told a destructive command was refused may act on a wrong state.

## Implementation Intent
Use the same running/cancelled classification for maintenance jobs as for appends. The CLI timeout comes from the Writer configuration it already loads and exceeds the server's own wait, so the server's reply arrives first. A lost reply after a send is reported as an unknown outcome, not as unreachable.

## Target Files or Areas
- `scripts/audit_store/writer_server.py`
- `scripts/audit_store/maintenance_cli.py`
- `docs/41_db/db_10_audit_store.md`

## Required Changes
- Classify a maintenance timeout with `_timeout_code()`.
- Derive the CLI socket timeout from the configured `request_timeout_seconds` plus a margin.
- Separate a connect failure from a missing reply in the CLI message.

## Constraints
The reply code set is closed and pinned by a test; reuse an existing code. The single worker thread stays the only user of the store connections.

## Acceptance Criteria
- A running maintenance job that exceeds the wait is answered as unknown, never `store_refused`.
- A job cancelled before it started is still `store_refused`.
- The CLI waits longer than the configured server timeout.

## Testing Expectations
Unit tests for both timeout cases on the server and for the CLI timeout and message.

## Documentation Impact
Update the maintenance socket failure behavior: what an unknown outcome means and how the operator checks the result.

## Out of Scope
Background job tracking, progress reporting, raising the append timeout.

## Dependencies
`issues/20261226-000011_auditsock001_drop-broken-writer-connection.md`: related, no required order.

## Unresolved Questions
Whether a long command also needs its own larger server-side wait is not decided (`Needs confirmation`: no timing data for a large store).

## AI Implementation Instruction
Keep the change to timeout classification and the CLI wait. Do not add job state or new request kinds.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-000044
- **Related target files**: `scripts/audit_store/writer_server.py`, `scripts/audit_store/maintenance_cli.py`, `docs/41_db/db_10_audit_store.md`
