## Goal

Add the audit-refusal stuck-state test: after a refused `emit_turn_end` append, `SessionTransitionService.load` and `clear_new` no longer raise the busy refusal (REQ-003: transition usable after the clear runs on the refused path).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 4 of `plans/20261221-102818_sessrev001_audit-failure-stuck-turn.md`. One file is modified: this test file, one new test.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580`: the busy-refusal pin is `test_active_turn_is_refused_without_any_change` at `tests/agent/services/test_session_transition.py:335`; no refused-emit case exists (Plan row 4 evidence).
- The test needs the post-fix emitter behavior (row 1), so it is added after that change; the existing refusal pins stay green (REQ-004).
- Session databases are built from `db.schema_sql` via `tests/agent/_session_test_store.py` (`rules/coding.md`); the fixture is reused, not copied.

## Design decisions

- Real ctx with `append_event` patched to raise, consistent with row 3's real-emitter decision; a mocked `emit_turn_end` would bypass the clear.

## Alternatives considered

- N/A: test-only row.

## Implementation
### Target file
`tests/agent/services/test_session_transition.py`

### Procedure

Add `test_transition_allowed_after_refused_turn_end_append` (new): set `current_turn_id` on the real ctx, trigger a refused `emit_turn_end` append (the typed error propagates through the emitter call), then call `load` and `clear_new` and assert they complete without the "turn is still running" refusal (REQ-003).

### Method

Use the existing fixture and helper patterns in this module.

### Details

- The existing refusal-while-running and running-workflow pins stay unchanged (REQ-004).

## Compatibility considerations

- N/A: test-only row.

## Security considerations

- N/A: test-only row.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| New test | `uv run pytest tests/agent/services/test_session_transition.py` | Passes after the row 1 change; existing refusal tests green |
| Gates | `uv run python tools/run_validation_gates.py` | Pass on the changed file |

## Completion criteria

- `load` / `clear_new` complete after a simulated refused turn-end append (REQ-003, AC-3).

## Out of Scope

- The emitter change (row 1); the docstring row (row 2); orchestrator tests (row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 2 | Add the new transition test per Procedure (REQ-003) | Completed | 20261221-161350 | 20261221-161350 | Files changed: `tests/agent/services/test_session_transition.py` (one parametrized new case in `TestIdleCheck`, plus the `AuditEventEmitter` / `AuditUnavailableError` / `time` imports the test needs). Red-first verified against the pre-change emitter: failed at HEAD, green after row 1. Event build needed `workflow.workflow_id` / `workflow.current_task_id` / `services_required.llm` on the ctx, extended in the test per this module's existing drive-path pattern; the fixture itself unchanged. |
| 3 | Run the validation sequence including this document's gates (AC-6) | Completed | 20261221-161350 | 20261221-161915 | Gates fast mode Pass (test taxonomy, mock patch targets, ruff format/check); file 25 passed, existing refusal pins green (REQ-004). End-of-batch full suite: 20213 passed, 1 skipped; diff-cover 100% on changed lines. One flaky failure in `tests/tools/test_workitem_status_update.py` (unrelated to this change, passed alone and on the rerun). |
| 5 | Documentation update per `docs/00_index.md` task-scope mapping | Completed | 20261221-161350 | 20261221-161350 | N/A: no docs/00_index.md task-scope mapping for `tests/agent/services/test_session_transition.py` |
| 6 | Validate documentation | Completed | 20261221-161350 | 20261221-161350 | N/A: no documentation changes to validate |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: `issues/20261221-012931_sessrev001_audit-failure-stuck-turn.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-102818_sessrev001_audit-failure-stuck-turn.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-144742
- **Related target files**: `tests/agent/services/test_session_transition.py`
