## Goal

State the all-or-nothing rerank response contract and the wrapped refined-path output shape in the
augment/stages document (REQ-007, AC-5).

## Scope
**Release unit**: rerank validation contract with its docs and tests

## Assumptions

- `:33` states only that `cross_encoder_rerank` raises `RagRerankError` if the LLM fails, so the
  validation contract is an addition, not a correction of a stale numeric claim.
- `:51` is the Content-only Invariance Rule and `:53` is the `sanitize_document()` contract; the marker
  neutralization claim at `:53` already matches the implementation and needs no change.

## Design decisions

- Add one sentence to the `use_rerank=True` bullet at `:33`: the score map must contain exactly one
  numeric score per candidate, and a partial, malformed, or out-of-range map raises `RagRerankError`
  rather than defaulting a candidate.
- Add the refined-path shape to the AugmentStage section: the refined block is wrapped with
  `[RAG_CONTEXT_START]` / `[RAG_CONTEXT_END]` like `_format_chunks`, with embedded markers neutralized.

## Alternatives considered

- Rewrite `:53` to describe the audit trail: rejected, that claim belongs to
  `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:43-45` (plan row 13) and `:53` describes
  the `str`-returning contract correctly.

## Implementation

### Target file
`docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`

### Procedure

Extend the `5.4 RerankStage` bullet at `:33` with the all-or-nothing validation rule, and add one bullet
to `5.5 AugmentStage` for the refined path's wrapped output shape.

### Method

Documentation-only change in the existing style of the section (single-line bullets, present tense,
implementation-anchored). No code reference is added beyond the paths already cited.

### Details

- Cite `scripts/rag/llm_prompts.py::_apply_rerank_scores` as the validation site and note the stage-level
  RRF fallback stays as described at `:37`.
- For the refined path, name `scripts/rag/pipeline_refiner.py` as the site that applies
  `sanitize_document_full` and the canonical markers, so the reader can see why the raw-chunk path is
  unchanged.
- Keep the risk-reduction framing: say the marker handling is the structural control, not a claim that
  sanitization guarantees safety.

## Compatibility considerations

- `docs/00_index.md` already maps this document by the "RAG stage status / diagnostics / error handling"
  task row (`docs/00_index.md:183`), so no index change is needed for this row.
- The docs consistency gates (`tests/docs/test_command_docs_sync.py`, `tools/detect_stale_references.py`)
  must pass after the change.

## Security considerations

- The wording must not overstate: sanitization reduces risk at the formatting site; it does not make
  retrieved content trustworthy.

## Rollback considerations

- Reverting this document re-creates the gap between the documented contract and the implemented
  validation behavior; revert with the release unit.

## Validation plan

- Run `uv run python tools/detect_stale_references.py` on the changed document and the docs consistency
  gates per `rules/toolchain.md`.

## Completion criteria

- The reader can determine from this document that a partial or malformed rerank response cannot promote a
  candidate, and that the refined path produces the same outer block structure as the raw path.

## Out of Scope

- The `sanitize_document()` contract paragraph at `:53` and the Content-only Invariance Rule at `:51`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-110211 | 20261209-110211 | Plan step 4, table row 11. The rerank bullet now states the all-or-nothing parse contract and the refined path gained the wrapped-output paragraph. Files: docs/21_rag/rag_03_05_query_pipeline-augment-stages.md. |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: documentation row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-110211 | 20261209-110211 | docs consistency gates pass (check_docs_quality, check_docs_content_policy, check_workitem_structure); citation checker clean on this document. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261209-110211 | 20261209-110211 | This document is the target; wording kept to risk reduction, not trust. |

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
- **Requirement ID**: `REQ-007` (documentation states the rerank validation contract and the risk-reduction wording)
- **Source issue**: `issues/20261125-093150_ragrem005_rag-rerank-context-trust.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-203143_ragrem005_rag-rerank-context-trust.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093624
- **Related target files**: `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`
