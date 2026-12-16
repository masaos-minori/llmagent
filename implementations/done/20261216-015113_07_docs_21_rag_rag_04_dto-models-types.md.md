## Goal

- Rewrite the final sentence of the `StageResult` entry in `docs/21_rag/rag_04_dto-models-types.md` (`:99` at HEAD 146f02001) so it names `RefinerStageName` instead of `PipelineStageName`, keeping the sentence's split structure: stage class name for stage objects, the single enum value for the refiner record (REQ-007).

## Scope

**Release unit**: documentation and hand-off

## Assumptions

- Verified at HEAD 146f02001: `docs/21_rag/rag_04_dto-models-types.md:99` is the `StageResult` entry ending "`stage_name` is the stage class name for a stage object and the `PipelineStageName` value for the refiner record."; this is the only match `rg -n "PipelineStageName" docs config registry tools` returns (Consumer scan). Matches the Plan's recorded evidence.
- `Gated`: `plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md` phase 7 - that Plan's Phase 7 rewrites this page (deletes the three dead enum entries), so the `StageResult` entry's final position and wording are re-located against its landed state (Plan Scope `Depends on` bullets; procedure `implementations/20261215-221251_08_docs_21_rag_rag_04_dto-models-types.md.md`).
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 9 - that Plan also edits this page's DTO documentation (its Phase 9, procedure `implementations/20261215-212855_09_docs_21_rag_rag_04_dto-models-types.md.md`), so both landed edits precede this sentence rewrite (Plan Assumptions 6: both docs pages are Plan-last phases precisely because a sentence added here can land in a paragraph another Plan rewrites).
- The page's remaining `status` and `fallback_reason` wording in the same entry is not this row's target and stays as landed.

## Design decisions

- Only the final sentence changes (REQ-007): the page already documents the vocabulary split as intended behavior, and the row's whole job is to make the page name the declaring enum that now exists, not to restate the DTO contract.
- Wording must match seq 01's module docstring and seq 08's vocabulary sentence so the three texts describe one design in the same terms (Plan Assumptions: rename is value-preserving, docs must not recreate the drift).

## Alternatives considered

- Deleting the `stage_name` clause from the page instead of rewriting it: rejected - the split is intentional behavior under Decision A and AC-5 requires the page to name `RefinerStageName` in prose.
- Landing this sentence in the rename commit (a literal reading of REQ-007's "in the same commit"): resolved against the Plan's own sequencing sections - `Implementation Intent` (commit 4), `Implementation steps` 5, and the `Release units` (phases 5, 6) all place both docs rewrites in the final commits because the page is also edited by the `piprev001` and `piprev004` Plans (Plan Assumptions 6), and AC-1/AC-5 verify the final state, so the sentence lands in the Plan's Phase 5 commit after both gated edits.

## Implementation

### Target file
`docs/21_rag/rag_04_dto-models-types.md`

### Procedure

1. After the gated `piprev004` Phase 7 and `piprev001` Phase 9 commits have landed, re-locate by content the `StageResult` entry (the bolded entry beginning "**StageResult** - A `TypedDict` recorded once per stage per run...") and its final sentence naming the stage-name vocabulary (Plan Phase 1).
2. Rewrite that final sentence so it reads "the stage class name for a stage object and the `RefinerStageName` value for the refiner record", changing no other sentence of the entry (Plan Phase 5, REQ-007).
3. Run `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag`, then `rg -n "RefinerStageName|PipelineStageName" docs` (Plan Phase 5, Validation plan).

### Method

- One-sentence rewrite; the proof is the docs checkers plus the docs scan showing the page names only the new enum.

### Details

- Keep the backtick code formatting style of the page for the enum name, matching the current sentence's formatting of `PipelineStageName`.
- `docs/21_rag/rag_05_04-error-handling-reference.md:139` (`dependency_failed:<failed stage class name>`) and `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` stay unchanged and are recorded as unchanged rather than silently skipped (REQ-008, Documentation Impact).

## Compatibility considerations

- `docs/00_index.md:182` ("RAG types / repository / LLM utils") routes this task here; the row's scope is bounded by that mapping and seq 08 covers the `:183` page (Documentation Impact).
- The page is the docs-side match AC-1's scan sweep includes; after this row no docs page names the old enum (AC-1).

## Security considerations

- None; documentation-only row.

## Rollback considerations

- Plan commit 4 is a single-sentence docs commit; reverting it leaves the code rename intact and only restores the stale sentence, which is why it is the Plan's second-to-last commit (Plan Dependency graphing).

## Validation plan

- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` report no issues (row Validation Status, AC-5).
- `rg -n "RefinerStageName|PipelineStageName" docs` shows `RefinerStageName` in this page (and in `rag_03_03` after seq 08) with no `PipelineStageName` match (Validation plan, AC-5).
- `git diff` shows `docs/21_rag/rag_05_04-error-handling-reference.md` and `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` unchanged (AC-5).

## Completion criteria

- The `StageResult` entry's final sentence names `RefinerStageName`, no docs page names `PipelineStageName`, and both docs checkers report no issues (REQ-007; AC-5).

## Out of Scope

- The three dead enum entry deletions on this page (Frozen `piprev004` Plan phase 7); the `PipelineRunResult` field documentation (Frozen `piprev001` Plan phase 9); the vocabulary sentence on the diagnostics page (seq 08); `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:78` and `docs/21_rag/rag_05_04-error-handling-reference.md:139`, which remain true under Decision A (REQ-008).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the StageResult entry's final sentence after both gated docs edits landed (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | StageResult entry at :90 after the gated piprev004/piprev001 edits, recorded drift |
| 2 | Rewrite the final sentence to name `RefinerStageName` (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | executed in Commit 1 5e3756f56 per REQ-007 same-commit rule; deviation from the five-commit sketch recorded in Execution Result |
| 3 | Run the docs quality and consistency checkers and the docs name scan (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | check_docs_quality and check_docs_consistency --domain rag clean; docs scan names only RefinerStageName |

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
- **Source issue**: issues/done/20261214-204010_piprev010_stage-name-vocabulary-mix.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-113740_piprev010_stage-name-vocabulary-mix.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-015113
- **Related target files**: `docs/21_rag/rag_04_dto-models-types.md`

## Execution Result (2026-12-16)
- Verification at HEAD e76862bbe: both gated docs edits had landed (piprev004 phase 7 page rewrite, piprev001 phase 9 `StageResult`/`PipelineRunResult` region edit) and the `StageResult` entry sits at `:90`, not `:99`.
- Deviation recorded: the sentence landed in the rename commit, not as a separate Commit 4. REQ-007 states the rewrite happens "in the same commit as REQ-002 and REQ-003", and the Plan's Dependency graphing note requires the sentence not to survive a commit in which the class it names no longer exists; the Implementation Intent's five-commit sketch contradicts both and the requirement text was followed. No commit ever documented a class name that no longer existed.
- Executed in Commit 1 (5e3756f56): the final sentence names `RefinerStageName`; `check_docs_quality.py` and `check_docs_consistency.py --domain rag` reported no issues; `rg -n "RefinerStageName|PipelineStageName" docs` names only the new enum (AC-5).
