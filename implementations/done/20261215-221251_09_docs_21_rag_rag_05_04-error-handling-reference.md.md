## Goal
- Rewrite the `ChunkFormatError` sibling list and the `SearchQueryError` raise guidance on `docs/21_rag/rag_05_04-error-handling-reference.md` so they name only classes that exist and describe what the retrieval legs actually do today (REQ-010).

## Scope
**Release unit**: data-model and error-vocabulary documentation

## Assumptions
- Verified at HEAD 146f02001: `:102-103` is the sibling enumeration "`RagLayerError` (`EmbeddingSchemaError`, `PipelineValidationError`, `SearchQueryError`, `TokenizationError`, `UnknownMetadataError`) each cover a distinct condition described in..." and `:104-105` carries the guidance ending "`SearchQueryError` for an unexecutable search query, not a malformed chunk document."; the `#### Exception hierarchy` paragraph at `:114-116` names only live classes (it mentions `MqeParseError` in `scripts/rag/llm_prompts.py`) and needs no edit. All match the Plan's recorded evidence exactly.
- No Gated marker: no gating Plan edits this page before this document (cross-checked against the piprev001 and piprev002 done Plans and their procedures), so the recorded line numbers stay valid.
- Replacement wording (REQ-010): an unexecutable FTS query is recorded in `SearchDiagnostics.fts_errors` by the retrieval leg rather than raised as a rag-layer class - the behavior at `scripts/rag/stages/search.py:77-85`, which the Plan fixes as the source of the new sentence.
- Forward overlap (no structured edge): the piprev012 review unit will rewrite the same paragraph region later as the owner of the retrieval-failure taxonomy; piprev012 runs after this Plan in the recommended order and must re-read the page, so this document writes only what the code already does today without pre-empting that decision (Plan Assumptions, Risk 4).

## Design decisions
- N/A (docs-only row): the Plan's AC-5 fixes the outcome - the replacement names only classes defined in `scripts/rag/exceptions.py` today.

## Alternatives considered
- Naming `SearchQueryError`-style guidance but pointing at a future taxonomy - rejected by the Plan: the paragraph must stay true the moment seq 06 deletes the class (Plan target-files row: "it becomes false the moment REQ-007 lands").

## Implementation
### Target file
`docs/21_rag/rag_05_04-error-handling-reference.md`

### Procedure
1. Rewrite the sibling list (`:101-103` baseline) so it names only `PipelineValidationError`, `TokenizationError`, `RagRerankError`, `RagExpansionError`, and `RagPipelineError` (REQ-010; AC-5).
2. Replace the raise guidance at `:104-105` with the current behavior: an unexecutable FTS query is recorded in `SearchDiagnostics.fts_errors` by the retrieval leg (`scripts/rag/stages/search.py:77-85`), not raised as a rag-layer class (REQ-010).
3. Land in the same commit as seq 06's exception deletions (REQ-010: "in the same commit as REQ-007").
4. Keep the `#### Exception hierarchy` paragraph (`:114-116`) and the rest of the page byte-identical (REQ-010).

### Method
- Two-paragraph rewrite located by content; no section restructuring and no taxonomy language beyond what `search.py` does today.

### Details
- The sentence must not adopt retrieval-failure-taxonomy vocabulary (for example a new class name or category list) - that is piprev012's decision (Plan Assumptions: "do not pre-empt the piprev012 taxonomy decision").

## Compatibility considerations
- `check_docs_quality.py`, `check_docs_consistency.py --domain rag`, and `check_compat_shims --check-doc-symbols` must all stay clean after the page stops naming deleted classes (Plan Validation plan; AC-7).
- The page is routed by `docs/00_index.md:183` ("RAG stage status / diagnostics / error handling"), the mapping that makes this edit required (Plan Documentation Impact).

## Security considerations
- N/A: descriptive text only.

## Rollback considerations
- N/A: revert the commit (landed together with seq 06 per REQ-010).

## Validation plan
- `rg -n "\b(EmbeddingSchemaError|SearchQueryError|UnknownMetadataError)\b" docs/21_rag/rag_05_04-error-handling-reference.md`: no match (AC-5).
- `git diff` review confirms `:114-116` untouched.
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, and `uv run python tools/check_docs_consistency.py --domain rag`: no issues (AC-7).
- Executed 2026-12-16 (commit 93bd97228): landed in the same commit as the exception deletions (REQ-010); the sibling list now names only `PipelineValidationError`, `TokenizationError`, `RagRerankError`, `RagExpansionError`, `RagPipelineError`, and the guidance states the current `SearchDiagnostics.fts_errors` leg behavior without taxonomy language; `git diff` confirms the `#### Exception hierarchy` paragraph untouched. `check_docs_quality.py` and `check_docs_structure.py` clean on this page.

## Completion criteria
- The paragraph names only classes defined in `scripts/rag/exceptions.py` today, the raise guidance states the counter-based behavior, and the hierarchy paragraph is untouched (REQ-010; AC-5).

## Out of Scope
- The exception class deletions themselves (seq 06), the retrieval-failure taxonomy and any new exception class decision (piprev012), the `#### Exception hierarchy` paragraph, and the DTO page (seq 08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the sibling list and the raise guidance in seq 06's commit (Plan Phase 8) | Completed | 2026-12-16 | 2026-12-16 | REQ-010; same commit as the exception deletions |
| 2 | Run the page scan and the docs checkers (Plan Phase 8, 9) | Completed | 2026-12-16 | 2026-12-16 | AC-5, AC-7 |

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
- **Requirement ID**: REQ-010, REQ-011
- **Source issue**: issues/20261214-204004_piprev004_drop-unused-rag-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-082930_piprev004_drop-unused-rag-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-221251
- **Related target files**: `docs/21_rag/rag_05_04-error-handling-reference.md`
