## Goal

Put the Refiner output inside the canonical RAG context block, neutralize markers that arrive with it,
and log the detection category and count at that point without document text (REQ-002, REQ-004, AC-2, AC-3).

## Scope
**Release unit**: Refiner output boundary with the detection shape

## Assumptions

- Wrapping stays above the LLM layer, in this orchestrator-facing wrapper, so `RagLLM.refine_context`
  keeps returning the raw model string and the direct pin at `tests/rag/test_augment_refiner.py:155`
  stays green (Plan Assumptions).
- The marker constants are read from `scripts/rag/utils.py:58-59` (post-execution position; `:46-47`
  pre-execution) (`RAG_BLOCK_START`, `RAG_BLOCK_END`)
  rather than redeclared, so the refined path produces the same outer structure as the raw-chunk path.
- `_format_chunks` is not called on the refined text: it adds source-label blocks and would change the
  refined-path output shape (D3).
- Refiner input is already sanitized by `refine_context` (`scripts/rag/llm_client.py:241`, sanitization
  call at `:254`); the gap this row closes is the output.

## Design decisions

- D3: boundary placement in `scripts/rag/pipeline_refiner.py`, at the point where `RefineResult.text`
  is produced (`scripts/rag/pipeline_refiner.py:105-108`).
- D5: the log line uses the audit trail's category names and counts only; no new logging layer.
- Fallback branches (`refiner_returned_empty`, `refiner_exception`) keep returning `text=None` with the
  same reasons, so the existing pins in `tests/rag/test_pipeline_refiner_fallback.py:32-69` stay green.

## Alternatives considered

- Wrap inside `refine_context` (`scripts/rag/llm_client.py:241`): rejected, it would move the pin at
  `tests/rag/test_augment_refiner.py:155` and mix transport-layer behavior with the trust boundary.
- Reuse `scripts/rag/stages/augment.py` `_format_chunks`: rejected (D3), the raw-chunk path must not change.

## Implementation

### Target file
`scripts/rag/pipeline_refiner.py`

### Procedure

In the success branch (`scripts/rag/pipeline_refiner.py:105-106`; `:107-108` is the
refiner-returned-empty branch, corrected this cycle), run the returned text through
`sanitize_document_full`, log the audit trail's category names (`patterns_detected`) and `counts`,
and return the text wrapped in `RAG_BLOCK_START` and `RAG_BLOCK_END`.

### Method

Sanitize first (marker neutralization), then wrap the sanitized text, so a marker inside the model
output cannot close the boundary that this function opens (AC-2).

### Details

- Import `sanitize_document_full` and the marker constants from `scripts/rag/utils.py`; both are
  same-layer imports within the `rag` package (`skills/DESIGN.md` Import Layer Contract).
- Log with `logger.info` in the existing style: category names and counts only, never the text.
- Keep the `RefineResult` contract unchanged (`text`, `reason`); only the value of `text` gains the
  outer block.

### Companion test files
- `tests/rag/test_augment_refiner.py`
  - Procedure: add cases that Refiner output is wrapped in the canonical markers and that an embedded
    `[RAG_CONTEXT_END]` in the model output cannot close the boundary; update the prompt-content
    assertions at `tests/rag/test_augment_refiner.py:213-214` and `:242-243` for the added no-instructions
    clause from plan row 2.
  - Validation: `uv run pytest tests/rag/test_augment_refiner.py`; the raw-string pin at `:155` must stay
    green, which confirms wrapping happens above the LLM layer.

## Compatibility considerations

- Consumers: `scripts/rag/augment.py` (`run_refiner`), `scripts/rag/pipeline.py` (`:249-264`), the MCP
  server response path. Consumers that read `RefineResult.text` as the raw model string will now see the
  wrapped block; `tests/rag/test_pipeline_refiner_fallback.py` (plan row 10) adds the shape test.
- `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` documents the wrapped refined-path shape
  (plan row 11).

## Security considerations

- This is the trust boundary the issue targets: untrusted retrieved text must not be able to close and
  reopen the context block (AC-2), and the log line must not carry document text (AC-3).

## Rollback considerations

- Reverting this file removes the boundary and fails the new shape tests while leaving the audit-trail
  fields asserted by `tests/rag/test_rag_pipeline.py`. Roll back with the release unit.

## Validation plan

- `uv run pytest tests/rag/test_augment_refiner.py tests/rag/test_pipeline_refiner_fallback.py`.
- Mutation check: removing the sanitize step must fail the embedded-marker case; removing the wrap must
  fail the outer-structure assertion (AC-2).
- Gates for this path per `rules/toolchain.md`.

## Completion criteria

- Raw and refined paths produce the same outer structure, and no marker inside model output can terminate
  the block.
- The Refiner log line contains category names and counts and no document text.

## Out of Scope

- The raw-chunk formatting in `scripts/rag/stages/augment.py` and the Refiner branch in
  `scripts/rag/pipeline.py` (Reference Files, must not be modified).
- The category naming and counting logic itself (`scripts/rag/utils.py`, plan row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-110211 | 20261209-110211 | Plan step 2, table row 5. The success branch sanitizes the model output with `sanitize_document_full`, wraps the sanitized text in the canonical markers, and logs the categories and counts without document text. Files: scripts/rag/pipeline_refiner.py. |
| 2 | Add or update tests per Validation plan | Completed | 20261209-110211 | 20261209-110211 | Companion test file, plan row 9, executed as this document's companion section (wrapping, embedded-marker, and log tests in tests/rag/test_augment_refiner.py); the shape test is plan row 10. Mutation checks caught: removing the sanitize step and removing the wrap both fail the new cases. The raw-string pin at tests/rag/test_augment_refiner.py:155 stayed green. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-110211 | 20261209-110211 | gates clean on this path. End-of-batch full suite recorded on the plan row 4; diff coverage on scripts/rag/pipeline_refiner.py is 100 percent. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is plan row 11, applied by procedure 11. |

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
- **Requirement ID**: `REQ-002` (Refiner output wrapped in the canonical context block, embedded markers neutralized); `REQ-004` (detection recorded by named category and count, no document text); `REQ-003` (prompt clause, tested by the companion)
- **Source issue**: `issues/20261125-093150_ragrem005_rag-rerank-context-trust.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-203143_ragrem005_rag-rerank-context-trust.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093624
- **Related target files**: `scripts/rag/pipeline_refiner.py`, `tests/rag/test_augment_refiner.py`
