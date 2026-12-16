## Goal
- State in the `RagScorer` section of `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` that `rrf_merge` requires the caller to pass `rrf_k`, so the documented contract matches the signature after the parameter default is removed (REQ-008).

## Scope
**Release unit**: documentation and hand-off

## Assumptions
- Verified at HEAD 146f02001: `### 7.2 RagScorer` heading at `:56` and the sentence at `:58` "Merges multiple search result lists using RRF (Reciprocal Rank Fusion) via `rrf_merge` (static method)." Matches the Plan's recorded evidence.
- `Gated` by four unexecuted Frozen Plans, all editing this page before this row executes (Plan `Depends on` bullets 4 to 6 and 7, Assumptions Step 8b):
  - `plans/done/20261215-085053_piprev005_unconsumed-repository-api.md` phases 5, 6, 7 - rewrites `:42` and this `RagScorer` section itself (deletes the `fetch_full_document` clause and names the live callables).
  - `plans/done/20261215-090628_piprev006_delete-dead-utils-vocabulary.md` phases 3, 5 - deletes the two `cosine_sim` documentation entries in the cross-reference region of this page.
  - `plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md` phase 8 - rewrites the sanitization-invariant paragraph sitting above this section.
  - `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 10 - restates the block origin in the `7.4 PipelineRunResult` section (`:68-70`), shifting the numbers below it.
- Every landing shifts the recorded `:56-58` numbers; the section is located by content after all four land (Plan Assumptions, re-locate by content).
- Adversarial verification 2026-12-16 at HEAD f00ed6e33: all four gated Plans have landed; re-located by content - `### 7.2 RagScorer` heading at `:54` and the `rrf_merge` sentence at `:56` (a -2 shift from the recorded `:56`/`:58`), the sentence itself byte-identical.

## Design decisions
- One sentence extension, not a signature restatement: the page documents the helper's contract, and after the change the contract has no default - the sentence says the caller must pass `rrf_k` (REQ-008; Plan target-file row).
- No owner or default sentence on this page: seq 11 and seq 14 carry those; this page's role is the helper contract (Plan Documentation Impact per-page assignments).

## Alternatives considered
- Adding a full signature line `rrf_merge(results_list, *, rrf_k: int)` - rejected: `check_function_references` tolerates the existing backticked `rrf_merge` reference, and a signature line duplicates `scripts/rag/repository.py` verbatim on a helpers page (Plan Design decision 4, Compatibility impact).
- Editing the section during the `piprev005` landing itself - rejected: the edits are different Plans' commits; this Plan's sentence rides in commit 3 after the gated regions land (Plan `Depends on` bullets).

## Implementation
### Target file
`docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`

### Procedure
1. Plan Phase 5 (commit 3): after all four gated landings complete, re-read the page, locate `### 7.2 RagScorer` by heading text, and read whatever `piprev005` phase 6 left in the section (REQ-008).
2. Extend the `rrf_merge` sentence so it states that `rrf_merge` requires the caller to pass `rrf_k` explicitly, keeping the static-method and RRF-formula facts intact (REQ-008; AC-6).
3. Keep the sanitized-section text `piprev002` rewrote and the `7.4 PipelineRunResult` origin text `piprev001` restated byte-identical (REQ-009).

### Method
- Content-anchored section edit (the `### 7.2 RagScorer` heading and the `rrf_merge` sentence); after the commit run `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_quality.py` (no findings) (Plan Validation plan).

### Details
- No removal or history phrasing ("removed", "previously", "no longer") - the sentence states the contract as it is (REQ-008; AC-6).
- The `rrf_merge` reference is already consistent with `scripts/rag/repository.py:223`'s definition, so `check_function_references` stays clean (Plan Design decision 4).

## Compatibility considerations
- This is the most contended page in the batch: four Frozen Plans plus the later `plans/20261215-140156_piprev013_merge-small-rag-modules.md` touch it; every edit occupies a different region and each landing re-locates by content (Plan Assumptions, Step 8b).
- The page is hand-written, so generated-reference checks are unaffected (Plan Documentation Impact).

## Security considerations
- N/A: text-only change (REQ-008).

## Rollback considerations
- One sentence reverts as text within the commit-3 unit; because the gated Plans' edits land in their own commits, this row's revert never touches their text (Plan Release units).

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain rag` reports no issue for the page (Plan Validation plan; AC-6).
- `uv run python tools/check_docs_quality.py` and `uv run python -m tools.check_compat_shims --check-removed-names --check-doc-symbols` report no finding (AC-6).

## Completion criteria
- The `RagScorer` section states that `rrf_merge` requires the caller to pass `rrf_k`; every region the four gated Plans edited is intact; the docs checkers report nothing (REQ-008; AC-6).

## Out of Scope
- The four gated Plans' own edits to this page; the `fetch_full_document` clause deletion (`piprev005`); the `cosine_sim` entries (`piprev006`); the sanitization paragraph (`piprev002`); the `7.4 PipelineRunResult` origin restatement (`piprev001`); owner and default sentences (seq 11, 14).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the `RagScorer` section after the four gated landings and state the required `rrf_k` in the commit-3 commit (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | REQ-008; AC-6; Gated: plans/done/20261215-085053_piprev005_unconsumed-repository-api.md phases 5, 6, 7; plans/done/20261215-090628_piprev006_delete-dead-utils-vocabulary.md phases 3, 5; plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md phase 8; plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 10 - all rewrite regions of this page and shift the cited lines executed in commit 00708a81f; docs gates and Plan Phase 6 checks green |
| 2 | Run check_docs_consistency.py --domain rag, check_docs_quality.py, and check_compat_shims (Plan Phases 5, 6) | Completed | 2026-12-16 | 2026-12-16 | AC-6 executed in commit 00708a81f; docs gates and Plan Phase 6 checks green |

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
- **Requirement ID**: REQ-008, REQ-009
- **Source issue**: issues/20261214-204007_piprev007_single-source-rrf-k.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094805_piprev007_single-source-rrf-k.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-233030
- **Related target files**: `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`
