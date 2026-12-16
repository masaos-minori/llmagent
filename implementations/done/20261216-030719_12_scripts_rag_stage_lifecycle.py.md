## Goal

- Re-point `scripts/rag/stage_lifecycle.py`'s `RagConfigImpl` import to `rag.models_data` in commit 2 and fold its `PipelineRunResult` import into the `rag.stage` import in commit 4, so the lifecycle module carries one import line per rag module (REQ-007).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: the live import block is `:15-26`: `rag.enums` `:15`, `rag.llm_client` `:16`, `rag.models_config` `:17`, `rag.models_data` `:18` (`TwoStageFetchResult`), `rag.models_result` `:19` (`SearchDiagnostics`), `rag.stage` `:20` (`PipelineContext, PipelineStage, StageResult`), `rag.stages.augment` to `rag.stages.search` `:21-25`, and `rag.types` `:26` (`PipelineRunResult`); the module never imports `rag.exceptions`.
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 2 - that Plan makes the lifecycle read the augment stage's product, editing this file's stage-record handling below the imports this document re-points and folds
- `Gated`: `plans/done/20261215-101408_piprev008_unread-cross-run-counters.md` phases 2, 5 - those Plans remove both counter pairs from this file and add the reintroduction guard, changing the region this document's fold lands beside
- `Gated`: `plans/done/20261215-120829_piprev011_false-lazy-import-claims.md` phase 4 - that Plan rewrites this file's lazy-import comment and cast lines in the same import block this document folds
- `piprev005`'s `__all__` edit lands in `scripts/rag/stage.py` (seq 36), not here: this file's imports name concrete names, not `*`, so the merged `__all__` changes nothing in this file (Plan rows for seq 12 and seq 36).

## Design decisions

- Join each moved name into the existing line for its module rather than editing a line in place: `:17` becomes part of `:18` and `:26` becomes part of `:20`, which is what reduces this module's rag import lines from eight to six (Plan REQ-007, Design decision 1).
- Split the two edits across the commits that make them necessary - commit 2 for the config move, commit 4 for the pipeline-types move - so no commit leaves a dangling import (Plan row responsibility, Release unit 2 and unit 4).

## Alternatives considered

- Wait and do both rewires in commit 4: rejected - commit 2 deletes `scripts/rag/models_config.py`, and a lifecycle module that still imports it cannot run, so the Plan's four-commit structure would be untestable at commit 2 (Plan Phase 3 gate list).
- Keep `PipelineRunResult` imported from `rag.types` and import `rag.types` from `stage.py`: rejected - `rag.types` is deleted in commit 4, and `stage.py` becomes the declaring module (seq 36, seq 37).

## Implementation

### Target file
`scripts/rag/stage_lifecycle.py`

### Procedure

1. Re-locate the import block by the module names it imports, after `piprev001` phase 2, `piprev008` phases 2 and 5, and `piprev011` phase 4 landed (Plan Phase 1).
2. Commit 2: merge the `RagConfigImpl` import into the `rag.models_data` line as `RagConfigImpl, TwoStageFetchResult` and delete the `rag.models_config` line (Plan Phase 3, REQ-007, AC-3).
3. Commit 4: merge `PipelineRunResult` into the `rag.stage` line as `PipelineContext, PipelineRunResult, PipelineStage, StageResult` and delete the `rag.types` line (Plan Phase 5, REQ-007, AC-5).
4. Run `uv run pytest tests/rag/test_stage_lifecycle.py -q`, `uv run mypy scripts`, and `uv run ruff check scripts/rag` in each editing commit (Plan Phase 3 and Phase 5 gate lists).

### Method

- Two import-line merges and two line deletions across two commits; no body statement changes.

### Details

- The merged `rag.stage` line lists four names in isort order, and `SearchDiagnostics` stays on the `rag.models_result` line, which is the module 19 import sites already use (seq 36, Plan row evidence).
- `piprev011` rewrites this file's lazy-import comment and cast lines in the same block, so the merged lines must be written against the post-`piprev011` text rather than the HEAD text recorded here (Plan Phase 1).

## Compatibility considerations

- The module's stage-record handling was reshaped by `piprev001` (augment product read) and `piprev008` (counter removal), so the Plan's AC-8 whole-batch comparison expects their test deltas before this Plan's three (Plan Phase 6).
- `tests/rag/test_stage_lifecycle.py` mirrors both edits in the same commits (seq 17).

## Security considerations

- No exception-handling change: the module still catches what it catches today, and this Plan touches only its imports (Plan REQ-007).

## Rollback considerations

- Each merge is inside the unit whose deletion it follows, so reverting commit 2 or commit 4 restores exactly that commit's import pair (Plan Release unit 2 and unit 4 reasons).

## Validation plan

- `rg -n "^from rag\.models_data import" scripts/rag/stage_lifecycle.py` reports one line naming `RagConfigImpl` and `TwoStageFetchResult`, and `rg -n "rag\.models_config" scripts/rag/stage_lifecycle.py` returns no match after commit 2 (AC-3).
- `rg -n "^from rag\.stage import" scripts/rag/stage_lifecycle.py` reports one line naming `PipelineContext`, `PipelineRunResult`, `PipelineStage`, and `StageResult`, and `rg -n "rag\.types" scripts/rag/stage_lifecycle.py` returns no match after commit 4 (AC-5).
- `uv run pytest tests/rag/test_stage_lifecycle.py -q` is green with the collected count `piprev008` left plus none added by this Plan, and `uv run ruff check scripts/rag` reports no isort finding (Plan Phase 1 baselines, AC-8).

## Completion criteria

- `scripts/rag/stage_lifecycle.py` has one `rag.models_data` import naming `RagConfigImpl` and one `rag.stage` import naming `PipelineRunResult`, and carries no `rag.models_config` or `rag.types` import (REQ-007; AC-3, AC-5).

## Out of Scope

- the stage-record and counter logic `piprev001`, `piprev008`, and `piprev011` own; `scripts/rag/stage.py`'s `__all__` (seq 36); `scripts/rag/models_result.py`, which this Plan verifies needs no edit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import block after the three gating Plans landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 2 - edits this file's stage-record handling; Gated: plans/done/20261215-101408_piprev008_unread-cross-run-counters.md phases 2, 5 - removes this file's counter pairs; Gated: plans/done/20261215-120829_piprev011_false-lazy-import-claims.md phase 4 - rewrites this file's lazy-import comment and casts executed in piprev013 commits 39304e50e dceb572f1 |
| 2 | Commit 2: merge `RagConfigImpl` into the `rag.models_data` import | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-3 executed in piprev013 commits 39304e50e dceb572f1 |
| 3 | Commit 4: merge `PipelineRunResult` into the `rag.stage` import | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-5 executed in piprev013 commits 39304e50e dceb572f1 |
| 4 | Run the lifecycle tests, mypy, and ruff in each commit | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-3, AC-5 executed in piprev013 commits 39304e50e dceb572f1 |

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
- **Related target files**: `scripts/rag/stage_lifecycle.py`

## Execution Result (2026-12-16)
- Verified at HEAD 287ba4fb4: the import block measured at `:13-23` (plan-cited `:15-26`), with `rag.models_config` at `:15` beside `rag.models_data` at `:16` and `rag.types` at `:23` beside `rag.stage` at `:17`; the module still imports no `rag.exceptions` (piprev011's claim confirmed).
- Executed in two commits as the row states: `39304e50e` folded `RagConfigImpl` into the models_data line as `RagConfigImpl, TwoStageFetchResult`; `dceb572f1` folded `PipelineRunResult` into the rag.stage line as `PipelineContext, PipelineRunResult, PipelineStage, StageResult`. Only import lines changed.
