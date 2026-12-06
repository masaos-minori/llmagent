## Goal

File the Needs Confirmation items for the reconciliation details.

## Scope
**Release unit**: F documentation

Phase 7 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 29): Modify: file the Needs Confirmation items for the reconciliation details that remain undecided.

## Assumptions

- `UNK-06` is open: what counts as evidence that a write landed when the Writer is unavailable, and how a human reconciles it, is the item to file; `not_reconcilable` and `reconciler_failed` codes exist without an audit-side rule.
- `docs/00_index.md` MCP known-issues row maps the governance doc.
- In `docs/00_governance/governance_03_issue-and-uncertainty-management.md` `NC-004` is open for the audit query interface and `SHARED-009` records that the Writer and `audit.sqlite` are not implemented. Re-measured 2026-12-06 against HEAD `7df285b9c3aa`: `NC-004` is at lines 366-368 and `SHARED-009` at lines 254-256, and the plan's citation (line 406 and line 294) is stale; line 294 is a "Priority Values" heading, not the marker. The `SHARED-009` wording is also stale: the store-side contract is implemented in `scripts/audit_store/`; what remains open is the Writer process and its IPC surface, which no code path runs.
- Correction (verified 2026-12-06): the evidence gap for the first entry is that the control contract has `not_reconcilable` and `reconciler_failed` (`scripts/shared/mcp_call_state_contract.py`) with no audit-side rule behind them, and the only implemented evidence rule is the CI/CD reconciler's outcome mapping (`scripts/mcp_servers/cicd/cicd_service_github_actions.py`). `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` states that a ledger transition proves ledger state only and that reconciling external state is a separate operator action, so that claim is what the entry registers.
- Correction (verified 2026-12-06): the second entry registers the operator step the outcome table promises ("resolved by an operator") while `docs/41_db/db_10_audit_store.md`'s runbook resolves only a store-shape mismatch by archive-and-recreate and names no per-call step; no code path changes a stored outcome.
- Correction (2026-12-06): the entries are filed without adding an inline marker to the source docs. The frozen target file for this row is the governance doc only, and the source docs state these as open design questions rather than unverified claims; `rules/tool-gates.md` requires registration for a marker, which the entries provide. If the maintainer wants the marker in the source doc, that is a separate change outside this row.
- Correction (2026-12-06): the two items to file are the evidence rule and the operator step, one entry each, because they are separate questions with different owners of the answer: `db_10` owns the audit store contract, and `db_10` also owns the operator runbook. The entries use the fifteen fields the inventory requires, in the order the doc lists them.
- Correction (verified 2026-12-06): the highest active entry is `NC-010`, so the new ids are `NC-011` and `NC-012` and they are appended at the end of Active Items. Source docs are cited by bare filename, which is what `tools/check_needs_confirmation_inventory.py` compares, and each entry carries Status, Assigned To, Last Reviewed, Priority, and Resolution Target, which the checker requires for an open item.

## Design decisions

- The governance doc is the inventory of unconfirmed claims and the docs gate reads it; shared row with Plan `auditsql003` row 59, which updates the `NC-004` evidence, so only the new items belong here.

## Alternatives considered

N/A: closing `NC-004` would decide a question owned by Plan `auditsql005`.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
Add the Needs Confirmation entries for the reconciliation evidence rule; do not close `NC-004`.

### Method
Register each item with its evidence gap and the resolution path per `rules/workflow-lifecycle.md`.

### Details
Lightweight docs row.



## Compatibility considerations

Read by the docs consistency gate for stale claims and NC markers.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs: pass, no stale claim, no unregistered NC marker.
- `uv run pytest tests/docs/test_db_ownership_boundaries.py -q`.

## Completion criteria

The reconciliation items are registered in the governance doc and `NC-004` stays open.

## Out of Scope

The `NC-004` evidence update owned by Plan `auditsql003` row 59; the query interface owned by Plan `auditsql005`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-183255 | 20261206-183255 | Documentation-only cycle. Changed file: docs/00_governance/governance_03_issue-and-uncertainty-management.md, two new Active Items entries (NC-011, NC-012). |
| 2 | Add the Needs Confirmation entries per Procedure | Completed | 20261206-183255 | 20261206-183255 | NC-011 is the audit-side evidence rule for a Writer outage, NC-012 the per-call operator step. NC-004 left open. No inline marker added to a source doc: the frozen target file is the governance doc only, recorded as a decision in Assumptions. |
| 3 | Run the docs gate (`uv run python tools/run_validation_gates.py`) | Completed | 20261206-183255 | 20261206-183255 | Docs gates pass, no stale claim, no unregistered NC marker; tests/docs/test_db_ownership_boundaries.py 6/6 pass. Full suite deferred to the single end-of-batch run for unit F. |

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
- **Requirement ID**: REQ-012; AC-8
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
