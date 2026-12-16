## Goal

- Re-point `tests/rag/test_stage_lifecycle.py:21` to `rag.models_data` in commit 2 and fold `:25` into `:22`'s `rag.stage` import in commit 4, so the lifecycle test mirrors the two module moves its production module follows (REQ-007).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `:21` is `from rag.models_config import RagConfigImpl`, `:22` is `from rag.stage import PipelineContext`, and `:25` is `from rag.types import PipelineRunResult`; the file's 42 tests are the count the Plan records as its Phase 1 baseline.
- `Gated`: `plans/done/20261215-101408_piprev008_unread-cross-run-counters.md` phase 2 - that Plan removes the two tests that read the unread counters from this file, shrinking it and moving the import block and the counter assertions
- `Gated`: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` phase 5 - that Plan deletes `embed_retry` and `embed_workers` from this file's `RagConfigImpl(...)` constructions and fixture data, so the assertions this document's import line feeds are those `piprev009` left, not the HEAD ones recorded here
- The commit 4 fold merges `PipelineRunResult` into the `PipelineContext` line as `PipelineContext, PipelineRunResult`, which is isort order, and deletes the `rag.types` line (Plan row evidence).

## Design decisions

- Mirror the production file's two commits exactly - the config rewire in commit 2, the `rag.stage` fold in commit 4 - so each commit's test run proves the tree was importable at that commit (Plan Release unit 2 and unit 4 reasons).
- Change no assertion in either commit: the Plan's `AC-8` requires no changed expectation outside the one guard rewrite in seq 19, and this file's 42 tests are the strongest evidence the moves are vocabulary-only (Plan AC-8).

## Alternatives considered

- Do both edits in commit 4: rejected - commit 2 deletes `scripts/rag/models_config.py`, which strands `:21` immediately.
- Keep `PipelineRunResult` imported from `rag.types` and let `stage.py` import it back: rejected - `scripts/rag/types.py` is deleted in commit 4 (seq 37).

## Implementation

### Target file
`tests/rag/test_stage_lifecycle.py`

### Procedure

1. Re-locate the import block by content, after `piprev008` phases 2 and 3 and `piprev009` phase 5 landed, and record the file's collected count (Plan Phase 1).
2. Commit 2: rewrite `:21` as `from rag.models_data import RagConfigImpl` (Plan Phase 3, REQ-007, AC-3).
3. Commit 4: rewrite the `rag.stage` line as `from rag.stage import PipelineContext, PipelineRunResult` and delete the `from rag.types import PipelineRunResult` line (Plan Phase 5, REQ-007, AC-5).
4. Run `uv run pytest tests/rag/test_stage_lifecycle.py -q` after each commit and compare the collected count with the Phase 1 baseline (Plan Phase 3 and Phase 5 gate lists).

### Method

- One import-line module change in commit 2; one import-line merge plus one line deletion in commit 4; no body edits.

### Details

- `piprev008` deleted this file's two counter-reading tests and `piprev011` left the reintroduction guard in `tests/rag/test_rag_pipeline.py` (seq 39), so the collected count this file carries into commit 2 is smaller than the HEAD count recorded here (Plan Phase 1).
- The file also imports `SearchDiagnostics` from `rag.models_result`, which stays (Plan Predictable fallout check).

## Compatibility considerations

- Two closed Plans edit this file before this Plan, so every line number here is a re-location anchor (Plan Phase 1 re-location rule).

## Security considerations

- No behavior change; the edits are import paths.

## Rollback considerations

- Each edit sits in the commit whose deletion it follows, so a revert restores this file's import block to that commit's state (Plan Release unit 2 and unit 4 reasons).

## Validation plan

- `rg -n "rag\.models_config" tests/rag/test_stage_lifecycle.py` returns no match after commit 2, and `rg -n "rag\.types" tests/rag/test_stage_lifecycle.py` returns no match after commit 4 (AC-3, AC-5).
- `rg -n "^from rag\.stage import" tests/rag/test_stage_lifecycle.py` reports one line naming `PipelineContext` and `PipelineRunResult` after commit 4 (AC-5).
- `uv run pytest tests/rag/test_stage_lifecycle.py -q` is green after each commit with the collected count equal to the Phase 1 baseline plus zero (Plan AC-8).

## Completion criteria

- The lifecycle test imports `RagConfigImpl` from `rag.models_data` and `PipelineRunResult` from `rag.stage`, carries no `rag.models_config` or `rag.types` import, and its tests pass with unchanged expectations (REQ-007; AC-3, AC-5).

## Out of Scope

- the counter tests `piprev008` removes; the guard rewrite in `tests/agent/test_rag_get_cfg.py` (seq 19); the production module's parallel edits (seq 12).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import block and record the collected count after the gating Plans landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence; Gated: plans/done/20261215-101408_piprev008_unread-cross-run-counters.md phase 2 - deletes this file's two counter-reading tests; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 5 - deletes the two embedding fields this file's fixtures and constructions pass executed in piprev013 commits 39304e50e dceb572f1 |
| 2 | Commit 2: re-point the `RagConfigImpl` import to `rag.models_data` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-3 executed in piprev013 commits 39304e50e dceb572f1 |
| 3 | Commit 4: fold `PipelineRunResult` into the `rag.stage` import | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-5 executed in piprev013 commits 39304e50e dceb572f1 |
| 4 | Run the lifecycle tests after each commit and compare the collected count | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-3, AC-5, AC-8 executed in piprev013 commits 39304e50e dceb572f1 |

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
- **Related target files**: `tests/rag/test_stage_lifecycle.py`

## Execution Result (2026-12-16)
- Verified at HEAD 287ba4fb4: `rag.models_config` at `:22` (plan-cited `:21`) and `rag.types` at `:27` (plan-cited `:25`), both shifted by the piprev011 and piprev012 edits to this file; `rag.stage` at `:24`.
- Executed in two commits: `39304e50e` renamed the models_config line in place; `dceb572f1` folded the run-result type into `:24` as `PipelineContext, PipelineRunResult` and deleted the `rag.types` line. No assertion changed: the module stays at 42 collected tests, confirmed by the collect-only count at execution (59 collected across this file plus `test_removed_rag_names.py` and `tests/agent/test_rag_get_cfg.py`).
