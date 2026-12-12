# Distinguish a persisted, a rejected, and an unknown audit append when the acknowledgement is lost

## Priority
Medium

## Summary
The audit client can report an append as refused although the Writer committed it: the client resends the same event once after a stale connection, and a duplicate `event_id` is refused, and the Writer also answers a request timeout with the same `store_refused` code while the queued write may still commit. Make the client and Writer distinguish a persisted, a rejected, and an unknown append, so an unknown result is neither called success nor reported as a clean refusal, and an unsafe resend cannot turn a committed record into a reported failure. The maintainer decided on 2026-12-12 to add the wire support and a typed client result, recorded below.

## Background
Verified against master at ff3650131 (adversarial verification of 2026-12-12; labels per `skills/DESIGN.md`).

Confirmed as written:
- `SocketWriter._exchange` sends the payload and, on `OSError` or `ProtocolError`, drops the connection and resends the identical payload once when the first connection was reused (`scripts/audit_store/socket_writer.py`) (Explicit in code).
- `SocketWriter.append` turns every reply that is not `ok` into `AuditUnavailableError`; the closed reply code set `REPLY_ERRORS` in `scripts/audit_store/ipc_protocol.py` has no member for "already persisted" or "unknown" (Explicit in code).
- `event_id` is the primary key of `audit_events` (`scripts/audit_store/ddl.py`), so a duplicate raises `sqlite3.IntegrityError`, which `AuditStore.append` rolls back and re-raises as `AuditStoreError`; the Writer answers any store failure, and a request timeout, with `store_refused` (Explicit in code).
- The Writer acknowledges only after commit; the behavior on a resend after a lost acknowledgement is not specified in `docs/41_db/db_10_audit_store.md` or in ADR-018 (Explicit in docs).
- `AuditEmission.emit` sets its emitted flag before the client append (`scripts/mcp_servers/audit.py`), so a refused or unknown append leaves the guard set (Explicit in code).
- `tests/audit_store/test_socket_writer.py` covers a reply timeout, a closed connection, a restarted Writer reconnected once, and a malformed success reply; no test injects a lost acknowledgement after commit (Explicit in tests).

Answers and corrections from verification:
- Timeout semantics (answers the second open question): on a Writer-side timeout `asyncio.wait_for` cancels the wrapped future, and the single worker skips a job it has not started (`set_running_or_notify_cancel`), so that job is never written. A job already running is not cancelled and commits. The append is therefore unknown only when the job was already running at the timeout (Explicit in code, `scripts/audit_store/writer_server.py`).
- Timeout interaction (third open question): the client's socket timeout default and the Writer's `request_timeout_seconds` are both 5 seconds (`scripts/audit_store/ipc_protocol.py`, `config/audit_writer.toml`), so the client can time out first, drop the connection, and resend while the first request is queued or running (Strongly implied by code; to be pinned by fault injection).
- The store connection is owned by the Writer's worker thread, so a duplicate check must run inside `AuditStore.append`, not in the asyncio handler (Explicit in code).
- A resend of an already committed intent record while the store is at critical capacity is refused with `capacity_critical` before it reaches the store, because the capacity check comes first in `_append` (Explicit in code). This stays a clean refusal in this issue.
- About 20 modules catch `AuditUnavailableError`; a subclass keeps every existing handler working. `REPLY_ERRORS` is pinned by `tests/audit_store/test_ipc_protocol.py`, and the refusal tests of the client and the maintenance CLI parametrize over it (Explicit in code and tests).
- `scripts/mcp_servers/audit.py` needs no code change: the guard already stays set after any failed append (Explicit in code). The guard test belongs in `tests/mcp_servers/test_audit_redaction.py` (class `TestAuditEmission`).
- Not covered elsewhere: no open Issue or Plan changes the client or Writer protocol (`rg` over `issues/` and `plans/`); the audit-backed reconciler and operator-resolution Plans edit the maintenance modules, not these.

## Problem
After a committed append whose acknowledgement is lost, the retry gets a duplicate-event refusal or the Writer times out first, and the caller sees `AuditUnavailableError`. The record exists, yet the call reports an audit failure, and an operator cannot tell a record that was never written from one that was. The uncertainty is conflated with a clean refusal.

## Reason for Change
Audit evidence is the basis for the operator step recorded in `db_10_audit_store.md`. A protocol that cannot say "unknown" makes that step guess. The condition needs a lost acknowledgement or a Writer timeout, so it is rare; the cost is a misleading failure report and an unsafe resend, which is why this is Medium.

## Implementation Intent
Maintainer decision of 2026-12-12 (wire addition plus a typed client result): the Writer acknowledges a resend of an event the store already holds, with identical content, as `ok` with the stored record hash and a new reply field that marks it persisted. For a request timeout the Writer answers a new reply code for an unknown outcome when the job was already running, and keeps `store_refused` when the job was abandoned before it started. The client raises a subclass of `AuditUnavailableError` for an unknown append (a reply of the new code, or a request sent with no reply) and keeps the plain error for an unreachable Writer and for typed refusals. Reproduce the lost-acknowledgement cases with fault injection first. Callers' response codes (`audit_unavailable`, `applied_audit_failed`) and the emission guard stay as they are; mapping the new subclass to caller-facing codes is a follow-up Issue. The per-server audit-failure policies and the fail-closed intent rule are unchanged.

## Target Files or Areas
Confirmed likely areas: `scripts/audit_store/ipc_protocol.py`, `scripts/audit_store/store.py`, `scripts/audit_store/writer_server.py`, `scripts/audit_store/client.py`, `scripts/audit_store/socket_writer.py`, the tests `tests/audit_store/test_ipc_protocol.py`, `tests/audit_store/test_store.py`, `tests/audit_store/test_writer_server.py`, `tests/audit_store/test_socket_writer.py`, `tests/mcp_servers/test_audit_redaction.py`, and `docs/41_db/db_10_audit_store.md`.

## Required Changes
- Add the new reply code and the persisted reply field to the protocol.
- Make `AuditStore.append` recognize a duplicate `event_id` with identical content and return the stored record hash, and still refuse a duplicate with different content.
- Make the Writer acknowledge a persisted resend and answer the unknown code for a timeout of a running job.
- Add the typed unknown error to the client and raise it where an append was sent without a reply or the Writer said unknown.
- Add fault-injection tests: a reply lost after commit, a reconnect failure, a duplicate resend, and a Writer timeout followed by a late commit.
- Add a guard test that the emission guard stays set after an unknown append.
- Document the three states and the resend rule in `db_10_audit_store.md`.

## Constraints
- The wire change is the one decided above; do not add other codes or fields.
- No second record is ever committed for one `event_id`; the hash chain and append-only rules stay as they are.
- Server-specific audit-failure policies (File Delete fail-closed intent, best-effort Git completion, `applied_audit_failed`) are unchanged.
- Tests use isolated stores and loopback sockets only.

## Acceptance Criteria
- A resend of a committed event is acknowledged as persisted and produces no duplicate row and no refusal; a duplicate `event_id` with different content is refused.
- A timeout of a running job, or a lost reply with no confirmation, is reported as unknown, not as success and not as a clean refusal; a job abandoned before it started stays a refusal.
- The emission guard stays set after an ambiguous failure and no silent second emission occurs.
- `uv run pytest tests/audit_store -q` and the documentation gates pass.

## Testing Expectations
Fault-injection unit tests with a stand-in Writer (like the existing stub server in `tests/audit_store/test_socket_writer.py`), a store-level duplicate test, the standard validation sequence for `scripts/`, and the documentation gates.

## Documentation Impact
`docs/41_db/db_10_audit_store.md` states the three append states and the resend rule. `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` is touched only through the MCP documentation Issue `issues/20261211-103016_mcpdocs001_stale-mcp-audit-statements.md`.

## Out of Scope
- The audit-backed reconciler and the operator-resolution event (planned separately).
- Mapping the new unknown error to caller-facing response codes (follow-up Issue).
- The Git server's emission guard use (gitreview005 Plan).
- Changing the append-only guarantees, retention, or capacity policy.

## Dependencies
- None required. The documentation change of `issues/done/20261210-143551_audout001_audit-outage-evidence.md` is already in master. The audout002 and audout003 Plans edit other modules of `scripts/audit_store/` (maintenance) and the same document in other places; they need no order.

## Unresolved Questions
- Whether ADR-018, which describes typed refusals and acknowledgement after commit, needs an amendment note for the added code and field (`不明`; the maintainer decides).
- Whether a resend of a committed intent record while the store is critical should be acknowledged as persisted instead of `capacity_critical` (`不明`; left as a clean refusal here).

## AI Implementation Instruction
Reproduce each case with a failing test before changing code. Implement only the decided wire addition. Do not weaken append-only or the hash chain, and do not clear the emission guard after an ambiguous failure. Keep the approved audit-failure policies unchanged. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-103015
- **Related target files**: scripts/audit_store/ipc_protocol.py, scripts/audit_store/store.py, scripts/audit_store/writer_server.py, scripts/audit_store/client.py, scripts/audit_store/socket_writer.py, docs/41_db/db_10_audit_store.md
