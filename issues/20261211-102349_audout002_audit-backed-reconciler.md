# Implement an audit-query-backed reconciler for write calls after a Writer outage

## Priority
Low

## Summary
The audit-side evidence rule for a Writer outage is now documented (`docs/41_db/db_10_audit_store.md`, "Writer outage evidence"), but no code applies it: the only registered reconciler is the CI/CD dispatch reconciler, and every other tool reports `unverifiable`. Implement a reconciler that reads the audit trail through the existing bounded query path and returns the documented `ReconcileEvidence` result, without ever authorizing re-execution.

## Background
- The rule maps a completion record with an applied-type `write_outcome` to `evidence_found`, an intent record only or no record to `no_evidence`, conflicting completions for one operation to `ambiguous`, and an impossible query to `unverifiable` (Explicit in docs).
- `Reconciler.reconcile(tool_name, call_key, snapshot)` and `RECONCILE_OUTCOMES` are defined in `scripts/shared/mcp_call_state_contract.py`; the only implementation is `DispatchReconciler` in `scripts/mcp_servers/cicd/cicd_service_github_actions.py`, which answers for `trigger_workflow` and returns `unverifiable` for any other tool (Explicit in code).
- The query surface is the bounded read path of the Audit Writer; its filter whitelist includes `request_id` and `operation_id` (`scripts/audit_store/maintenance_query.py`) and the reply omits `idempotency_key_hash` (Explicit in code and `docs/22_mcp/mcp_06_05_reading-audit-logs.md`).
- Declared `reconciliation_policy` values across the MCP tools: 39 `not_required`, 15 `local_state`, 10 `external_state` (Operationally observed with `rg`).

## Problem
After a Writer outage, an operator resolves each call by hand because no reconciler reports audit-side evidence, and the control codes `not_reconcilable` and `reconciler_failed` are not produced from the documented conditions.

## Reason for Change
The documentation fixes the rule; code that applies it removes the manual lookup for the common case. It is optional hardening, not a defect.

## Implementation Intent
Add one reconciler that queries by `request_id` or `operation_id` for the call's period and maps the rows to the documented results, registered at the control-API registry seam for the tools whose `reconciliation_policy` is not `not_required`. Keep it read-only and never let a result trigger a replay.

## Target Files or Areas
Unknown (to be confirmed by the plan). Likely areas: `scripts/shared/mcp_call_state_contract.py`, the control-API registry seam of the MCP servers, `scripts/audit_store/`, and the tests for them.

## Required Changes
- Define the query-to-result mapping exactly as the documented table states it.
- Register the reconciler for the tools that declare `local_state` or `external_state`.
- Produce `not_reconcilable` and `reconciler_failed` under the documented conditions.
- Add tests for each of the four results and for the no-replay guarantee.

## Constraints
- Read-only: no store write, no stored outcome rewrite, no automatic retry.
- Use the existing bounded query path; no new SQL surface and no change to the whitelist unless justified.
- Follow `docs/41_db/db_10_audit_store.md` "Writer outage evidence" and update it only if the implementation shows the rule is incomplete.

## Acceptance Criteria
- Each of `evidence_found`, `no_evidence`, `ambiguous`, and `unverifiable` is produced from a fixture of audit rows.
- No result path re-executes a tool call.
- `not_reconcilable` and `reconciler_failed` follow the documented conditions.

## Testing Expectations
Unit tests with stand-in audit rows for each result, a test that an unreachable Writer gives `unverifiable`, and the standard validation sequence.

## Documentation Impact
`docs/41_db/db_10_audit_store.md` and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` state the implemented behavior; no new decision text.

## Out of Scope
- An operator-resolution audit event (`issues/20261211-102350_audout003_operator-resolution-audit-event.md`).
- Changing the dedup ledger transitions or stored outcomes.

## Dependencies
- Depends on the documentation change of `issues/done/20261210-143551_audout001_audit-outage-evidence.md`, now planned (the Plan for audout001 must land first).

## Unresolved Questions
- Whether the reconciler runs in the Agent or in each MCP server (`不明`; the control-API registry seam is per server).
- Whether `file_write`, `git`, and `shell`, which have no intent phase, should add one (`不明`; out of scope here).

## AI Implementation Instruction
Confirm the target files in the plan phase before coding; keep the reconciler read-only; do not change stored outcomes or the audit schema.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-102349
- **Related target files**: N/A: not yet confirmed
