# Record the audit-side evidence rule for a Writer outage and the per-call operator resolution step

## Priority
Medium

## Summary
Two open Needs-Confirmation entries, NC-011 and NC-012, leave the Writer-outage reconciliation contract undefined on the audit side. Obtain the maintainer's decision on what evidence shows that a write landed when the Audit Writer was unavailable, then on the per-call operator step that resolves a no-auto-retry outcome, and record both in `docs/41_db/db_10_audit_store.md`. The two are one decision chain (NC-011 blocks NC-012) with one owning document, so they are filed together.

## Background
- NC-011 (`docs/00_governance/governance_03_issue-and-uncertainty-management.md`, status open, assigned to the maintainer, last reviewed 2026-12-06): `not_reconcilable` and `reconciler_failed` are control codes in `scripts/shared/mcp_call_state_contract.py` with no audit-side rule behind them. The only implemented evidence rule is the CI/CD reconciler's outcome mapping in `scripts/mcp_servers/cicd/cicd_service_github_actions.py`, which answers for one tool. A ledger transition proves ledger state only (Explicit in docs and code).
- The audit read path exists and is the bounded query command stated by `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, so a query can show the record a call appended, but no rule states what that record proves when the Writer was unavailable during the call (Explicit in docs).
- NC-012 (same ledger, open, `Related NC: NC-011`): `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` says `applied_audit_failed` is resolved by an operator. The runbook in `docs/41_db/db_10_audit_store.md` resolves a store-shape mismatch by archive-and-recreate and names no per-call step. No code path changes a stored outcome, and the store is never rebuilt from a source (Explicit in docs; code claim as stated by the ledger).
- NC-011 carries `Blocking: NC-012`, and NC-012's required action says the step depends on the NC-011 evidence rule.
- `issues/20261210-093032_adrstat001_audit-writer-status-drift.md` lists NC-011 and NC-012 as out of scope for its own edits; this issue owns them.

## Problem
A reconciliation result is reported with codes whose conditions are undefined for the audit side, and the outcome table names an operator resolution path that no document defines. A reader cannot tell what evidence a resolution requires for a Writer outage, and two operators can resolve the same call differently while the record is the only trace of the decision.

## Reason for Change
Both entries are open decisions assigned to the maintainer and carry no time limit. They are filed now so the decision is tracked as work rather than only as ledger text. No runtime defect is claimed: this is a missing normative rule, not a reproduced failure.

## Implementation Intent
Decision first, documentation second. The maintainer defines the evidence rule (NC-011); the rule is recorded in `db_10_audit_store.md`, which owns the event contract. The per-call operator step (NC-012) is then written in the same document's runbook against that rule, and `mcp_02_03_audit-logging-and-errors.md` links to it instead of restating it. Each ledger entry is removed only when its Resolution Target is met. Code changes are not part of this issue unless the maintainer's decision requires them, in which case they are split into a separate issue.

## Target Files or Areas
- `docs/41_db/db_10_audit_store.md` (primary owner)
- `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
- `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` (NC-011 source location)
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (remove NC-011 and NC-012 on resolution)
- Read only: `scripts/shared/mcp_call_state_contract.py`, `scripts/mcp_servers/cicd/cicd_service_github_actions.py`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`

## Required Changes
- Obtain the maintainer's decision for the NC-011 evidence rule and record it in `db_10_audit_store.md`.
- After that, obtain the NC-012 per-call operator resolution step (no automatic retry) and record it in the same document's runbook.
- Align `mcp_02_03_audit-logging-and-errors.md` and `db_09_mcp_dedup_and_execution_snapshot.md` with the recorded rule by reference.
- Remove NC-011, then NC-012, from the ledger once each Resolution Target is met.

## Constraints
- Do not invent the rule, the operator step, an approver, or a date. Without an explicit maintainer decision, stop and report the item as blocked.
- Do not infer a decision from Git history or from test success.
- Follow the docs content policy: state intent, boundaries and failure behavior; do not duplicate implementation detail.
- Order is fixed: NC-011 before NC-012.

## Acceptance Criteria
- [ ] `db_10_audit_store.md` states what evidence shows a write landed when the Writer was unavailable, or the item is reported as blocked with the open question.
- [ ] `db_10_audit_store.md` states the per-call operator step for a no-auto-retry outcome and what it resolves against when the audit record is missing.
- [ ] No document names a resolution path that another document does not define.
- [ ] NC-011 and NC-012 are removed from the ledger only when their Resolution Targets are met.
- [ ] The documentation validation gates pass.

## Testing Expectations
Documentation-only unless the decision requires a code change. Run `uv run python tools/run_validation_gates.py` after `git add -N` of any new file, plus `uv run python tools/check_issue_inventory_conformance.py` and `uv run python -m tools.check_known_deviation_sync`. Record the actual commands and exit codes. Note that `check_issue_inventory_conformance.py` already exits 1 on MCP-003 (see `issues/20261210-094739_ci004_governance-docs-content-failures.md`); that failure is not caused by this issue.

## Documentation Impact
Yes. `db_10_audit_store.md` gains the evidence rule and the per-call operator step (failure behavior, operational notes). The ledger loses NC-011 and NC-012 on resolution.

## Out of Scope
- Implementing a new reconciler, changing stored outcomes, or rebuilding the store from a source.
- ADR-018, ADR-001 and ADR-012 status edits (`issues/20261210-093032_adrstat001_audit-writer-status-drift.md`).
- AAL-021 to AAL-023, AAL-044, NC-015, and the Shell sandbox entries (`issues/20261210-143611_shellnc001_shell-prod-preconditions.md`).

## Dependencies
- Related, not blocking: `issues/20261210-093032_adrstat001_audit-writer-status-drift.md` (it explicitly leaves NC-011 and NC-012 to this issue; the two touch different files).
- External: a maintainer decision for each entry.

## Unresolved Questions
- 不明: what evidence rule the maintainer approves for a Writer outage (NC-011).
- 不明: the per-call operator resolution step and what it resolves against when the audit record is missing (NC-012).
- Assumption: the code-side claims of NC-012 ("no code path changes a stored outcome") are taken from the ledger and were not re-verified when this issue was filed.

## AI Implementation Instruction
Do not write the evidence rule or the operator step yourself. Ask the maintainer, record only the stated decision, and keep the edits to the files listed under Target Files. Stop and report if no decision is given. Do not touch unrelated ADR or ledger entries. Do not commit or push unless instructed.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-143551
- **Related target files**: `docs/41_db/db_10_audit_store.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
