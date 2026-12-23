# Extract context-budget enforcement from LLMTurnRunner

## Priority
Low

## Summary
Move payload categorization, measurement, and budget evaluation into its own module, leaving the runner with the streaming and tool loop.

## Background
The runner module is under the module size limit, so this is a maintainability proposal, not a gate violation.
Verification (2026-12-23, adversarial re-check): Confirmed. The six members read only the context and the message list, and the check is called at both stream sites. No file under docs/ names these members, so documentation impact is expected to be none. tests/agent/test_llm_turn_runner.py references the moved members.

## Problem
`Explicit in code`: `llm_turn_runner.py` contains `_payload_category_groups`, `_message_category`, `_measure_payload`, `_effective_limit`, `_check_final_payload_budget`, and `_stage_pairs`, which use only the context and the message list.

## Reason for Change
Budget rules and loop control change for different reasons and are tested through one large class.

## Implementation Intent
Move those members into one gate with a single check entry point, still called immediately before every stream call.

## Target Files or Areas
- scripts/agent/llm_turn_runner.py
- tests/agent/test_llm_turn_runner.py

## Required Changes
- Create the gate module.
- Call it from both stream sites.
- Retarget tests and patches.

## Constraints
Behavior must not change. There must remain exactly one enforcement point, called right before each request, with no cached budget state.

## Acceptance Criteria
- The runner holds no budget computation.
- Budget fail-closed tests pass unchanged in behavior.

## Testing Expectations
`uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`. Run `uv run python tools/check_mock_patch_targets.py`.

## Documentation Impact
Check documents that name the runner as the enforcement point.

## Out of Scope
Changing budget rules in `context_budget.py`.

## Dependencies
Depends on replref004. sessref008 also edits llm_turn_runner.py.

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
- **Generated at**: 20261223-002439
- **Related target files**: scripts/agent/llm_turn_runner.py, tests/agent/test_llm_turn_runner.py
