## Goal
- Rewrite the `:64` invariant paragraph of `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` so it names one shared implementation point with three shapes instead of three sanitizing sites (REQ-009).

## Scope
**Release unit**: rendering documentation

## Assumptions
- `Gated`: this document is gated on `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 10 - that Plan's own edit on this page (its Implementation step 10 adds a block-origin sentence to section 7.4 at `:68-70`) must land first; re-read the page at execution time rather than assuming the frozen text.
- Verified current text at HEAD 146f02001: `:64` states the invariant as three formatting sites - "`refine_context` (refiner prompt) and `_build_rerank_prompt` (rerank previews) in this module - both import `sanitize_document` from `rag.utils` - in addition to the augment stage's `_format_chunks`" - and keeps the `summarize_tool_result` different-boundary sentence and the "structural control" closing sentence.
- The two edits on this page are disjoint: `:64` (this document) versus `:68-70` (the gating Plan's sentence), so the shared baseline is the only coordination needed (Plan Assumptions, compatible judgment).

## Design decisions
- N/A (docs-only row): the Plan's AC-6 fixes the outcome (the page names the shared implementation point instead of three sanitizing sites).

## Alternatives considered
- N/A: the Plan fixes the wording outcome (REQ-009, AC-6).

## Implementation
### Target file
`docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`

### Procedure
1. Rewrite `:64`: the invariant now runs through `format_chunk_content` and `chunk_label` (`scripts/rag/utils.py`), the single implementation point of the sanitize-then-truncate-then-flatten order and the label rule, which the three call sites - `_format_chunks` (injected block), `refine_context` (refiner items), `_build_rerank_prompt` (rerank previews) - each call with their own explicit shape (REQ-009).
2. Keep the `summarize_tool_result` different-boundary sentence and the "phrase matching is best-effort / boundary markers are the structural control" sentence.
3. Leave the stale `result_source`-field claim at `:70` unchanged (Plan Out-of-Scope).

### Method
- One paragraph rewrite; the `7.4 PipelineRunResult` section body stays as the gating Plan left it.

### Details
- The paragraph must still be readable if the reader knows only the old three-site wording: name each site and its shape (untruncated block / labeled truncated items / single-line unlabeled preview) so the intentional divergence stays recorded.

## Compatibility considerations
- Land with the sibling docs rows (seq 08-09) as the release unit `rendering documentation`; AC-6 fails until all three pages land (Plan Release units).
- `docs/91_security/security_01_architecture-and-trust-boundaries.md:73,177,180` (reference) stays accurate without edit because `sanitize_document()` remains the sanitizer the shared helper calls (Plan Documentation Impact).

## Security considerations
- N/A: descriptive text only; the sanitization description keeps its meaning.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `rg -n "in addition to the augment stage's ._format_chunks." docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`: no match (three-site statement replaced, Plan AC-6).
- `git diff` review confirms `:70` is untouched.
- Correction (Step 3b): `tools/check_docs_claims.py` named in the frozen text does not exist; the applied doc gates are `run_validation_gates.py` plus `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py` (global run), and `check_docs_consistency.py --domain rag` - all clean.

## Completion criteria
- The page names the shared implementation point and the three shapes it produces, with the different-boundary and structural-control sentences intact (Plan AC-6).

## Out of Scope
- The `7.4` block-origin sentence (owned by the gating piprev001 Plan), the stale `result_source` claim at `:70`, and all code changes (seq 01-06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `:64` invariant paragraph to name the shared implementation point and the three shapes (Plan Phase 8) | Completed | 2026-12-16 | 2026-12-16 | REQ-009; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - that Plan's 7.4 sentence on this page must land first |
| 2 | Run the documentation checkers (`rules/tool-gates.md` doc gates) | Completed | 2026-12-16 | 2026-12-16 | Plan AC-6, AC-8; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - that Plan's 7.4 sentence on this page must land first |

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
- **Requirement ID**: REQ-009 (helper documentation names one implementation point with three shapes)
- **Source issue**: issues/20261214-204002_piprev002_dedupe-chunk-formatting-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-213757
- **Related target files**: `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`
