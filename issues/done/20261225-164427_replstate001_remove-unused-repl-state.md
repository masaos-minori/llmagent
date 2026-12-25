# Remove unused state in the REPL and tool loop guard

## Priority
Low

## Summary
Delete fields, constants, and methods in the REPL input and tool loop guard code that production code never reads or calls.

## Background
Input handling moved to `ReplInputController`, and guard hint writes moved to the record and flush path.

## Problem
`Explicit in code`, confirmed with `rg -n` over `scripts` and `tests`: `ConversationState.is_processing` and `ReplInputLoop._input_coro` are written but never read in `scripts`; `ReplInputController.set_state` has no caller; `PromptKind.MEMORY_DELETE` and `MEMORY_PRUNE` are not used by any command (the maintenance job confirmation uses `NORMAL`); `GUARD_HINT` and `TurnLoopState._round_tool_names` appear only at their definitions; `ToolLoopGuard._save_guard_hint` is called only by one test.

## Reason for Change
Dead state suggests behavior (a processing flag, memory-specific prompts) that does not exist.

## Implementation Intent
Remove each item and point the tests at the production path.

## Target Files or Areas
- `scripts/agent/context.py`
- `scripts/agent/repl_input_loop.py`
- `scripts/agent/repl_input_controller.py`
- `scripts/agent/tool_loop_guard.py`
- `tests/agent/test_repl.py`
- `tests/agent/test_repl_error_handling.py`
- `tests/agent/test_repl_shutdown_machine.py`
- `tests/agent/test_tool_loop_guard.py`
- `tests/agent/test_repl_input_controller.py`

## Required Changes
- Remove the items listed under Problem and correct the controller module docstring.
- Change the guard-hint containment test to exercise `_record_guard_hint` or `_persist_guard_hint_payload`.
- Rewrite the two shutdown tests that read `_input_coro` so they observe the input task through the controller's `submit`.

## Constraints
- REPL input, Ctrl-C and shutdown behavior, and guard decisions must not change.

## Acceptance Criteria
- `rg -n 'is_processing|_input_coro|MEMORY_DELETE|MEMORY_PRUNE|GUARD_HINT\b|_save_guard_hint|_round_tool_names: set' scripts` returns nothing.
- The shutdown-during-input and cancelled-input cases remain covered.

## Testing Expectations
`uv run ruff check scripts/ tests/`, `uv run ruff format --check scripts/ tests/`, `uv run mypy scripts/`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/agent`.

## Documentation Impact
Regenerate the generated reference tables; `uv run python tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py` must pass.

## Out of Scope
- `InputRequest.prompt_kind` and `created_at`, which identify a request.
- Changes to interrupt state transitions.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none. Verified 2026-12-25: `tests/agent/test_repl_input_controller.py` uses `PromptKind.MEMORY_DELETE` for a destructive request and switches to `TOOL_APPROVAL`; `ToolLoopGuard` diagnostic-save containment stays in `_persist_guard_hint_payload`.

## AI Implementation Instruction
Delete only. Keep every behavior currently asserted by tests.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164427
- **Related target files**: scripts/agent/context.py, scripts/agent/repl_input_loop.py, scripts/agent/repl_input_controller.py, scripts/agent/tool_loop_guard.py, tests/agent/test_repl.py, tests/agent/test_repl_error_handling.py, tests/agent/test_repl_shutdown_machine.py, tests/agent/test_tool_loop_guard.py, tests/agent/test_repl_input_controller.py
