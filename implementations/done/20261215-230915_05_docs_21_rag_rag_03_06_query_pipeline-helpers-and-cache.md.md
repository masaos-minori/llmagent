## Goal
- Delete the `cosine_sim` cross-reference sentence from `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` in the same Plan Phase 3 commit that deletes the helper, leaving every other paragraph of the Helper Classes section intact (REQ-005, REQ-007).

## Scope
**Release unit**: unconsumed vector helper removal

## Assumptions
- Verified at HEAD 146f02001: `:54` is the single sentence "`cosine_sim` is not a repository method; it is a shared helper in `rag.utils` — see [rag_02_09_ingestion_pipeline-shared-utilities.md](rag_02_09_ingestion_pipeline-shared-utilities.md)." closing the RagRepository subsection; the page's front-matter `:16` lists the rag_02_09 page as a related document and stays. Matches the Plan's recorded evidence.
- `Gated`: `plans/done/20261215-085053_piprev005_unconsumed-repository-api.md` phase 5-6 rewrite the `:42` "Owns all SQL for retrieval..." sentence of this same page (its procedures `implementations/20261215-223314_10_docs_21_rag_rag_03_06_query_pipeline-helpers-and-cache.md.md` touch `:42` and explicitly leave `:54` to this Plan). Both Plans are Frozen and archived but those phases are unexecuted, so the sentence is located by content and the page is re-read after that Plan's edits (Plan Depends-on; Plan Phase 4 gate).
- `plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md` phase 8 rewrites the `:64` invariant paragraph of this page; different paragraph, so the relation is ordering (Plan overlap analysis).
- The same-commit rule applies: `check_function_references` fails if the `def cosine_sim` under `scripts/` disappears while this page still names it (REQ-005; Plan Step 8 analysis).

## Design decisions
- Delete the whole sentence including its link, not just the name: the sentence exists only to disambiguate a helper this Plan deletes, and its target bullet in the rag_02_09 page (seq 04) is deleted in the same commit, so a name-only edit would leave a dangling pointer (Plan target-row evidence).
- No replacement text and no note about the removal: the page documents the live helper surface (Plan Design decision 1).

## Alternatives considered
- Repointing the sentence to the guard module - rejected: the Plan's Scope names deletion of the cross-reference, and the helper-documentation pattern in this page is the inventory of live classes only (REQ-005).
- Editing `:42` too - rejected: `:42` is a frozen target row edit of the piprev005 Plan (its seq 10 procedure owns that sentence); this Plan does not touch it (REQ-007).

## Implementation
### Target file
`docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`

### Procedure
1. In the Plan Phase 3 commit, re-read the page after the piprev005 phase 5-6 rewrite of the `:42` sentence lands, locate the cross-reference sentence by its opening "`cosine_sim` is not a repository method", and delete that sentence together with the blank line that makes it a standalone paragraph, leaving the RagRepository subsection and the RagScorer heading well-formed (Plan Phase 3; REQ-005).
2. Record the deletion in the same commit message as the helper, suite, and rag_02_09 bullet deletions, and confirm at Plan Phase 4 that the `:42` sentence reads with `RagRepository.vector_search` and `RagRepository.fts_search` after piprev005's commit (Plan Phase 4 gate; REQ-005).

### Method
- Content-anchored deletion of the named sentence, verified by `rg -n "cosine_sim" docs` (no match anywhere) and `uv run python -m tools.check_compat_shims --check-doc-symbols` after the commit (AC-2).

### Details
- Keep the `**Deduplication:**` paragraph at `:52`, the "Japanese FTS5 Tokenization" block, the Sudachi block, and the `### 7.2 RagScorer` heading untouched (REQ-007).
- Do not touch the `:64` sanitize invariant paragraph (`piprev002` phase 8) or the front-matter related-document list (REQ-007).

## Compatibility considerations
- `uv run python -m tools.check_compat_shims --check-doc-symbols` must stay clean with the helper and both documentation references gone in the same commit (REQ-001 baselines).
- `rg -n "cosine_sim" docs` must return no match after the Phase 3 commit (AC-2).
- `uv run python tools/generate_reference_table.py --check` stays clean: prose-only edit (Plan Compatibility).

## Security considerations
- N/A: documentation cross-reference removal only (REQ-007).

## Rollback considerations
- Reverting the Phase 3 commit restores this sentence together with the helper, the suite, the guard assertion, and the seq 04 bullet as one unit (Plan Release unit "unconsumed vector helper removal").

## Validation plan
- `rg -n "cosine_sim" docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` returns no match (AC-2).
- `rg -n "cosine_sim" docs` returns no match across all documentation pages after seq 04 and 05 land (AC-2).
- Page re-read at Plan Phase 4 confirms the piprev005 `:42` rewrite and this deletion coexist without contradicting each other (Plan Phase 4 gate).
- Executed 2026-12-16: the sentence was still at `:54` at execution - the landed piprev005 phases 5-6 rewrote `:42` in-line without shifting the count (piprev005 seq 10 explicitly left `:54` to this Plan) - and the sentence plus its paragraph blank line were deleted in Phase 3 commit deff26f6b; the Phase 4 re-read confirms `:42` names `RagRepository.vector_search`/`RagRepository.fts_search` and the RagRepository subsection and `### 7.2 RagScorer` heading are well-formed. `rg cosine_sim docs` returns no match anywhere; the only "removed" match on the page (`:46`) predates both Plans and describes token sanitization, not this removal. The `:64` invariant paragraph, the front-matter related-document list, and rag_05_03:42-50 are byte-identical (git diff on rag_05_03 empty).

## Completion criteria
- The cross-reference sentence is gone, no documentation page references `cosine_sim`, the deletion rode in the Phase 3 commit, and the Phase 4 re-read confirms consistency with the piprev005 rewrite of the same page (REQ-005; AC-2).

## Out of Scope
- The `:42` retrieval sentence (`piprev005` seq 10 procedure), the `:64` invariant paragraph (`piprev002` phase 8), the rag_02_09 bullet (seq 04), the helper and suite deletions (seq 01, 02), and merging this page (`piprev013`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the cross-reference sentence in the Phase 3 commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-005; Gated: plans/done/20261215-085053_piprev005_unconsumed-repository-api.md phase 5 - rewrites the `:42` sentence of this page before the Phase 4 re-read |
| 2 | Run the rg and doc-symbol checks after the commit (Plan Phases 3, 5) | Completed | 2026-12-16 | 2026-12-16 | AC-2 |
| 3 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-16 | 2026-12-16 | N/A: this row is the documentation edit |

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
- **Requirement ID**: REQ-005, REQ-007
- **Source issue**: issues/20261214-204006_piprev006_delete-dead-utils-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-090628_piprev006_delete-dead-utils-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-230915
- **Related target files**: `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`
