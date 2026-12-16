## Goal

- Rewrite six docstring and comment regions of `scripts/rag/pipeline.py`: extend the module docstring's summary line and the Pipeline order list to five stages, add the `rag/augment.py` row to the Module layout block, extend the `RagPipeline` class docstring chain and `run()`'s docstring chain (keeping the `on_clear` clause), and delete `no cache hit` from `augment()`'s empty-return list, re-locating every region by content (REQ-001, REQ-002, REQ-003, REQ-008).

## Scope

**Release unit**: code surface states the real pipeline

## Assumptions

- Verified at HEAD 146f02001: `:4` is the four-stage summary line ending `Cross-Encoder rerank.`; `:6-11` is the `[1]`-`[4]` Pipeline order list; the Module layout block spans `:12-20` and ends with the `rag/pipeline.py` row; `:80` is the class docstring's four-stage chain; `:82` is the `Wraps RagLLM, RagRepository, and RagScorer` sentence this document does not touch; `:156` is `run()`'s docstring `Execute MQE→search→RRF→rerank on an open DB; returns PipelineRunResult; on_clear() called on exit.`; the `no cache` phrase wraps over `:191-192`; `:196` is the fallback-chain step 2 naming `refine_context()`; `:208` is the `Updates ``self.last_stage_results``` line this document does not touch; `rg -c "rag/augment.py"` is 1 and `rg -c "on_clear"` is 6.
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 3 - that Plan removes the second `augment_result` producer from this file's `augment()`, editing the region that holds the empty-return list this document rewrites
- `Gated`: `plans/done/20261215-075115_piprev003_refiner-concern-split.md` phase 2 - that Plan deletes the dead refiner collaborator and setter from this file's constructor region, renames `refine_context` to `refine_reranked_chunks` (new), and edits the `augment()` docstring block at `:194-197` that contains this document's step 2 wording and cache-line deletion
- `Gated`: `plans/done/20261215-101408_piprev008_unread-cross-run-counters.md` phase 2 - that Plan removes both unread cumulative counter pairs and the misleading comment from this file, shrinking the body under every anchor this document cites
- `Gated`: `plans/done/20261215-120829_piprev011_false-lazy-import-claims.md` phase 4 - that Plan's `REQ-008` deletes this file's `from typing import cast` and `from rag.models_config import RagConfigImpl` imports, which is the largest single source of line drift for the regions this document edits
- `Gated`: `plans/done/20261215-140156_piprev013_merge-small-rag-modules.md` phase 4 - that Plan merges `scripts/rag/types.py` and `scripts/rag/enums.py` families, re-pointing this file's imports and moving the line numbers of every region below the import block
- Every region is located by its content anchor (the `Module layout:` block header, the `Pipeline order:` list, the class docstring's first line, `run()`'s chain sentence, the `Return values:` empty-string bullet, the `Fallback chain` step 2), never by a literal line number: the five gating Plans above move lines in this file (Plan Assumptions re-location rule).
- `tools/check_docstrings.py` checks this file's module docstring and already grandfathers it as `empty description` (`tools/check_docstrings_baseline.txt:225` at HEAD); the summary-line and list edits must not change that violation kind (Plan Design decision 4).

## Design decisions

- Edit all three chain statements (`:4`, `:80`, `:156`) plus the `[5]` entry and the layout row, not only the two the Issue names: leaving `:80` would make this file's own class docstring contradict its module docstring (Plan Design decision 1).
- Keep `:82` (`Wraps RagLLM, RagRepository, and RagScorer into a single runnable unit`) and `:208` (`Updates ``self.last_stage_results``` with per-stage status`) as accurate family-view and self-view statements (Plan Design decision 2).
- Add only the `rag/augment.py` row to the Module layout block: the block follows a family-view convention that already names a module the file does not import, so making it an exhaustive import list is out of scope (Plan Design decision 3, `UNK-03`).

## Alternatives considered

- Editing only the two statements the Issue names: rejected - `grep -n "rerank" scripts/rag/pipeline.py` shows three chain claims and `scripts/rag/stage_lifecycle.py:116` already states five (Plan Design decision 1).
- Rewriting the Module layout block as an exhaustive import list with eight added rows: rejected on measurement - the block already lists `rag/repository.py` while the file's import structure differs, and the convention is undocumented (`UNK-03`) (Plan Design decision 3).
- Deleting the whole `Return values:` empty-string bullet instead of dropping `no cache` from it: rejected - the other three conditions (`Pipeline disabled`, `no search results`, `all stages produced empty output`) are true and asserted by `tests/rag/test_pipeline_outcomes.py` (Plan row evidence).

## Implementation

### Target file
`scripts/rag/pipeline.py`

### Procedure

1. Read this file after the five gating Plans (`piprev001`, `piprev003`, `piprev008`, `piprev011`, `piprev013`) have landed and re-locate the six regions by the content anchors in Assumptions (Plan Phase 1).
2. Extend the module docstring summary line to end `... Cross-Encoder rerank → augment.` and append the `[5]` entry to the Pipeline order list naming both block-forming carriers, `AugmentStage` and the `rag/augment.py` refiner orchestrator, wording consistent with `docs/21_rag/rag_03_01_query_pipeline-overview.md:38-43` (Plan Phase 2, REQ-001, AC-1).
3. Insert the `rag/augment.py` layout row immediately after the `rag/pipeline_refiner.py` row, aligned with the block's existing column style (Plan Phase 2, REQ-001, AC-1).
4. Extend the class docstring chain at the first line to `... → Cross-Encoder rerank → augment.` and `run()`'s docstring chain to `Execute MQE→search→RRF→rerank→augment on an open DB`, keeping its `on_clear() called on exit` clause byte-identical (Plan Phase 2, REQ-002, AC-1, AC-2, AC-3).
5. In `augment()`'s docstring: drop `no cache hit` from the `""` (empty string) bullet so it reads `Pipeline disabled (``use_search=False``), no search results, or all stages produced empty output` (the phrase may wrap over one or two lines after the gating Plans; keep the continuation indented as at HEAD), and confirm the fallback-chain step 2 names `refine_reranked_chunks` (new) - if `piprev003` renamed it and the docstring still says `refine_context()`, that rename is `piprev003`'s responsibility and this document only verifies the name, changing nothing itself (Plan Phase 2, REQ-003, AC-2).
6. Run the validation commands below in the commit that edits this file (Plan Phase 2 gates).

### Method

- Six docstring and comment line edits in the pipeline facade; no executable statement, import, signature, or constant changes, which AC-7 enforces hunk by hunk.

### Details

- The `[5]` entry must name both carriers: `AugmentStage` (`scripts/rag/stages/augment.py:39-40`) formats the stage output and `AugmentRefiner` (`scripts/rag/augment.py`) is the fallback refiner the list's other entries name methods for (Plan row evidence).
- `rg -c "rag/augment.py"` must rise from 1 to 2: the existing occurrence is the `from rag.augment import AugmentRefiner` import, the new one is the layout row (AC-1).
- `rg -c "on_clear"` must stay at the step 1 capture (6 at HEAD: `:83,93,99,156,179,233`); `:179` and `:233` are executable lines that must be absent from the diff (AC-3).

## Compatibility considerations

- All line numbers in this document are re-location anchors: five closed Plans already edit this file (Plan Risks, Assumptions re-location rule).
- The module docstring stays a grandfathered `empty description` row in `tools/check_docstrings_baseline.txt`: the edits add a list entry and a layout row, not a description after the separator (Plan Design decision 4, AC-7).

## Security considerations

- No behavior changes; the edits are wording only, so the pipeline's exception handling, fallback counters, and `on_clear` call site are untouched (Plan REQ-002, REQ-008).

## Rollback considerations

- All six edits are inside the single code commit of the unit `code surface states the real pipeline`; reverting that commit restores every chain statement and removes the layout row, and the commit message records the step 1 "before" greps so the revert target is written down (Plan Release unit 1 reason).

## Validation plan

- `rg -n "^  \[5\] Augment" scripts/rag/pipeline.py` returns exactly one match; `rg -c "Cross-Encoder rerank → augment"` returns 2; `rg -n "^   rag/augment\.py"` returns one match adjacent to the `rag/pipeline_refiner.py` row and `rg -c "rag/augment.py"` rises from the step 1 capture to capture+1 (AC-1).
- `rg -in "cache" scripts/rag/pipeline.py` returns no match, and `rg -n "Pipeline disabled\|no search results\|all stages produced empty output"` still matches all three conditions (AC-2).
- `rg -c "on_clear" scripts/rag/pipeline.py` equals the step 1 capture (6 at HEAD) and `rg -n "self._on_clear()"` is unchanged in the diff (AC-3).
- `rg -n "^  \[[1-4]\]" scripts/rag/pipeline.py` shows the four original lines absent from the diff (Plan Validation plan "Existing stage descriptions stay true").

## Completion criteria

- `scripts/rag/pipeline.py` states the five-stage chain in all three statements, carries the `rag/augment.py` layout row, contains no cache claim, keeps `:82`, `:208`, and every `on_clear` line unchanged, and passes its tests unchanged (REQ-001 to REQ-003, REQ-008; AC-1 to AC-3, AC-7).

## Out of Scope

- the `augment()` body, the fallback-chain rename itself (`piprev003`'s), the constructor region (`piprev003`), the counter fields (`piprev008`), the imports (`piprev011`, `piprev013`), and `tools/check_docstrings_baseline.txt` (Plan REQ-008).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the six regions by content anchors after the five gating Plans landed | Completed | 2026-12-16 | 2026-12-16 | re-located by content anchors after all gating Plans landed (drift recorded: pipeline.py class-docstring chain now :74, run() :146, empty-return :179-180, rg -c rag/augment.py = 0 (import dotted; plan cited 1 at HEAD), stage_lifecycle run() docstring :111 and REPLAgent comment :136, StageResult class at :30, docs bullet at :35) |
| 2 | Apply the six docstring and comment edits | Completed | 2026-12-16 | 2026-12-16 | six regions edited in commit 4fd6989e2: [5] at :11, rag/augment.py layout row at :17 after the pipeline_refiner row, class chain :74, run() chain :148 with its on_clear clause byte-identical, empty-return rewritten at :181-182; :82 and Updates-self line untouched |
| 3 | Run this file's validation greps and tests in the editing commit | Completed | 2026-12-16 | 2026-12-16 | after greps: [5] 1 match, spaced chain 2, layout row adjacent, rag/augment.py 0->1, [1]-[4] unchanged in diff, rg -in cache 0, three conditions match :181-182, on_clear 6 unchanged, Updates-self matches :202; check_docstrings identical; pytest tests/rag 1096 delta 0 |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-008
- **Source issue**: issues/20261214-204014_piprev014_stale-docstring-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-160317_piprev014_stale-docstring-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-042323
- **Related target files**: `scripts/rag/pipeline.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 3b2d4ee8f (post-`piprev013` closeout): all six regions re-located by content anchor; measured drift against the plan's HEAD citations - class chain `:80` to `:74`, `run()` docstring `:156` to `:146`, empty-return `:191-192` to `:179-180`, layout block `:12-20` to `:13-21` - and `rg -c "rag/augment.py"` is 0, not the plan's cited 1 at HEAD, because the only occurrence is the dotted `from rag.augment import AugmentRefiner`; AC-1's rise holds as capture+1 (0 to 1, the new layout row).
- Fallback-chain step 2 verified: the docstring already names `refine_reranked_chunks()` (`piprev003`'s rename present in the tree at `:184` pre-edit); per the procedure only the name was verified, nothing changed.
- Executed in commit 4fd6989e2: summary line and class docstring end `Cross-Encoder rerank → augment.` (AC-1 spaced-chain count 2), `[5]` entry at `:11` naming both carriers, `rag/augment.py` layout row at `:17` immediately after the `rag/pipeline_refiner.py` row and aligned with the block's dominant dash column, `run()`'s chain `MQE→search→RRF→rerank→augment` with its own `on_clear() called on exit` clause byte-identical, and `no cache hit` deleted from the empty-return list - the phrase was re-wrapped so `no search results` stays on one line and AC-2's three string assertions all match.
- Gates in the editing commit: `rg -in "cache"` 0 matches; the three kept conditions match at `:181-182`; `on_clear` count 6 equals the step 1 capture with `self._on_clear()` and the `:225` comment unchanged in the diff; `Updates ``self.last_stage_results``` still matches at `:202`; the `Wraps RagLLM...` sentence unchanged; `check_docstrings.py` output byte-identical (`OK - no new violations (252 grandfathered in the baseline).`); ruff, ruff format and mypy clean; lint-imports 10 kept; `pytest tests/rag -q` 1096 passed, delta zero.
