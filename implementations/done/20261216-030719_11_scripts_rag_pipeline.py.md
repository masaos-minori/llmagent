## Goal

- Fold `scripts/rag/pipeline.py`'s `from rag.types import PipelineRunResult` into its `rag.stage` import as `PipelineRunResult, StageResult` in commit 4, and re-point its `rag.models_config` import in commit 2 only if `piprev011` left it standing (REQ-007).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `scripts/rag/pipeline.py` imports `from typing import cast` at `:25`, `from rag.models_config import RagConfigImpl` at `:39`, `from rag.models_data import TwoStageFetchResult` at `:40`, `from rag.stage import StageResult` at `:42`, and `from rag.types import PipelineRunResult` at `:47`.
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 3 - that Plan removes the second `augment_result` producer from this file, changing the run body under the imports this document folds
- `Gated`: `plans/done/20261215-075115_piprev003_refiner-concern-split.md` phase 2 - that Plan deletes the dead collaborator and setter from this file's constructor region and re-points the refiner call, moving every line number below it
- `Gated`: `plans/done/20261215-101408_piprev008_unread-cross-run-counters.md` phase 2 - that Plan removes both unread counter pairs and the misleading comment from this file, shrinking the run body
- `Gated`: `plans/done/20261215-120829_piprev011_false-lazy-import-claims.md` phase 4 - that Plan's `REQ-008` deletes this file's `from rag.models_config import RagConfigImpl` at `:39` with the two casts it served, so the `rag.models_data` join commit 2 would have made here does not happen and only commit 4's fold remains
- isort is enabled (`pyproject.toml:110`), so a merged `rag.stage` import lists `PipelineRunResult, StageResult` in alphabetical order and the Plan records the merged lines rather than an added line (Plan row evidence).

## Design decisions

- Prefer folding into the existing `rag.stage` import line over adding a second import from the same module: the Plan's goal is fewer cross-module imports, and two lines importing from one module would undo that (Plan REQ-007, Design decision 1).
- Treat the commit 2 edit as conditional and decide it in Plan Phase 1 by reading the file: the expected post-`piprev011` state has no `rag.models_config` import here, so the plan records commit 4 as the only certain edit for this file (Plan row responsibility).

## Alternatives considered

- Keep `pipeline.py` importing `rag.types` and let `types.py` re-export from `stage.py`: rejected - `scripts/rag/types.py` is deleted in commit 4, and its `SearchDiagnostics` re-export already has zero consumers (seq 37, Plan row evidence).
- Leave two `rag.stage` import lines instead of merging them: rejected - `uv run ruff check .`'s isort rules would report the duplicate import, and the merged form is the state the Plan's AC-5 asserts.
- Move `PipelineRunResult` into `scripts/rag/models_result.py` instead: rejected - it is an in-process pipeline type whose annotations reference `StageResult`, which lives in `stage.py`, so the merge direction the Plan chose is the one that removes a `TYPE_CHECKING` import (Plan Design decision 1).

## Implementation

### Target file
`scripts/rag/pipeline.py`

### Procedure

1. In Plan Phase 1, read this file's import block after `piprev001`, `piprev003`, `piprev008`, and `piprev011` landed, and record whether the `rag.models_config` line is still present (Plan Phase 1).
2. Commit 2, only if the line is present: re-point it to `rag.models_data`, joining the existing `TwoStageFetchResult` import as `RagConfigImpl, TwoStageFetchResult` (Plan Phase 3, REQ-007, AC-3).
3. Commit 4: fold `PipelineRunResult` into the `rag.stage` import as `PipelineRunResult, StageResult` and delete the `from rag.types import PipelineRunResult` line (Plan Phase 5, REQ-007, AC-5).
4. Run `uv run ruff check .`, `uv run mypy scripts`, and `uv run pytest tests/rag/test_rag_pipeline.py -q` in the commit that edits this file (Plan Phase 3 and Phase 5 gate lists).

### Method

- Up to two import-line edits in a 600-line module; no statement, annotation, or call in the module changes.

### Details

- `from typing import cast` at `:25` is what `piprev011` `REQ-008` consumes together with the `rag.models_config` import; if that Plan landed, this file needs no commit 2 edit at all (Plan row evidence, `piprev011:REQ-008`).
- The merged `rag.stage` import keeps `StageResult` used by the pipeline's stage-record handling that `piprev008` left (seq 12's companion edits).

## Compatibility considerations

- Four closed Plans already edit this file, so every line number in this document is a re-location anchor rather than a fixed position - the import block is located by the module names it imports (Plan Phase 1 re-location rule).
- `tests/rag/test_rag_pipeline.py` has its own import rewires in commit 4 (seq 39), and `tests/rag/test_rag_pipeline_stage.py` in commit 2 (seq 13).

## Security considerations

- No behavior changes; the edits are import-graph only, so the pipeline's exception handling and fallback counters are untouched (Plan REQ-007).

## Rollback considerations

- Commit 4's fold is inside the pipeline-types unit, and commit 2's conditional join is inside the config unit, so each revert restores one import line and its module (Plan Release unit 2 and unit 4 reasons).

## Validation plan

- `rg -n "from rag\.types import" scripts/rag/pipeline.py` returns no match after commit 4, and `rg -n "^from rag\.stage import" scripts/rag/pipeline.py` reports one line listing `PipelineRunResult` and `StageResult` (AC-5).
- `rg -n "rag\.models_config" scripts/rag/pipeline.py` returns no match after commit 2 whether the line was re-pointed or already deleted by `piprev011` (AC-3).
- `uv run ruff check .` reports no isort finding for this file, and `uv run pytest tests/rag/test_rag_pipeline.py -q` is green with unchanged expectations (Plan Phase 3, Phase 5).

## Completion criteria

- `scripts/rag/pipeline.py` imports `PipelineRunResult` from `rag.stage` on a single `rag.stage` line, carries no `rag.types` or `rag.models_config` import, and the pipeline tests pass unchanged (REQ-007; AC-3, AC-5).

## Out of Scope

- the run body, fallback counters, and casts, which `piprev001`, `piprev003`, `piprev008`, and `piprev011` own; `scripts/rag/types.py` itself (seq 37); the lifecycle file's parallel fold (seq 12).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read the import block after the four gating Plans landed and record whether `:39` survives | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 3 - removes the second `augment_result` producer; Gated: plans/done/20261215-075115_piprev003_refiner-concern-split.md phase 2 - deletes the dead collaborator and setter; Gated: plans/done/20261215-101408_piprev008_unread-cross-run-counters.md phase 2 - removes both counter pairs and the misleading comment; Gated: plans/done/20261215-120829_piprev011_false-lazy-import-claims.md phase 4 - deletes this file's `rag.models_config` import and the two casts executed in piprev013 commits dceb572f1 |
| 2 | Commit 2 if `:39` survives: join `RagConfigImpl` with the `rag.models_data` import | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-3 executed in piprev013 commits dceb572f1 |
| 3 | Commit 4: fold `PipelineRunResult` into the `rag.stage` import | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-5 executed in piprev013 commits dceb572f1 |
| 4 | Run ruff, mypy, and the pipeline tests for the editing commit | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-3, AC-5 executed in piprev013 commits dceb572f1 |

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
- **Related target files**: `scripts/rag/pipeline.py`

## Execution Result (2026-12-16)
- Verified: the plan's conditional held - piprev011 `REQ-008` had already deleted `from rag.models_config import RagConfigImpl`, so commit 2 (39304e50e) left this file untouched, exactly as the row's 'expected state is commit 4 only' predicts. At execution HEAD the rag imports are `rag.exceptions`, `rag.llm_client`, `rag.models_data` (TwoStageFetchResult), `rag.models_result`, `rag.stage` (StageResult) at `:36-40`, and `rag.types` (PipelineRunResult) at `:42`.
- Executed in Commit 4 (dceb572f1): `:40` became `from rag.stage import PipelineRunResult, StageResult` and the `rag.types` line was deleted - an import-only change (AC-5), alphabetical order kept under the enabled isort config.
