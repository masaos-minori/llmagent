# Keep partial LLM stream output on every failure and translate every httpx error

## Priority
High

## Summary
After tokens were shown, a heartbeat timeout or malformed frame triggers a reconnect that shows them again, and several httpx errors escape `LLMClient.stream` untranslated.

## Background
The `scripts/shared/llm_reconnect.py` module docstring guarantees that a stream with partial output is not reconnected and that retry exhaustion carries `partial_text`.

## Problem
- `LlmReconnectHandler._receive_with_reconnect` tests partial output with its own `content_parts` / `tool_calls_map`, which stay empty when `stream_once` raises, because `stream_once` builds its own lists. Only `e.partial_text` is effective.
- `LlmSseStreamHandler.stream_once` re-raises an `LLMTransportError` (HEARTBEAT_TIMEOUT, MALFORMED_SSE_FRAME) without setting `partial_text`.
- Reproduced with `httpx.MockTransport`: one content token then silence gives `on_token` calls `['Hello', 'Hello']` and `partial_text == ''`.
- `stream_once` catches only `TimeoutError`, `ConnectError`, `ReadTimeout` and `RemoteProtocolError`. A mid-stream `httpx.ReadError` reaches the caller raw (reproduced); `ConnectTimeout`, `WriteError`, `PoolTimeout` are not in the list either.
- `LLMTurnRunner.run` handles only `LLMTransportError`, so a raw error skips the diagnostic and partial-completion records.

## Reason for Change
The user sees duplicated output (heartbeat retry is on by default) and a lost connection bypasses the documented error path.

## Implementation Intent
Let the function that owns the received parts attach them to every exception it raises, and translate the whole `httpx.RequestError` family there.

## Target Files or Areas
- `scripts/shared/llm_sse_stream.py`
- `scripts/shared/llm_reconnect.py`
- `tests/shared`

## Required Changes
- Set `partial_text` on an `LLMTransportError` raised inside `stream_once` as well as on translated errors.
- Catch `httpx.RequestError` (all subclasses) and translate it; keep the existing kinds for `ConnectError` and `ReadTimeout`; choose `retryable` explicitly for the others (connect-phase timeouts retryable, unknown errors not).
- Remove or make effective the unused outer `content_parts` / `tool_calls_map` check.
- Decide whether tool-call-only partial output blocks a reconnect and pin it with a test.

## Constraints
Retry and backoff counts stay as they are. A stream with no received output keeps reconnecting.

## Acceptance Criteria
- Content token followed by a heartbeat timeout: one stream attempt, each token delivered once, `partial_text` equals the delivered content.
- Same for an exhausted malformed-frame budget with `llm_stream_retry_on_malformed_chunk=True`.
- `httpx.ReadError` and `httpx.ConnectTimeout` surface as `LLMTransportError`.
- A heartbeat timeout before any output still reconnects.

## Testing Expectations
New cases in `tests/shared/test_llm_reconnect.py` / `test_llm_sse_stream.py` that drive the real `stream_once` through a mock transport (not a mocked `stream_once`), then `uv run pytest tests/shared tests/agent`, ruff, mypy, lint-imports.

## Documentation Impact
Check the LLM streaming docs under `docs/23_agent/` for statements about reconnect and partial output; update only if they differ.

## Out of Scope
- Restructuring the parameter passing (`llmparams001`).
- Changing retry settings.

## Dependencies
`issues/20261225-211414_llmparams001_bundle-llm-stream-settings.md` depends on this issue.

## Unresolved Questions
N/A: none

## Verification (20261225)
- Confirmed in current code. Decision: tool-call-only partial output does not block a reconnect (current behaviour; the calls are never shown or executed, and the next attempt accumulates its own). The outer `content_parts`/`tool_calls_map` check is removed.

## AI Implementation Instruction
Write the failing transport-level tests first.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-211413
- **Related target files**: `scripts/shared/llm_sse_stream.py`, `scripts/shared/llm_reconnect.py`, `tests/shared`
