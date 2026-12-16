## Goal
- Restate the refiner sections of `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` so the class no longer advertises a diagnostics collaborator and each refiner function is named together with its owning file (REQ-009).

## Scope
**Release unit**: refiner documentation

## Assumptions
- `Gated`: this document is gated on `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 7 and `plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sides.md` phase 10 - both Plans rewrite lines of this page above the four sections this document edits (piprev001: three lines per its Augment-stage documentation phase; piprev002: `:41,43,46,56`), so the page must be re-read at execution and every cited line re-located by content rather than by the numbers recorded here (Plan Depends-on bullets).
- Verified at HEAD 146f02001 (pre-both-dependencies baseline): `:48` is the "Refined path: `scripts/rag/pipeline_refiner.py` passes the model output through `sanitize_document_full`..." bullet; `:62` is the `AugmentRefiner` Purpose line listing "Dependencies (`RagConfig`, optional status callback, diagnostics object, optional `RagLLM`)" - the "diagnostics object" entry; `:66` the "Observational callback (`on_status`)" category, `:67` "Functionally required (`llm`)", `:68` "**Functionally inert default** (`search_diagnostics`): its default value (a fresh `SearchDiagnostics()`) only determines the diagnostics object's starting state..."; `:74` "Returns `RefineResult` (`scripts/rag/pipeline_refiner.py`): `text` is the summarized context..."; `:82` the integration paragraph ending "The class maintains its own `SearchDiagnostics` and `StageResult` tracking separate from `RagPipeline`'s own diagnostics." All match the Plan's recorded evidence exactly.
- `:41`'s formatting/ownership claim is owned by the two gating Plans (piprev002's seq 09 rewrites it); this document does not touch `:41` and re-reads whatever text replaced it.

## Design decisions
- N/A (docs-only row): the Plan's AC-7 fixes the outcome (each refiner function named with its owning file; no diagnostics-collaborator claim remains).

## Alternatives considered
- N/A: the Plan fixes the wording outcome (REQ-009).

## Implementation
### Target file
`docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`

### Procedure
1. Update the refined-path ownership line (`:48` baseline) so it names `refine_reranked_chunks` in `scripts/rag/pipeline_refiner.py` as the function that produces the refined text before the `sanitize_document_full` audit and marker wrap (REQ-009).
2. Remove "diagnostics object" from the `AugmentRefiner` dependency list on the Purpose line (`:62`) - the constructor now takes `RagConfig`, optional status callback, and optional `RagLLM` (REQ-009; seq 02 removes the parameter).
3. Delete the "Functionally inert default (`search_diagnostics`)" category bullet (`:68`) and keep the observational-callback and functionally-required categories (`:66-67`); the page then lists two parameter categories instead of three (REQ-009).
4. Update the `run_refiner` return line (`:74`) so `RefineResult` is tied to the renamed function and its owning file (REQ-009).
5. Rewrite the integration paragraph (`:82`): the class maintains its own `StageResult` tracking separate from `RagPipeline`'s diagnostics, and the `SearchDiagnostics` claim is removed; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` remains the page documenting the diagnostics surface (`:36`, `:47`), unchanged (REQ-010, AC-7).

### Method
- Sentence-level rewrites located by content against the page as it stands after both gating Plans' documentation units land; no section restructuring.

### Details
- Where the page already names `scripts/rag/pipeline_refiner.py` for `RefineResult` (`:74`), the edit adds the function name so the two-layer chain (`refine_reranked_chunks` in `pipeline_refiner.py`, `refine_context` in `llm_client.py`) reads unambiguously (Plan Assumptions, UNK-04 resolution).
- The "Content-only Invariance Rule" paragraph and the stage-status vocabulary are untouched (piprev010 adjacency, Plan Out-of-Scope).

## Compatibility considerations
- Land with seq 09 (the overview page) as the release unit `refiner documentation`; AC-7 fails until both pages land together (Plan Release units).
- `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` and `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` are read for consistency and need no edit from this Plan: the `:64` mention in the helpers page sits inside the `RagLLM` section and resolves to the method once the policy function is renamed (Plan Documentation Impact; AC-7 reading record).

## Security considerations
- N/A: descriptive text only; the marker-neutralization sentence on the refined-path bullet keeps its meaning (AC-5).

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `rg -n "search_diagnostics" docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`: no match (the collaborator is no longer documented).
- `rg -n "refine_reranked_chunks" docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`: the policy-layer function named with `scripts/rag/pipeline_refiner.py` (AC-7).
- Correction (Step 3b): `tools/check_docs_claims.py` named in the frozen text does not exist; the applied doc gates are `run_validation_gates.py` plus `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py` (global run), and `check_docs_consistency.py --domain rag` - all clean. `uv run python tools/generate_reference_table.py --check`: no drift.
- Gate resolved (2026-12-16): the marker's piprev002 file name `..._dedupe-chunk-formatting-sides.md` is a frozen typo for `plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md`; both gates landed (piprev001 phase 7 in commit bca9ac43a, piprev002 commit c2b20a12c) and the page was re-read: the anchors `:48`, `:62`, `:66-68`, `:74`, `:82` were preserved unchanged. Reading record: the `refine_context` mentions in `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` (`:62`, `:64`) are scoped to the `RagLLM` section and resolve to `RagLLM.refine_context` - no edit needed (AC-7).

## Completion criteria
- The page names each refiner function with its owning file, lists two constructor parameter categories, and carries no `AugmentRefiner` diagnostics-collaborator claim (REQ-009; AC-5, AC-7).

## Out of Scope
- The `:41` formatting claim (owned by the gating piprev002 Plan's docs unit), the helpers page `:64` reading record (no edit), the `rag_03_03` diagnostics page, and all code changes (seq 01-07).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read the page after both gating docs units land and restate the four sections (`:48`, `:62`, `:66-68`, `:74`, `:82` baseline anchors) (Plan Phase 7) | Completed | 2026-12-16 | 2026-12-16 | REQ-009; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 7; plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sides.md phase 10 - both Plans rewrite lines above these sections first |
| 2 | Run the doc `rg` checks and the documentation checkers (Plan Phase 7) | Completed | 2026-12-16 | 2026-12-16 | AC-5, AC-7, AC-8; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 7; plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sides.md phase 10 - the page text these checks read lands with them |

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
- **Requirement ID**: REQ-009
- **Source issue**: issues/20261214-204003_piprev003_refiner-concern-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-075115_piprev003_refiner-concern-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-215813
- **Related target files**: `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`
