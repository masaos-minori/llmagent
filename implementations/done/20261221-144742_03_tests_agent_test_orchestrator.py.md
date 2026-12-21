## Goal

Add the refused turn-end append cases that lock the cleared state and the unchanged reporting route (REQ-001: clear on every exit path; REQ-002: reporting unchanged; REQ-003: session transition usable after a refused append).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 3 of `plans/20261221-102818_sessrev001_audit-failure-stuck-turn.md`. One file is modified: this test file, two new tests.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580`: success-path clear assertions exist at `tests/agent/test_orchestrator.py:1607,1630`; no existing test patches `append_event` to raise `AuditUnavailableError` at turn end (Plan row 3 evidence).
- Overlap candidate judged compatible: `plans/20261221-100427_replrev003_partial-text-derivation-split.md` rewrites one existing test (`test_committed_partial_text_reports_both_signals`, `:1686-1712`) in this file; the new tests are separate additions, no contradiction.
- The tests must fail (red) against the current code before row 1's change lands (Plan Step 1 red-first order).

## Design decisions

- Real emitter with `append_event` patched to raise, not a mocked `emit_turn_end`: a mocked emitter bypasses the clear being tested (Plan Risks); existing mock sites at `:3832,3863,4092` stay as is.

## Alternatives considered

- N/A: test-only row.

## Implementation
### Target file
`tests/agent/test_orchestrator.py`

### Procedure

- Emitter-level test `test_refused_turn_end_append_clears_turn_id` (new): patch `append_event` to raise `AuditUnavailableError`, call `emit_turn_end` through the real emitter, assert `current_turn_id is None` and the typed error propagates (REQ-001).
- Orchestrator-level test `test_refused_turn_end_append_reported_and_turn_id_cleared` (new): full `_execute_turn` with the refused turn-end append; assert the "turn_end audit refused" warning, the `_on_error` call, no re-raise, and `current_turn_id is None` (REQ-002, REQ-003).

### Method

Use the existing test fixtures in this module; patch at the `append_event` symbol the emitter imports.

### Details

- The existing clear assertions on success paths (`:1607,1630`) stay green (REQ-004).

## Compatibility considerations

- N/A: test-only row.

## Security considerations

- N/A: test-only row.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| New tests (red before row 1, green after) | `uv run pytest tests/agent/test_orchestrator.py` | New tests pass after the emitter change; existing turn-end tests unchanged |
| Gates | `uv run python tools/run_validation_gates.py` | Pass on the changed file |

## Completion criteria

- Both new tests pass against the post-change code and fail against the pre-change code (REQ-001, REQ-003, AC-1).

## Out of Scope

- The emitter change (row 1); the transition test (row 4); existing mock-based tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two new tests per Procedure; confirm red against current code (REQ-001, REQ-002) | Completed | 20261221-160430 | 20261221-160430 | Files changed: `tests/agent/test_orchestrator.py` (two new tests in `TestTurnEndBracket`, plus the `AuditUnavailableError` and `logging` imports the tests need). Red-first verified: both tests failed against the pre-change emitter (`git stash` of row 1's change), then green after restore; full file 149 passed. caplog needs `propagate=True` on `agent.orchestrator` because the project Logger sets it False. |
| 3 | Run the validation sequence including this document's gates (AC-6) | Completed | 20261221-160430 | 20261221-161915 | Gates fast mode Pass (mock patch targets, test taxonomy, ruff format/check on the changed file). End-of-batch full suite: 20213 passed, 1 skipped; diff-cover 100% on changed lines. One flaky failure in `tests/tools/test_workitem_status_update.py` (unrelated to this change, passed alone and on the rerun). |
| 5 | Documentation update per `docs/00_index.md` task-scope mapping | Completed | 20261221-160430 | 20261221-160430 | N/A: no docs/00_index.md task-scope mapping for `tests/agent/test_orchestrator.py` |
| 6 | Validate documentation | Completed | 20261221-160430 | 20261221-160430 | N/A: no documentation changes to validate |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: `issues/20261221-012931_sessrev001_audit-failure-stuck-turn.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-102818_sessrev001_audit-failure-stuck-turn.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-144742
- **Related target files**: `tests/agent/test_orchestrator.py`
