# Define the LLM streaming retry and partial-completion contract

## Priority
Medium

## Summary
Consolidated issue SHARED-C05 (original requirement SHARED-M01). Make the caller-visible contract of `LLMClient.stream()` explicit for normal completion, completion after a reconnect, retry exhaustion, and cancellation: what survives, who owns partial output, and what is only a diagnostic. Remove the unused reconnect-derived return value only if the usage search and tests allow it. Diagnostic partial text must never be treated as a completed answer.

## Background
- `Explicit in code`: `LlmReconnectHandler.stream()` returns a five-element tuple whose last element, `partial_completions`, is computed as the reconnect count when the final attempt produced content and zero otherwise. `LLMClient.stream()` unpacks it, adds the other three counts to its instance counters, and returns only an `LLMResponse`, so the value is discarded (`scripts/shared/llm_reconnect.py`, `scripts/shared/llm_client.py`).
- `Explicit in code`: `LLMResponse` carries only the message, the finish reason and usage (`scripts/shared/llm_types.py`). `LLMTransportError` carries `partial_text`, set when a stream fails after content arrived (`scripts/shared/llm_exceptions.py`, `scripts/shared/llm_sse_stream.py`).
- `Explicit in code`: the partial-completion counter that the agent reports is `ctx.stats.stat_partial_completions`, incremented in the turn runner's error path when an `LLMTransportError` carries `partial_text`; the same path writes the `llm_transport_error` and `partial_completion` diagnostics and does not append the partial text to history (`scripts/agent/llm_turn_runner.py`, `tests/agent/test_llm_partial_completion.py`). The turn-end audit field is derived from the exception's `partial_text` (`scripts/agent/orchestrator.py`).
- `Strongly implied by code`: a reconnect happens only when the failed attempt carried no partial text, because the retry decision requires `not has_partial`. In `_evaluate_stream_error` the `content_parts` and `tool_calls_map` arguments are the outer lists, which the loop assigns only when an attempt succeeds, so `has_partial` effectively reduces to `bool(e.partial_text)`, and the `clear()` calls after a reconnect have nothing to clear. The name `partial_completions` therefore does not count partial outputs; it counts reconnects of a call that finished with content.
- `Verified by test`: `LlmReconnectHandler.stream()` returns `partial_completions == 0` without a reconnect and `== 1` after one reconnect (`tests/shared/test_llm_reconnect.py`). No test in `tests/shared/test_llm_client_characterization.py` asserts what `LLMClient.stream()` does with the value, and no test in `tests/shared/test_llm_sse_stream.py` or `tests/shared/test_llm_reconnect.py` covers cancellation.
- `Explicit in code`: the `stat_parse_errors_ref` parameter of `LlmReconnectHandler.stream()` is declared but never read in its body, and `LLMClient.stream()` does not pass it; the parse-error count returns through the fourth return value instead. The reconnect handler's call to `LlmSseStreamHandler.stream_once()` does not pass a reference either, so the same-named parameter of `stream_once()` (`scripts/shared/llm_sse_stream.py`, read-only here) is exercised only by tests (`tests/shared/test_llm_sse_stream.py`).
- `Explicit in code`: the identifier `partial_completions` also names the agent-side counter (`state.partial_completions` in `scripts/agent/commands/cmd_context.py`, and `tests/agent/test_session_persister.py`), so an unqualified search returns unrelated hits; qualify the search by the reconnect handler's return value.
- `Documentation only`: `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md` already states that `LlmReconnectHandler.stream()` returns partial completions and `LLMClient.stream()` discards them; the contract for the other exits is not stated.
- Prior art: the completed plan `plans/done/20261104-115736_partialcount001_partial-completion-counter-dead.md` moved the counter to `ctx.stats` and removed the client's unused counter attribute; it recorded that the fifth reconnect-derived value has different semantics and explicitly kept the streaming logic and `LLMTransportError` out of scope, so the value and the exit contract remain open.
- The memo's claim that partial output may be lost on some exit is only partly confirmed: the exception path preserves `partial_text`; the cancellation path is not evidenced (see Unresolved Questions).
- Re-verification (2026-12-06, memo unchanged): the reconnect-count computation, the `has_partial` reduction and the discarded fifth value hold. The `stat_parse_errors_ref` evidence and the `partial_completions` name collision above were added in this pass.

## Problem
The streaming client has one return channel for a completed answer and one exception channel for failure, plus a reconnect-derived integer that no caller reads and whose name suggests a different meaning than its computation. The guarantees for each exit (normal, completed after reconnect, exhausted retries, cancelled, malformed stream) are implicit, partly untested, and not stated in the design document, so a caller or maintainer cannot tell what partial output survives or whether it may be shown, stored, or retried.

## Reason for Change
The agent already shows a warning and stores diagnostics for partial completions, so the contract is relied on operationally. The mismatch between the value's name and its computation, and the lack of tests for cancellation and for the client's handling of the value, can mislead a future change into reporting diagnostic text as an answer or into silently dropping partial output. Timing is not critical; this is a maintainability and correctness-clarity item, hence Medium.

## Implementation Intent
Inspect the reconnect handler and the agent consumers, then state the guarantee of each exit as a short contract: a completed answer is the `LLMResponse` only; partial text exists only on `LLMTransportError.partial_text` and is diagnostic; the reconnect count is a statistic, not an output. Remove the unused reconnect-derived return value (or rename it to its real meaning) only after a usage search shows no consumer, updating the tests that assert it. Add the missing tests for each exit. Preserve the retry rule that a stream with partial output is not reconnected, preserve `ctx.stats.stat_partial_completions` as the single agent-side counter, and do not change the SSE parsing or the error kinds.

## Target Files or Areas
- `scripts/shared/llm_client.py`
- `scripts/shared/llm_reconnect.py`
- `scripts/shared/llm_exceptions.py`
- `scripts/shared/llm_types.py`
- `tests/shared/test_llm_reconnect.py`, `tests/shared/test_llm_client_characterization.py`, and `tests/shared/test_llm_sse_stream.py` for the exit-by-exit tests (test files are edited only as part of this issue's code change)
- Read-only evidence: `scripts/shared/llm_sse_stream.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/orchestrator.py`, `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md` (owned by `issues/20261204-102137_shared003_concurrency-health-error-contract.md`; record findings there as a handoff, do not edit it here)

## Required Changes
- Inspect the reconnect handler and every agent consumer of `LLMClient.stream()` and of `LLMTransportError.partial_text`, and record the guarantee of each exit.
- Add tests for each exit: normal completion, completion after a reconnect, retry exhaustion with and without partial text, a non-retryable kind with partial text, and cancellation during a stream.
- Decide, from the usage search, whether the fifth return value is removed or renamed to its real meaning (reconnects of a call that completed with content); apply it together with the tests that pin it.
- Remove the unused `stat_parse_errors_ref` parameter of `LlmReconnectHandler.stream()` only if a full search (`scripts/`, `tests/`, `tools/`) confirms no caller passes it; the first search found none. Leave the separate parameter of `LlmSseStreamHandler.stream_once()` untouched (read-only file).
- Hand the caller-visible guarantees to the owner of the LLM client design document (SHARED-C03) as a written finding.

## Constraints
- The retry rule must stay: a stream that already produced partial text is not reconnected, because replay would duplicate output.
- `ctx.stats.stat_partial_completions` stays the single agent-side counter; no second counter is added on the client.
- Partial text must not be appended to conversation history or shown as a completed answer.
- Compatibility-only fields are removed only after a caller, test, and security-impact search.
- The SSE parsing, `LLMErrorKind` values, and `LLMTransportError` fields are not changed unless an exit requires a documented contract change.

## Acceptance Criteria
- [ ] The guarantee of each exit (normal, reconnect then success, exhaustion, cancellation, malformed stream) is stated and verified by a test.
- [ ] Ownership and availability of partial output are explicit: it exists only on `LLMTransportError.partial_text` and is diagnostic.
- [ ] The reconnect-derived return value is removed or renamed with its tests updated, or is retained with a recorded reason and a name that matches its computation.
- [ ] No diagnostic partial text is returned as, or appended as, a completed answer.
- [ ] Documented behavior is checked against the approved ADRs and tests; any implementation/design conflict is reported separately and not silently resolved.
- [ ] No unrelated file or generated block is hand-edited.
- [ ] All original requirement evidence is reported, and approved architecture and the implementation are compared with discrepancies reported.

## Testing Expectations
- Unit tests under `tests/shared/` for each exit listed in Required Changes, including a cancellation test.
- Update the existing assertions in `tests/shared/test_llm_reconnect.py` if the fifth return value changes.
- Run `uv run pytest tests/shared tests/agent/test_llm_partial_completion.py tests/agent/test_orchestrator.py -q`, then `uv run ruff check`, `uv run ruff format --check`, `uv run mypy` for the touched files, and `uv run python tools/run_validation_gates.py`.
- Report exact results and any check that could not run.

## Documentation Impact
- The design document `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md` must describe the caller-visible guarantees (intent, boundaries, failure behavior), but it is owned by SHARED-C03: this issue only supplies the findings. No file list, signature table, or per-exception table is to be added (`skills/DESIGN.md` Avoid implementation-reference duplication).
- No obsolete issue names or dates may be added to current-spec documentation.

## Out of Scope
- The SSE parser, the heartbeat and malformed-frame retry policy, and the error-kind vocabulary.
- The agent-side counter, the diagnostics persistence, and the REPL warning (already settled by the archived plan referenced in Background).
- Editing the design Markdown owned by SHARED-C03, and any generated reference block.
- Changing the retry rule for streams with partial output.

## Dependencies
- Depends on `issues/20261204-102137_shared003_concurrency-health-error-contract.md` (SHARED-C03): complete it first, because it owns the LLM and MCP client design document that this issue's findings feed, and its error taxonomy must be settled before the stream contract is documented.
- Blocks `issues/20261204-102137_shared006_shared-docs-cleanup.md` (SHARED-C06): the cleanup must run after this issue.
- Related, archived: `plans/done/20261104-115736_partialcount001_partial-completion-counter-dead.md` (counter ownership; this issue must be re-verified against its outcome and does not repeat it).
- Sibling check: no open issue or plan under `issues/` or `plans/` targets `scripts/shared/llm_client.py` or `scripts/shared/llm_reconnect.py`; `implementations/done/20261105-084444_03_scripts_shared_llm_client.py.md` is the only recent item touching the client and is already completed.

## Unresolved Questions
- `不明` (`Needs confirmation`): what survives when the stream task is cancelled. `asyncio.CancelledError` is not an `LLMTransportError`, no module under `scripts/shared/llm_*.py` handles it, and no test covers it; the orchestrator reads `partial_text` through `getattr` on any exception, so a cancelled turn reports none. Whether partial text should be preserved on cancellation is a design decision to confirm before changing it.
- `不明` (`Needs confirmation`): whether the reconnect-derived value has any consumer outside `scripts/` and `tests/` (for example in tools). The in-repository search found none; confirm with a full search before deleting it.
- `不明` (`Needs confirmation`): whether the effective `has_partial` reduction to `bool(e.partial_text)` is intended or a latent defect; a test that fails an attempt after content arrived would settle it.
- Assumption: the memo's statement that `LLMClient` does not include `partial_completions` in its successful return is accepted as confirmed (`Explicit in code`); the memo's broader concern that output is lost on some exit is not confirmed beyond cancellation.

## AI Implementation Instruction
Do not change the retry rule or the SSE parsing. First record the guarantee of each exit from the code and the existing tests, then add the missing tests (including cancellation) before changing any return value. Remove or rename the fifth return value only after the usage search (`scripts/`, `tests/`, `tools/`; qualified, because the agent-side counter shares the name `partial_completions`) shows no consumer, and update `tests/shared/test_llm_reconnect.py` in the same change. Do not edit `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`; report the findings for its owner. Stop and report if cancellation behavior needs a design decision. Do not touch unrelated files or generated blocks.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261204-102137
- **Related target files**: `scripts/shared/llm_client.py`, `scripts/shared/llm_reconnect.py`, `scripts/shared/llm_exceptions.py`, `scripts/shared/llm_types.py`, `tests/shared/test_llm_reconnect.py`, `tests/shared/test_llm_client_characterization.py`, `tests/shared/test_llm_sse_stream.py`
