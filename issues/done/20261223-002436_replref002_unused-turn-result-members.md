# Remove unused turn-executor members and decide TurnResult.compensation

## Priority
Low

## Summary
`LlmTurnExecutor.process_turn_result` and the executor's stored `diagnostic_store` have no production use and can be removed. `TurnResult.compensation` is also never set or read by production code, but an approved requirement asks for it, so its removal needs an owner decision.

## Background
`compensation` was added by an earlier cliplc010 change to report the compensation outcome of a turn.
Verification (2026-12-23, adversarial re-check): Corrected. The three members have no production use. However plans/done/20261126-211240_cliplc010_strict-turn-persistence.md REQ-003 requires the compensation status on both ConversationPersistenceError and TurnResult; only the error half is live. Removing the field reverses that requirement.

## Problem
`Explicit in code`, by `rg`: `process_turn_result` is called only by tests; `LlmTurnExecutor._diagnostic_store` is assigned and never read; no production code sets or reads `TurnResult.compensation` (the REPL reads `ConversationPersistenceError.compensation`), although its comment says the orchestrator reads it.

## Reason for Change
These read as part of the live turn flow and keep tests on code that never runs.

## Implementation Intent
Delete `process_turn_result` and the stored `diagnostic_store` with the tests that only cover them, and drop the matching constructor argument in the orchestrator. Change `TurnResult.compensation` only after the owner decides.

## Target Files or Areas
- scripts/agent/llm_turn_executor.py
- scripts/agent/turn_result.py
- scripts/agent/orchestrator.py
- tests/agent/test_llm_turn_executor.py

## Required Changes
- Remove `process_turn_result` and the `diagnostic_store` parameter.
- `TurnResult.compensation`: with owner approval, remove it and its tests in test_llm_turn_executor.py; otherwise keep it and correct its comment, which says the orchestrator reads it.
- Keep assertions on the context-budget `error_kind` through a test of `handle_llm_turn`.

## Constraints
Behavior must not change. ADR-014 single-instance ownership of `LlmTurnExecutor` stays.

## Acceptance Criteria
- `rg -w "process_turn_result" scripts tests` finds nothing, and `LlmTurnExecutor` takes no `diagnostic_store`.
- The `compensation` comment or removal matches the owner's decision.
- Turn executor and orchestrator tests pass.

## Testing Expectations
`uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
N/A: internal cleanup. Regenerate the generated API reference with `tools/generate_reference_table.py` if it lists a removed symbol.

## Out of Scope
Workflow engine adapter result handling.

## Dependencies
N/A: none

## Unresolved Questions
Whether to drop `TurnResult.compensation` despite cliplc010 REQ-003 is `Needs confirmation` from the owner.

## AI Implementation Instruction
Refactor only. Keep public behavior, keep the diff to the listed files and their tests, re-run the caller search before deleting a symbol, and stop and report if a production caller exists.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-002436
- **Related target files**: scripts/agent/llm_turn_executor.py, scripts/agent/turn_result.py, scripts/agent/orchestrator.py, tests/agent/test_llm_turn_executor.py
