## Goal
- Update the one mocked `PipelineRunResult` construction in `tests/rag/test_rag_pipeline.py` for the new required field, and add the stage-parity assertion for `RagPipeline.augment()`'s raw-chunk result (REQ-004: mocks fail loudly; REQ-005: block parity at pipeline level).

## Scope
**Release unit**: augment-block-producer

## Assumptions
- The single construction is inside `mock_run` (verified at `:362-369`, HEAD 146f02001); it passes `reranked=[]`, so the `:245-246` guard short-circuits and the new value is never observed — passing `augment_result=""` changes only the argument list (Plan Assumptions).
- `TestFormatChunksGoldenParity` (`:592`, golden literal at `:600-611`) imports `_augment_format_chunks` from `rag.stages.augment` directly, so it stays valid after seq 03 removes the pipeline-side import.
- The ADR-009 cited tests in this file (`TestFormatChunksDesign2::test_content_appears_in_output`, `::test_normalized_content_does_not_appear`, `::test_real_normalized_content_attribute_excluded`) keep their names and passing state (enforced by `.github/run_cited_adr_tests.py`).

## Design decisions
- New parity assertion compares `augment()`'s raw-chunk return against the block produced by the real `_format_chunks` on the same `reranked` hits (byte for byte), not against a hand-written literal (the golden literal already covers the formatter shape).

## Alternatives considered
- N/A (lightweight row): the Plan fixes the assertion set (`Tests`, REQ-005); no design choice is left to this document.

## Implementation
### Target file
`tests/rag/test_rag_pipeline.py`

### Procedure
1. In `mock_run`'s `PipelineRunResult(...)` construction (`:362-369`), add `augment_result=""` after `reranked=[]` (REQ-004); keep `assert result == ""` for the empty-`reranked` contract (REQ-005).
2. Add one new assertion (or a small new test beside the existing `augment()` tests, next to the `:352-377` contract test) that drives `RagPipeline.augment()` with a non-empty `reranked` mock and compares the returned raw-chunk block byte for byte against `_format_chunks(reranked)` on the same hits (REQ-005, Plan AC-3).

### Method
- Argument-list edit plus one added test using the file's existing `_make_pipeline()`/mock-run pattern and the `_augment_format_chunks` import already present at `:16-22`.

### Details
- Keep the `try/finally` that restores `pipeline.run` in the contract test.
- Do not rename or restructure `TestFormatChunksGoldenParity` or `TestFormatChunksDesign2`.
- The new parity test must not depend on a live DB: reuse the mock-run pattern (the Plan's end-to-end parity regression lives in seq 05).

## Compatibility considerations
- The construction only compiles once seq 01 adds the field (release unit); run `pytest tests/rag` only after phases 1-6 land together.
- The file's ADR-cited test names must survive for `.github/run_cited_adr_tests.py` (Plan Reference Files).

## Security considerations
- N/A: test-only change; the golden literal's sanitization expectations are unchanged.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_rag_pipeline.py -q`: all tests green, the contract test still asserts `""` (Plan AC-5), and the new parity assertion passes (Plan AC-3).
- `rg -n "PipelineRunResult(" tests/rag` after seq 04-06 land: all eight constructions pass `augment_result=` (Plan AC-4).
- `uv run python .github/run_cited_adr_tests.py`: the four ADR-009 cited tests still exist and pass.

## Completion criteria
- The mocked construction carries `augment_result=""`, the empty-`reranked` contract is unchanged, and a pipeline-level assertion proves `augment()`'s raw-chunk result equals the stage-produced block byte for byte.

## Out of Scope
- Source-side changes (seq 01-03), the other test files (seq 05-06), docs pages (seq 07-10), and the freshness regression (owned by seq 05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `augment_result=""` to the mocked construction and the stage-parity assertion | Completed | 20261216-134847 | 20261216-134910 | REQ-004, REQ-005 Files: tests/rag/test_rag_pipeline.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) after seq 01-03 land (release unit) | Completed | 20261216-134910 | 20261216-142603 | Plan AC-3, AC-4, AC-5 release-unit allowed red: targeted run 7 failed/19766 passed, remaining failures only seq 05/06 constructor tests; new parity test passed; ADR-cited names unchanged end-of-unit run: full suite 19775 passed/0 failed, diff-cover 100%, baseline 0 known failures |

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
- **Requirement ID**: REQ-004 (mock constructions state the block); REQ-005 (pipeline-level parity and empty contract)
- **Source issue**: issues/20261214-204001_piprev001_augment-stage-output-unread.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-070915_piprev001_augment-stage-output-unread.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-212855
- **Related target files**: `tests/rag/test_rag_pipeline.py`
