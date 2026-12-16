## Goal

- Rewrite the DTO page so it names the modules that survive the two merges: drop `models_config.py` from the title and scope sentence and fold its section body into `models_data.py` in commit 2, and retitle the `types.py` section to `scripts/rag/stage.py` in commit 4 (REQ-009).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `:2` is the front-matter title `"DTO Models and Types (`scripts/rag/models_data.py`, `models_result.py`, `models_config.py`, `types.py`)"`, `:19` is the scope sentence naming the four modules, and the section headings are `## models_data.py` (`:21`), `## models_result.py` (`:84`), `## types.py` (`:93`), `## models_config.py` (`:103`), `## rag_pipeline_models.py` (`:109`).
- Verified at HEAD 146f02001: `:105` is `RagConfigImpl is the concrete implementation of the RagConfig Protocol (scripts/shared/types.py), defining the flat configuration contract ...` and `:107` is `Any object satisfying the RagConfig Protocol can be passed to RagPipeline ... This is NOT a file-format DTO ...`: the two lines that form the section body the Plan moves.
- Verified at HEAD 146f02001: `:97` is the `PipelineRunResult` entry and `:99-101` are the `StageResult` and `PipelineOutcome` entries, which stay correct because `scripts/rag/stage.py` already owns those two declarations (Plan row evidence).
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 9 - that Plan documents the DTO shape this page describes, rewriting the section text this document moves and retitles
- `Gated`: `plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md` phase 7 - that Plan updates this DTO page when it deletes the five dead result DTOs - its row records that the page title and section headings are left for this Plan to change - and deletes the `RagQuery` entry at `:95`, which moves every line number in the section list recorded here
- `Gated`: `plans/done/20261215-113740_piprev010_stage-name-vocabulary-mix.md` phases 1, 5 - that Plan captures this page's stage-name baseline in its phase 1 and updates its stage-name wording in its phase 5, both of which touch the section positions this document cites
- The `RagQuery` entry at `:95` is gone before this Plan runs, so the commit 4 retitle lands on a `## types.py` section holding only the `PipelineRunResult` entry (Plan row evidence, `piprev004` `REQ-005`).

## Design decisions

- Fold the `models_config.py` section body under `## models_data.py` rather than deleting it: the `RagConfig` Protocol relationship the two lines describe is still true after the merge, so the page loses a heading, not information (Plan Design decision 2, AC-7).
- Retitle the `types.py` section to name `scripts/rag/stage.py` in commit 4 instead of deleting the section: the `PipelineRunResult` documentation is the page's only description of the pipeline return type, and `piprev013`'s whole purpose is that the type now lives in `stage.py` (Plan row responsibility).
- Land the title, scope, and section changes for the config family in commit 2, and the `types.py` retitle in commit 4, so each commit's diff is a truthful description of that commit's code (Plan `## Documentation Impact`, Release unit 2 and unit 4 reasons).

## Alternatives considered

- Delete the `models_config.py` section and let the DTO page lose the Protocol paragraph: rejected - the paragraph is the page's explanation of why `RagPipeline` accepts any `RagConfig`-shaped object, and it becomes more true, not false, after the merge (Plan row evidence).
- Leave the `## types.py` heading in place after commit 4: rejected - the heading would name a deleted module, which is exactly the stale-documentation class this Plan exists to prevent (REQ-009).
- Move the pipeline-types documentation into `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` wholesale and delete the section here: rejected - the sibling page already carries the detailed entry (seq 41) and this page is the DTO index; the Plan keeps both pages' roles distinct (Plan `## Documentation Impact`).

## Implementation

### Target file
`docs/21_rag/rag_04_dto-models-types.md`

### Procedure

1. Re-locate the title, the scope sentence, and the five section headings by content, after `piprev001` phase 9, `piprev004` phase 7, and `piprev010` phase 5 landed (Plan Phase 1).
2. Commit 2: drop `models_config.py` from the title and the scope sentence; move the two-line section body out of `## models_config.py` into the end of the `## models_data.py` section; change the `rag.models_config.*` wording to `rag.models_data.*`; delete the now-empty heading (Plan Phase 3, REQ-009).
3. Commit 4: retitle `## types.py (scripts/rag/types.py)` to name `scripts/rag/stage.py`, and change the `scripts/rag/types.py` citations inside that section to `scripts/rag/stage.py` (Plan Phase 5, REQ-009).
4. Run `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` in each editing commit (Plan Validation plan).

### Method

- Two commit-scoped documentation edits in one page: three small text changes plus a section-body move in commit 2; one heading retitle and two citation re-points in commit 4.

### Details

- `docs/21_rag/rag_04_dto-models-types.md` is the only page naming all four modules, which is why the Plan routes every DTO-family documentation change through this row (Plan row evidence).
- The Frozen `piprev004` Plan records that its own edit leaves this page's title and section headings for `piprev013`, so the two Plans must not both rewrite the same heading (Plan row evidence, `piprev004` `:78`).
- The `## rag_pipeline_models.py` section (`:109`) documents the MCP-side config DTO and is not touched: that module is untouched by this Plan (Plan Predictable fallout check).

## Compatibility considerations

- Three closed Plans edit this page before this Plan, so every citation number in this document is a re-location anchor rather than a fixed position (Plan Phase 1 re-location rule).
- The page's cross-links to `rag_00_document-guide.md` (seq 21) and the shared types page (seq 22) must describe the same module names in the same commit.

## Security considerations

- No security property; the edit keeps the documentation truthful about which module owns which declaration.

## Rollback considerations

- Reverting commit 2 restores the title, the scope sentence, and the section; reverting commit 4 restores the heading and its citations together with `scripts/rag/types.py` (Plan Release unit 2 and unit 4 reasons).

## Validation plan

- `rg -n "models_config|types\.py" docs/21_rag/rag_04_dto-models-types.md` returns no match after commit 4, and the title names only `models_data.py` and `models_result.py` plus the MCP models file (AC-7).
- `rg -n "scripts/rag/stage.py" docs/21_rag/rag_04_dto-models-types.md` reports the retitled section and its re-pointed citations (AC-7).
- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` are green after each editing commit (Plan Validation plan, AC-7).

## Completion criteria

- The DTO page names only surviving modules, the `RagConfigImpl` documentation sits under `models_data.py`, the pipeline-types section names `scripts/rag/stage.py`, and the documentation gates are green (REQ-009; AC-7).

## Out of Scope

- the `models_result.py` and `rag_pipeline_models.py` sections; the helper and cache page's `7.4` entry (seq 41); the chapter-map row in the rag document guide (seq 21).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the title, scope sentence, and section headings after the three gating Plans landed | Completed | 2026-12-16 | 2026-12-16 | REQ-009 evidence; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 9 - rewrites this page's DTO section text; Gated: plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md phase 7 - updates this page and deletes its `RagQuery` entry; Gated: plans/done/20261215-113740_piprev010_stage-name-vocabulary-mix.md phases 1, 5 - edit this page's stage-name wording executed in piprev013 commits 39304e50e dceb572f1 |
| 2 | Commit 2: drop `models_config.py` and fold its section body under `models_data.py` | Completed | 2026-12-16 | 2026-12-16 | REQ-009, AC-7 executed in piprev013 commits 39304e50e dceb572f1 |
| 3 | Commit 4: retitle the `types.py` section to `scripts/rag/stage.py` and re-point its citations | Completed | 2026-12-16 | 2026-12-16 | REQ-009, AC-5, AC-7 executed in piprev013 commits 39304e50e dceb572f1 |
| 4 | Run the docs quality and rag docs consistency gates in each commit | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-7 executed in piprev013 commits 39304e50e dceb572f1 |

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
- **Requirement ID**: REQ-009
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `docs/21_rag/rag_04_dto-models-types.md`

## Execution Result (2026-12-16)
- Verification at HEAD 287ba4fb4: piprev004 and piprev010 had already edited this page, so the section anchors moved - `## types.py` at `:86` (plan-cited `:93`), `## models_config.py` at `:94` (plan `:103`), and the `rag.models_config.*` reference at `:98` (plan `:107`); the `scripts/rag/types.py` citation inside the types section is indeed gone (piprev004 deleted it), leaving the section heading as the only stale name.
- Executed in two commits. `39304e50e`: the title and scope sentence drop `models_config.py`, and the `models_config.py` section body moves into the `models_data.py` section as a `RagConfigImpl` subsection with its `rag.models_data.*` reference (REQ-009). `{C4}`: the title and scope sentence name `stage.py`, and the `## types.py` heading becomes `## stage.py` (`scripts/rag/stage.py`); the PipelineRunResult, StageResult and PipelineOutcome entries are unchanged because they carry no module citation.
- Gates: `check_docs_quality.py` and `check_docs_consistency.py --domain rag` clean in both commits; the delegation the plan cites (piprev004: only piprev013 changes these headings) was honoured - no other plan touched the title or headings.
