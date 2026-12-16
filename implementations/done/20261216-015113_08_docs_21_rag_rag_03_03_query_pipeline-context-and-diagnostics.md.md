## Goal

- Add one sentence to the `stage_results` paragraph of `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` (`:53` area at HEAD 146f02001) stating the two vocabularies of `stage_results[].stage_name` - stage class name for the lifecycle-recorded stages, the single declared `RefinerStageName.REFINER` value for the refiner record - and that `timings` keys are the class names (REQ-007).

## Scope

**Release unit**: documentation and hand-off

## Assumptions

- Verified at HEAD 146f02001: the section `### 4.3 get_diagnostics() Return Value` documents the grouping (`stage_results`, `timings`) at `:47`, and the paragraph at `:53` begins "`RagPipeline.run()` records one immutable `StageResult` (`stage_name`, `status`, `elapsed_seconds`, `fallback_reason`) per stage" and never states which vocabulary the names carry - the Issue's Documentation Impact gap; page has 59 lines. Matches the Plan's recorded evidence.
- `Gated`: `plans/done/20261215-101408_piprev008_unread-cross-run-counters.md` phase 4 - that Plan's Phase 4 adds a per-run ownership sentence to this same page (procedure `implementations/20261216-000651_07_docs_21_rag_rag_03_03_query_pipeline-context-and-diagnostics.md.md`), so the paragraph is re-located against its landed state (Plan Scope `Depends on` bullets).
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 8 - that Plan's Phase 8 ("Context documentation") also edits this page (procedure `implementations/20261215-212855_08_docs_21_rag_rag_03_03_query_pipeline-context-and-diagnostics.md.md`) before this sentence lands (Plan Assumptions 6: both docs pages are Plan-last phases).
- The class-name fact the sentence states is production-pinned: `scripts/rag/stage_lifecycle.py:73` writes `self.last_timings[stage.__class__.__name__]` and `:76` names the record from the stage class (Plan Reference Files); this row documents that landed behavior without editing it.

## Design decisions

- One sentence in the existing paragraph (REQ-007): the page already describes the payload keys; the missing piece is the vocabulary statement, so the row adds prose rather than a new section or table.
- The sentence must state both halves (class names plus the single declared refiner value) so the page cannot be read as claiming a full enum coverage - the same honesty the enum rename itself delivers (Plan Design decision 1).

## Alternatives considered

- Adding the vocabulary note to `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` instead: rejected - that page's `:78` already names the `refiner` stage name and remains accurate (REQ-008), and the `docs/00_index.md:183` routing puts the payload-vocabulary statement on this page (row Repository Evidence).
- Restating the whole `stage_results` contract here: rejected as scope creep - the DTO page (seq 07) owns the `StageResult` entry; this page only names the vocabularies of the keys it documents.

## Implementation

### Target file
`docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`

### Procedure

1. After the gated `piprev001` Phase 8 and `piprev008` Phase 4 commits have landed, re-locate by content the paragraph beginning "`RagPipeline.run()` records one immutable `StageResult`" in the `get_diagnostics()` section (Plan Phase 1).
2. Add one sentence to that paragraph stating that `stage_results[].stage_name` carries the stage class name for the lifecycle-recorded stages and the single declared `RefinerStageName.REFINER` value for the refiner record, and that `timings` keys are the class names (Plan Phase 5, REQ-007).
3. Run `uv run python tools/check_docs_quality.py`, then `rg -n "RefinerStageName|PipelineStageName" docs` (Plan Phase 5, Validation plan).

### Method

- One sentence insertion; the proof is the docs checkers plus the docs scan showing the page names only the new enum.

### Details

- Use the exact member spelling `RefinerStageName.REFINER` so the prose matches the guard assertions (seq 06) and the seq 01 docstring.
- Keep the canonical status words (`success`, `degraded`, `skipped`, `disabled`, `failure`) in the paragraph untouched (REQ-008: `StageStatus` unchanged).
- The `timings` clause must say the keys are class names, mirroring `scripts/rag/stage_lifecycle.py:73` - this is also the fact that makes the follow-up issue of `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py:240,274` reviewable (REQ-009 first follow-up).

## Compatibility considerations

- `docs/00_index.md:183` ("RAG stage status / diagnostics / error handling") routes this task here (row Repository Evidence).
- The page is a run-and-edit target of two earlier Frozen Plans; landing last (unit 3) means the wording check sees all three Plans' sentences in place (Plan Release units 3).

## Security considerations

- None; documentation-only row.

## Rollback considerations

- Plan commit 5 (the final commit) is this single-sentence docs change; reverting it leaves every code and test change intact (Plan Implementation Intent).

## Validation plan

- `uv run python tools/check_docs_quality.py` reports no issues (row Validation Status, AC-5); `check_docs_consistency.py --domain rag` runs at the Plan level (AC-7).
- `rg -n "RefinerStageName|PipelineStageName" docs` shows only `RefinerStageName` matches in `rag_04` and this page (Validation plan, AC-5).
- `uv run python -m tools.check_compat_shims --check-doc-symbols` keeps "All checks passed" with the new doc symbol reference (AC-7).

## Completion criteria

- The paragraph states both vocabularies of `stage_results[].stage_name` and the class-name rule for `timings` keys in prose, the docs checkers report no issues, and no docs page names `PipelineStageName` (REQ-007; AC-5).

## Out of Scope

- The `StageResult` DTO entry rewrite (seq 07); the per-run ownership sentence (Frozen `piprev008` Plan phase 4); the augment-stage page's `refiner` mention (unchanged, REQ-008); the MCP timings fixture mismatch (follow-up Issue row of the Plan, REQ-009 - that test file is not edited here).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the StageResult paragraph after both gated docs edits landed (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | paragraph at :53 after the gated piprev001/piprev008 edits |
| 2 | Add the two-vocabulary sentence for `stage_results[].stage_name` and `timings` keys (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | executed in Commit 4 290d1adb6, the Plan final docs commit |
| 3 | Run the docs quality checker and the docs name scan (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | check_docs_quality clean; docs scan names only RefinerStageName |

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
- **Related target files**: `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`

## Execution Result (2026-12-16)
- Verification at HEAD e76862bbe: both gated edits landed (piprev001 phase 8 context edits, piprev008 phase 4 per-run ownership sentence in the 4.3 paragraph area); the `RagPipeline.run()` paragraph sits at `:53` as recorded; the page is longer than the recorded 59 lines.
- Executed in Commit 4 (290d1adb6, the Plan's final docs commit): the vocabulary sentence was added after the canonical-statuses sentence stating both halves - the stage class name for lifecycle-recorded stages and the single declared `RefinerStageName.REFINER` value for the refiner record - and the class-name rule for `timings` keys; `check_docs_quality.py` reported no issues and the docs scan names only `RefinerStageName` on this page and `rag_04` (AC-5).
