## Goal
- Make `scripts/shared/llm_reconnect.py` return the four values a consumer actually reads, drop the parameter no caller passes, and state the caller-visible guarantee of each streaming exit in the module docstring, without changing the retry rule or any error behavior.

## Scope
**Release unit**: return-shape change

- The removal of the fifth tuple element and its computation (`REQ-003`), the removal of the unused parameter (`REQ-004`), the docstring restatements (`REQ-001`, `REQ-008`), and the preserved no-reconnect-on-partial rule (`REQ-005`).

## Assumptions
- The Step 3a note re-verified at HEAD `21ba64110` that `stat_parse_errors_ref` appears only in the signature, that `vulture --min-confidence 80` reports it unused with 100% confidence, and that the fifth value has no reader outside this family and the pins in the two test rows.
- `scripts/shared/llm_client.py` is the module's only production consumer, and its unpacking is changed by the paired row in the same release unit.
- The `clear()` calls and the outer-list arguments in the reconnect loop stay untouched: the loop assigns the outer lists only on a successful attempt, so they are dead but out of scope (`UNK-03`).

## Design decisions
- Removal over rename (`AC-03`): the Plan records the decision — the value is derivable from the reconnect count plus whether the final attempt produced content, and a correctly named dead value is still dead. The alternative (retain the value under a name matching its computation, for example completed_after_reconnects) is reported to the streaming owner as the rejected option, not left implicit.
- The guarantee statements go in the module docstring, in prose, one short guarantee per exit: normal completion returns the `LLMResponse` only; completion after a reconnect carries only the final attempt's content; retry exhaustion exits through `LLMTransportError` with `partial_text` set from content that arrived before the failure, never as a return; a stream that produced partial output is not reconnected; cancellation propagates `asyncio.CancelledError` untranslated and produces no `partial_text` (no survival guarantee, stated as the current behavior, not as a decision — `UNK-01`). No symbol lists, no line-number references in the docstring (`REQ-008`).
- The function docstring's return-shape sentence is rewritten to the four-element tuple in the same edit that removes the element, so the docstring never describes a shape the function no longer returns.
- `_evaluate_stream_error`, `resolve_retryable`, the reconnect loop, the backoff and the heartbeat counting are untouched: the row changes the returned shape and the text, not the retry decision (`REQ-005`).

## Alternatives considered
- Keep the parameter and document it as reserved: rejected because no caller passes it, the parse count already reaches the caller through the fourth return value, and a dead parameter is the second place a future change is most likely to read incorrectly (`REQ-004`).
- Pass the parse count by mutation through a new attribute: rejected because `LlmSseStreamHandler.stream_once()` already accumulates it into the returned count and that path is pinned in `tests/shared/test_llm_sse_stream.py`.
- State the guarantees only in the design document: rejected because the Plan's row names the module docstring as the carrier and the design page is owned by another plan (`REQ-008`, `REQ-009`).

## Implementation
### Target file
`scripts/shared/llm_reconnect.py`

### Procedure
- Delete the `stat_parse_errors_ref: list[int] | None = None` parameter from `LlmReconnectHandler.stream()` (the signature at `:82`); no call site in the repository passes it (`AC-04`).
- Change the return annotation at `:83` from `tuple[LLMResponse, int, int, int, int]` to `tuple[LLMResponse, int, int, int]`, delete the `partial_completions = reconnect_count if content_parts else 0` computation and its comment at `:147-148`, and delete the fifth element from the return tuple at `:150-155`.
- Rewrite the function docstring sentence at `:84` to the four-element shape: returns `(LLMResponse, reconnect_count, heartbeat_timeout_count, parse_errors)`; raises `LLMTransportError` with `partial_text` on failure.
- Extend the module docstring (the opening paragraph after the shebang line) with one short guarantee per exit, as decided above, and one ownership sentence: a completed answer is the `LLMResponse`; partial output exists only on `LLMTransportError.partial_text` and is diagnostic (`REQ-001`, `REQ-002`).
- Leave the reconnect loop, `_evaluate_stream_error`, `resolve_retryable`, the `clear()` calls and the heartbeat-count mutation byte-for-byte unchanged (`REQ-005`, `UNK-03`).

### Method
- Signature, return-shape and docstring edits; three executable deletions (one parameter, one computed value, one tuple element). No control-flow, retry-rule or exception-translation change.

### Details
- The consumer evidence for each deletion: the parameter is read nowhere in the body (Step 3a vulture confirmation); the value's readers are the client unpacking — changed by the paired row — and the pins in `tests/shared/test_llm_reconnect.py`, changed in the same release unit.
- The four-element shape keeps its positional meaning identical for every remaining element, so the paired client row's change is a deletion of one unpacking line, not a reorder.
- The cancellation guarantee is stated as current behavior: `stream_once()`'s exception clause does not include `CancelledError`, which derives from `BaseException`, so nothing translates it and the attempt's accumulated content is discarded.

## Compatibility considerations
- `scripts/shared/llm_client.py` is the module's only production consumer; its five-value unpacking at `:118-123` is updated by the paired row of the same unit, so this row cannot pass validation alone and is validated together with the two test rows (`AC-03`).
- The test-module unpackings in `tests/shared/test_llm_reconnect.py` — three asserting pins and six placeholder unpackings — are all updated by the Phase 2 row; none may remain five-element or fail with a `ValueError`.
- No import changes: the module keeps its current imports, so the `shared-is-leaf` contract and the recorded import shape are unaffected.
- `tests/shared/test_llm_sse_stream.py` pins the `stream_once()` parameter this row keeps; it must pass unchanged (`AC-04`).

## Security considerations
- The retry rule is the safety property of this module: a stream that already produced partial output is never reconnected, and this row changes no part of that decision (`REQ-005`).
- Removing the value removes a misleading name from the surface: a future change can no longer read a reconnect count as a partial-output count.

## Rollback considerations
- Restoring the parameter, the computation, the fifth tuple element, the annotation and the two docstring sentences restores the file; the paired client and test rows revert in the same commit, since the pins assert the four-element shape. No data or configuration migration is involved.

## Validation plan
- `uv run pytest tests/shared/test_llm_reconnect.py tests/shared/test_llm_stream_exit_contract.py -q` — passes on the four-element tuple once the paired rows land (`AC-03`).
- `uv run pytest tests/shared/test_llm_sse_stream.py -q` — passes unchanged; the kept `stream_once()` parameter stays exercised.
- `uv run ruff check && uv run ruff format --check && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` — clean; the annotation change and the removed parameter produce no new finding (`REQ-004`).
- `uv run python tools/check_module_size.py` — no finding: the file is 5771 B before the change and shrinks, below the 32768 B default, with no baseline entry.
- `uv run lint-imports` — 10 contracts kept, `shared-is-leaf` KEPT; no import is added or removed.
- `uv run python tools/generate_reference_table.py --check` — no drift: no generated block lists the reconnect tuple.

## Completion criteria
- AC-01: the module docstring states each exit's guarantee in the form the Plan's `Design` records.
- AC-03: the fifth element is gone, the removal is supported by the recorded no-consumer evidence, and the rejected retain-and-rename alternative is reported as a decision.
- AC-04: the parameter removal applies only to `LlmReconnectHandler.stream()`; the `stream_once()` parameter is untouched and its pins pass.
- AC-05: the no-reconnect-on-partial rule is unchanged and still pinned at `tests/shared/test_llm_reconnect.py:123-131` plus the new pin.

## Out of Scope
- The client unpacking and its docstring (`scripts/shared/llm_client.py`, its own row).
- The pin updates and the new `has_partial` pin (`tests/shared/test_llm_reconnect.py`, its own row).
- The exit-by-exit contract module (`tests/shared/test_llm_stream_exit_contract.py`, its own row).
- The dead outer-list arguments and the two `clear()` calls in the reconnect loop, handed off to the streaming owner (`UNK-03`).
- The sentence at `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md:51` the removal makes obsolete: a handoff to that page's owner (`REQ-009`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-040416 | 20261211-040416 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-040416 | 20261211-040416 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-040416 | 20261211-040416 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-040416 | 20261211-040416 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-008`
- **Source issue**: `issues/done/20261204-102137_shared005_llm-streaming-partial-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-173606_shared005_llm-streaming-partial-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-013616
- **Related target files**: `scripts/shared/llm_reconnect.py`
