## Goal

- Re-point `tests/rag/test_pipeline_refiner_fallback_counters.py:19` from `rag.types` to `rag.stage` in commit 4, with no assertion change, so the fallback-counter test builds `PipelineRunResult` from its new home (REQ-007).

## Scope

**Release unit**: pipeline in-process types merged

## Assumptions

- Verified at HEAD 146f02001: `:19` is `from rag.types import PipelineRunResult`, and `:16` is `from rag.models_result import SearchDiagnostics`, which stays: the test constructs both objects as fixtures (Plan row evidence).
- Verified at HEAD 146f02001: the file's fixtures return `PipelineRunResult(queries=..., search_results=..., merged=..., reranked=..., stage_results=..., diagnostics=SearchDiagnostics())`, and its assertions read `pipeline.get_diagnostics()["refiner_exception_count"]` against `fallback_reason` literals such as `refiner_exception: timeout` (Plan row evidence, HEAD inspection).
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 5 - that Plan adds the fallback-path regressions to this file, so the assertions the import line this document re-points feeds are that Plan's, not the HEAD ones recorded here
- `Gated`: `plans/done/20261215-075115_piprev003_refiner-concern-split.md` phases 1, 4, 6 - that Plan pins the stage-record guarantee in this file across three phases, rewriting fixtures and adding cases that move every line number recorded here
- `rag.stage` sorts after `rag.models_result`, so the re-pointed line stays below it in the import block (Plan row evidence, `pyproject.toml:110`).

## Design decisions

- Change only the module in the import line: the fixtures construct the dataclass by keyword, and a keyword construction is insensitive to where the class is declared, so no fixture edit is needed even though `piprev001` added a field (Plan row responsibility, `AC-8`).
- Land it in commit 4 with the append, the deletion, and the other six rewires, because commit 4 deletes the module this test imports (Plan Release unit 4 reason).

## Alternatives considered

- Add `augment_result=` to the fixtures while rewiring: rejected - the fixtures omit optional fields today and adding one changes test data the Plan does not authorize (`AC-8`); `piprev001`'s own row already decided the fixture shape (Plan row evidence).
- Keep the `rag.types` import and re-export from `stage.py`: rejected at seq 37.

## Implementation

### Target file
`tests/rag/test_pipeline_refiner_fallback_counters.py`

### Procedure

1. Re-locate the import block and the `PipelineRunResult(` fixture constructions by content, after `piprev001` phase 5 and `piprev003` phases 1, 4, and 6 landed, and record the file's collected count (Plan Phase 1).
2. Rewrite `:19` as `from rag.stage import PipelineRunResult` (Plan Phase 5, REQ-007).
3. Confirm the `refiner_exception` fallback-reason literals and the counter assertions are byte-identical (Plan row responsibility).
4. Run `uv run pytest tests/rag/test_pipeline_refiner_fallback_counters.py -q` and `uv run ruff check tests/rag` (Plan Phase 5 gate list).

### Method

- One import-line module change; no body edits.

### Details

- `SearchDiagnostics` stays imported from `rag.models_result` - the module the Plan records as its only declaration site (Plan Predictable fallout check).
- The file's stage-record assertions were rewritten by `piprev003` across three phases, so the assertions this Plan must not change are that Plan's text (Plan Phase 1).

## Compatibility considerations

- Two closed Plans edit this file before commit 4, so `:19` is a re-location anchor rather than a fixed line (Plan Phase 1 re-location rule).

## Security considerations

- The fallback counters this file guards are the diagnostics surface the agent layer reads; the rewiring leaves them untouched (Plan REQ-007, AC-8).

## Rollback considerations

- Reverting commit 4 restores the import line together with `scripts/rag/types.py` (Plan Release unit 4 reason).

## Validation plan

- `rg -n "rag\.types" tests/rag/test_pipeline_refiner_fallback_counters.py` returns no match, and `rg -n "^from rag\.stage import PipelineRunResult" tests/rag/test_pipeline_refiner_fallback_counters.py` returns one match (AC-5).
- `uv run pytest tests/rag/test_pipeline_refiner_fallback_counters.py -q` is green with the collected count recorded in Plan Phase 1 plus zero (Plan Phase 1 baselines, AC-8).

## Completion criteria

- The fallback-counter test imports `PipelineRunResult` from `rag.stage`, keeps `SearchDiagnostics` from `rag.models_result`, and its counter assertions are unchanged (REQ-007; AC-5).

## Out of Scope

- the counter assertions `piprev001` and `piprev003` own; `scripts/rag/models_result.py`; the production append and deletion (seq 36, seq 37).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import block and fixtures after `piprev001` and `piprev003` landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 5 - adds the fallback-path regressions to this file; Gated: plans/done/20261215-075115_piprev003_refiner-concern-split.md phases 1, 4, 6 - pins the stage-record guarantee in this file executed in piprev013 commits dceb572f1 |
| 2 | Re-point the import to `rag.stage` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-5 executed in piprev013 commits dceb572f1 |
| 3 | Run the counter tests and ruff | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-5, AC-8 executed in piprev013 commits dceb572f1 |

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
- **Related target files**: `tests/rag/test_pipeline_refiner_fallback_counters.py`

## Execution Result (2026-12-16)
- Verified at `:21` (plan-cited `:19`, shifted by piprev008's counter additions) and executed in Commit 4 (dceb572f1) in place. Implementation note: the rename put `rag.stage` out of isort order in that file, so `ruff check --fix` reordered the import block in the same commit (I001); no assertion changed and the `refiner_exception` expectations are unchanged.
