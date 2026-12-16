## Goal
- Delete the lifecycle-level cumulative search-failure pair from `scripts/rag/stage_lifecycle.py`: the two field declarations at `:53-54` and the two `+=` writes at `:152-153`, and rewrite the `:150` comment so it states only the per-run save (REQ-003, REQ-004).

## Scope
**Release unit**: counter removal

## Assumptions
- Verified at HEAD 146f02001: `:52` `self.last_search_diagnostics: SearchDiagnostics | None = None`, `:53-54` the two counter declarations; `:150` "# Save search diagnostics and accumulate cumulative counters", `:151` `self.last_search_diagnostics = ctx.search_diagnostics`, `:152-153` the two `+=` writes; `:163-169` the `PipelineRunResult` construction with `diagnostics=ctx.search_diagnostics` at `:169`; file size 6289 B; `rg -n "cumulative" scripts/rag` returns exactly the `:150` comment. Matches the Plan's recorded evidence.
- The class is constructed per run at `scripts/rag/pipeline.py:157` (verified: the only production construction; `rg -n "RagPipelineStageLifecycle\(" scripts` returns exactly 1 match), so the cross-run accumulation the comment describes is impossible (Plan Scope Background).
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 11 (its phases 2 and 11 edit this file) and `plans/done/20261215-075115_piprev003_refiner-concern-split.md` phase 2 (its phase 2 shifts `scripts/rag/pipeline.py` line numbers and touches this file's neighbours). Both Plans are Frozen and archived but their phases are unexecuted, so every cited region is re-located by content (Plan `Depends on` bullets).

## Design decisions
- Rewrite the `:150` comment rather than delete it: the save at `:151` needs an explanation (it exists for the two-stage-fetch callers named by the neighbouring `:143` comment), and the fix is to state only what a per-run object does (Plan Assumptions, REQ-004).
- Delete in the same commit as the pipeline pair and the two field-reading tests (Plan Phase 2): splitting leaves `uv run pytest tests/rag -q` failing with `AttributeError` (Plan Risks, mitigation).

## Alternatives considered
- Delete the comment along with the fields - rejected: `:151` is a must-stay line (Issue Required Changes) and an unexplained save invites reintroduction of the counters (REQ-003, REQ-004).
- Keep the fields and reset them per run - rejected: a per-run object needs no reset, and no reader exists (Plan Design decision 1).

## Implementation
### Target file
`scripts/rag/stage_lifecycle.py`

### Procedure
1. Plan Phase 2 (commit 1): after the gated landings, re-read the constructor and the post-stage block; locate the two counter declarations by content next to `self.last_search_diagnostics` and delete them (REQ-003).
2. Locate the "# Save search diagnostics and accumulate cumulative counters" comment and its block; delete the two `+=` lines, keeping `self.last_search_diagnostics = ctx.search_diagnostics` (REQ-003).
3. Rewrite the comment so it states only the per-run save, removing the word "cumulative" (REQ-004).
4. Confirm the `PipelineRunResult` construction keeps `diagnostics=ctx.search_diagnostics` (REQ-003).
5. Run `rg -n "cumulative" scripts/rag` (expect no match) as part of the commit-1 checks owned by seq 01's step 3 (AC-3).

### Method
- Content-anchored deletion and comment rewrite; verified by `rg -n "cumulative" scripts/rag` returning no match and `rg -n "ctx.search_diagnostics" scripts/rag/stage_lifecycle.py` still matching both the save and the `PipelineRunResult` construction (Plan Validation plan).

### Details
- The replacement comment must describe the per-run object ("Save this run's search diagnostics" shape), present tense, no removal history (REQ-004).
- Do not touch `:143`'s neighbouring comment or the `PipelineRunResult` construction (REQ-008).

## Compatibility considerations
- `RagPipelineStageLifecycle` is internal to the rag layer with one production construction; no test outside `tests/rag/test_stage_lifecycle.py` and the new guard reads the removed attributes (REQ-008).
- The same regions are edited earlier by the Frozen `piprev001` (phases 2, 11); this row lands after it per the execution order (Plan Step 8b overlap judgment).

## Security considerations
- N/A: no input handling or boundary changes.

## Rollback considerations
- Two declarations, two `+=` lines, and the original comment string restore the state; the reintroduction guard (seq 05) fails against a revert and must be removed with it (Plan Reversibility).

## Validation plan
- `rg -n "cumulative" scripts/rag` returns no match (1 at HEAD) (Plan Validation plan; AC-3).
- `rg -n "ctx.search_diagnostics" scripts/rag/stage_lifecycle.py` matches both the save and `diagnostics=ctx.search_diagnostics` (AC-3).
- `rg -n "RagPipelineStageLifecycle\(" scripts` still returns exactly the one production construction at `scripts/rag/pipeline.py:157` (AC-3).
- `uv run python tools/check_module_size.py`: this file under 6289 B after the deletions (AC-7).

## Completion criteria
- Both declarations and both writes are gone, the comment no longer says "cumulative", `:151` and the `PipelineRunResult` `diagnostics=` argument are intact, and the `cumulative` scan over `scripts/rag` is empty (REQ-003, REQ-004; AC-1, AC-3).

## Out of Scope
- `scripts/rag/pipeline.py`'s pair (seq 01); the pipeline-side argument deletion owned by the Frozen `piprev003` phase 2; the replacement lifecycle test (seq 03); the guard module (seq 05).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the REQ-001 baselines before any edit (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | REQ-001 executed in commit b4b1aec61; gates green at Plan Phase 5 |
| 2 | Delete the two declarations and two writes, rewrite the :150 comment in the commit-1 commit after the gated landings (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-003, REQ-004; AC-1, AC-3; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 11 - edits this file in its phases 2, 11 and shifts the cited lines; plans/done/20261215-075115_piprev003_refiner-concern-split.md phase 2 - shifts the scripts/rag/pipeline.py construction line numbers this row cites executed in commit b4b1aec61; gates green at Plan Phase 5 |
| 3 | Run the cumulative-scan and construction-count checks with the commit-1 checks (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | AC-3 executed in commit b4b1aec61; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-003, REQ-004, REQ-008
- **Source issue**: issues/20261214-204008_piprev008_unread-cross-run-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-101408_piprev008_unread-cross-run-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-000651
- **Related target files**: `scripts/rag/stage_lifecycle.py`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD 7bf09298c: declarations `:53-54`, comment `:150` ("# Save search diagnostics and accumulate cumulative counters"), save `:151`, writes `:152-153` are byte-identical to the record - this file did not shift under piprev001. File size 6336 B (record 6289 B), gate 32768 B unchanged.
- `rg -n "cumulative" scripts/rag` re-measured at HEAD: exactly the `:150` comment (1 match).
- Anchor correction: the `PipelineRunResult` `diagnostics=ctx.search_diagnostics` line is now `:170` (record `:169`), and the single production construction is `RagPipelineStageLifecycle(` at `scripts/rag/pipeline.py:153` (record `:157`) - the AC-3 count of exactly one production construction still holds.
- `FusionStage(use_rrf=..., rrf_k=self._cfg.rrf_k)` (`:124`) already carries the piprev007 keyword-only signature; untouched by this row.
