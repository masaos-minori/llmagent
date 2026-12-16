## Goal
- Remove the `EmbeddingResponse`, `ChunkRecord`, and `RagQuery` sections from `docs/21_rag/rag_04_dto-models-types.md` and correct the result-DTO enumeration to the three surviving DTOs (REQ-009).

## Scope
**Release unit**: data-model and error-vocabulary documentation

## Assumptions
- `Gated`: this document is gated on `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 9 - that Plan adds the `augment_result` field to the `PipelineRunResult` description on this page, so the `:89` enumeration and `:95` entry must be re-located by content from the page as it stands after that edit lands, not by the line numbers recorded here (Plan Depends-on and Assumptions).
- Verified at HEAD 146f02001 (pre-piprev001 baseline): `:29-30` is the "#### EmbeddingResponse" section (two lines), `:58-60` is the "#### ChunkRecord - Chunk with embedding vector (used by query pipeline)" section - the false claim AC-5 deletes - `:89` is the six-name result-DTO enumeration ("`ExpandedQuerySet`, `SkipInfo`, `RagSearchRequest`, `RagSearchResult`, `PipelineExecutionResult`, `SearchDocsResult`") plus the `SanitizeResult` sentence, `:95` is the "**RagQuery**" entry, and `:97-101` are live type descriptions this Plan does not edit. All match the Plan's recorded evidence exactly.
- Forward overlap (no structured edge): the piprev014 review unit will later edit the same page at `:89`, `:95`, and `:107` (the `rag.models_config.*` claim, piprev014's, not this Plan's); whichever lands later re-locates by content (Plan Assumptions).
- Omit rather than annotate (Plan Design decision 4): `check_docs_quality.py`'s `history_phrasing_in_active_doc` rule rejects change-history phrasing in active documents, so no "removed" note is added for any deleted name.

## Design decisions
- N/A (docs-only row): the Plan's AC-5 fixes the outcome - neither page names a deleted name, the false "used by query pipeline" claim is deleted rather than reworded, and the enumeration names only `SkipInfo`, `SanitizeResult`, `SearchDiagnostics`.

## Alternatives considered
- N/A: the Plan fixes the wording outcome (REQ-009); the inline-removal-note alternative is rejected by the Plan (Design decision 4).

## Implementation
### Target file
`docs/21_rag/rag_04_dto-models-types.md`

### Procedure
1. Delete the `EmbeddingResponse` section (`:29-30` baseline) and the `ChunkRecord` section (`:58-60` baseline, section heading through its field-definition sentence).
2. Rewrite the result-DTO enumeration (`:89` baseline) so it names only `SkipInfo`, `SanitizeResult`, and `SearchDiagnostics`, keeping the `SanitizeResult` description sentence unchanged (REQ-009; AC-5).
3. Delete the `RagQuery` entry (`:95` baseline) and add no removal note anywhere on the page (REQ-009).
4. Keep the page title (`:2`), the module section headings (`models_data.py`, `models_result.py`, `types.py`, `models_config.py` - all four modules survive), the `:97-101` live descriptions, and the `:107` `rag.models_config.*` claim (piprev014's) byte-identical (REQ-009, REQ-011).

### Method
- Section-level deletions and one enumeration rewrite, located by content against the page as it stands after the gating docs edit lands.

### Details
- The removal record lives in the guard module's docstring and the commit messages (Plan UNK-04 resolution), not on this page.
- `docs/00_index.md:181-182` routes this change to this page ("RAG pipeline modification", "RAG types / repository / LLM utils"); `40_shared/shared_02_01` needs no edit because its `:60` rule concerns shared hit names (Plan Documentation Impact).

## Compatibility considerations
- `tools/generate_reference_table.py` generates RAG configuration tables only (`:136`), so `--check` stays clean without regeneration (Plan Documentation Impact).
- The `check_compat_shims --check-doc-symbols` gate must stay clean: after seq 01-06 land, the page naming no deleted name is exactly what that checker verifies against `scripts/` (Plan Validation plan).

## Security considerations
- N/A: descriptive text only.

## Rollback considerations
- N/A: revert the commit (landed together with seq 09 per the release unit).

## Validation plan
- `rg -n "\b(EmbeddingResponse|ChunkRecord|RagQuery)\b" docs/21_rag/rag_04_dto-models-types.md`: no match (AC-5).
- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag`: no issues (AC-7).
- `uv run python -m tools.check_compat_shims --check-removed-names --check-doc-symbols`: "All checks passed" (AC-7).
- Gate resolved and executed 2026-12-16: the gating piprev001 docs edit landed in commit bca9ac43a; re-read the page at execution and all four content anchors (`:29-30`, `:58-60`, `:89`, `:95`) were confirmed unchanged from the baseline, so the deletions applied at the recorded positions. The enumeration now names `SkipInfo`, `SanitizeResult`, `SearchDiagnostics`; the `ChunkRecord` "used by query pipeline" claim is deleted, not reworded; no removal note added anywhere (the `git diff` shows only the four regions). `check_docs_quality.py` and `check_docs_structure.py` clean on this page; `check_docs_content_policy.py` and `check_docs_consistency.py --domain rag` clean globally; `generate_reference_table.py --check`: no drift.

## Completion criteria
- The page names none of the deleted DTOs, its result-DTO sentence names only the surviving three, and the title, section headings, live descriptions, and piprev014-owned claim are untouched (REQ-009; AC-5).

## Out of Scope
- The error-handling page paragraph (seq 09), the `rag.models_config.*` claim at `:107` (piprev014), module consolidation of the DTO modules (piprev013), and any "removed" annotation (Plan Design decision 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the three sections and rewrite the result-DTO enumeration (Plan Phase 7) | Completed | 2026-12-16 | 2026-12-16 | REQ-009; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 9 - that Plan edits the `PipelineRunResult` description on this page first, so every region here is content-located after it lands |
| 2 | Run the page scan and the docs checkers (Plan Phase 7, 9) | Completed | 2026-12-16 | 2026-12-16 | AC-5, AC-7; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 9 - the page text these checks read lands with it |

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
- **Requirement ID**: REQ-009, REQ-011
- **Source issue**: issues/20261214-204004_piprev004_drop-unused-rag-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-082930_piprev004_drop-unused-rag-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-221251
- **Related target files**: `docs/21_rag/rag_04_dto-models-types.md`
