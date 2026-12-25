# Pass LLM stream settings as one object

## Priority
Medium

## Summary
The same settings travel positionally through three layers.

## Background
`LLMClient.stream` calls `LlmReconnectHandler.stream` with 14 arguments, which forwards them to `_receive_with_reconnect`, then to `stream_once` and `_process_next_chunk` (12 arguments).

## Problem
- Adjacent `int`, `float` and `bool` positional arguments can be swapped without a type error.
- `stream_once(stat_parse_errors_ref=...)` is never passed by any caller (`rg stat_parse_errors_ref scripts tests`), so that branch is dead in production.

## Reason for Change
Every new stream setting changes four signatures.

## Implementation Intent
A frozen dataclass for the request and retry settings, built by `LLMClient`; remove the unused ref parameter.

## Target Files or Areas
- `scripts/shared/llm_client.py`
- `scripts/shared/llm_reconnect.py`
- `scripts/shared/llm_sse_stream.py`
- `tests/shared/test_llm_*.py`

## Required Changes
- Introduce the settings object.
- Drop `stat_parse_errors_ref` and count errors in one place.

## Constraints
Hot reload (`LlmHotConfigHandler` field names) keeps working: build the object per call. No change to payloads or retry behaviour.

## Acceptance Criteria
- No stream function takes the individual settings positionally.
- Existing behaviour tests pass.

## Testing Expectations
`uv run pytest tests/shared tests/agent/services/test_config_reload_transaction.py`, ruff, mypy.

## Documentation Impact
N/A: internal signatures.

## Out of Scope
- Collapsing the handler classes.

## Dependencies
Depends on `issues/20261225-211413_llmpartial001_keep-llm-partial-output.md`; implement after it.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do after llmpartial001.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-211414
- **Related target files**: `scripts/shared/llm_client.py`, `scripts/shared/llm_reconnect.py`, `scripts/shared/llm_sse_stream.py`, `tests/shared/test_llm_*.py`

## Verification (2026-12-25)
- Confirmed: 14-argument call chain and positional settings; `stat_parse_errors_ref` is never passed in `scripts/`.
- Correction: the issue says no caller passes it; two tests in `tests/shared/test_llm_sse_stream.py` do. They now assert the returned parse error count, the production path.
- The llmpartial001 dependency is archived (implemented).
