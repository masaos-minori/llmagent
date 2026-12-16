## Goal

- Delete the trailing `; on_clear() called on exit` from `run()`'s docstring and replace the `REPLAgent._run_turn` example comment above the `last_fetch_result` write with the three consumers that exist, keeping the module docstring and every executable line byte-identical (REQ-004, REQ-005, REQ-008).

## Scope

**Release unit**: code surface states the real pipeline

## Assumptions

- Verified at HEAD 146f02001: `:116` is `run()`'s docstring `Execute MQE→search→RRF→rerank→augment on an open DB; returns PipelineRunResult; on_clear() called on exit.` - the only `on_clear` occurrence in this file; `:143` is `# Store for two-stage fetch callers (e.g. REPLAgent._run_turn)` directly above the `self.last_fetch_result = TwoStageFetchResult(` write; `rg -n "class REPLAgent" scripts tests` returns nothing; the three real consumers are `scripts/rag/pipeline.py:101,167,279` and `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:49,165-170`.
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 2 - that Plan edits the `PipelineRunResult` construction in this file to pass `augment_result`, which shifts the lines around `run()`'s docstring
- `Gated`: `plans/done/20261215-101408_piprev008_unread-cross-run-counters.md` phase 2 - that Plan deletes the cumulative counter fields above `:143` and rewrites the comment two lines below it in the same block, so the replacement comment's final wording must be read against that Plan's state (`UNK-04`)
- `Gated`: `plans/done/20261215-120829_piprev011_false-lazy-import-claims.md` phase 3 - that Plan deletes this file's false lazy-import comment and cast imports, moving every line number in this document
- `Gated`: `plans/done/20261215-140156_piprev013_merge-small-rag-modules.md` phase 4 - that Plan merges `scripts/rag/types.py` into `scripts/rag/stage.py` and re-points this file's imports, shifting the regions around both edit sites
- `pyproject.toml:113` ignores `E501`, so a two-line replacement comment stays lint-clean (Plan Reference Files).

## Design decisions

- Delete the `on_clear` clause rather than restate it: this class has no `on_clear` parameter, attribute, or call - the callback is owned by `RagPipeline` (`scripts/rag/pipeline.py:93,99,179`) - so the clause asserts a contract of the wrong class (Plan row responsibility, AC-3).
- Name the three real consumers in the replacement comment rather than a hypothetical caller: the write is read through `RagPipeline`'s copy and export and through the rag-pipeline MCP service, and no class named `REPLAgent` exists (Plan Design decision 2 consumer scan, `UNK-04`).

## Alternatives considered

- Keeping the comment's example phrasing with a different class name: rejected - `rg -n "class REPLAgent" scripts tests` returns nothing and `rg -rn "REPLAgent" docs/` returns nothing, so any single-class example would repeat the same failure mode the Issue documents (Plan consumer scan).
- Deleting the whole comment: rejected - the comment is the only in-file statement of why `last_fetch_result` exists at all, and `tests/rag/test_stage_lifecycle.py:177-217` pin the behavior it describes (Plan row evidence).

## Implementation

### Target file
`scripts/rag/stage_lifecycle.py`

### Procedure

1. Read this file after the four gating Plans (`piprev001`, `piprev008`, `piprev011`, `piprev013`) have landed and re-locate both edit sites by their content anchors: `run()`'s `Execute MQE→search→RRF→rerank→augment` docstring line and the `# Store for two-stage fetch callers` comment directly above the `self.last_fetch_result = TwoStageFetchResult(` write (Plan Phase 1).
2. Delete the trailing `; on_clear() called on exit` from `run()`'s docstring, keeping the rest of the line byte-identical (Plan Phase 2, REQ-004, AC-3).
3. Replace the `REPLAgent._run_turn` example comment with a comment naming the three consumers that exist - `RagPipeline` copies the result (`scripts/rag/pipeline.py:167` region, post-`piprev008` state), the pipeline exposes `last_fetch_result` to its callers (`:279` region), and the rag-pipeline MCP service reads the exported key (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:49,165-170`); at most two comment lines (Plan Phase 2, REQ-005, AC-4, `UNK-04` wording check).
4. Run the validation commands below in the commit that edits this file (Plan Phase 2 gates).

### Method

- One docstring clause deletion and one comment replacement; the module docstring (`:1-4`) and every executable line stay byte-identical, which AC-3 and AC-7 enforce.

### Details

- The false claim and the false example both entered in `09a4c547c`, the module-extraction commit that copied `run()`'s docstring and comments out of `pipeline.py` without re-checking them (Plan Historical analysis).
- The chain sentence in `run()`'s docstring already states five stages and stays; only the `on_clear` clause is deleted, and `scripts/rag/pipeline.py:156` will state the same chain in the same style after doc 01 lands (AC-2).
- The stage-record append at `:74` is one of the two writers the `scripts/rag/stage.py` docstring rewrite (doc 04) names; this document does not edit it.

## Compatibility considerations

- Every line number is a re-location anchor: `piprev011` deletes this file's cast imports, `piprev008` deletes fields and rewrites a comment inside the same block as the `:143` comment, and `piprev013` re-points the imports (Plan Risks).
- `tests/rag/test_stage_lifecycle.py:177-217` must pass unchanged - they assert `last_fetch_result` behavior and are also `piprev008` and `piprev009` target rows whose post-edit state this Plan reads (Plan Reference Files).

## Security considerations

- No behavior changes; the callback ownership, the `TwoStageFetchResult` write, and the exported payload keys are untouched (Plan Operational dependency inspection).

## Rollback considerations

- Both edits are inside the single code commit of the unit `code surface states the real pipeline`; reverting restores the clause and the example comment exactly as step 1 captured them (Plan Release unit 1 reason).

## Validation plan

- `rg -n "on_clear" scripts/rag/stage_lifecycle.py` returns no match, and `rg -c "on_clear" scripts/rag/pipeline.py` equals the step 1 capture (AC-3).
- `rg -n "REPLAgent" scripts/rag` returns no match; `rg -n "last_fetch_result" scripts/rag/stage_lifecycle.py scripts/rag/pipeline.py` still matches at the write, copy, and export sites; `rg -n "fetch_result" scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` still matches (AC-4).
- `uv run pytest tests/rag/test_stage_lifecycle.py -q` passes with no changed assertion and no new test, against the step 1 count (AC-4).

## Completion criteria

- `scripts/rag/stage_lifecycle.py` names no callback it does not own and no caller class that does not exist, and `tests/rag/test_stage_lifecycle.py` passes unchanged (REQ-004, REQ-005, REQ-008; AC-3, AC-4).

## Out of Scope

- the cumulative counters and the comment below `:143` (`piprev008`'s), the imports (`piprev011`, `piprev013`), the `PipelineRunResult` construction (`piprev001`'s), the agent-layer `REPLAgent` claims in `scripts/agent/` (`UNK-01` follow-up), and the chain sentence itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate both edit sites by content anchors after the four gating Plans landed | Completed | 2026-12-16 | 2026-12-16 | re-located by content anchors after all gating Plans landed (drift recorded: pipeline.py class-docstring chain now :74, run() :146, empty-return :179-180, rg -c rag/augment.py = 0 (import dotted; plan cited 1 at HEAD), stage_lifecycle run() docstring :111 and REPLAgent comment :136, StageResult class at :30, docs bullet at :35) |
| 2 | Apply the docstring clause deletion and the comment replacement | Completed | 2026-12-16 | 2026-12-16 | on_clear clause deleted and the three-consumer comment written (two comment lines, no hypothetical caller class) in commit 4fd6989e2; module docstring and executable lines byte-identical |
| 3 | Run this file's validation greps and test_stage_lifecycle.py in the editing commit | Completed | 2026-12-16 | 2026-12-16 | lifecycle on_clear 0 matches, pipeline on_clear 6 unchanged, REPLAgent 0 matches in scripts/rag, last_fetch_result write/copy/export sites match, MCP service reads fetch_result; test_stage_lifecycle + refiner_fallback_counters 52 passed delta 0 |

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
- **Requirement ID**: REQ-004, REQ-005, REQ-008
- **Source issue**: issues/20261214-204014_piprev014_stale-docstring-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-160317_piprev014_stale-docstring-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-042323
- **Related target files**: `scripts/rag/stage_lifecycle.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 3b2d4ee8f: re-located by content anchors - `run()`'s docstring `:116` to `:111`, the `# Store for two-stage fetch callers` comment `:143` to `:136` (drift predicted by the four gating Plans; anchors unchanged). `UNK-04` wording check: the post-`piprev008`/`piprev009` block was read - the `TwoStageFetchResult` write is followed by the `last_stage_results` and `last_search_diagnostics` writes and the degraded-stages log - and a two-line comment naming the three consumers is optimal against that shape; the comment below it was not touched.
- Executed in commit 4fd6989e2: `; on_clear() called on exit` deleted (the five-stage chain sentence stays, matching `pipeline.py:148` in the same unspaced style); the `REPLAgent._run_turn` example replaced with `# Store for two-stage fetch callers: RagPipeline.run() copies this, get_diagnostics()` / `# exports it as fetch_result, and the rag-pipeline MCP service reads its hits.` - two comment lines naming no hypothetical caller class. The module docstring and every executable line are byte-identical (line-by-line diff review).
- Gates in the editing commit: `rg -n "on_clear" scripts/rag/stage_lifecycle.py` 0 matches; the pipeline count is 6, equal to the step 1 capture; `rg -n "REPLAgent" scripts/rag` 0 matches; `last_fetch_result` still matches at lifecycle `:48`/`:138`, pipeline `:97`/`:159`/`:273`, and the MCP service reads `fetch_result` at `:49` and `:165-170`; `tests/rag/test_stage_lifecycle.py` plus `tests/rag/test_pipeline_refiner_fallback_counters.py` 52 passed unchanged.
