## Goal

Add the failing-compensation case to `TestRollbackPartialTurn` that locks the degraded state, the `True` return, and the unchanged memory restore (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 2 of `plans/20261221-103723_sessrev002_compensation-failure-degraded-flag.md`. One file is modified: this test file, one new case.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): `TestRollbackPartialTurn` at `tests/agent/test_turn_persistence.py:225` holds only the True/False pair; failure-injection pattern confirmed at `test_failing_restore_leaves_rows_and_raises` (`:363`); degraded assertion pattern confirmed at `test_failed_compensation_reports_failed_and_marks_degraded` (`:722`).
- The case must fail (red) against the current code before row 1's change lands (Plan Step 1 red-first order).
- The test must not assert `was_compensated`; the audit mapping is locked by the existing orchestrator tests (`tests/agent/test_orchestrator.py:1683,1711`, REQ-005, no edit expected).

## Design decisions

- Assert the observable consequence (degraded flag) rather than the log line; the log stays as is (REQ-001 scope).

## Alternatives considered

- N/A: test-only row.

## Implementation
### Target file
`tests/agent/test_turn_persistence.py`

### Procedure

Add `test_compensation_failure_marks_degraded` (new) to `TestRollbackPartialTurn` (`:225`): committed turn write, `_compensate` failing with `sqlite3.Error` through the `wired` fixture's failure-injection hook, assert the method returns `True`, `session.is_degraded` is `True`, and memory history and the undo floor are restored (REQ-004, REQ-003).

### Method

Mirror the injection pattern at `:363` for the failing compensation and the committed-write precondition used by the existing True/False pair.

### Details

- The existing True/False pair and `TestCompensationStatus` stay green (REQ-005).

## Compatibility considerations

- N/A: test-only row.

## Security considerations

- N/A: test-only row.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| New case (red before row 1, green after) | `uv run pytest tests/agent/test_turn_persistence.py` | New case passes |
| Gates | `uv run python tools/run_validation_gates.py` | Pass on the changed file |

## Completion criteria

- The new case asserts the degraded state, `True` return, and unchanged restore on the failing-compensation path (REQ-004, AC-1, AC-3).

## Out of Scope

- The `mark_degraded()` call and docstring (row 1); existing orchestrator failure-path tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the new failing-compensation case per Procedure; confirm red against current code (REQ-004, REQ-003) | Completed | 20261221-164910 | 20261221-164910 | Files changed: `tests/agent/test_turn_persistence.py` (one new case, `test_compensation_failure_marks_degraded`, in `TestRollbackPartialTurn`). Red-first verified: failed against the pre-row-1 code (`git stash`), green after. Injection uses the `wired` fixture's `fail_next` guard at the failing compensation; the undo-floor restore is asserted by setting the turn-start floor before the boundary and mutating it during the turn, matching the existing pattern in `TestRewriteCompensation`. File 28 passed. |
| 3 | Run the validation sequence including this document's gates (AC-5) | Completed | 20261221-164910 | 20261221-164910 | Gates fast mode Pass (test taxonomy, mock patch targets, ruff format/check). End-of-batch full suite: 20237 passed, 1 skipped; diff-cover 100% on changed lines (`scripts/agent/turn_persistence.py`). Existing True/False pair and `TestCompensationStatus` green (REQ-005). |
| 5 | Documentation update per `docs/00_index.md` task-scope mapping | Completed | 20261221-164910 | 20261221-164910 | N/A: no docs/00_index.md task-scope mapping for `tests/agent/test_turn_persistence.py` |
| 6 | Validate documentation | Completed | 20261221-164910 | 20261221-164910 | N/A: no documentation changes to validate |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: `issues/20261221-012932_sessrev002_compensation-failure-degraded-flag.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-103723_sessrev002_compensation-failure-degraded-flag.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-150457
- **Related target files**: `tests/agent/test_turn_persistence.py`
