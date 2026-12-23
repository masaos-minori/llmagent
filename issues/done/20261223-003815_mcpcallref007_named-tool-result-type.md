# Replace the positional tool result tuple with a named type

## Priority
Low

## Summary
A six-field positional tuple carries tool results through preparation, execution and round completion. An unused dataclass with exactly these fields already exists.

## Background
agent.tool_models.ToolExecutionResult declares tc_id, name, args, full_text, is_error, llm_text.
Verification (2026-12-23, adversarial re-check): Confirmed.
- ToolExecutionResult has no reference outside its definition. plans/done/20260611-101022 planned exactly this adoption for tool_runner's return value and it was never wired, so adopting it (not deleting it) follows the recorded intent.
- Positional reads also exist in tool_round_completion (r[0] in two places). tool_result_pairing only reads keys of the collected mapping and does not change.
- After adoption agent/tool_models.py has production importers, so its row in the ADR-019 "Dead-code flags" table becomes outdated. The table records a dated scan; do not rewrite the scan.

## Problem
- Explicit in code: the shape tuple[str, str, dict, str, bool, str] is spelled in tool_runner and tool_preparation (_PrepFailure), and tool_round_completion reads r[0].
- Explicit in code (rg): ToolExecutionResult has no reference outside its definition.

## Reason for Change
Positional access is easy to break silently when a field is added or reordered.

## Implementation Intent
Adopt ToolExecutionResult for execution results and preparation failures, and type the RoundState collections with it.

## Target Files or Areas
- scripts/agent/tool_runner.py
- scripts/agent/tool_preparation.py
- scripts/agent/tool_round_completion.py
- scripts/agent/tool_models.py
- tests/agent/

## Required Changes
- Return ToolExecutionResult from execute_one_tool_call(), _recorded_call() and _reject().
- Replace tuple indexing and unpacking with attribute access.
- Update tests that build or unpack the tuple (tests/agent/test_tool_runner.py, tests/agent/test_tool_round_completion.py, tests/agent/test_tool_preparation.py and others that call these functions).

## Constraints
Persisted rows and LLM-facing text must not change.

## Acceptance Criteria
- No six-field tuple annotation remains in these modules.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
Regenerate the generated reference tables if needed.

## Out of Scope
Changing result content or truncation.

## Dependencies
Blocks issues/20261223-003816_mcpcallref008_dead-tool-dtos-exceptions.md (which must keep this class).
Blocks issues/20261223-003817_mcpcallref009_extract-toolcall-state-writers.md (do the type change before moving code).
Run after mcpcallref001 and mcpcallref005, which edit tool_runner.py.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Mechanical type change only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003815
- **Related target files**: scripts/agent/tool_runner.py, scripts/agent/tool_preparation.py, scripts/agent/tool_round_completion.py, scripts/agent/tool_models.py, tests/agent/
