## Goal

Make the state operations the enforcement point of the intent gate and the no-auto-retry rule.

## Scope
**Release unit**: B state vocabulary and intent gate

Phase 3 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 05): Modify: the intent gate writes the state row before the intent event, refuses dispatch without a committed intent, records the refused-dispatch terminal state, keeps the two crash windows distinct, and never replays a row whose outcome is in the no-auto-retry set.

## Assumptions

- The logical call id already stored as `tool_call_state.idempotency_key` is the operation id, so the join needs no new column and no schema change.
- The terminal state for a refused dispatch is the existing `failed` state (UNK-03, closed 2026-12-04).
- Baseline (2026-12-04): `_STALE_REPLAYABLE_STATES` line 141, `_STALE_OUTCOME_UNKNOWN_STATES` line 142, `classify_stale_pending()` lines 182-241, `reconstruct_replay_directives()` lines 244-265.

## Design decisions

- The stale scan already separates never-dispatched from dispatched rows; the gate connects the committed intent to the replay decision at this point.

## Alternatives considered

N/A: a shape-based stale scan cannot decide the outcome rule.

## Implementation
### Target file
`scripts/agent/workflow/tool_call_state_ops.py`

### Procedure
Write the row, commit the intent, refuse dispatch when the intent is not acknowledged, record the terminal state, keep the two crash windows distinct, and skip a no-auto-retry outcome on replay.

### Method
Extend the stale classification and the replay-directive path to read `NO_AUTO_RETRY_OUTCOMES` from `scripts/shared/write_outcome.py`; no outcome value is stored in the state row (UNK-04, closed 2026-12-04).

### Details
The runner calls this module's write path (`scripts/agent/tool_runner.py`, Plan row 6); the outcome is recorded only in the audit event.

### Companion test files
- `tests/agent/workflow/test_workflow_state_store.py`
  - Procedure: Assert the refused-dispatch terminal state, the two crash windows, and that a no-auto-retry outcome produces no replay directive.
  - Validation: `uv run pytest tests/agent/workflow/test_workflow_state_store.py -q`.

## Compatibility considerations

The state store is shared across the engine, the recovery path, and the Agent execution path; behavior visible to callers changes for the refused-dispatch case.

## Security considerations

Fail-closed: dispatch is refused when the intent cannot be committed, per ADR-018 Decision 7 and INV-04.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/workflow/test_workflow_state_store.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

Refused dispatch, both crash windows, and the no-auto-retry skip are asserted through the state store.

## Out of Scope

The intent commit placement between `pending` and `dispatch_starting`, which Plan row 6 owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Extend the gate per Procedure/Method and the companion assertions | Pending | — | — | |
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
- **Requirement ID**: REQ-004, REQ-006, REQ-007; AC-1, AC-5, AC-6
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`, `tests/agent/workflow/test_workflow_state_store.py`
