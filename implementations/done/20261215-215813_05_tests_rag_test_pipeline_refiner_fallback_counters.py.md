## Goal
- Add the stage-record non-mutation characterization test and the end-to-end refiner-exception counter test, and update the patch string for the renamed refiner function in `tests/rag/test_pipeline_refiner_fallback_counters.py` (REQ-001, REQ-005, REQ-008).

## Scope
**Release unit**: dead-refiner-state removal

## Assumptions
- `Gated`: this document is gated on `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 5 - that Plan adds four `PipelineRunResult` constructions and two new tests to this file, so the `_augment_with_refiner` helper region and the existing assertions must be re-derived from the file as it stands after those additions land (Plan Depends-on and Assumptions).
- Verified at HEAD 146f02001 (pre-piprev001 baseline): `:18` imports `RefineResult` from `rag.pipeline_refiner` (module name unchanged, stays); `:68-84` is `_augment_with_refiner` with the patch string `"rag.augment.refine_context"` at `:79`; the six existing counter assertions sit at `:113,142,171,200,217,235`; `:203-237` is the real augment path (`test_refiner_success_record_merges_and_derives_outcome` and siblings); the assignments at `:93,122,151,180` target `pipeline.last_stage_results` (the `RagPipeline` attribute at `scripts/rag/pipeline.py:105`), not the deleted refiner setter.
- "Passes against the unmodified source" (REQ-001) means unmodified by this Plan: the test is written before any piprev003 source edit, at the state the gated dependencies left behind, and re-run after each commit (Plan Tests).
- The new non-mutation test must capture the `pipeline.last_stage_results` list before a second `augment()` call and assert the captured list is unchanged in place - the guarantee `reset_request_state()` documents (`scripts/rag/augment.py:61-71`) and `scripts/rag/pipeline.py:254-256` relies on.

## Design decisions
- The end-to-end exception test mocks only the `RagLLM` transport (raise `httpx.RequestError`) and runs the real policy-layer function, so the string contract `scripts/rag/diagnostics.py:49,54` (`fallback_reason` starting with `refiner_exception:`) is pinned at the layer boundary (REQ-008; Plan consumer scan found the existing counters tests write records by hand instead).

## Alternatives considered
- Writing the exception test against a hand-built `StageResult` record like the existing counter tests - rejected by the Plan: it would not pin the real chain the rename and signature change move.

## Implementation
### Target file
`tests/rag/test_pipeline_refiner_fallback_counters.py`

### Procedure
1. Phase 1 first: add the two-consecutive-`augment()` non-mutation test on the existing `_augment_with_refiner` path and confirm it passes before any source file changes (REQ-001; AC-4).
2. Update the patch string at `:79` to `"rag.augment.refine_reranked_chunks"` in the rename commit (REQ-005; AC-2: `rg -n "rg.augment.refine_context" tests` returns no match).
3. Add the `use_refiner=True` exception test: real policy layer, transport mocked to raise `httpx.RequestError`, asserting `get_diagnostics()["refiner_exception_count"] == 1` and a `refiner_exception:` reason recorded under the `refiner` stage name (REQ-008; AC-4).
4. Keep the six existing counter assertions (`:113,142,171,200,217,235` at baseline; located by content after the gating Plan) byte-identical, and keep the `RefineResult` import at `:18` (Plan Assumptions).

### Method
- Extend the file's existing helpers and fixtures (`_make_pipeline`, `_augment_with_refiner`); the new tests follow the `:203-237` real-augment-path pattern already in the file.

### Details
- The non-mutation test runs through the real refiner path both times so the reset behavior, not a mock, is under test; the exception test reads the stage record exactly as `scripts/rag/diagnostics.py` does (`fallback_reason` prefix matching).
- The new tests add two to this file; at the full-gate run the whole `tests/rag` structure must differ from its baseline only by the additions and deletions the Plan enumerates (Validation plan: "two added tests and six removed", counted at execution across seq 04-07).

## Compatibility considerations
- Patch-string rename (step 2) lands in the same commit as seq 01/02/04 (Plan Release unit 2); a stale patch target produces a confusing intermediate failure (Plan Risk 2).
- `tests/rag/test_rag_quality_regression.py` (`:324,366` assert `refiner_exception_count == 1`) and `tests/rag/test_diagnostics.py` (`:213-216`, `:396-402`) gate the counter keys unchanged (AC-5).

## Security considerations
- N/A: the diagnostics counters themselves are not modified; the new test only proves the reason-string contract survives the rename.

## Rollback considerations
- N/A: revert the commits; the characterization test stays valid after rollback (Plan Design decision 1 reversibility).

## Validation plan
- `uv run pytest tests/rag/test_pipeline_refiner_fallback_counters.py -q`: the new non-mutation test passes against the pre-change source, and the six existing counter assertions pass unchanged after each commit (Plan Validation plan; AC-4).
- `rg -n "rg.augment.refine_context" tests`: no match after the rename (AC-2).
- `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q` at the final gate (Plan Tests).
- Correction (execution, 2026-12-16): the piprev001 phase-5 additions (landed in commit bca9ac43a) shifted the anchors — `_augment_with_refiner` sits at `:69-85`, the patch string appears at `:80` (the helper) and at `:270` (inside piprev001's `test_raw_chunk_fallback_matches_stage_block`), and the six existing counter assertions sit at `:115,145,175,205,222,240-241`. AC-2 (`rg -n "rg.augment.refine_context" tests`: no match) requires renaming both patch strings, so both were renamed in the rename commit; the six assertions were kept byte-identical.

## Completion criteria
- Both new tests exist and pass, the patch string names the renamed function, and all six existing counter assertions are byte-identical (REQ-001, REQ-005, REQ-008; AC-2, AC-4).

## Out of Scope
- The source deletions and rename (seq 01-03), the budget pass-through test (seq 04), the augment test-file edits (seq 06-07), and the docs pages (seq 08-09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the stage-record non-mutation test and confirm it passes before any source edit (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | REQ-001; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 5 - that Plan adds constructions and tests to this file first |
| 2 | Update the patch string for the renamed function (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | REQ-005; same commit as seq 01/02/04 |
| 3 | Add the end-to-end refiner-exception counter test (Plan Phase 6) | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-4 |
| 4 | Re-run this suite after every commit of the release units (Plan Phase 9) | Completed | 2026-12-16 | 2026-12-16 | AC-4; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 5 - assertions are located by content after its additions |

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
- **Requirement ID**: REQ-001, REQ-005, REQ-008
- **Source issue**: issues/20261214-204003_piprev003_refiner-concern-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-075115_piprev003_refiner-concern-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-215813
- **Related target files**: `tests/rag/test_pipeline_refiner_fallback_counters.py`
