# Deduplicate diagnostic and message-validation blocks in LLMTurnRunner

## Priority
Low

## Summary
`LLMTurnRunner` repeats a best-effort diagnostic-save block and a validate-ephemeral-message block, and `_span_ctx` takes arguments no production caller passes.

## Background
Verification (2026-12-23, adversarial re-check): Confirmed: three best-effort to_thread diagnostic writes in _handle_llm_error (two diagnostics.save, one save_partial_completion), two validate_message blocks, and a production _span_ctx call that passes only the name. WorkflowEngine has its own _span_ctx; leave it.

## Problem
`Explicit in code`: `_handle_llm_error` has three copies of the to-thread save with the same catch and warning; `_build_control_entry` and `_finalize_after_guard` each import `validate_message` locally and handle failure and exceptions the same way; the only production call of `_span_ctx` passes just the span name, the other parameters being exercised by tests.

## Reason for Change
Repetition hides the parts that differ and makes the error path long.

## Implementation Intent
Add one helper for best-effort diagnostic writes and one for validating an ephemeral entry; reduce `_span_ctx` to what is used.

## Target Files or Areas
- scripts/agent/llm_turn_runner.py
- tests/agent/test_llm_turn_runner.py

## Required Changes
- Extract the two helpers.
- Remove unused `_span_ctx` parameters and retarget their tests.

## Constraints
Behavior must not change. Log messages keep their kind labels; the hard-stop and no-injection fallbacks stay.

## Acceptance Criteria
- Each pattern exists once.
- Turn runner tests pass.

## Testing Expectations
`uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
N/A: internal cleanup. Regenerate the generated API reference with `tools/generate_reference_table.py` if it lists a removed symbol.

## Out of Scope
Budget enforcement and loop guard logic.

## Dependencies
Do before replref005, which edits the same file. sessref008 also edits llm_turn_runner.py.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Refactor only. Keep public behavior, keep the diff to the listed files and their tests, re-run the caller search before deleting a symbol, and stop and report if a production caller exists.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-002438
- **Related target files**: scripts/agent/llm_turn_runner.py, tests/agent/test_llm_turn_runner.py
