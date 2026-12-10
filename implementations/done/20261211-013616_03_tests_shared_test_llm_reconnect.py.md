## Goal
- Update every unpacking of `LlmReconnectHandler.stream()` in `tests/shared/test_llm_reconnect.py` to the four-element tuple in the same change that removes the fifth element, and add the pin that fails an attempt after content arrived so the `has_partial` reduction is asserted rather than inferred.

## Scope
**Release unit**: N/A: not part of a release unit

- The pin updates for the removal (`REQ-003`, `AC-03`) and the new `has_partial` pin (`REQ-005`, `AC-05`).

## Assumptions
- The reconnect row (row 1) changes the returned tuple in the same commit; this row cannot pass against a five-element return, and the Plan's release unit exists exactly because Phases 1 and 3 land together.
- The Step 3a note records nine unpacking sites at HEAD: three asserting pins at `:191`/`:198`, `:424`/`:431` and `:643`/`:647`, and six placeholder unpackings at `:226`, `:325`, `:352`, `:382`, `:599` and `:714`. Every one must change shape or the test fails with a `ValueError` before any assertion runs.
- The file's harness stays as it is: `respx.mock` routes with `side_effect` callbacks, `patch("asyncio.sleep", new_callable=AsyncMock)` keeps backoff instant, and the module stays an unclassified entry in `tools/test_taxonomy_baseline.txt:199` (`REQ-008`).

## Design decisions
- The new pin is one test method inside `TestStreamReconnect`, named `test_failure_after_partial_content_raises_without_reconnect` (new), because the behavior it settles — an attempt that produced content is never reconnected — is the reconnect class's own contract, and the Plan's UNK-03 reading is that the guard already behaves as intended.
- The new case produces the mid-stream failure with a response body that yields one content delta and then raises `httpx.RemoteProtocolError` (the shape the module's malformed-frame tests already use), so `partial_text` is set by the stream handler itself and the guard is exercised through `e.partial_text`, not through a hand-built exception. A pre-stream failure with a hand-built partial `content_parts` list would pin `_evaluate_stream_error` in isolation instead of the loop behavior UNK-03 asks about.
- The assertions are the three facts the reduction rests on: exactly one HTTP call happens (no reconnect), the raised error is `LLMTransportError`, and its `partial_text` equals the content that arrived. A fourth assertion reads back that the reconnect count is not involved, by checking the call count rather than any counter.
- Placeholder unpackings are rewritten to the same four names as their asserting neighbors (`response, reconnect_count, _, parse_errors, _` becomes a four-target form), not collapsed to a single `_`, so a future fifth element still fails loudly at every site.

## Alternatives considered
- Collapsing every updated unpacking to `response, *_ = result`: rejected because `*_` would silently absorb a future shape change, and the module's style names each position.
- Adding the new case as a `_evaluate_stream_error` unit test with a constructed exception: rejected for this row because `:123-131` already pins the helper directly; the open question (UNK-03) is the loop's behavior when content arrived through the real path.
- Reclassifying the module as characterization to justify the pin edits: rejected because the module is an existing baseline entry and reclassification would force the baseline to shrink (`REQ-008`, Plan Assumptions); the normative assertions live in the new contract module instead.

## Implementation
### Target file
`tests/shared/test_llm_reconnect.py`

### Procedure
- Update the nine unpackings to the four-element shape: remove the `partial_completions,` target and its `assert partial_completions == ...` line at the three asserting sites (`:191`/`:198`, `:424`/`:431`, `:643`/`:647`), and rewrite the six placeholder unpackings at `:226`, `:325`, `:352`, `:382`, `:599` and `:714` to four targets.
- Add `test_failure_after_partial_content_raises_without_reconnect` (new) to `TestStreamReconnect`: a `respx` route whose first (and only) response streams one `content` delta and then raises `httpx.RemoteProtocolError`, called with reconnect enabled (`reconnect_max=3`, `llm_stream_retry_on_malformed_chunk=True`); assert the call count is 1, `pytest.raises(LLMTransportError)`, and `exc_info.value.partial_text == "part"` for the delta text the body emitted.
- Leave every other test, helper and fixture in the file unchanged, including the `_evaluate_stream_error` pins at `:123-131` and the exhausted-reconnect cases.

### Method
- Nine unpacking-shape edits plus one added test method reusing the module's existing `respx` + `AsyncMock` sleep pattern; no fixture and no helper is added.

### Details
- The new pin settles the Plan's UNK-03 reading: the guard fires through `bool(e.partial_text)` because the loop assigns the outer lists only on success, which is also why the `clear()` calls stay dead — this row changes neither (`UNK-03` handoff).
- The three asserting pins' surviving assertions still check `reconnect_count` (`0`, `1`, `2` at their sites), so the reconnect-count evidence the removed value was derived from stays pinned after the removal (`AC-03`).
- The delta text in the new case is a single short token so `partial_text` compares exactly; the malformed-chunk retry flag is on to prove the guard, not the retry flag, is what blocks the reconnect.

## Compatibility considerations
- All nine sites are in one file and one commit with the reconnect row; an intermediate state with a mixed tuple shape is not a shippable state, which is the reason the Plan declares the release unit (`AC-03`).
- The module keeps its baseline entry at `tools/test_taxonomy_baseline.txt:199` and its classification does not change (`REQ-008`); the requirement-cited assertions are the new module's job.
- The pins this row must not weaken: the no-reconnect-on-partial evidence at `:123-131`, the exhaustion cases, and the backoff-delay test stay byte-for-byte unchanged.

## Security considerations
- The added pin strengthens the safety evidence: it proves through the real stream path that content-producing attempts are never reconnected, which is the rule that keeps partial output from being presented as, or retried into, a completed answer (`REQ-005`).

## Rollback considerations
- The unpacking edits are mechanical inverses of the reconnect row's tuple change and revert with it; the new test method is self-contained and deletes cleanly. No data or configuration migration is involved.

## Validation plan
- `uv run pytest tests/shared/test_llm_reconnect.py -q` — passes on the four-element tuple; the new case asserts no reconnect after content with `partial_text` set (`AC-03`, `AC-05`).
- `uv run pytest tests/shared -q` — passes; the sibling modules' pins are unaffected.
- `uv run ruff check && uv run ruff format --check && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` — clean.
- `uv run python tools/check_test_taxonomy.py` — passes; the module stays a baseline entry with its classification unchanged (`AC-06`).
- `uv run python tools/check_mock_patch_targets.py` — clean; the new case patches only `asyncio.sleep`, the pattern the module already uses.

## Completion criteria
- AC-03: the five-element pins are gone, the removal is supported by the recorded no-consumer evidence, and the retained alternative is reported as a decision.
- AC-05: the new case settles the `has_partial` reduction by failing an attempt after content arrived, and the ADR check stands as reported (no conflict).
- AC-06: no unrelated test, helper or classification changes.

## Out of Scope
- The handler's tuple and parameter (`scripts/shared/llm_reconnect.py`, its own row).
- The exit-by-exit contract module and the cancellation cases (`tests/shared/test_llm_stream_exit_contract.py`, its own row).
- The dead outer-list arguments and the two `clear()` calls, handed off to the streaming owner (`UNK-03`).
- Any reclassification of existing test modules (`REQ-008`).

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
- **Requirement ID**: `REQ-003`, `REQ-005`, `REQ-008`
- **Source issue**: `issues/done/20261204-102137_shared005_llm-streaming-partial-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-173606_shared005_llm-streaming-partial-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-013616
- **Related target files**: `tests/shared/test_llm_reconnect.py`
