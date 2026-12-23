# Remove dead LLM streaming and cache helpers

## Priority
Low

## Summary
Four helpers have only test callers or none.

## Background
- `check_heartbeat`, `accumulate_parse_errors`, `_estimate_chars`, and `_cap_result` have no production caller; the live heartbeat timeout is in the SSE stream reader.

## Problem
Dead code that suggests a second heartbeat mechanism.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete them and the parser state only the heartbeat check reads; keep the configuration key.

## Target Files or Areas
- `scripts/shared/sse_parser.py`
- `scripts/shared/llm_sse_helpers.py`
- `scripts/shared/token_counter.py`
- `scripts/shared/mcp_dedup_rows.py`

## Required Changes
- Delete the helpers and parser state; update tests and the consumer named in the documents.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- The heartbeat timeout behavior is unchanged.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/23_agent/agent_08_01_*` and the parser behavior list in `docs/23_agent/agent_05_*`.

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
- **Generated at**: 20261224-000307
- **Related target files**: `scripts/shared/sse_parser.py`, `scripts/shared/llm_sse_helpers.py`, `scripts/shared/token_counter.py`, `scripts/shared/mcp_dedup_rows.py`
