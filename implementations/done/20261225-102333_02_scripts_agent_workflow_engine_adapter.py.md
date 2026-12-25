## Goal
The adapter propagates the persistence error from turn entry and from the execute stage (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `_run_turn_entry` and `_run_execute_attempt`.
- Out of scope: compensation and status vocabulary.

## Assumptions
- `Orchestrator` already has a persistence branch; the REPL reports the turn as not persisted.

## Design decisions
- Turn entry keeps the best-effort `halted` write, then re-raises (Plan D-1).
- With the side-effect flag set, the persistence error wins and a warning is logged (Plan D-2).

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/agent/workflow_engine_adapter.py`
### Procedure
1. Import `ConversationPersistenceError` from `agent.turn_persistence` at runtime (the module is imported only for type checking today).
2. In `_run_turn_entry`, raise the original error after the status write instead of wrapping it.
3. In `_run_execute_attempt`, handle it before the side-effect conversion.
### Method
In `_run_turn_entry`: after the `halted` write, `if isinstance(prepared_exc, ConversationPersistenceError): raise`. In `_run_execute_attempt`: add an `except ConversationPersistenceError:` clause above `except Exception` that logs a warning when `attempt_side_effect` is set and re-raises.
### Details
The warning names no tool arguments. The `finally` block of `execute_turn` stays as it is.

### Companion test files
- `tests/agent/test_orchestrator.py`
  - Procedure: the turn-entry persistence test expects `ConversationPersistenceError` to propagate instead of a halt (fallout found by the full run; the Plan was already archived).
  - Validation: `uv run pytest tests/agent/test_orchestrator.py -q`

## Compatibility considerations
N/A: no signature, schema or setting changes.

## Security considerations
N/A: no new input or trust boundary.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/workflow -q`; `uv run mypy scripts`.

## Completion criteria
- `execute_turn` raises the persistence error in all three cases and the halt handler is not called.

## Out of Scope
Engine retry loop and tool round.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-104828 | 20261225-104828 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-104828 | 20261225-104828 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-104828 | 20261225-104828 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-104828 | 20261225-104828 |  |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261224-211806_sess001_persistence-failure-stage-retry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091615_sess001_persistence-failure-stage-retry.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-102333
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`, `tests/agent/test_orchestrator.py`
