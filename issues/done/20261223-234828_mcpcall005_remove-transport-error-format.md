# Remove the unused transport error formatter

## Priority
Low

## Summary
`format_transport_error` and `TransportErrorInfo` are used only by tests.

## Background
- In `scripts/` only the definitions exist; the tests are in `tests/shared/test_tool_executor_helpers.py` and `tests/agent/test_llm_client.py`. The registry manifests and generated references do not list them.

## Problem
Unused types and formatting.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete both and their tests.

## Target Files or Areas
- `scripts/shared/tool_executor_helpers.py`
- `scripts/shared/transport_dto.py`

## Required Changes
- Delete the function and the type.
- Update tests, documents, and generated references.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No reference remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/90_shared/` mentions and the reference.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-234828
- **Related target files**: `scripts/shared/tool_executor_helpers.py`, `scripts/shared/transport_dto.py`
