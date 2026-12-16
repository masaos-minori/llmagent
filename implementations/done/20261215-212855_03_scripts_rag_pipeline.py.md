## Goal
- Make `RagPipeline.augment()` consume `pipeline_result.augment_result` instead of calling `_format_chunks` a second time, removing the pipeline-side second producer (REQ-003: one production path builds the block).

## Scope
**Release unit**: augment-block-producer

## Assumptions
- `scripts/rag/pipeline.py:44-46` imports `_format_chunks as _augment_format_chunks`; `:265` is the only production call (verified unchanged at HEAD 146f02001).
- The `if not pipeline_result.reranked: return ""` guard at `:245-246` short-circuits before the block is read, so mocks passing `reranked=[]` never observe the new field's value (Plan Assumptions).
- `docs/21_rag/rag_03_01_query_pipeline-overview.md:52-56` (reference only) stays accurate under this design and must be confirmed, not rewritten.

## Design decisions
- The raw-chunk fallback value comes from the DTO; `augment()` keeps its return contract byte-identical (Plan AC-3 pins this; UNK-01 closed by keeping the contract).
- The docstring fallback chain is reworded to name the stage-produced value, not a formatter call inside `augment()`.

## Alternatives considered
- Keeping the formatter call as a defensive second path when `augment_result` is empty: rejected — it preserves the two-producer state the Plan removes; the empty-`reranked` guard already defines the empty contract.

## Implementation
### Target file
`scripts/rag/pipeline.py`

### Procedure
1. Delete the `from rag.stages.augment import (_format_chunks as _augment_format_chunks,)` import block at `:44-46` (REQ-003).
2. Replace `context_block: str = _augment_format_chunks(pipeline_result.reranked)` at `:265` with `context_block: str = pipeline_result.augment_result` (REQ-003).
3. Update the `augment()` docstring chain lines: the `3. Raw chunks:` line at `:197` and the `_format_chunks()` paragraph at `:204` must name the value the augment stage produced and carried in `PipelineRunResult.augment_result`, not a formatter call in `augment()` (REQ-003).

### Method
- Three localized edits: one import deletion, one expression replacement, two docstring lines. No new branches.

### Details
- Keep unchanged: the five-stage loop order, the `if not pipeline_result.reranked: return ""` guard at `:245-246`, the refiner path (`refined.text` return) and its `StageResult` join order, and `derive_outcome` (`:52-76`) with its call order (REQ-007).
- After the edit, `rg -n "_format_chunks" scripts/rag/pipeline.py` must return no match (Plan AC-1), and `rag.stages.augment` no longer appears in the file's imports.
- `RAG_BLOCK_START`/`RAG_BLOCK_END` and the sanitizers in `scripts/rag/utils.py` (reference) keep their values and call order — untouched here.

## Compatibility considerations
- `RagPipeline.augment()`'s one production caller is `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:199` (Plan Dependency graphing); its observable behavior (returned string) is unchanged.
- Depends on seq 01/02: until the DTO field and its population land, `pipeline_result.augment_result` does not exist. The release unit validates only after phases 1-6 land.
- Removing the `rag.stages.augment` import narrows one intra-layer edge; all 10 `lint-imports` contracts must stay kept (Plan AC-7).

## Security considerations
- N/A: no change to the sanitization rules or marker constants; they stay in `_format_chunks` (reference file, unchanged).

## Rollback considerations
- Reverting restores the formatter call at `:265` and the import block; one commit, no data migration (Plan `Design` reversibility).

## Validation plan
- `uv run pytest tests/rag/test_rag_pipeline.py -q`: `TestFormatChunksGoldenParity::test_format_chunks_output_golden_parity` passes unchanged (Plan AC-3); the empty-`reranked` contract test at `:352-377` still asserts `""` (Plan AC-5).
- `rg -n "_format_chunks" scripts/rag/pipeline.py`: no match (Plan AC-1).
- `PYTHONPATH=scripts uv run lint-imports`: 10 contracts kept, 0 broken (Plan AC-7).
- New regressions live in seq 04/05 documents.

## Completion criteria
- The raw-chunk fallback returned by `augment()` is byte-identical to the block the stage produced, and the file contains no `_format_chunks` reference.
- `tests/rag/test_pipeline_outcomes.py` passes with no assertion removed (outcome vocabulary preserved).

## Out of Scope
- The DTO field (seq 01), the lifecycle population (seq 02), test files (seq 04-06), docs pages (seq 07-10), and the three-site formatter consolidation owned by `piprev002`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the `_augment_format_chunks` import, read `pipeline_result.augment_result` at `:265`, and reword the docstring chain lines | Completed | 20261216-134151 | 20261216-134210 | REQ-003, REQ-007 Files: scripts/rag/pipeline.py |
| 2 | Run the validation sequence (`rules/toolchain.md`); validate only after seq 01/02 land (release unit) | Completed | 20261216-134210 | 20261216-142603 | Plan AC-1, AC-3, AC-5, AC-7 release-unit allowed red: targeted run 8 failed/19764 passed unchanged from seq 02 run, only mock-constructor tests (seq 04-06); AC-1 rg no-match confirmed end-of-unit run: full suite 19775 passed/0 failed, diff-cover 100%, baseline 0 known failures |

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
- **Requirement ID**: REQ-003 (pipeline consumes the DTO block); REQ-007 (loop, guard, outcome, sanitization preserved)
- **Source issue**: issues/20261214-204001_piprev001_augment-stage-output-unread.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-070915_piprev001_augment-stage-output-unread.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-212855
- **Related target files**: `scripts/rag/pipeline.py`
