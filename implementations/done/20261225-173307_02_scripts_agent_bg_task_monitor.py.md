## Goal
Production never uses them (REQ-002).

## Scope
**Release unit**: remove-turn-deps

## Assumptions
- No other writer changes this file during the cycle.

- The Plan evidence still matches the source.

## Design decisions
- Delete or move only; add no new behavior.

## Alternatives considered
N/A: confined internal change.

## Implementation
### Target file
`scripts/agent/bg_task_monitor.py`
### Procedure
Delete `ctx`, `on_discard`, `register`, `_identities`, `_identity_of` registry branch; correct the class docstring.
### Method
Direct edit.
### Details
N/A: stated in Procedure.

### Companion test files
- `tests/agent/test_orchestrator_bg_failure_threshold.py`
  - Procedure: Update construction calls; move identity tests to `bind_task_identity`.
  - Validation: `uv run pytest tests/agent/test_orchestrator_bg_failure_threshold.py`

## Compatibility considerations
N/A: confined internal change.

## Security considerations
N/A: confined internal change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
Run `uv run pytest tests/agent`.

## Completion criteria
The change in Procedure is in place and validation passes.

## Out of Scope
`ConversationStateManager` and `LlmTurnExecutor` callbacks.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Procedure | Completed | 20261225-173649 | 20261225-173649 | Implemented and validated |
| 2 | Run the validation sequence | Completed | 20261225-173649 | 20261225-173649 | Implemented and validated |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261225-164426_turndeps001_remove-unused-turn-dependencies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-173105_turndeps001_remove-unused-turn-dependencies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-173307
- **Related target files**: `scripts/agent/bg_task_monitor.py`, `tests/agent/test_orchestrator_bg_failure_threshold.py`
