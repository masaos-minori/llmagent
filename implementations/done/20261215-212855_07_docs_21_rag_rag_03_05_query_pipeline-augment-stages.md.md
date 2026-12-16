## Goal
- Rewrite the AugmentStage section of `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` so one producer and one consumer are described (REQ-006: documentation matches the single production path).

## Scope
**Release unit**: augment-stage documentation

## Assumptions
- Verified current text at HEAD 146f02001: `:41` states "both AugmentStage and the raw-chunk fallback in `RagPipeline.augment()` call it"; the `Stores in ctx.augment_result` bullet and the empty-block sentence sit in the bullet list at `:43-48`; the Stage Status paragraph states the empty boundary block "is still stored in `ctx.augment_result`".
- The Plan sequences this page with `piprev002` and `piprev003` (shared doc text): sequencing-only, separate commits, rebase whichever lands second.

## Design decisions
- N/A (docs-only row): follow the Plan's AC-6 wording targets; keep the Content-only Invariance Rule paragraph and the refined-path paragraph untouched.

## Alternatives considered
- N/A: the Plan fixes the wording outcome (AC-6).

## Implementation
### Target file
`docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`

### Procedure
1. Rewrite the `:41` sentence: `_format_chunks` (`scripts/rag/stages/augment.py`) is called by `AugmentStage` only; the produced block is carried out of the stage loop as `PipelineRunResult.augment_result`, and `RagPipeline.augment()` reads that value for the raw-chunk fallback instead of calling the formatter (REQ-006).
2. Update the `Stores in ctx.augment_result` bullet to name the consumer: the lifecycle copies the value into `PipelineRunResult.augment_result` (`scripts/rag/stage_lifecycle.py`), which `RagPipeline.augment()` consumes (REQ-006).
3. Update the empty-block wording: the empty boundary block is still stored in `ctx.augment_result` and carried in the DTO, while `RagPipeline.augment()` returns `""` for empty `reranked` before reading the block (REQ-006, Plan contract nuance).

### Method
- Three sentence-level rewrites in section 5.5; no new sections, no changes to the formatting-rule bullets' semantics.

### Details
- Keep unchanged: the chunk-format bullet list semantics, the refined-path paragraph, and the **Content-only Invariance Rule** paragraph (`:52`, cited as the invariance rule the Plan must not contradict).
- The Stage Status paragraph keeps `success`/`degraded` vocabulary (`degraded` with reason `no reranked results`) — REQ-007 preserves it; only the "still stored" clause gains the DTO carrier wording.

## Compatibility considerations
- Must land together with the sibling docs rows (seq 08-10) as the release unit `augment-stage documentation`; AC-6 is satisfied only when all four pages land (Plan Release units).
- `docs/21_rag/rag_03_01_query_pipeline-overview.md` (reference) needs no edit; confirm its "3. Raw Chunks" row stays accurate.

## Security considerations
- N/A: descriptive text only; the sanitization description is unchanged.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `rg -n "raw-chunk fallback in \`RagPipeline.augment()\` call" docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`: no match (two-call-site statement removed, Plan AC-6).
- `uv run python tools/run_validation_gates.py`: the doc gates it selects (`check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py`, `check_docs_japanese.py`; Step 3b correction: `check_docs_claims.py` as named here does not exist in `tools/` — the run_validation_gates doc gates are the applicable checkers per `rules/tool-gates.md`): clean.
- `tests/rag/test_rag_pipeline_stage.py` keeps passing (row's Related Tests anchor; no code change here).

## Completion criteria
- The page names one producer (`AugmentStage` via `ctx.augment_result` into `PipelineRunResult.augment_result`) and one consumer (`RagPipeline.augment()`), and no sentence states two formatter call sites (Plan AC-6).

## Out of Scope
- The sanitization invariant text owned by `piprev002`; the other three docs pages (seq 08-10); all code changes (seq 01-06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `:41` producer sentence, the store bullet, and the empty-block clause | Completed | 20261216-142759 | 20261216-142948 | REQ-006 REQ-006 Files: docs/21_rag/rag_03_05_query_pipeline-augment-stages.md |
| 2 | Run the documentation checkers (`rules/tool-gates.md` doc gates) | Completed | 20261216-142948 | 20261216-143224 | Plan AC-6 rg two-call-site statement removed; test_rag_pipeline_stage.py 28 passed; doc gates run at unit end end-of-unit doc gates: run_validation_gates all Pass, check_docs_structure clean, check_docs_consistency --domain rag clean; coverage N/A: documentation-only change |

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
- **Requirement ID**: REQ-006 (docs describe one producer and the DTO field)
- **Source issue**: issues/20261214-204001_piprev001_augment-stage-output-unread.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-070915_piprev001_augment-stage-output-unread.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-212855
- **Related target files**: `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`
