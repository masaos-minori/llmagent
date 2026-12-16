## Goal
- Name the policy-layer refiner function and its owning file in the pipeline diagram line and the augment result-chain row of `docs/21_rag/rag_03_01_query_pipeline-overview.md` (REQ-009).

## Scope
**Release unit**: refiner documentation

## Assumptions
- Verified at HEAD 146f02001: `:42` is the diagram line "→ use_refiner=True? → refine_context() (compresses chunks; falls back to raw chunks on error)"; `:55` is the "2. Refiner" row of the augment result-chain table ("Compressed text (`str`) or `None` ... `last_stage_results` (`StageResult` recorded under the `refiner` stage name...)"). Neither line names which of the two same-named functions it means (Plan row evidence, exact match).
- Neither gating Plan edits this page: the piprev001 Plan lists it as a reference file whose "3. Raw Chunks" row must be confirmed rather than rewritten (its Reference Files row for `:52-56`), and the piprev002 Plan does not list it at all, so the recorded line numbers stay valid and no Gated marker applies (cross-checked against both done Plans and their procedures at HEAD).
- The rename this page names only exists after Plan Phase 4 lands; the documentation unit lands after the code units (Plan Release units), so the new name is real by the time this page is edited.

## Design decisions
- N/A (docs-only row): the Plan's AC-7 fixes the outcome (each refiner function named with its owning file).

## Alternatives considered
- N/A: the Plan fixes the wording outcome (REQ-009).

## Implementation
### Target file
`docs/21_rag/rag_03_01_query_pipeline-overview.md`

### Procedure
1. Rewrite `:42`: the diagram step names `refine_reranked_chunks` (`scripts/rag/pipeline_refiner.py`) instead of the ambiguous `refine_context()`, keeping the parenthetical behavior description (compresses chunks; falls back to raw chunks on error) unchanged (REQ-009).
2. Rewrite `:55`: the Refiner row names the producing function `refine_reranked_chunks` with its owning file alongside the existing `StageResult`/`refiner` stage-name description (REQ-009).
3. Keep the rest of the diagram and the result-chain table, including the "3. Raw Chunks" row the piprev001 Plan confirmed accurate, byte-identical.

### Method
- Two line-level edits; no table or diagram restructuring.

### Details
- The page must stay readable to a reader who knows only the old two-name ambiguity: the owning-file qualification is added inline in parentheses, matching the page's existing qualification style (AC-7 names functions "together with its owning file").
- `tests/rag/test_pipeline_outcomes.py` is the row's gate (Plan target-files row): the documented behavior it pins is unchanged by this document.

## Compatibility considerations
- Land with seq 08 (the augment-stages page) as the release unit `refiner documentation`; AC-7 fails while one page names `refine_context()` and the other names the new function (Plan Release units).
- No generated block contains these lines (`tools/generate_reference_table.py:132` generates RAG configuration tables only), so `--check` must stay clean (Plan Documentation Impact).

## Security considerations
- N/A: descriptive text only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `rg -n "refine_context()" docs/21_rag/rag_03_01_query_pipeline-overview.md`: no match - both mentions now name the policy-layer function (AC-7).
- `git diff` review confirms the "3. Raw Chunks" row and all other rows are untouched.
- Correction (Step 3b): `tools/check_docs_claims.py` named in the frozen text does not exist; the applied doc gates are `run_validation_gates.py` plus `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py` (global run), and `check_docs_consistency.py --domain rag` - all clean. The recorded anchors `:42` and `:55` were re-confirmed unchanged at execution; `git diff` shows only those two rows/lines changed.

## Completion criteria
- Both the diagram line and the Refiner row name `refine_reranked_chunks` with `scripts/rag/pipeline_refiner.py`, and the rest of the page is unchanged (REQ-009; AC-7).

## Out of Scope
- The augment-stages page sections (seq 08), the `pipeline.py` docstring rename (seq 03), and all code changes (seq 01-07).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite `:42` and `:55` to name the renamed function with its owning file (Plan Phase 8) | Completed | 2026-12-16 | 2026-12-16 | REQ-009 |
| 2 | Run the page `rg` check and the documentation checkers (Plan Phase 8) | Completed | 2026-12-16 | 2026-12-16 | AC-7, AC-8 |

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
- **Related target files**: `docs/21_rag/rag_03_01_query_pipeline-overview.md`
