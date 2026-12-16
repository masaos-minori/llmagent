## Goal
- Update `:41`, `:43`, `:46`, and `:56` of `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` so the sole-implementation claim names the shared renderer and the three renderings are recorded as intentional shapes (REQ-009).

## Scope
**Release unit**: rendering documentation

## Assumptions
- `Gated`: this document is gated on `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 10 - both Plans write this page's `:41`: that Plan's procedure (its seq 07) rewrites the sentence that names the call sites reaching `_format_chunks`, this document then rewrites the wording that names the implementation behind it; the designs do not contradict, so the relation is ordering, and the page must be re-read at execution rather than assumed (Plan Assumptions, sequencing judgment).
- Verified current text at HEAD 146f02001 (pre-piprev001 baseline): `:41` states `_format_chunks` is "the sole formatting implementation; both AugmentStage and the raw-chunk fallback in `RagPipeline.augment()` call it"; `:43` formats each chunk as `[Source: {title or url} | {url}]\n{sanitize_document(content)}`; `:46` states "Sanitizes content using `rag.utils.sanitize_document(c.content)` before formatting"; `:56` enumerates the three formatting sites (`_format_chunks`, `RagLLM.refine_context`, `_build_rerank_prompt`). After the gating Plan lands, `:41` names the DTO producer/consumer instead; this document edits the page's then-current text.

## Design decisions
- N/A (docs-only row): the Plan's AC-6 fixes the outcome (no two-call-site claim; shared renderer named; three shapes intentional).

## Alternatives considered
- N/A: the Plan fixes the wording outcome (REQ-009, AC-6).

## Implementation
### Target file
`docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`

### Procedure
1. Rewrite `:41`: `_format_chunks` composes its block from `format_chunk_content` and `chunk_label` (`scripts/rag/utils.py`), the shared implementation point, while keeping the producer/consumer wording the gating Plan established (REQ-009).
2. Rewrite `:43` and `:46` so the format description names the helpers - `chunk_label` for the title-or-url rule, `format_chunk_content(c.content)` for the untruncated, newline-preserving content - instead of direct `sanitize_document`/`sanitize_field` call phrasing (REQ-009).
3. Rewrite `:56` so the invariant names one shared implementation point with three intentional shapes (injected block, refiner items, rerank preview) instead of three independent sanitizing sites (REQ-009).

### Method
- Four sentence-level rewrites; the formatting-rule bullets' semantics, the refined-path paragraph, and the **Content-only Invariance Rule** paragraph stay intact.

### Details
- The stage-status vocabulary paragraph (`success`/`degraded`, `no reranked results`) is not touched by this document (piprev010 territory, Plan Out-of-Scope adjacency).
- Keep the cross-link to `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` (seq 07 rewrites its `:64` counterpart in the same unit).

## Compatibility considerations
- Land with the sibling docs rows (seq 07-08) as the release unit `rendering documentation`; AC-6 fails until all three pages land (Plan Release units).
- `tests/rag/test_rag_pipeline_stage.py` (the row's Related Tests anchor) keeps passing; no code change here.

## Security considerations
- N/A: descriptive text only; the sanitizer description keeps its meaning.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `rg -n "sole formatting implementation" docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`: the claim now names the shared renderer, and no sentence states `_format_chunks` is reached by two pipeline call sites (Plan AC-6).
- Correction (Step 3b): `tools/check_docs_claims.py` named in the frozen text does not exist; the applied doc gates are `run_validation_gates.py` plus `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py` (global run), and `check_docs_consistency.py --domain rag` - all clean. `rg -n "sole formatting implementation"` reports no match: the claim now reads "sole block formatter" naming `format_chunk_content` and `chunk_label`, and no sentence states two pipeline call sites.

## Completion criteria
- The page names the shared renderer behind `_format_chunks`, records the three shapes as intentional divergence, and carries no two-call-site claim (Plan AC-6).

## Out of Scope
- The `:64` paragraph (seq 07), the utilities inventory (seq 08), the stale DTO-lineage claim at `:70` in the helpers page (Plan Out-of-Scope), and all code changes (seq 01-06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite `:41`, `:43`, `:46`, `:56` against the page as it stands after the gating Plan (Plan Phase 10) | Completed | 2026-12-16 | 2026-12-16 | REQ-009; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - that Plan rewrites this page's `:41` first |
| 2 | Run the documentation checkers (`rules/tool-gates.md` doc gates) | Completed | 2026-12-16 | 2026-12-16 | Plan AC-6, AC-8; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - that Plan rewrites this page's `:41` first |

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
- **Requirement ID**: REQ-009 (augment-stage page names the shared renderer and the intentional shapes)
- **Source issue**: issues/20261214-204002_piprev002_dedupe-chunk-formatting-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-213757
- **Related target files**: `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`
