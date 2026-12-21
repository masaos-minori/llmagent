# Mark the session degraded when rollback_partial_turn compensation fails

## Priority
Medium

## Summary
`TurnPersistence` has two compensation entry points. `_fail_from_error` marks the session degraded when its compensation fails; `rollback_partial_turn` catches the identical `sqlite3.Error` failure, logs it, and still returns `True`, leaving the session non-degraded and the turn audit recording `was_compensated=True`. Close the asymmetry so the degraded guard covers both entry points.

## Background
In `scripts/agent/turn_persistence.py`, `_fail_from_error` wraps `_compensate()` in `try/except sqlite3.Error`, sets `CompensationStatus.FAILED`, calls `session.mark_degraded()`, and raises `ConversationPersistenceError` with the status (REQ-004/AC-3, covered by `TestCompensationStatus`). `rollback_partial_turn` — used when a non-persistence exception reaches `Orchestrator._execute_turn`'s `except BaseException` branch after a committed write — wraps the same `_compensate()` call, but its `except sqlite3.Error` only logs an error; the `finally` restores memory history and undo floor, and the method returns `True`. `TestRollbackPartialTurn` holds only a True/False pair with no failing-compensation case. `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` states unconditionally that a session whose compensation failed is marked degraded.

## Problem
When compensation itself fails on this path, the DB keeps the turn's partial rows while memory is rolled back, the session stays non-degraded, and the audit line reports a successful compensation. The next turn runs against diverged memory/DB state, and the repository's chosen divergence circuit-breaker (`is_degraded` gating) never engages.

## Reason for Change
The docs and REQ-004 already define compensation failure as a degraded-session condition; one of the two entry points silently bypasses it, and no test exercises that bypass.

## Implementation Intent
On compensation failure inside `rollback_partial_turn`, call `session.mark_degraded()` before returning, so both entry points enforce the same REQ-004 consequence. Keep the boolean return contract; if the orchestrator needs the distinction, the alternative (returning `CompensationStatus`) must preserve `was_compensated` audit semantics explicitly rather than by truthiness of `True`.

## Target Files or Areas
- `scripts/agent/turn_persistence.py` (`rollback_partial_turn`)
- `scripts/agent/orchestrator.py` (`except BaseException` branch, reference)
- `tests/agent/test_turn_persistence.py` (`TestRollbackPartialTurn`)

## Required Changes
- `mark_degraded()` on the failing-compensation path of `rollback_partial_turn`.
- A `TestRollbackPartialTurn` case injecting a `sqlite3.Error` from `_compensate` and asserting the degraded state (and the audit-visible consequence).
- Docs stay as written; the code catches up to the documented invariant.

## Constraints
- The `finally` memory restore (`restore_messages`, undo-floor reset) unchanged.
- The `_write_committed` early-return (`False`) unchanged.
- `ConversationPersistenceError` taxonomy unchanged; this path raises no new exception type.

## Acceptance Criteria
- With compensation failing, the session is degraded and the next turn's degraded gating engages.
- `was_compensated` semantics for a failed compensation are explicitly defined (documented in the docstring) and tested.
- `tests/agent/test_turn_persistence.py` passes with the new case.

## Testing Expectations
Targeted pytest on `tests/agent/test_turn_persistence.py` plus the orchestrator failure-path tests. No full-suite run.

## Documentation Impact
None if the shipped state-model docs already state the invariant (they do). Only clarify the `was_compensated` value for a failed compensation if the chosen representation changes what the audit records.

## Out of Scope
The partial-text derivation on the same orchestrator branch (`issues/20261221-010540_replrev003_partial-text-derivation-split.md`); compensation internals (`_compensate` itself); the degraded-flag lifecycle beyond this site.

## Dependencies
- REQ-004/AC-3 as recorded in `turn_persistence.py` and `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` — the invariant this issue enforces on the second entry point.

## Unresolved Questions
- Whether `was_compensated=True` for a failed compensation is acceptable as "the compensation attempt ran" or must become distinguishable in audit (`Needs confirmation`, audit consumer reading).

## AI Implementation Instruction
Change only `rollback_partial_turn`'s failure branch and its tests. If the orchestrator's `was_compensated` derivation must change to represent failure distinctly, record that in the docstring and audit docs rather than silently redefining the boolean.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-012932
- **Related target files**: `scripts/agent/turn_persistence.py`, `scripts/agent/orchestrator.py`, `tests/agent/test_turn_persistence.py`
