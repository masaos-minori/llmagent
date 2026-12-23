## Goal
- `TurnResult.compensation` stays but its comment describes its actual use (REQ-003 keep the field and describe it truthfully).

## Scope
**Release unit**: N/A: not part of a release unit
- In-Scope: rewrite the field comment.
- Out-of-Scope: the field, its default, and `ConversationPersistenceError.compensation`.

## Assumptions
- The Plan's owner decision (Option A: keep the field) is adopted under the standing owner instruction; it is not an individually given approval.

## Design decisions
- Comment-only change: no behavior and no test change (REQ-003, REQ-004).

## Alternatives considered
- N/A: the Plan's Design section records the rejected Options B and C.

## Implementation
### Target file
`scripts/agent/turn_result.py`

### Procedure
1. Replace the comment on the `compensation` field so it states that the compensation status is carried on the persistence error and that no production path sets or reads this result field.

### Method
- Edit the comment text above `compensation: CompensationStatus = CompensationStatus.NOT_NEEDED`.

### Details
- Keep the `CompensationStatus.NOT_NEEDED` default and the import unchanged.
- Read `scripts/agent/turn_persistence.py` and `scripts/agent/repl_input_loop.py` first: they define and read the status on the error, which the new comment names.

## Compatibility considerations
- N/A: comment text only.

## Security considerations
- N/A: comment text only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_llm_turn_executor.py` (`TestTurnResultCompensationField` stays unchanged and passes)

## Completion criteria
- The comment no longer claims the orchestrator reads the field (Plan AC-2) and the compensation field test passes.

## Out of Scope
- Removing the field; wiring the orchestrator to set it; `ConversationPersistenceError.compensation`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the field comment | Completed | 20261223-114803 | 20261223-114803 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-114803 | 20261223-114803 |  |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261223-002436_replref002_unused-turn-result-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013013_replref002_unused-turn-result-members.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093724
- **Related target files**: `scripts/agent/turn_result.py`
