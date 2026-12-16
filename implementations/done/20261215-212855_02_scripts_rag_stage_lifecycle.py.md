## Goal
- Populate `augment_result=ctx.augment_result` in the `PipelineRunResult` construction so the block the augment stage stored in the context leaves the stage loop (REQ-002: the lifecycle reads the stage product).

## Scope
**Release unit**: augment-block-producer

## Assumptions
- `ctx.augment_result` is set by `AugmentStage.run()` at `scripts/rag/stages/augment.py:54` on every path; when `reranked` is empty it is the empty boundary block (`scripts/rag/stage.py:51` declares the field with a `""` default). Verified unchanged.
- `tests/rag/test_stage_lifecycle.py` and `tests/rag/test_rag_pipeline_stage.py` pass unchanged (Plan Reference Files); their `augment_result` matches read the context, not the DTO.
- Overlaps with `piprev010`/`piprev013` on `scripts/rag/stage_lifecycle.py` are sequencing-only (separate commits, rebase whichever lands second).

## Design decisions
- The lifecycle reads `ctx.augment_result` at the single `PipelineRunResult` construction (`scripts/rag/stage_lifecycle.py:163-170`); no other carrier (return tuple, attribute on the lifecycle) is introduced — the DTO is the only value `run()` returns.

## Alternatives considered
- N/A: the Plan fixes this mechanism (`Implementation Intent`); alternatives would change the frozen Plan's design and belong to a Plan revision.

## Implementation
### Target file
`scripts/rag/stage_lifecycle.py`

### Procedure
1. In the `PipelineRunResult` construction inside `RagPipelineStageLifecycle.run()` (`:163-170`), add `augment_result=ctx.augment_result` after the `reranked=` argument (REQ-002).

### Method
- One keyword argument added to one existing construction; no control-flow change.

### Details
- Construction today: `queries`, `search_results`, `merged`, `reranked`, `stage_results=list(ctx.stage_results)`, `diagnostics=ctx.search_diagnostics` (verified against HEAD 146f02001).
- Keyword order should mirror the dataclass field order added by seq 01 (`augment_result` after `reranked`) for reviewability; the `stage_results` copy and the refiner-record join order after `run()` (REQ-007) must not change.
- `PipelineContext` construction at `:117` stays as is.

## Compatibility considerations
- Depends on seq 01 (`scripts/rag/types.py`): before it lands, this argument is a mypy error (unexpected keyword); the release unit `augment-block-producer` validates only after phases 1-6 land together.
- `tests/rag/test_stage_lifecycle.py` asserts DTO identity and the `AugmentStage` record; it must pass without any assertion removed (Plan AC-7).

## Security considerations
- N/A: no new data flow; the value is already built in-process at `scripts/rag/stages/augment.py:54`.

## Rollback considerations
- N/A: revert the commit; no data migration.

## Validation plan
- `uv run pytest tests/rag/test_stage_lifecycle.py -q`: green once seq 01 lands; the returned DTO carries the populated field (Plan Tests, REQ-001/REQ-002).
- `rg -n "augment_result" scripts` after the unit lands: the four contract sites of Plan AC-1 (declaration, stage write, lifecycle read, DTO field) plus the pipeline.py consumption line and seq 03's mandated docstring mentions (see the Step 3b correction recorded in seq 01).

## Completion criteria
- `PipelineRunResult` returned by `run()` carries the block the stage produced, and the `AugmentStage` status record stays a single `degraded` or `success` entry (Plan Tests).

## Out of Scope
- The DTO field definition (seq 01), pipeline-side consumption (seq 03), test mock updates (seq 04-06), and docs pages (seq 07-10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `augment_result=ctx.augment_result` to the `PipelineRunResult` construction | Completed | 20261216-133601 | 20261216-133613 | REQ-002, REQ-007 Files: scripts/rag/stage_lifecycle.py |
| 2 | Run the validation sequence (`rules/toolchain.md`); run tests only after seq 01 lands (release unit) | Completed | 20261216-133613 | 20261216-142603 | Plan AC-2, AC-7 release-unit allowed red: targeted run 8 failed/19764 passed, only the 8 mock-constructor tests (seq 04-06); mypy scripts green end-of-unit run: full suite 19775 passed/0 failed, diff-cover 100%, baseline 0 known failures |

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
- **Requirement ID**: REQ-002 (lifecycle carries the stage product); REQ-007 (record and join order preserved)
- **Source issue**: issues/20261214-204001_piprev001_augment-stage-output-unread.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-070915_piprev001_augment-stage-output-unread.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-212855
- **Related target files**: `scripts/rag/stage_lifecycle.py`
