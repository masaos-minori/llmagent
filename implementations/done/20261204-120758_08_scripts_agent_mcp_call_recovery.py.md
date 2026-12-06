## Goal

Make recovery outcome-aware and idempotent per operation.

## Scope
**Release unit**: C replay and recovery gate

Phase 4 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 08): Modify: consume the no-auto-retry set in the recovery decision, and reuse the operation id so a recovery after a Writer outage does not create a second intent for one operation.

## Assumptions

- Baseline (2026-12-04): module docstring states that recovery of a side effect must not repeat it; `_LEDGER_STATES` line 34; `_resolved_target` handling in the state ops.
- `UNK-05` plan decision: reuse the same `operation_id` and skip the commit when an acknowledged intent already exists; the event name is owned by the contract plan.
- Owner decision (2026-12-06): the outcome part of this row is limited to `outcome_unknown`, which the recovery path already reaches through `resolve_state()`. The acknowledged-intent skip is not implemented because it needs a read of the audit store; `NC-004` (open) is owned by Plan `auditsql005`, and the client stays append-only. Operation-id reuse is implemented through the existing `idempotency_key` carrier, which the client already hashes into `operation_id` at commit, so no read is needed and no new field is introduced.
- Correction (2026-12-06): two parts of this row have no enforcement point at HEAD `7df285b9c3aa`. "Skip the commit when an acknowledged intent already exists" needs a read of the audit store, and the client exposes `append()`, `is_available()`, and `caller_identity()` only; the query interface is `NC-004`, which is open in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` and owned by Plan `auditsql005`. `AuditEvent.operation_id` exists (`scripts/audit_store/events.py` line 242) but `scripts/agent/tool_audit.py::build_event()` never populates it, so "reuse the operation id" has to choose between the contract field and the existing `idempotency_key_hash`/details `call` carrier. The outcome rule is implementable only for `outcome_unknown`, which the recovery service already reaches through `resolve_state()` (line 150); `applied_audit_failed` has no state representation. Needs the owner's decision before Step 3d.
- Owner decision (2026-12-06, for the enforcement point): the outcome rule is not implemented inside the recovery service, because recovery records nothing and decides no replay; it stays enforced at the caller's gate (`agent.workflow.tool_call_state_ops._is_no_auto_retry`, Plan row 5). This row is a comment in the recovery module documenting the two rules, plus the companion assertions for operation-id reuse and the no-auto-retry outcome.

## Design decisions

- Recovery never executes a handler; the outcome rule is the missing part of its decision.

## Alternatives considered

N/A: a second intent for one operation is the state the decision closes.

## Implementation
### Target file
`scripts/agent/mcp_call_recovery.py`

### Procedure
Read `NO_AUTO_RETRY_OUTCOMES` in the recovery decision and reuse the operation id.

### Method
Skip the intent commit for an acknowledged intent; route a no-auto-retry outcome to reconciliation instead of replay.

### Details
The mapping is read through `scripts/shared/mcp_call_state_contract.py` (Plan row 10), which adds no outcome entry.

Recorded during implementation (2026-12-06): the change landed as a module-docstring record of the two
rules, per the owner decision above. Recovery keys its control read on `row.idempotency_key`, the
carrier the client hashes into `operation_id` at commit; the outcome rule is enforced at the caller's
gate, and the acknowledged-intent skip stays blocked by `NC-004`.

### Companion test files
- `tests/agent/test_mcp_call_recovery.py`
  - Procedure: Assert recovery reuses the operation id and refuses replay for a no-auto-retry outcome.
  - Validation: `uv run pytest tests/agent/test_mcp_call_recovery.py -q`.

## Compatibility considerations

Recovery reads the shared mapping table; the decision change is visible to the reconciliation path.

## Security considerations

Fail-closed: a no-auto-retry outcome is never replayed.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_mcp_call_recovery.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

Recovery skips the intent commit for an acknowledged intent and refuses replay for a no-auto-retry outcome.

## Out of Scope

The reconciliation evidence rule, which `UNK-06` files as Needs Confirmation in the governance doc.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261206-133329 | Comment-only per the 2026-12-06 owner decision: the recovery module records the operation-id key and the outcome rule; enforcement stays at the caller's gate (row 05). No read path added, client stays append-only. |
| 2 | Wire the outcome rule per Procedure/Method and the companion assertions | Completed | — | 20261206-133329 | tests/agent/test_mcp_call_recovery.py: 2 assertions — control read keyed on the same operation id with no second record, and a no-auto-retry outcome produces no replay directive though retry_class is retryable. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261206-133329 | 27 passed; fast gates pass for the changed files; full suite deferred to the release-unit boundary (row 09). |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 7 rows of the Plan |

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
- **Requirement ID**: REQ-003, REQ-007; AC-4, AC-6
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/mcp_call_recovery.py`, `tests/agent/test_mcp_call_recovery.py`
