# Merge small LLM modules into their consumers

## Priority
Low

## Summary
Three LLM modules of 2 KB or less have a single natural target.

## Background
- `llm_types.py` already imports `types`; `llm_payload.py` is imported only by `llm_reconnect.py`; `llm_transport_errors.py` only by `llm_sse_stream.py`.

## Problem
Small modules beside their consumers.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Merge each into its target. The owner's 2026-12-23 merge instruction applies.

## Target Files or Areas
- `scripts/shared/llm_types.py`
- `scripts/shared/types.py`
- `scripts/shared/llm_payload.py`
- `scripts/shared/llm_reconnect.py`
- `scripts/shared/llm_transport_errors.py`
- `scripts/shared/llm_sse_stream.py`

## Required Changes
- Merge, delete, and update imports, patch strings, and documents.

## Constraints
- Stop for a merge that creates a cycle or breaches the module size limit.

## Acceptance Criteria
- `uv run lint-imports` and size checks pass.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/40_shared/`.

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
- **Generated at**: 20261224-000309
- **Related target files**: `scripts/shared/llm_types.py`, `scripts/shared/types.py`, `scripts/shared/llm_payload.py`, `scripts/shared/llm_reconnect.py`, `scripts/shared/llm_transport_errors.py`, `scripts/shared/llm_sse_stream.py`
