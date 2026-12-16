## Goal
- Add the new `augment_result` field to the `PipelineRunResult` description in `docs/21_rag/rag_04_dto-models-types.md` so the page matches the dataclass (REQ-006: DTO documentation).

## Scope
**Release unit**: augment-stage documentation

## Assumptions
- Verified current text at HEAD 146f02001: the **PipelineRunResult** paragraph lists "the expanded queries, per-query search results, merged hits (RRF), reranked hits, per-stage `StageResult` list, and `SearchDiagnostics`" — six fields, no `augment_result` (the `:97` paragraph).
- The Plan sequences this page with `piprev004`, `piprev010`, `piprev013` (shared doc text): sequencing-only, separate commits.

## Design decisions
- N/A (docs-only row): extend the existing field enumeration in place; the Plan's AC-6 fixes the outcome.

## Alternatives considered
- N/A: the Plan fixes the wording outcome (AC-6).

## Implementation
### Target file
`docs/21_rag/rag_04_dto-models-types.md`

### Procedure
1. In the **PipelineRunResult** paragraph, insert the raw-chunk block field after "reranked hits": the `augment_result` string the augment stage produced for the run (REQ-006).

### Method
- One sentence edit; keep the paragraph's enumeration order aligned with the dataclass field order (seq 01 places `augment_result` after `reranked`).

### Details
- Keep the **RagQuery** and **StageResult** paragraphs unchanged.
- The page is a summary; the fields "are defined by the dataclass in `scripts/rag/types.py`" sentence stays.

## Compatibility considerations
- Land with the sibling docs rows (seq 07, 08, 10) as the release unit `augment-stage documentation`; AC-6 requires all four pages.
- `tools/generate_reference_table.py` generates only configuration tables (`:132`), so no generated block contains dataclass fields; `--check` must stay clean (Plan Documentation Impact).

## Security considerations
- N/A: descriptive text only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `rg -n "augment_result" docs/21_rag/rag_04_dto-models-types.md`: the DTO description lists the new field (Plan AC-6).
- `uv run python tools/generate_reference_table.py --check`: no drift.
- `uv run python tools/run_validation_gates.py`: the doc gates it selects (`check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py`, `check_docs_japanese.py`; Step 3b correction: `check_docs_claims.py` as named here does not exist in `tools/` — see the same correction recorded in seq 07): clean.

## Completion criteria
- The `PipelineRunResult` description names seven fields matching the dataclass, including `augment_result` (Plan AC-6).

## Out of Scope
- The `RagQuery` and `StageResult` descriptions, `PipelineContext` documentation (seq 08), and all code changes (seq 01-06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the `augment_result` field into the PipelineRunResult paragraph | Completed | 20261216-143039 | 20261216-143052 | REQ-006 REQ-006 Files: docs/21_rag/rag_04_dto-models-types.md |
| 2 | Run the documentation checkers (`rules/tool-gates.md` doc gates) | Completed | 20261216-143052 | 20261216-143224 | Plan AC-6 rg lists the new field; generate_reference_table --check clean; doc gates run at unit end end-of-unit doc gates: run_validation_gates all Pass, check_docs_structure clean, check_docs_consistency --domain rag clean; coverage N/A: documentation-only change |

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
- **Requirement ID**: REQ-006 (DTO page lists the new field)
- **Source issue**: issues/20261214-204001_piprev001_augment-stage-output-unread.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-070915_piprev001_augment-stage-output-unread.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-212855
- **Related target files**: `docs/21_rag/rag_04_dto-models-types.md`
