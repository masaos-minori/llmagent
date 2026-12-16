## Goal
- In `tests/rag/test_stage_lifecycle.py`'s `TestStageExecutionOrder`: delete the vacuous `test_cumulative_counters_increment` (`:165-174`, decorator included) and add `test_search_diagnostics_are_per_run` (new), which proves the per-run diagnostics contract the deleted counters claimed to serve (REQ-005).

## Scope
**Release unit**: replacement coverage and ownership record

## Assumptions
- Verified at HEAD 146f02001: `:165-174` the decorated test reading `lifecycle.stat_search_embed_failed` and `lifecycle.stat_search_fts_errors` at `:168-169` and asserting `>=` at `:173-174` with `_run_stage` patched (`:170-171`), so the counters stay zero and the assertion cannot fail; `:72-80` the `lifecycle` fixture; `:28-57` the `mock_cfg` `RagConfigImpl`; `:185-190` the neighbouring `test_last_search_diagnostics_set` showing the class's patch-`_run_stage` style; 42 tests collected in the file. Matches the Plan's recorded evidence.
- `RagPipelineStageLifecycle.run()` builds a fresh `PipelineContext` per call and `_run_stage(self, stage, ctx, db)` receives it (`scripts/rag/stage_lifecycle.py:83-85`, `:116`), so a `_run_stage` side effect can write `ctx.search_diagnostics` counters and `scripts/rag/stage.py:53-55`'s `default_factory=SearchDiagnostics` guarantees fresh values per run (REQ-005; AC-4).
- The deletion lands in the commit-1 unit (`counter removal`, seq 01 and seq 02) and the replacement test lands in the commit-2 unit; the row participates in both, so the file stays green at every commit (Plan Assumptions, Risks mitigation).

## Design decisions
- Replace in the same class rather than move the coverage elsewhere: `TestStageExecutionOrder` already drives the lifecycle directly without HTTP or DB mocking, which is where the per-run save at `scripts/rag/stage_lifecycle.py:151` is exercised (Plan Design decision 2).
- Assert exact equality with the second run's two counter values rather than `>=`: a summed field or a constant zero fails the assertion, which is the vacuity the deleted test accepted (REQ-005; AC-4).

## Alternatives considered
- Keep the growth test and only add the pipeline-level test - rejected: the Issue names this test as the false abstraction, and it stays unfailable once the fields are gone (REQ-005).
- Put the replacement in `tests/rag/test_pipeline_refiner_fallback_counters.py` - rejected: that file's module docstring (`:1-8`) declares its scope as refiner fallback counters (Plan Design decision 2).

## Implementation
### Target file
`tests/rag/test_stage_lifecycle.py`

### Procedure
1. Plan Phase 2 (commit 1): re-locate `test_cumulative_counters_increment` by content (`async def test_cumulative_counters_increment`) after the gated landings and delete the whole test including its `@pytest.mark.asyncio` decorator (REQ-006; AC-5).
2. Plan Phase 3 (commit 2): add `test_search_diagnostics_are_per_run` (new) to `TestStageExecutionOrder` in the deleted test's position, using the `lifecycle` and `mock_cfg` fixtures.
3. Patch `_run_stage` with a side effect taking `(stage, ctx, db)` that sets `ctx.search_diagnostics.embed_failed` and `ctx.search_diagnostics.fts_errors` to a per-call pair chosen from the call count (for example 1/2 then 3/4) and returns `StageStatus.SUCCESS` (import `StageStatus` from `rag.enums`, which the file does not import at HEAD).
4. Call `await lifecycle.run(query=..., db=MagicMock())` twice on the same lifecycle object with different pairs, then assert `lifecycle.last_search_diagnostics.embed_failed` and `.fts_errors` equal exactly the second run's pair (REQ-005; AC-4).
5. Run `uv run pytest tests/rag/test_stage_lifecycle.py -q` (42 collected) and `uv run pytest tests/rag -q`.

### Method
- Content-anchored deletion and in-class addition; the non-vacuity proof is that the side effect writes non-zero values on both runs, so neither a summed field nor a constant zero satisfies the equality (Plan Validation plan).

### Details
- Follow the class's existing patch-`_run_stage` style from `test_last_search_diagnostics_set` (`:185-190`): `with patch.object(lifecycle, "_run_stage") as mock_run_stage:` and `await lifecycle.run(query="test query", db=MagicMock())`.
- Docstring states the invariant in present tense: search diagnostics are per run and do not accumulate (no removal-history phrasing).

## Compatibility considerations
- Collected count stays 42: one test replaced one-for-one (AC-5).
- `tests/rag/test_stage_lifecycle.py` is also targeted by the Frozen `piprev001` (its phases edit this file); this row lands after that Plan's phase 11 per the execution order, so anchors are content-based (Plan Step 8b overlap judgment).
- The side effect depends on `_run_stage` keeping the `(stage, ctx, db)` signature; the Plan's `piprev001`/`piprev003` risk row records re-reading the signature before writing the test (Plan Risks).

## Security considerations
- N/A: test-only change.

## Rollback considerations
- One test deleted and one added; reverting the commit series restores the growth test with the fields it read (Plan Reversibility).

## Validation plan
- `uv run pytest tests/rag/test_stage_lifecycle.py -q --collect-only` reports 42 collected (unchanged) and `uv run pytest tests/rag/test_stage_lifecycle.py -q` is green (Plan Validation plan; AC-5).
- The new test fails if `scripts/rag/stage_lifecycle.py` reintroduces a summed field (the equality assertion against the second run's pair), which is the non-vacuity proof AC-4 requires.
- `uv run pytest tests/rag -q` green at 1054 (AC-7).

## Completion criteria
- `test_cumulative_counters_increment` is gone; `test_search_diagnostics_are_per_run` (new) exists in `TestStageExecutionOrder`, passes, and asserts exact equality with the second run's two counter values; the file collects 42 (REQ-005; AC-4, AC-5).

## Out of Scope
- The pipeline-level invariant test (seq 06); the guard module (seq 05); the `scripts/rag/stage_lifecycle.py` field deletions (seq 02); any change to the `lifecycle` or `mock_cfg` fixtures.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the growth test with its decorator in the commit-1 commit (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-006; AC-5; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 11 - edits this file in its earlier phases and shifts the cited lines deletion in commit b4b1aec61, replacement tests in commit 0fdfcfe25; gates green at Plan Phase 5 |
| 2 | Add test_search_diagnostics_are_per_run to TestStageExecutionOrder in the commit-2 commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-005; AC-4 deletion in commit b4b1aec61, replacement tests in commit 0fdfcfe25; gates green at Plan Phase 5 |
| 3 | Run the file-level and tests/rag regression sets (Plan Phases 2, 3) | Completed | 2026-12-16 | 2026-12-16 | AC-5, AC-7 deletion in commit b4b1aec61, replacement tests in commit 0fdfcfe25; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-005, REQ-006
- **Source issue**: issues/20261214-204008_piprev008_unread-cross-run-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-101408_piprev008_unread-cross-run-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-000651
- **Related target files**: `tests/rag/test_stage_lifecycle.py`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD 7bf09298c: `test_cumulative_counters_increment` decorator at `:165`, def `:166-174` (record `:165-174` holds); file collects 42 unchanged; `mock_cfg` (`:28-57`, RagConfigImpl with `rrf_k=60`) and `lifecycle` (`:75-80`) fixtures confirmed; `test_last_search_diagnostics_set` (`:184-189`) shows the patch-`_run_stage` style; the file does not import `StageStatus` at HEAD (`rag.enums`, confirmed at `scripts/rag/enums.py:31`).
- Mechanism confirmed: `run()` builds a fresh `PipelineContext` per call (`scripts/rag/stage_lifecycle.py:116`) whose `search_diagnostics` is a `default_factory=SearchDiagnostics` field (`scripts/rag/stage.py:53-55`), and `_run_stage(self, stage, ctx, db)` keeps its signature (`stage_lifecycle.py:83-85`); the return value is only compared to `StageStatus.FAILURE` (`:140`), so a side effect returning `StageStatus.SUCCESS` (or `None`, as the existing tests use) is safe. `patch.object` auto-selects `AsyncMock` for the async target, which is why the existing `return_value=None` tests pass.
- Correction to the pairing shape in Procedure step 3: pair the counter values by `ctx` identity (a fresh `ctx` per run), not by call count - `_run_stage` call counts per run depend on stage-skip paths, while per-run identity is guaranteed. A `seen: dict[int, tuple[int, int]]` keyed on `id(ctx)` gives run 1 the pair 1/2 and run 2 the pair 3/4 regardless of call counts.
- Vacuity probe recorded: the growth test passes at HEAD with `_run_stage` patched (all-zero counters, `>=` against zeros).
