# Handle transport errors of the guard fallback final-answer call

## Priority
Medium

## Summary
When the final-answer call that follows a tool loop guard fails in transport, the error must be
handled like any other LLM transport error of the turn instead of escaping as a generic
exception.

## Background
`LLMTurnRunner.run()` turns an `LLMTransportError` from a normal call into a failed
`TurnResult` through `_handle_llm_error()`, which saves partial text and diagnostics. The guard
fallback (`_finalize_after_guard()`) makes one more LLM call with no tools.

## Problem
`Explicit in code`:

- `run()` returns `await self._finalize_after_guard()` outside its `LLMTransportError` handler
  (`scripts/agent/llm_turn_runner.py`), and `LlmTurnExecutor.handle_llm_turn()` handles only
  `ContextBudgetExceededError`.
- The exception reaches `_run_execute_attempt()` in
  `scripts/agent/workflow_engine_adapter.py`. With no side effect attempted it is re-raised, and
  the workflow engine classifies it as kind `exception`, which `config/workflows/default.json`
  retries (`execute` is retryable, `max_attempts` 3).
- A retry runs the tool loop again with a new guard, on a history that still holds the previous
  rounds and the ephemeral "answer without tools" message.
- With a side effect attempted, the turn halts with "side effect attempted", which hides the
  LLM failure.
- Partial text and the transport diagnostics are not saved on either path.

`Strongly implied by code`: not observed in a running system.

## Reason for Change
A guard that stopped a loop can lead to the loop being run again, and the operator does not see
the LLM error that caused it.

## Implementation Intent
Route the fallback call's transport error through the same handling as the other calls of the
turn, so it returns a failed result with the error kind and partial text.

## Target Files or Areas
- `scripts/agent/llm_turn_runner.py`
- `tests/agent/test_llm_turn_runner.py`

## Required Changes
- Add a failing test for a transport error on the guard fallback call.
- Return the failed `TurnResult` from the existing error handler for that call.
- Correct the `_stream_llm` docstring, which describes injection behavior that does not exist.

## Constraints
- The successful fallback and the "fallback returned tool calls" outcomes stay unchanged.
- `ContextBudgetExceededError` keeps its current handling.

## Acceptance Criteria
- A transport error on the fallback call produces a failed `TurnResult` with its error kind, and
  partial text is saved to diagnostics.
- The execute stage is not retried because of it.

## Testing Expectations
`uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_orchestrator.py`, ruff,
mypy.

## Documentation Impact
N/A: the turn-flow document already describes the fallback as an attempt that ends the turn.

## Out of Scope
- Retry policy of the workflow definition.
- Guard thresholds and detection logic.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Reuse the existing transport error handler; do not add a second error path.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-235851
- **Related target files**: `scripts/agent/llm_turn_runner.py`, `tests/agent/test_llm_turn_runner.py`
