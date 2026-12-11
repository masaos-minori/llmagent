# Distinguish a persisted, a rejected, and an unknown audit append when the acknowledgement is lost

## Priority
Medium

## Summary
The audit client can report an append as refused although the Writer committed it: the client resends the same event once after a stale connection, and a duplicate `event_id` is refused, and the Writer also answers a request timeout with the same `store_refused` code while the queued write may still commit. Make the client and Writer distinguish a persisted, a rejected, and an unknown append, so an unknown result is neither called success nor reported as a clean refusal, and an unsafe resend cannot turn a committed record into a reported failure.

## Background
- `SocketWriter._exchange` sends the payload and, on `OSError` or `ProtocolError`, drops the connection and resends the identical payload once when the first connection was reused (`scripts/audit_store/socket_writer.py` lines 94-108) (Explicit in code).
- `SocketWriter.append` turns every reply that is not `ok` into `AuditUnavailableError`, naming the reply code (lines 112-120). The reply code set has no member for "already persisted" or "unknown" (`REPLY_ERRORS` in `scripts/audit_store/ipc_protocol.py` lines 43-53) (Explicit in code).
- The store rejects a duplicate `event_id` (`sqlite3.IntegrityError` becomes `AuditStoreError`, `scripts/audit_store/store.py` lines 233-234), and the Writer answers any store failure with `store_refused` (`scripts/audit_store/writer_server.py` lines 499-500). A request timeout is answered with the same code (lines 496-498) while the single store worker may still commit the queued request (Explicit in code).
- The Writer acknowledges only after commit (the original auditwriter001 Plan, archived, states "acknowledge only after commit" and accepts that an unacknowledged request is seen as a failed append). The behavior on a resend after a lost acknowledgement is not specified there or in `docs/41_db/db_10_audit_store.md` (Explicit in docs).
- `AuditEmission.emit` sets its emitted flag before the client append (`scripts/mcp_servers/audit.py` line ~295), so a refused or unknown append leaves the guard marked and a second emission is ignored with a warning (Explicit in code); the shell and file paths then report `audit_unavailable` or `applied_audit_failed` (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`).
- `tests/audit_store/test_socket_writer.py` covers a restarted Writer being reconnected once and a malformed success reply; no test injects a lost acknowledgement after commit (Explicit in tests).
- Not covered elsewhere: the Git exactly-once Plan (gitreview005) covers the Git server's use of the emission guard, not the client/Writer protocol; the audout001 documentation change covers the operator evidence rule, not the protocol (`rg` over `issues/` and `plans/`).

## Problem
After a committed append whose acknowledgement is lost, the retry gets a duplicate-event refusal or the Writer times out first, and the caller sees `AuditUnavailableError`. The record exists, yet the call reports an audit failure (`audit_unavailable`, or `applied_audit_failed` for an applied write), and an operator cannot tell a record that was never written from one that was. The uncertainty is conflated with a clean refusal.

## Reason for Change
Audit evidence is the basis for the operator step recorded in `db_10_audit_store.md`. A protocol that cannot say "unknown" makes that step guess. The condition needs a lost acknowledgement or a Writer timeout, so it is rare; the cost is a misleading failure report and an unsafe resend, which is why this is Medium.

## Implementation Intent
Reproduce the lost-acknowledgement cases with fault injection first. Then give the protocol a way to say that an append is already persisted (a resend of an event the store already holds is acknowledged as persisted, with the stored record hash) and that an outcome is unknown (a timeout or a lost reply with no later confirmation), and map both distinctly in the client. Do not clear the emission guard after an ambiguous failure. Keep the approved per-server audit-failure policies and the fail-closed intent rule unchanged.

## Target Files or Areas
- `scripts/audit_store/socket_writer.py`
- `scripts/audit_store/ipc_protocol.py`
- `scripts/audit_store/writer_server.py`
- `scripts/audit_store/client.py`
- `scripts/mcp_servers/audit.py`
- `tests/audit_store/test_socket_writer.py`
- `docs/41_db/db_10_audit_store.md`

## Required Changes
- Add fault-injection tests: a reply lost after commit, a reconnect failure, a duplicate resend, and a Writer timeout followed by a late commit.
- Define and implement the persisted-on-resend acknowledgement and the unknown state in the protocol and the client, with a typed result a caller can read.
- Make the emission guard and the callers report an unknown append distinctly from a refusal, without clearing the guard.
- Document the three states and the resend rule in `db_10_audit_store.md`.

## Constraints
- A decision on a new protocol code or reply field is the maintainer's; stop and ask rather than inventing the wire change.
- No second record is ever committed for one `event_id`; the hash chain and append-only rules stay as they are.
- Server-specific audit-failure policies (File Delete fail-closed intent, best-effort Git completion, `applied_audit_failed`) are unchanged.
- Tests use isolated stores and loopback sockets only.

## Acceptance Criteria
- A resend of a committed event is acknowledged as persisted and produces no duplicate row and no refusal.
- A timeout or lost reply with no confirmation is reported as unknown, not as success and not as a clean refusal.
- The emission guard stays set after an ambiguous failure and no silent second emission occurs.
- `uv run pytest tests/audit_store -q` and the documentation gates pass.

## Testing Expectations
Fault-injection unit tests with a stand-in Writer (like the existing stub server in `tests/audit_store/test_socket_writer.py`), a store-level duplicate test, the standard validation sequence for `scripts/`, and the documentation gates.

## Documentation Impact
`docs/41_db/db_10_audit_store.md` states the three append states and the resend rule; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` is touched only through the MCP documentation Issue `issues/20261211-103016_mcpdocs001_stale-mcp-audit-statements.md`.

## Out of Scope
- The audit-backed reconciler and the operator-resolution event (`issues/20261211-102349_audout002_audit-backed-reconciler.md`, `issues/20261211-102350_audout003_operator-resolution-audit-event.md`).
- The Git server's emission guard use (gitreview005 Plan).
- Changing the append-only guarantees, retention, or capacity policy.

## Dependencies
- N/A: none blocking. The audout001 documentation change (Plan frozen) states the evidence rule; this Issue changes the protocol it depends on and should keep that text accurate.

## Unresolved Questions
- Whether the wire format may gain a reply field or code for "already persisted" (`不明`; requires the maintainer's decision under the Writer boundary ADR).
- Whether the Writer should abandon a queued request when it answers a timeout (`Needs confirmation`; the worker's cancellation behavior was not traced).
- How the single-resend rule interacts with the Writer's request timeout and the client timeout (`Needs confirmation`).

## AI Implementation Instruction
Reproduce each case with a failing test before changing code. Do not choose a wire change yourself; ask the maintainer. Do not weaken append-only or the hash chain, and do not clear the emission guard after an ambiguous failure. Keep the approved audit-failure policies unchanged. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-103015
- **Related target files**: `scripts/audit_store/socket_writer.py`, `scripts/audit_store/ipc_protocol.py`, `scripts/audit_store/writer_server.py`, `scripts/audit_store/client.py`, `scripts/mcp_servers/audit.py`, `tests/audit_store/test_socket_writer.py`, `docs/41_db/db_10_audit_store.md`
