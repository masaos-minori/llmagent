## Goal

Make the state operations the enforcement point of the intent gate and the no-auto-retry rule.

## Scope
**Release unit**: B state vocabulary and intent gate

Phase 3 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 05): Modify: the intent gate writes the state row before the intent event, refuses dispatch without a committed intent, records the refused-dispatch terminal state, keeps the two crash windows distinct, and never replays a row whose outcome is in the no-auto-retry set.

## Assumptions

- The logical call id already stored as `tool_call_state.idempotency_key` is the operation id, so the join needs no new column and no schema change.
- The terminal state for a refused dispatch is the existing `failed` state (UNK-03, closed 2026-12-04).
- Baseline (2026-12-04): `_STALE_REPLAYABLE_STATES` line 141, `_STALE_OUTCOME_UNKNOWN_STATES` line 142, `classify_stale_pending()` lines 182-241, `reconstruct_replay_directives()` lines 244-265. All four are confirmed at HEAD `7df285b9c3aa`.
- Correction (2026-12-06): the outcome rule has no source to read from. `tool_call_state` has no outcome column (`scripts/db/schema_sql.py` line 234-243: idempotency_key, task_id, tool, state, retry_class, args_hash, created_at, updated_at), and UNK-04 closed keeps the outcome out of the state row, while `scripts/audit_store/client.py` exposes `append()`, `is_available()`, and `caller_identity()` only — there is no audit read path, and the query interface is `NC-004`, owned by Plan `auditsql005`. Only `outcome_unknown` is enforceable today, through the state itself (`_STALE_OUTCOME_UNKNOWN_STATES` already excludes it from replay); `applied_audit_failed` has no state representation, so the "never replays a row whose outcome is in the no-auto-retry set" rule needs an owner decision on the outcome source before this row can be implemented.
- Owner decision (2026-12-06): implement the rule for `outcome_unknown` only, which the state already expresses, and record `applied_audit_failed` as deferred to `NC-004` (Plan `auditsql005`). No read path and no outcome column are added by this row; the docs statement in Plan row 27 says the same. The `NO_AUTO_RETRY_OUTCOMES` constant stays the assertion target and the single source of the vocabulary.

## Design decisions

- The stale scan already separates never-dispatched from dispatched rows; the gate connects the committed intent to the replay decision at this point.

## Alternatives considered

N/A: a shape-based stale scan cannot decide the outcome rule.

## Implementation
### Target file
`scripts/agent/workflow/tool_call_state_ops.py`

### Procedure
Write the row, commit the intent, refuse dispatch when the intent is not acknowledged, record the terminal state, keep the two crash windows distinct, and skip a replay for the no-auto-retry outcome the state can express, `outcome_unknown`; `applied_audit_failed` is not readable here and is recorded as deferred to `NC-004` (Plan `auditsql005`).

### Method
Extend the stale classification and the replay-directive path to read `NO_AUTO_RETRY_OUTCOMES` from `scripts/shared/write_outcome.py`; no outcome value is stored in the state row (UNK-04, closed 2026-12-04).

### Details
The runner calls this module's write path (`scripts/agent/tool_runner.py`, Plan row 6); the outcome is recorded only in the audit event.

### Companion test files
- `tests/agent/workflow/test_workflow_state_store.py`
  - Procedure: Assert the refused-dispatch terminal state, the two crash windows, and that the `outcome_unknown` member of `NO_AUTO_RETRY_OUTCOMES` produces no replay directive. The `applied_audit_failed` member is not asserted because the state row carries no outcome and the client has no read path (see Assumptions); the assertion target stays the constant, not a literal.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-123022 | 20261206-123022 | NO_AUTO_RETRY_STATES intersection + _is_no_auto_retry gate in reconstruct_replay_directives |
| 2 | Extend the gate per Procedure/Method and the companion assertions | Completed | 20261206-123022 | 20261206-123022 | refused-dispatch, two crash windows, constant-derived skip asserted; 59 tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-123022 | 20261206-123022 | fast gates pass for the changed files; full suite deferred to the release-unit B boundary (row 07) |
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
