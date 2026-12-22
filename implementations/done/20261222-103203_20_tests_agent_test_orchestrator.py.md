## Goal
Move the orchestrator tests from the ambient field to the explicit parameter and add the missing-boundary construction case (`REQ-001`; `REQ-003`; `REQ-006`).

## Scope
**Release unit**: explicit-turn-boundary

## Assumptions
- Depends on `seq` 09 and `seq` 10.
- The fixture still builds `ctx.session.turn_boundary` (`:169`); only the field assignment (`:168`) goes away.
- Overlap: flowrev002 adds a test in this module; it uses the new keyword when it lands second.

## Design decisions
- Assertions that read the ambient ctx.turn.persistence_boundary field (`:1442` `:2326` `:2341` `:2359` `:2385` `:3979`) read the boundary mock returned by the `turn_boundary` fixture instead, since the orchestrator passes that object to `execute_turn`.
- The sentinel pin (`:3864-3875`) becomes an assertion that `execute_turn` receives the object as `boundary=`.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`tests/agent/test_orchestrator.py`

### Procedure
- Remove the ctx.turn.persistence_boundary = _persistence_boundary_mock() assignment at `:168`, keeping the `turn_boundary` mock.
- Rewrite the sentinel pin at `:3864-3875` to assert the `boundary` keyword of `execute_turn` is the object `session.turn_boundary` returned.
- Add `test_missing_boundary_is_impossible_by_construction` (new): a degraded session makes `session.turn_boundary()` raise and `execute_turn` is never called, which is the single remaining turn-entry failure.

### Method
- Edit the lines above; run the module after each group of edits.

### Details
- Do not weaken the `rollback_partial_turn` and audit tests; they do not depend on the field.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run pytest tests/agent/test_orchestrator.py -q`
- mypy, ruff, fast gates; coverage of changed `scripts/` lines is measured by the release unit.

## Completion criteria
- No reference to the removed persistence_boundary field remains in the module; the construction case passes.

## Out of Scope
- The adapter guard tests (`seq` 25).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the field assertions to the parameter shape | Completed | 20261222-172400 | 20261222-173200 | Files: tests/agent/test_orchestrator.py. Fixture: single ctx.boundary handle also returned by session.turn_boundary(); all ctx.turn.persistence_boundary assertions read ctx.boundary. boundary=ctx.boundary added to 23 execute_turn, 7 handle_llm_turn, 2 handle_history_compression and 3 append_user_message calls (12 execute_turn sites inside _status_harness use orch._ctx.boundary because the harness owns ctx). The two method-replacement stubs _raise_history_error and _slow_compress take *, boundary. The sentinel pin now asserts execute_turn.call_args.kwargs["boundary"] is the sentinel (test renamed to test_boundary_created_once_and_passed_to_execute_turn). The compensation test _failing_execute_turn receives the real boundary via the boundary= parameter instead of reading the field. |
| 2 | Add the construction case | Completed | — | 20261222-173200 | Files: tests/agent/test_orchestrator.py. Added test_missing_boundary_is_impossible_by_construction: session.turn_boundary() raises, the turn re-raises with the boundary still None (no compensation route runs), and execute_turn is never awaited. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-173200 | 20261222-171556 | ruff format/check Pass. Targeted run: 150 passed on tests/agent/test_orchestrator.py. No persistence_boundary reference remains in the module (completion criterion). Full validation deferred to the end of the release unit. End of release unit: filtered full suite rc=0, 20419 passed, 12 skipped; mypy clean over 707 source files; coverage diff-cover against origin/master 100% of 25 changed lines (fail-under 90 pass); run_validation_gates fast mode all Pass |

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
- **Requirement ID**: `REQ-001`, `REQ-003` (construction case), `REQ-006`
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `tests/agent/test_orchestrator.py`
