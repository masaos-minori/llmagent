## Goal

- Re-point `tests/rag/test_rag_quality_regression.py:16` from `rag.types` to `rag.stage` in commit 4, with no assertion change, so the quality-regression test builds its pipeline results from the new home (REQ-007).

## Scope

**Release unit**: pipeline in-process types merged

## Assumptions

- Verified at HEAD 146f02001: `:16` is `from rag.types import PipelineRunResult`, and `:14` is `from rag.models_result import SearchDiagnostics`, which stays (Plan row evidence).
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 6 - that Plan updates the remaining mocks in this file, rewriting the fixtures whose return values the re-pointed import constructs
- `Gated`: `plans/done/20261215-113740_piprev010_stage-name-vocabulary-mix.md` phase 2 - that Plan's `REQ-002` updates this file's stage-name consumer sites when it renames and shrinks the stage-name enum, editing assertions near the import this document re-points
- `piprev010` `REQ-002` renamed and shrank the stage-name enum and updated this file's consumer sites, so the stage-name literals this file asserts are `piprev010`'s `RefinerStageName` shape when commit 4 lands (Plan row evidence, `piprev010`).

## Design decisions

- Change the module in the import line only: the mock fixtures this file builds are the ones `piprev001` phase 6 updated, and this Plan adds nothing to them (Plan row responsibility).
- Land it in commit 4 with the module deletion and the other rewires (Plan Release unit 4 reason).

## Alternatives considered

- Re-point the import in commit 2 with the config rewires: rejected - `scripts/rag/types.py` survives commit 2 and its `PipelineRunResult` moves only in commit 4.
- Replace the mock fixtures with real pipeline runs: rejected - a redesign of the test's strategy that the Plan does not authorize.

## Implementation

### Target file
`tests/rag/test_rag_quality_regression.py`

### Procedure

1. Re-locate the import block by content, after `piprev001` phase 6 and `piprev010` phase 2 landed, and record the file's collected count (Plan Phase 1).
2. Rewrite `:16` as `from rag.stage import PipelineRunResult`, keeping it after the `rag.models_result` line so isort order holds (Plan Phase 5, REQ-007).
3. Confirm every mock, stage-name literal, and quality assertion is byte-identical (Plan row responsibility).
4. Run `uv run pytest tests/rag/test_rag_quality_regression.py -q` and `uv run ruff check tests/rag` (Plan Phase 5 gate list).

### Method

- One import-line module change; no body edits.

### Details

- `SearchDiagnostics` stays imported from `rag.models_result` (Plan Predictable fallout check).
- This file is the last row of the Plan's landing order before the helper-and-cache documentation page, and it is the file whose stage-name vocabulary `piprev010` already normalized (Plan rows 40, 41).

## Compatibility considerations

- Two closed Plans edit this file before commit 4, so `:16` is a re-location anchor (Plan Phase 1 re-location rule).

## Security considerations

- No behavior change; the quality-regression assertions guard retrieval quality, which this Plan does not touch.

## Rollback considerations

- Reverting commit 4 restores the import line with `scripts/rag/types.py` (Plan Release unit 4 reason).

## Validation plan

- `rg -n "rag\.types" tests/rag/test_rag_quality_regression.py` returns no match, and `rg -n "^from rag\.stage import PipelineRunResult" tests/rag/test_rag_quality_regression.py` returns one match (AC-5).
- `uv run pytest tests/rag/test_rag_quality_regression.py -q` is green with the collected count `piprev001` and `piprev010` left, plus zero from this Plan (Plan Phase 1 baselines, AC-8).

## Completion criteria

- The quality-regression test imports `PipelineRunResult` from `rag.stage`, keeps `SearchDiagnostics` from `rag.models_result`, and its mocks and assertions are unchanged (REQ-007; AC-5).

## Out of Scope

- the mock updates `piprev001` owns; the stage-name literals `piprev010` owns; the production append and deletion (seq 36, seq 37).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import block after `piprev001` and `piprev010` landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 6 - updates this file's mocks; Gated: plans/done/20261215-113740_piprev010_stage-name-vocabulary-mix.md phase 2 - updates this file's stage-name consumer sites executed in piprev013 commits dceb572f1 |
| 2 | Re-point the import to `rag.stage` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-5 executed in piprev013 commits dceb572f1 |
| 3 | Run the quality-regression tests and ruff | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-5, AC-8 executed in piprev013 commits dceb572f1 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | —

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-007
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `tests/rag/test_rag_quality_regression.py`

## Execution Result (2026-12-16)
- Verified at `:16` as cited and executed in Commit 4 (dceb572f1) in place; the module's tests pass unchanged.
