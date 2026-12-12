# Implement an audit-query-backed reconciler for write calls after a Writer outage

## Priority
Low

## Summary
The audit-side evidence rule for a Writer outage is documented (`docs/41_db/db_10_audit_store.md`, "Writer outage evidence"), but no code applies it: the only registered reconciler is the CI/CD dispatch reconciler, and every other tool reports `not_reconcilable`. Implement a reconciler that reads the audit trail and returns the documented `ReconcileEvidence` result without ever authorizing re-execution. The existing bounded query cannot carry the evidence the rule needs, so the query contract is extended first (maintainer decision of 2026-12-12, recorded below).

## Background
Verified against master at 9346491e3 (adversarial verification of 2026-12-12; labels per `skills/DESIGN.md`).

Confirmed as written:
- The rule maps a completion record with an applied-type `write_outcome` to `evidence_found`, an intent record only or no record to `no_evidence`, conflicting completions for one operation to `ambiguous`, and an impossible query to `unverifiable` (Explicit in docs; the section is already in master since commit f3286249f).
- `Reconciler.reconcile(tool_name, call_key, snapshot)` and `RECONCILE_OUTCOMES` are defined in `scripts/shared/mcp_call_state_contract.py`. The only implementation is `DispatchReconciler` in `scripts/mcp_servers/cicd/cicd_service_github_actions.py`, registered in `scripts/mcp_servers/cicd/cicd_server.py` (Explicit in code).
- Declared `reconciliation_policy` values across the MCP tools: 39 `not_required`, 15 `local_state`, 10 `external_state` (Operationally observed with `rg`, re-run).
- The filter whitelist of `scripts/audit_store/maintenance_query.py` includes `request_id` and `operation_id`, and the reply omits `idempotency_key_hash` (Explicit in code and `docs/22_mcp/mcp_06_05_reading-audit-logs.md`).

Corrections found by verification:
- The original Problem said the control codes `not_reconcilable` and `reconciler_failed` are not produced. They are: `build_reconcile` in `scripts/mcp_servers/control_api.py` reports `not_reconcilable` when no reconciler is registered for the tool, and `reconciler_failed` when the reconciler raises or returns an outcome outside the vocabulary (Explicit in code). The remaining gap is that it never reads the tool's declared `reconciliation_policy`, so a tool declaring `not_required` with a registered reconciler is not reported as `not_reconcilable`.
- The reconciler registry is per MCP server process (`register_reconciler`, `_reconcilers` in `control_api.py`), so the reconciler runs in each MCP server, not in the Agent (Explicit in code). This answers the first original open question.
- The documented dependency on `issues/done/20261210-143551_audout001_audit-outage-evidence.md` is already satisfied in master: the rule text is in `docs/41_db/db_10_audit_store.md`. The audout001 Plan still shows every Execution Status row as `Pending` (Explicit in data).

What the existing query path cannot do (Explicit in code, `scripts/audit_store/maintenance_query.py` and `scripts/audit_store/maintenance_protocol.py`):
- The reply carries 17 identification fields (an owner decision of 2026-12-08, pinned by tests). It has no `outcome`, no `write_outcome`, and no `details_json`, so an intent record and a completion record cannot be told apart and an applied-type outcome cannot be read.
- One filter column per query. `idempotency_key_hash` is not a filter column, although the stored hash is the only link from a call key to its audit rows.
- Every completed query run appends one `maintenance_op` record through the normal append path, so the path is not free of store writes.
- It is served on the maintenance socket (mode 0600, kernel-credential uid allow-list that resolves to the Writer's effective uid when empty, as the runtime list does). The runtime `AuditClient` offers append only.

What `reconcile` receives (Explicit in code): `call_key`, which is the `x-idempotency-key` value, the tool name, and the execution snapshot (deployment fingerprints only). The ledger row carries `created_epoch` but no `request_id` or `operation_id`. The audit record stores `sha256(key)` (`idempotency_key_hash` in `scripts/mcp_servers/audit.py`). That the ledger key and the audit key are the same header value is Strongly implied by code and must be pinned by a test.

Intent records are `mcp_tool_exec` or `tool_exec` events with outcome `allowed`; every other record of the operation is a completion record (Explicit in code, `scripts/audit_store/writer_server.py`).

## Problem
After a Writer outage, an operator resolves each call by hand because no reconciler reports audit-side evidence. The bounded query cannot supply that evidence (no outcome fields, no lookup by call key), and the reconcile inputs carry no `request_id`, so the reconciler cannot be written against the existing query contract.

## Reason for Change
The documentation fixes the rule; code that applies it removes the manual lookup for the common case. It is optional hardening, not a defect, so the priority stays Low.

## Implementation Intent
Maintainer decision of 2026-12-12 (contract extension plus reconciler): extend the query contract with an `idempotency_key_hash` filter and the `outcome` and `write_outcome` reply fields; add one read-only reconciler that looks a call up by the hash of its call key over a bounded period starting at the ledger row's creation time and maps the rows to the documented results; register it once at the server bootstrap for every tool whose `reconciliation_policy` is not `not_required` and that has no reconciler yet; let the control API apply the declared policy. The reconciler reaches the Writer through the maintenance socket, and the one `maintenance_op` record each run appends is accepted. It never re-executes a call and never changes a stored outcome.

## Target Files or Areas
Confirmed likely areas (the plan fixes the exact rows): `scripts/audit_store/maintenance_query.py`, `scripts/audit_store/maintenance_protocol.py`, `scripts/mcp_servers/control_api.py`, `scripts/mcp_servers/server.py`, a new reconciler module under `scripts/mcp_servers/`, the tests of the query and protocol contract under `tests/audit_store/`, the control API and reconciler tests under `tests/mcp_servers/`, `docs/41_db/db_10_audit_store.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`.

## Required Changes
- Add `idempotency_key_hash` to the query filter whitelist and `outcome` and `write_outcome` to the query reply fields, keeping the closed, parameterized statement and the reply size bound.
- Define the row-to-result mapping exactly as the documented table states it, with intent records told apart by `outcome` `allowed`.
- Add the reconciler: look the call up by `sha256(call_key)`, treat an unreachable Writer, a period beyond the query bound, or a truncated reply as `unverifiable`, and never call a tool handler.
- Register it for the tools that declare `local_state` or `external_state` without disturbing an existing registration such as the dispatch reconciler.
- Make the control API report `not_reconcilable` for a tool that declares no reconciliation and keep a blocking socket call off the event loop.
- Add tests for each of the four results, the no-replay guarantee, the unreachable Writer, and the two codes.

## Constraints
- Read-only with respect to tool execution, the dedup ledger transitions, and stored outcomes: no automatic retry and no rewrite. The one `maintenance_op` record each query run appends is accepted (decision of 2026-12-12).
- Keep the statement closed and parameterized; the filter whitelist and reply fields change only as listed, with the justification recorded here.
- The owner decision of 2026-12-08 on the 17 reply fields is superseded for the two added fields by the decision of 2026-12-12.
- Follow `docs/41_db/db_10_audit_store.md` "Writer outage evidence" and update it to state the implemented behavior.
- Do not change the dedup ledger transitions or the audit schema.

## Acceptance Criteria
- Each of `evidence_found`, `no_evidence`, `ambiguous`, and `unverifiable` is produced from a fixture of audit rows.
- No result path re-executes a tool call.
- `not_reconcilable` and `reconciler_failed` follow the documented conditions, including a tool that declares no reconciliation.
- The query reply carries `outcome` and `write_outcome`, and the query filters on `idempotency_key_hash`, with the contract tests, the export field test, and the full-cap reply size test updated and passing.

## Testing Expectations
Unit tests with stand-in audit rows for each result, a test that an unreachable Writer gives `unverifiable`, a test that the ledger key and the stored hash agree, the contract tests for the query and protocol, and the standard validation sequence.

## Documentation Impact
`docs/41_db/db_10_audit_store.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` state the implemented behavior; no new decision text beyond the recorded decision.

## Out of Scope
- An operator-resolution audit event (`issues/20261211-102350_audout003_operator-resolution-audit-event.md`).
- Changing the dedup ledger transitions or stored outcomes.
- Adding an intent phase to `file_write`, `git`, and `shell`.

## Dependencies
- None required. The documentation change of `issues/done/20261210-143551_audout001_audit-outage-evidence.md` is already in master; its Plan still lists its steps as `Pending`, and the two do not need an order.

## Unresolved Questions
- Which `write_outcome` values count as applied-type (`不明`; the documents name the term but not the set).
- Whether the full-cap reply still fits the 1 MiB maintenance frame with the two added fields (`不明`; measure in the contract test).
- Whether a no-record `no_evidence` for a tool whose retry policy is `same_logical_call_only` should stay `no_evidence` (`不明`; the control API moves the row the same way for every result, and this issue does not change that).

## AI Implementation Instruction
Confirm the target files in the plan phase before coding; keep the reconciler read-only; do not change stored outcomes, the dedup transitions, or the audit schema.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-102349
- **Related target files**: scripts/audit_store/maintenance_query.py, scripts/audit_store/maintenance_protocol.py, scripts/mcp_servers/control_api.py, scripts/mcp_servers/server.py, docs/41_db/db_10_audit_store.md, docs/22_mcp/mcp_06_05_reading-audit-logs.md, docs/22_mcp/mcp_02_03_audit-logging-and-errors.md
