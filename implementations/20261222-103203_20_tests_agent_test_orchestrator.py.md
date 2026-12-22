## Goal
Move the orchestrator tests from the ambient field to the explicit parameter and add the missing-boundary construction case (`REQ-001`; `REQ-003`; `REQ-006`).

## Scope
**Release unit**: explicit-turn-boundary

## Assumptions
- Depends on `seq` 09 and `seq` 10.
- The fixture still builds `ctx.session.turn_boundary` (`:169`); only the field assignment (`:168`) goes away.
- Overlap: flowrev002 adds a test in this module; it uses the new keyword when it lands second.

## Design decisions
- Assertions that read `ctx.turn.persistence_boundary` (`:1442` `:2326` `:2341` `:2359` `:2385` `:3979`) read the boundary mock returned by the `turn_boundary` fixture instead, since the orchestrator passes that object to `execute_turn`.
- The sentinel pin (`:3864-3875`) becomes an assertion that `execute_turn` receives the object as `boundary=`.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`tests/agent/test_orchestrator.py`

### Procedure
- Remove `ctx.turn.persistence_boundary = _persistence_boundary_mock()` at `:168`, keeping the `turn_boundary` mock.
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
- No reference to `persistence_boundary` remains in the module; the construction case passes.

## Out of Scope
- The adapter guard tests (`seq` 25).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the field assertions to the parameter shape | Pending | — | — | |
| 2 | Add the construction case | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
