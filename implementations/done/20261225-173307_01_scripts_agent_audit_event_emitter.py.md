## Goal
Nothing reads them (REQ-001).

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
`scripts/agent/audit_event_emitter.py`
### Procedure
Delete four parameters, their members, the static method, and unused imports.
### Method
Direct edit.
### Details
N/A: stated in Procedure.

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261225-164426_turndeps001_remove-unused-turn-dependencies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-173105_turndeps001_remove-unused-turn-dependencies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-173307
- **Related target files**: `scripts/agent/audit_event_emitter.py`
