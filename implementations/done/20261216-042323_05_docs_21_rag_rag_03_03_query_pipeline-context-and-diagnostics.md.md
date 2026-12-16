## Goal

- Restate the `stage_results` bullet of the context-and-diagnostics page in writer view so it matches the convention of the bullets around it and the `StageResult` docstring this Plan rewrote in the same batch, touching no other line of the page (REQ-007).

## Scope

**Release unit**: documentation agrees with the code

## Assumptions

- Verified at HEAD 146f02001: the field list spans `:29-36`; every other field bullet is writer view (`written by MqeStage`, `written by SearchStage`, ..., `replaced by SearchStage with a new SearchDiagnostics object`), and `:35` reads `- `stage_results` — appended by `RagPipeline.run()`` - the single misattributed line.
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 3 - that Plan's docs row edits `:34` of the same field list (the `augment_result` bullet), so this document must apply after that Plan's wording is in the tree
- `Gated`: `plans/done/20261215-101408_piprev008_unread-cross-run-counters.md` phase 3 - that Plan's docs row adds a sentence in the `:45-49` section of the same page
- `Gated`: `plans/done/20261215-113740_piprev010_stage-name-vocabulary-mix.md` phase 3 - that Plan's docs row adds the `stage_results` vocabulary sentence to this page and region, which this restatement must not disturb
- The wording must reuse the two writer names doc 04 wrote into `scripts/rag/stage.py` in the previous commit: `RagPipelineStageLifecycle.run()` and `AugmentRefiner` (Plan Dependency graphing).

## Design decisions

- One-bullet diff: the page is a three-owner region (`piprev001`, `piprev008`, `piprev010` each own a row), so this document's edit is confined to the `stage_results` bullet line and AC-6 asserts that scope (Plan Risks).

## Alternatives considered

- Restating the whole field list in writer view: rejected - every other bullet is already writer view and the other three owners' rows would collide (Plan row evidence).
- Leaving the bullet in caller view while only fixing the source docstring: rejected - the page is the surface a reader copies into new code, and the Issue's owner decision adopts writer view for both surfaces (Plan Design decision 2).

## Implementation

### Target file
`docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`

### Procedure

1. Read this page after the three docs-row owners (`piprev001`, `piprev008`, `piprev010`) and doc 04's code commit have landed, and re-locate the `stage_results` bullet by its content anchor `` - `stage_results` — appended by `` (Plan Phase 3).
2. Restate the bullet in writer view: appended per stage by `RagPipelineStageLifecycle.run()` and by `AugmentRefiner` for the refiner record, matching the wording doc 04 wrote into `scripts/rag/stage.py` and the em-dash style of the surrounding bullets, and touch no other line of the page (Plan Phase 3, REQ-007, AC-6).
3. Run the validation commands below in the documentation commit (Plan Phase 3 gates).

### Method

- One bullet line rewritten in place in a documentation page; no other line of the page changes.

### Details

- The bullet must stay a single line (or the same wrap the list uses) so `git diff -- <page>` shows exactly one changed bullet (AC-6, Plan Validation plan "Docs page is one bullet").
- `docs/00_index.md:183` ("RAG stage status / diagnostics / error handling") names this page as the task-scope documentation target (Plan Reference Files).

## Compatibility considerations

- The page is edited by three other closed Plans' rows; this document runs after all three and AC-6's single-bullet assertion is the collision guard (Plan Risks).
- The docs checkers were clean for `docs/21_rag` at evidence time, which is what makes the corrected bullet's consistency measurable (Plan Validation quality baseline).

## Security considerations

- No behavior changes; documentation wording only (Plan REQ-007).

## Rollback considerations

- The edit is its own commit in the unit `documentation agrees with the code`, so it can be re-sequenced or reverted without touching the code commit (Plan Release unit 2 reason).

## Validation plan

- `rg -n "recorded by RagPipeline.run()" scripts/rag/stage.py` returns no match and `rg -n "RagPipelineStageLifecycle" scripts/rag/stage.py docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` names the writer in both files (AC-6).
- `git diff -- docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` shows only the `stage_results` bullet line changed (AC-6).
- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` report no issues (Plan Phase 3).

## Completion criteria

- The page's `stage_results` bullet names the same writers as `StageResult`'s docstring, the page diff is one bullet, and both docs checkers are clean (REQ-007; AC-6).

## Out of Scope

- every other bullet and section of the page (`piprev001`, `piprev008`, `piprev010` own their rows), the source docstrings (docs 01-04), and the vocabulary sentence `piprev010` adds.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the `stage_results` bullet after the three docs-row owners and doc 04 landed | Completed | 2026-12-16 | 2026-12-16 | re-located by content anchors after all gating Plans landed (drift recorded: pipeline.py class-docstring chain now :74, run() :146, empty-return :179-180, rg -c rag/augment.py = 0 (import dotted; plan cited 1 at HEAD), stage_lifecycle run() docstring :111 and REPLAgent comment :136, StageResult class at :30, docs bullet at :35) |
| 2 | Restate the bullet in writer view matching doc 04's wording | Completed | 2026-12-16 | 2026-12-16 | bullet :35 restated in writer view naming RagPipelineStageLifecycle.run() and AugmentRefiner, matching doc 04's wording, in commit 876d8595d |
| 3 | Run the docs checkers and the one-bullet diff assertion in the documentation commit | Completed | 2026-12-16 | 2026-12-16 | page diff exactly one bullet; RagPipelineStageLifecycle named in stage.py docstring and page bullets; check_docs_quality and check_docs_consistency --domain rag report no issues |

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
- **Requirement ID**: REQ-007
- **Source issue**: issues/20261214-204014_piprev014_stale-docstring-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-160317_piprev014_stale-docstring-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-042323
- **Related target files**: `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 3b2d4ee8f: the bullet sits at `:35` with no drift; the three owners' post-edit states were read - `:34` is `piprev001`'s writer-view `augment_result` bullet, the `:37-41` continuation is `piprev010`-adjacent `SearchDiagnostics` text, and `:47` plus the `:53` vocabulary sentence carry `piprev008`'s and `piprev010`'s edits; none is touched by this document.
- Executed in commit 876d8595d: the bullet now reads `- `stage_results` — appended per stage by `RagPipelineStageLifecycle.run()` and by `AugmentRefiner` for the refiner record`, reusing doc 04's two writer names and the list's em-dash style as a single-line bullet; the page diff is exactly this one bullet line.
- Gates in the documentation commit: `recorded by RagPipeline.run()` 0 matches in `scripts/rag/stage.py`; `RagPipelineStageLifecycle` matches in both files (docstring `:31`, bullets `:34` and `:35`); `pipeline.py`'s `Updates ``self.last_stage_results``` unchanged, proving the accurate self-view sentence was not "fixed"; `check_docs_quality.py` and `check_docs_consistency.py --domain rag` report no issues.
