# Four raised error types have no test that asserts the raise

## Priority
Medium

## Summary
Add `pytest.raises` pins for the error types production code raises but no test asserts:
`MqeParseError`, `ApprovalPreviewError`, `ApprovalPreviewBlockingError`, and `TokenizationError`.

## Background
The sibling types in the same families are pinned: `RagRerankError` has 7 `pytest.raises` pins,
`RagExpansionError` 4, `RagPipelineError` 2 (`rg -c -F 'pytest.raises(<Class>' tests/` for each). The
docs name the unpinned ones as contracts: `docs/21_rag/rag_05_04-error-handling-reference.md:102`
places `MqeParseError` in the RAG-layer error hierarchy, and
`docs/23_agent/agent_13_reference-api-generated.md:210-211` states `ApprovalPreviewError` is
"Raised when dry-run preview execution fails" and `ApprovalPreviewBlockingError` is "Raised when
dry-run preview returns an explicit error result". Re-measured at HEAD `5fdd48322` (2026-12-24): all
counts are unchanged (`pytest.raises` 0 for the four named types; zero textual tests/ matches for
`MqeParseError` and both approval types; 3 for `TokenizationError`; siblings 7/4/2;
`HistoryCompressionError` 10 text / 0 raises) and every line citation below is re-anchored to this
HEAD: `MqeParseError` def `scripts/rag/llm_prompts.py:47`, raises at `:182, :186, :188`, exported at
`:289`, imported by `scripts/rag/llm_client.py:45` and converted at `:135`; the malformed-fallback
class is `tests/rag/test_stage_lifecycle.py:537`; the docs citations above are the re-anchored lines.

## Problem
At HEAD `1ccb5881b`, `rg -c -F 'pytest.raises(<Class>)' tests/` reports 0 for all four named types:
- `MqeParseError` (`scripts/rag/llm_prompts.py:47`) is raised at three sites (lines 182, 186, 188)
  when an MQE response carries no JSON array, is malformed, or parses to an unusable shape. The name
  appears nowhere in `tests/` (`rg -c -F "MqeParseError" tests/` → no file). What is pinned is the
  layer around it: `tests/rag/test_llm_client_timeout.py:234
  test_expand_queries_malformed_response_converts` asserts the outer conversion to
  `RagExpansionError` with `isinstance(exc_info.value.__cause__, ValueError)`, and
  `tests/rag/test_stage_lifecycle.py:537 TestMqeMalformedResponseFallback` asserts the degradation
  ("no exception, queries stay [query], status is degraded/mqe_exception"). No pin names the
  intermediate type, so replacing `MqeParseError` with a bare `ValueError` keeps every test green.
- `ApprovalPreviewError` (`scripts/agent/tool_exceptions.py:22`) is raised when a dry-run preview
  execution fails, and `ApprovalPreviewBlockingError` (line 26, its subclass) when the dry-run
  returns an error result. Both are raised in `scripts/agent/tool_approval.py` (lines 154 and 163)
  and the base type is caught at line 268, where line 269 discriminates the subclass with
  `isinstance`, yet neither name appears in `tests/`. `rg -c -F
  'ApprovalPreviewError' tests/` reports nothing, so the catch path's behavior is also unpinned.
- `TokenizationError` (`scripts/rag/exceptions.py:21`) is raised at `scripts/rag/ingestion/chunk_japanese.py:107`.
  Two test files mention the name textually — 3 occurrences in total, in
  `tests/rag/ingestion/test_chunk_splitter.py` (a stub docstring naming "the TokenizationError
  conversion") and `tests/tools/test_check_docs_content_policy.py` (a docs-table fixture) — and the
  conversion does run inside a pin
  (`tests/rag/ingestion/test_chunk_splitter.py:2186
  TestNormalizationFailureIngest::test_normalization_failure_produces_no_chunks`, which injects the
  `_RaisingTokenizer` stub at line 2219), but that pin asserts the ingestion result
  (`result.failures == {src_page: IngestionFailureReason.UNEXPECTED_FAILURE}`), not the exception
  type or its cause chain.

## Reason for Change
An unpinned raise is a contract only the docs keep: a change that swaps the exception type, or one
that stops raising and degrades silently instead, keeps every test green while callers documented to
catch a specific type stop catching.

## Implementation Intent
For each type, pin the site that raises it with `pytest.raises(<Type>)` and, where the raise is a
conversion, pin that the original cause appears in `__cause__` or in the message. Where a caller
catches the type (`scripts/agent/tool_approval.py:268`), pin the caller's observable outcome rather
than the exception, so both ends of the contract are covered. Keep each pin on the smallest input
that reaches the raise.

## Target Files or Areas
- `scripts/rag/llm_prompts.py`, `scripts/rag/exceptions.py`, `scripts/rag/ingestion/chunk_japanese.py`
- `scripts/agent/tool_exceptions.py`, `scripts/agent/tool_approval.py`
- `tests/rag/`, `tests/rag/ingestion/`, `tests/agent/` (the existing homes of the sibling pins)

## Required Changes
- Add `pytest.raises(MqeParseError)` pins for the three parse refusals in `scripts/rag/llm_prompts.py`,
  each asserting the distinguishing part of the message.
- Add `pytest.raises(ApprovalPreviewError)` and `pytest.raises(ApprovalPreviewBlockingError)` pins at
  their preview sites, and a pin for the outcome when the preview error is caught.
- Add a `pytest.raises(TokenizationError)` pin at the tokenizer-failure conversion site, asserting
  the cause chain.
- Leave the sibling types' existing pins untouched.

## Constraints
- `ApprovalPreviewBlockingError` is a subclass of `ApprovalPreviewError`: the blocking pin must
  assert the subclass, and the base pin must show the subclass is distinguishable.
- Pins must not depend on a real Sudachi dictionary or a real LLM response; drive them with the
  existing stubs.
- Do not change any production exception type, message text, or catch policy. If a pin exposes a
  mismatch with the docs, report it as a finding before editing either side.
- `HistoryCompressionError` is excluded: at HEAD it has 10 textual references in `tests/` and 0
  `pytest.raises` pins, and its behavior is exercised there, so only the `pytest.raises` shape is
  missing; the Plan may add it after the four.

## Acceptance Criteria
- `rg -c -F 'pytest.raises(MqeParseError' tests/`, `...ApprovalPreviewError`,
  `...ApprovalPreviewBlockingError`, and `...TokenizationError` each report a non-zero count.
- Each new pin fails under a local mutation that changes the raised type or drops the raise.
- `uv run pytest tests/rag tests/agent -q` and the full filtered run pass.

## Testing Expectations
- Unit pins near the raise sites, in the files that already test those modules.
- Mutation verification per pin.
- Full: `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and
  not repo_scan"`.

## Documentation Impact
None if the pins confirm the documented contract. If a pin shows the docs describe a raise that does
not happen, the documentation fix follows the code decision, per `docs/21_rag/rag_05_04-error-handling-reference.md`
and the generated agent API reference.

## Out of Scope
- Consolidating exception hierarchies.
- The retrieval-failure catch-policy work already completed in
  `issues/done/20261214-204012_piprev012_leg-failure-taxonomy.md`.
- Changing any error message wording.

## Dependencies
None. History to respect: `issues/done/20261214-204012_piprev012_leg-failure-taxonomy.md` already
consolidated the rag retrieval catch policies that mention `MqeParseError`.

## Unresolved Questions
- Is `MqeParseError` part of the public contract, or an internal detail of `scripts/rag/llm_prompts.py`?
  It is exported (`scripts/rag/llm_prompts.py:289`) and imported by `scripts/rag/llm_client.py:45`,
  which converts it to `RagExpansionError` at line 135, and `MqeStage` then swallows that to degrade
  the query. The pins must state which layer owns the type before they assert it.

## AI Implementation Instruction
Pin the raise with the smallest stub input that reaches it. Assert message content that distinguishes
the site, and assert `__cause__` only where the code chains a cause. Do not add mocks where a stub
return value is enough.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111441
- **Related target files**: `scripts/rag/llm_prompts.py`, `scripts/rag/exceptions.py`, `scripts/rag/ingestion/chunk_japanese.py`, `scripts/agent/tool_exceptions.py`, `scripts/agent/tool_approval.py`, `tests/rag`, `tests/rag/ingestion`, `tests/agent`
