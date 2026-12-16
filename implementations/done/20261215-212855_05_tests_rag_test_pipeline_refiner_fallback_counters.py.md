## Goal
- Update the four mocked `PipelineRunResult` constructions in `tests/rag/test_pipeline_refiner_fallback_counters.py` and add the raw-chunk byte-parity and per-request freshness regressions on the refiner-fallback path (REQ-004: mocks fail loudly; REQ-005: stage output reaches the caller).

## Scope
**Release unit**: augment-block-producer

## Assumptions
- The file already drives `augment()` end to end: `_augment_with_refiner` patches `rag.pipeline.RagDatabaseConnection`, `rag.stages.search._search_all_queries`, and `rag.augment.refine_context` (verified at `:68-84`, HEAD 146f02001); the new regressions reuse it.
- The four mocked constructions (`:101`, `:130`, `:159`, `:188`) pass `reranked=[]`, so they short-circuit at the `pipeline.py:245-246` guard; `augment_result=""` changes only their argument lists.
- The parity regressions must use non-empty `reranked`: they let the real stage loop run (search mocked at `rag.stages.search._search_all_queries`, refiner mocked to fall back), so the `AugmentStage` really produces the block.

## Design decisions
- Parity is proven end to end: compare `pipeline.augment()`'s return against `_format_chunks` applied to the same search hits, with the refiner patched to return empty text (`RefineResult` fallback), which is the existing fallback trigger in this file.
- Freshness is proven with two sequential `augment()` calls whose mocked search returns different hits; the second return must contain only the second request's content.

## Alternatives considered
- N/A (lightweight row): the Plan fixes the regression pair (`Tests`, REQ-005); constructing a `PipelineRunResult` with a precomputed `augment_result` instead of running the stage would not test the producer chain.

## Implementation
### Target file
`tests/rag/test_pipeline_refiner_fallback_counters.py`

### Procedure
1. Add `augment_result=""` after `reranked=[]` in the four `PipelineRunResult(...)` constructions at `:101`, `:130`, `:159`, `:188` (REQ-004); keep every existing assertion unchanged.
2. Add a parity regression (REQ-005): with `_augment_with_refiner`-style patches but a refiner that falls back, run the full stage loop so `AugmentStage` formats the search hits, and assert the returned block equals the stage-produced block byte for byte (recompute the expectation with `rag.stages.augment._format_chunks` on the same hits).
3. Add a freshness regression (REQ-005): two `augment()` calls on one long-lived pipeline with different mocked search hits; assert the second call returns only the second request's block.

### Method
- Argument-list edits plus two new async tests reusing `_make_pipeline()`, `_fake_db`, and the patch set of `_augment_with_refiner`; import `_format_chunks` from `rag.stages.augment` for the expected value.

### Details
- The fallback trigger is `refine_context` returning an empty-text `RefineResult` (existing tests in this file use that shape); the parity test asserts the returned string starts with `[RAG_CONTEXT_START]` and equals the recomputed block exactly.
- Do not change the existing counter tests' expectations (`refiner_fallback_count` semantics are out of scope here).
- The stage record for `augment` must stay a single entry in `pipeline.last_stage_results` in the new tests (REQ-007 vocabulary is exercised by other files; keep these assertions light).

## Compatibility considerations
- The constructions only compile once seq 01 adds the field (release unit `augment-block-producer`).
- `tests/rag/test_rag_pipeline.py`'s golden parity test (seq 04) pins the formatter shape; this file pins the production chain. No overlap conflict: different files, one design.

## Security considerations
- N/A: test-only change with mocked search and refiner; no live DB, no network.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_pipeline_refiner_fallback_counters.py -q`: green, including the two new regressions (Plan Validation plan: returned block equals the stage-produced block byte for byte; a second request returns only its own block).
- `uv run pytest tests/rag -q` after the unit lands: green with all eight constructions passing `augment_result=` (Plan AC-4).

## Completion criteria
- The refiner-fallback path returns exactly what the real `AugmentStage` produced, and a second request on the same pipeline instance returns only its own block (Plan AC-3, REQ-005).

## Out of Scope
- Source-side changes (seq 01-03), the other test files (seq 04, 06), docs pages (seq 07-10), and the refiner counter semantics.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `augment_result=""` to the four constructions and the parity plus freshness regressions | Completed | 20261216-135616 | 20261216-135651 | REQ-004, REQ-005 Files: tests/rag/test_pipeline_refiner_fallback_counters.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) after seq 01-03 land (release unit) | Completed | 20261216-135651 | 20261216-142603 | Plan AC-3, AC-4 release-unit allowed red: targeted run 3 failed/19772 passed, remaining only seq 06 constructor tests; 2 new regressions (parity, freshness) pass; file-local run 8 passed end-of-unit run: full suite 19775 passed/0 failed, diff-cover 100%, baseline 0 known failures |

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
- **Requirement ID**: REQ-004 (mock constructions state the block); REQ-005 (end-to-end parity and per-request freshness)
- **Source issue**: issues/20261214-204001_piprev001_augment-stage-output-unread.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-070915_piprev001_augment-stage-output-unread.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-212855
- **Related target files**: `tests/rag/test_pipeline_refiner_fallback_counters.py`
