## Goal

Make recovery outcome-aware and idempotent per operation.

## Scope
**Release unit**: C replay and recovery gate

Phase 4 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 08): Modify: consume the no-auto-retry set in the recovery decision, and reuse the operation id so a recovery after a Writer outage does not create a second intent for one operation.

## Assumptions

- Baseline (2026-12-04): module docstring states that recovery of a side effect must not repeat it; `_LEDGER_STATES` line 34; `_resolved_target` handling in the state ops.
- `UNK-05` plan decision: reuse the same `operation_id` and skip the commit when an acknowledged intent already exists; the event name is owned by the contract plan.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Wire the outcome rule per Procedure/Method and the companion assertions | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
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
