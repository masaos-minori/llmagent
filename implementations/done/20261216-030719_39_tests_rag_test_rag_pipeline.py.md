## Goal

- Re-point the function-local `from rag.types import PipelineRunResult` at `tests/rag/test_rag_pipeline.py:357` to `rag.stage` in commit 4, with no assertion change (REQ-007).

## Scope

**Release unit**: pipeline in-process types merged

## Assumptions

- Verified at HEAD 146f02001: `:357` is an in-function import inside a test body, not a module-level import line, which is why the Plan's consumer scan names it separately: a `rg` pass over module-level import statements alone would miss it (Plan `## Adversarial Verification` consumer scan).
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 4 - that Plan updates this file's pipeline tests, rewriting the run-shape assertions the in-function import feeds
- `Gated`: `plans/done/20261215-101408_piprev008_unread-cross-run-counters.md` phase 3 - that Plan adds the replacement coverage and the reintroduction guard to this file, appending content that moves the line number recorded here
- The file's other rag imports (`SearchDiagnostics` from `rag.models_result`, stage and pipeline names) are untouched by this commit, and `piprev008` phase 3's reintroduction guard stays where that Plan left it (Plan row evidence).

## Design decisions

- Keep the import function-local and change only its module: the test deliberately imports inside the body to isolate the run path, and moving the line to module scope would change the test's structure (Plan row responsibility).
- Land it in commit 4 with the module deletion, because after commit 4 the name cannot be imported at all from the old path (Plan Release unit 4 reason).

## Alternatives considered

- Promote the import to the module's import block while re-pointing it: rejected - it changes the test's shape for no reason the Plan gives, and `AC-8` keeps the batch vocabulary-only.
- Delete the local import and let the module-level names resolve it: rejected - the file has no module-level `PipelineRunResult` import today, so the test would fail (Plan row evidence).

## Implementation

### Target file
`tests/rag/test_rag_pipeline.py`

### Procedure

1. Re-locate the in-function import by its surrounding test body, after `piprev001` phase 4 and `piprev008` phase 3 landed, and record the file's collected count (Plan Phase 1).
2. Rewrite the line as `from rag.stage import PipelineRunResult`, leaving it at the same place inside the test (Plan Phase 5, REQ-007).
3. Confirm the guard `piprev008` added and every assertion are byte-identical (Plan row responsibility).
4. Run `uv run pytest tests/rag/test_rag_pipeline.py -q` and `uv run ruff check tests/rag` (Plan Phase 5 gate list).

### Method

- One import-line module change inside a test body; no other edits.

### Details

- This is the only commit 4 rewire whose import is function-local, so the Plan's Phase 5 checklist must search inside test bodies, not only at module scope (Plan row evidence).
- `piprev008` phase 3 added the reintroduction guard that keeps the removed unread counters from returning; it lives in this file and this Plan must not disturb it (Plan row evidence).

## Compatibility considerations

- Two closed Plans edit this file before commit 4, so `:357` is a re-location anchor (Plan Phase 1 re-location rule).

## Security considerations

- No behavior change; the pipeline run-path assertions the file guards are unchanged.

## Rollback considerations

- Reverting commit 4 restores the import line together with `scripts/rag/types.py` (Plan Release unit 4 reason).

## Validation plan

- `rg -n "rag\.types" tests/rag/test_rag_pipeline.py` returns no match, and `rg -n "from rag\.stage import PipelineRunResult" tests/rag/test_rag_pipeline.py` returns one match at the same indentation depth as the old line (AC-5).
- `uv run pytest tests/rag/test_rag_pipeline.py -q` is green with the collected count `piprev008` left, plus zero from this Plan (Plan Phase 1 baselines, AC-8).

## Completion criteria

- The pipeline test's in-function import names `rag.stage`, the import stays function-local, and the file's assertions and guard are unchanged (REQ-007; AC-5).

## Out of Scope

- the reintroduction guard `piprev008` owns; the run-path assertions `piprev001` owns; the production append and deletion (seq 36, seq 37).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the in-function import after `piprev001` and `piprev008` landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 4 - updates this file's pipeline tests; Gated: plans/done/20261215-101408_piprev008_unread-cross-run-counters.md phase 3 - adds the reintroduction guard to this file executed in piprev013 commits dceb572f1 |
| 2 | Re-point the in-function import to `rag.stage` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-5 executed in piprev013 commits dceb572f1 |
| 3 | Run the pipeline tests and ruff | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-5, AC-8 executed in piprev013 commits dceb572f1 |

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
- **Related target files**: `tests/rag/test_rag_pipeline.py`

## Execution Result (2026-12-16)
- Verification delta: the file holds two function-local `from rag.types import PipelineRunResult` sites, at `:357` and `:387`, not the plan's single `:357` - piprev008 added a second run-shape test after this plan was written. Both were re-pointed to `rag.stage` in Commit 4.
- Executed in Commit 4 (dceb572f1); piprev011's `rag.models_config` site at `:39` is confirmed absent, which is why commit 2 did not touch this file (AC-3, AC-5). The module's tests pass unchanged (7111 passed in the REQ-011 run).
- Batch verification delta recorded here because no procedure row exists for it: two test modules created after this plan by the closed `piprev008` and `piprev009` Plans import `RagConfigImpl` (`tests/rag/test_removed_pipeline_counters.py:17`, `tests/rag/test_removed_rag_config_fields.py:23`), so commit 2 rewired 11 `rag.models_config` sites rather than the plan's nine, and `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41` names `PipelineRunResult.augment_result` and moved with the module in commit 4. REQ-007 covers stranded importers by content, and the commit messages of 39304e50e and dceb572f1 carry the evidence.
