# Do not retry the execute stage after a conversation persistence failure

## Priority
High

## Summary
A failed conversation write must end the turn with a persistence error instead of being retried as an ordinary stage exception.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: `ConversationPersistenceError` subclasses `Exception` (`scripts/agent/turn_persistence.py:68`), and the boundary compensates (deletes the turn's rows and restores history) before raising it (`scripts/agent/turn_persistence.py:280`).
- `Explicit in code`: the stage loop catches `Exception` and retries the `exception` kind (`scripts/agent/workflow/workflow_engine.py:294`); `config/workflows/default.json` sets `retry_on` to `exception`.
- `Operationally observed` (throwaway script, real `WorkflowEngine`, simulated execute function): after one simulated `database is locked`, the second attempt ran without the user message and left only an assistant row.

## Problem
Compensation removes the user message, then the retry calls the LLM without it. The turn can succeed with an answer to nothing, and the database keeps an assistant row with no user row. A persistence error raised during input preparation is also wrapped into `WorkflowHaltError`, so the dedicated persistence message is not shown (`Strongly implied by code`).

## Reason for Change
This silently corrupts conversation history, and `database is locked` is a transient condition that can occur in normal operation.

## Implementation Intent
Treat a persistence failure as terminal for the turn at the workflow boundary and let it reach the handler that reports it.

## Target Files or Areas
- `scripts/agent/workflow/workflow_engine.py`
- `scripts/agent/turn_persistence.py`
- `scripts/agent/workflow_engine_adapter.py`

## Required Changes
- Exclude the persistence error from stage retry and from halt wrapping.
- Add an engine-level test with a failing write.

## Constraints
Retry behaviour for LLM failures, timeouts, and other exceptions must not change.

## Acceptance Criteria
- A write failure during execute ends the turn after one attempt.
- No assistant row is left without the user row of the same turn.
- The operator sees the persistence error message.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Update the failure-behaviour description of workflow retry if it says every exception is retried.

## Out of Scope
Retry policy values, and the compensation algorithm itself.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Change only how the persistence error is classified and propagated. Do not add new retry settings.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211806
- **Related target files**: `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/workflow_engine_adapter.py`
