# Remove the Python 3.13 fallback for UUIDv7 call ids

## Priority
Low

## Summary
Replace the hand-built UUIDv7 fallback in tool preparation with a direct `uuid.uuid7()` call.

## Background
`pyproject.toml` sets `requires-python = ">=3.14"`, and every workflow under `.github/workflows/` uses Python 3.14.

## Problem
`Explicit in code`: `_new_logical_call_id` still reads `uuid7` through `getattr` and composes the UUID by hand. Its docstring and `test_fallback_id_is_valid_uuid7` state that CI runs 3.13, which is no longer true.

## Reason for Change
This is a compatibility leftover that cannot run on a supported interpreter.

## Implementation Intent
Call `uuid.uuid7()` directly and delete the fallback and its test.

## Target Files or Areas
- `scripts/agent/tool_preparation.py`
- `tests/agent/test_tool_preparation.py`

## Required Changes
- Return `str(uuid.uuid7())` (inline `_new_logical_call_id` if it then adds nothing).
- Remove `secrets` and `time` imports if unused.
- Replace the fallback test with an assertion that a new call id has UUID version 7.

## Constraints
- The call id format (UUIDv7 string) must not change.
- A retry directive must still supply its original call id.

## Acceptance Criteria
- `rg -n '3\.13' scripts/agent tests/agent/test_tool_preparation.py` returns nothing.
- A test confirms the generated id is version 7.

## Testing Expectations
`uv run ruff check scripts/ tests/`, `uv run ruff format --check scripts/ tests/`, `uv run mypy scripts/`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/agent/test_tool_preparation.py tests/agent/test_tool_runner.py`.

## Documentation Impact
Not required: no documentation describes the fallback.

## Out of Scope
- The `pythonVersion = "3.13"` setting in `[tool.pyright]`.

## Dependencies
N/A: none

## Unresolved Questions
- `[tool.pyright] pythonVersion` is still 3.13 and may report `uuid.uuid7` as missing. Assumption: raise it to 3.14 only if pyright is run and reports it.

## AI Implementation Instruction
Keep the change to the id generation only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164422
- **Related target files**: scripts/agent/tool_preparation.py, tests/agent/test_tool_preparation.py
