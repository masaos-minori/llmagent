## Goal
- A stream that produced output is never reconnected, keeps its partial text, and every httpx request failure surfaces as `LLMTransportError`.

## Priority
High

## Scope
- **In-Scope**: Partial-output marking in `stream_once`, request-error translation, the reconnect check, tests, doc.
- **Out-of-Scope**: Parameter passing; retry settings; the non-streaming call.
- **Dependencies**: N/A: none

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
`stream_once`, which owns the received parts, marks every error it raises; the reconnect check reads only the error.

## Requirements
- `REQ-001`: Every `LLMTransportError` leaving `stream_once` carries the received content as `partial_text` and records received tool-call deltas.
- `REQ-002`: No reconnect after content or tool-call deltas; a stream with no output still reconnects with unchanged counts.
- `REQ-003`: Every `httpx.RequestError` is translated; connect-phase timeouts are retryable, other new cases are not.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/llm_exceptions.py` | Modify `LLMTransportError` to carry `has_partial_tool_calls`. | Tool-call output has no text to carry. | REQ-001 / AC-1 | `llm_exceptions.py` `LLMTransportError` attributes (checked in Step 3) | `tests/shared/test_llm_reconnect.py` | Verified |
| `scripts/shared/llm_sse_stream.py` | Modify `stream_once` and `translate_stream_error`. | Errors raised inside lose the parts. | REQ-003 / AC-2 | `llm_sse_stream.py` `stream_once` `except LLMTransportError: raise` (checked in Step 3) | `tests/shared/test_llm_reconnect.py` | Verified |
| `scripts/shared/llm_reconnect.py` | Modify `_evaluate_stream_error` to read the error only. | The outer lists stay empty on failure. | REQ-002 / AC-1 | `llm_reconnect.py` `_receive_with_reconnect` local `content_parts` (checked in Step 3) | `tests/shared/test_llm_reconnect.py` | Verified |
| `tests/shared/test_llm_reconnect.py` | Modify: add transport-level tests and update the signature tests. | Existing tests mock around `stream_once` failures. | REQ-002 / AC-1 | `tests/shared/test_llm_reconnect.py` `TestEvaluateStreamError` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_05_llm-and-streaming.md` | Modify the reconnect boundary and error text. | It must name the mechanism and the translation. | REQ-002 / AC-1 | `agent_05_llm-and-streaming.md` Boundary Condition (checked in Step 3) | none | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/llm_turn_runner.py` | Consumes `partial_text` | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): A token or tool-call delta followed by a heartbeat timeout or an exhausted malformed budget gives one attempt; `partial_text` equals the delivered content.
- `AC-2` (`REQ-003`): `httpx.ReadError` and `httpx.ConnectTimeout` surface as `LLMTransportError`.

## Tests
- `httpx.MockTransport` tests driving the real `stream_once` (REQ-001, REQ-002, REQ-003).

## Documentation Impact
`docs/23_agent/agent_05_llm-and-streaming.md` (REQ-002, REQ-003).

## Assumptions
- The documented reconnect boundary (tool-call partial output blocks a reconnect) is the intended contract.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None | N/A | N/A: none open | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/llm_exceptions.py` | Modify | Low | N/A | N/A | None |
| `scripts/shared/llm_sse_stream.py` | Modify | Low | N/A | N/A | None |
| `scripts/shared/llm_reconnect.py` | Modify | Low | N/A | N/A | None |
| `tests/shared/test_llm_reconnect.py` | Modify | Low | N/A | N/A | None |
| `docs/23_agent/agent_05_llm-and-streaming.md` | Modify | Low | N/A | N/A | None |

## Design
- Tool-call-only partial output blocks a reconnect: the agent_05 Boundary Condition states it, and the outer check meant to enforce it never saw the parts, so it is made effective instead of removed.

## Implementation steps
1. **Phase 1: Tests and fix**
   - [ ] Add failing tests to `tests/shared/test_llm_reconnect.py` (REQ-001, REQ-002, REQ-003).
   - [ ] Update `scripts/shared/llm_exceptions.py` (REQ-001).
   - [ ] Update `scripts/shared/llm_sse_stream.py` (REQ-001, REQ-003).
   - [ ] Update `scripts/shared/llm_reconnect.py` (REQ-002).
2. **Phase 2: Docs**
   - [ ] Update `docs/23_agent/agent_05_llm-and-streaming.md` (REQ-002, REQ-003).
   - [ ] Run the validation gates.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/shared/test_llm_reconnect.py` | Unit | `uv run pytest tests/shared tests/agent -q` | Pass | N/A: baseline not run at plan time |

## Risks
- **Risk**: A tool-call-only stream that reconnected and recovered before now raises. → **Mitigation**: This is the documented contract; the turn reports the transport error.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tests and fix | Completed | — | 20261225-213124 |  |
| 2 | Docs | Completed | — | 20261225-213124 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-212825_01_scripts_shared_llm_exceptions.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-212825_02_scripts_shared_llm_sse_stream.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-212825_03_scripts_shared_llm_reconnect.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-212825_04_tests_shared_test_llm_reconnect.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-212825_05_docs_23_agent_agent_05_llm-and-streaming.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-211413_llmpartial001_keep-llm-partial-output.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-212815
- **Evidence revision**: 520aa8243cbc280221434edea1dd168c312e45e8
- **Related target files**: `scripts/shared/llm_exceptions.py`, `scripts/shared/llm_sse_stream.py`, `scripts/shared/llm_reconnect.py`, `tests/shared/test_llm_reconnect.py`, `docs/23_agent/agent_05_llm-and-streaming.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/llm_exceptions.py` | 1 | AC-1 | `tests/shared/test_llm_reconnect.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/shared/llm_sse_stream.py` | 1 | AC-2 | `tests/shared/test_llm_reconnect.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/shared/llm_reconnect.py` | 1 | AC-1 | `tests/shared/test_llm_reconnect.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/shared/test_llm_reconnect.py` | 1 | AC-1 | `tests/shared/test_llm_reconnect.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_05_llm-and-streaming.md` | 2 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-212825 -->
