## Goal
- Add `test_search_diagnostics_not_cumulative_across_runs` (new) to `TestGetDiagnostics` in `tests/rag/test_rag_pipeline.py`: one `RagPipeline` instance, two driven runs with different search diagnostics, and an assertion that `get_diagnostics()["search_diagnostics"]` reports only the second run's `embed_failed` and `fts_errors` (REQ-005).

## Scope
**Release unit**: replacement coverage and ownership record

## Assumptions
- Verified at HEAD 146f02001: `:383-412` `_make_pipeline_cfg` (`use_search=True`, `use_mqe=False`, `use_rerank=False`, `use_refiner=False`, `rrf_k=60`); `:415-457` `TestGetDiagnostics` with the `_make_pipeline` helper at `:416-417` (`RagPipeline(MagicMock(), _make_pipeline_cfg(**overrides))`); `:463-499` `TestPipelineLastOutcome` already drives two-argument `pipeline.run("query", MagicMock())` with `rag.stages.search._search_all_queries` patched through `AsyncMock` (`:475-478`) and a `_diagnostics(**overrides)` builder (`:484-498`); 55 tests collected. Matches the Plan's recorded evidence.
- `RagPipeline.run()` takes an already-open `db` (`scripts/rag/pipeline.py:150-154`), so `run()` needs no `RagDatabaseConnection` patch; that patch belongs to the `augment()` path the reference driver in `tests/rag/test_pipeline_refiner_fallback_counters.py:62-84` exercises.
- `RagPipeline` is constructed once per test and holds `last_search_diagnostics` across calls (`scripts/rag/pipeline.py:109`, `:168-169`), which is exactly the state the test must show is not cumulative (REQ-005).

## Design decisions
- Reuse the in-file driver shape of `TestPipelineLastOutcome._run` (`run("query", MagicMock())` with `_search_all_queries` patched) rather than copying the refiner file's `_fake_db` patch verbatim: it is the same driver minus the DB patch `augment()` needs, and it keeps the new test native to `TestGetDiagnostics`'s existing helper (Plan REQ-005 names the reference driver; the DB patch is unnecessary for `run()` - recorded as an executed-shape note, not a scope change).
- Assert against the payload (`get_diagnostics()["search_diagnostics"]["embed_failed"]` and `["fts_errors"]`) rather than the private attribute: the payload is what callers read, and the first run's non-zero values are proven by the same driver (REQ-005; AC-4).

## Alternatives considered
- Add the test to `tests/rag/test_pipeline_refiner_fallback_counters.py` because it already has the driver - rejected: that module's docstring (`:1-8`) declares its scope as refiner fallback counters (Plan Design decision 2).
- Assert `>=` on two payload reads - rejected: `>=` is the vacuity pattern the Plan removes (AC-4).

## Implementation
### Target file
`tests/rag/test_rag_pipeline.py`

### Procedure
1. Plan Phase 3 (commit 2): re-locate `TestGetDiagnostics` by content and add `test_search_diagnostics_not_cumulative_across_runs` (new) at the end of the class, decorated with `@pytest.mark.asyncio` as the neighbouring async tests in the file are (REQ-005).
2. Build one pipeline with `self._make_pipeline()` and drive two runs on it with `patch("rag.stages.search._search_all_queries", new_callable=AsyncMock, side_effect=[([hits1], diag1), ([hits2], diag2)])`, calling `await pipeline.run("query", MagicMock())` twice.
3. Build `diag1` and `diag2` with distinct non-zero `embed_failed` and `fts_errors` (for example 1/2 then 3/4), reusing the `SearchDiagnostics` builder shape already in the file (`TestPipelineLastOutcome._diagnostics`, `:484-498`); `SearchDiagnostics` is already imported at `:14`.
4. Assert `pipeline.get_diagnostics()["search_diagnostics"]["embed_failed"]` equals the second run's value and `["fts_errors"]` equals the second run's value - exactly, not `>=` (REQ-005; AC-4).
5. Run `uv run pytest tests/rag/test_rag_pipeline.py -q` (56 collected) and `uv run pytest tests/rag/test_pipeline_refiner_fallback_counters.py tests/rag/test_augment_refiner.py tests/rag/test_augment_integration.py -q` to confirm those three files are unchanged (REQ-008; AC-7).

### Method
- In-file driver reuse; non-vacuity is proven by asserting the first run's values are non-zero in the driver's own data, so a summed payload fails the equality (Plan Validation plan).

### Details
- `RawHit` is already imported in the file for the neighbouring class; keep the hits minimal (`RawHit(chunk_id=1, content="a", url="u")`).
- Docstring states the invariant in present tense: `search_diagnostics` reports the most recent run only (no removal-history phrasing).

## Compatibility considerations
- The test patches `rag.stages.search._search_all_queries` and depends on it staying patchable; the Plan's risk row records re-reading the patch target after the Frozen `piprev001` landings (Plan Risks).
- The collected count rises 55 to 56 (AC-5); `tests/rag` total rises to 1054 (AC-7).
- `tests/rag/test_rag_pipeline.py` is also targeted by the Frozen `piprev001` (its phase 4 edits this file), so anchors are content-based (Plan Step 8b overlap judgment).

## Security considerations
- N/A: test-only change.

## Rollback considerations
- One test reverts as text within the commit-2 unit; the pipeline-level invariant disappears only if the whole commit series is reverted (Plan Release units).

## Validation plan
- `uv run pytest tests/rag/test_rag_pipeline.py -q --collect-only` reports 56 collected (up from 55) and `uv run pytest tests/rag/test_rag_pipeline.py -q` is green (Plan Validation plan; AC-5).
- `uv run pytest tests/rag/test_pipeline_refiner_fallback_counters.py tests/rag/test_augment_refiner.py tests/rag/test_augment_integration.py -q` passes unchanged, the check that this Plan stayed out of `piprev003`'s region (AC-7).
- The test fails if the payload reports summed counters, which is the non-vacuity proof AC-4 requires.

## Completion criteria
- `test_search_diagnostics_not_cumulative_across_runs` (new) exists in `TestGetDiagnostics`, passes, and asserts exact equality with the second run's `embed_failed` and `fts_errors` in the payload; the file collects 56 (REQ-005; AC-4, AC-5).

## Out of Scope
- The lifecycle-level invariant test (seq 03); the guard module (seq 05); `TestPipelineLastOutcome` and its driver (unchanged); the refiner diagnostics region owned by `piprev003`.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add test_search_diagnostics_not_cumulative_across_runs to TestGetDiagnostics in the commit-2 commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-005; AC-4; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 11 - its phase 4 edits this file and shifts the cited lines, so re-locate by content deletion in commit b4b1aec61, replacement tests in commit 0fdfcfe25; gates green at Plan Phase 5 |
| 2 | Run the file-level, refiner-driver, and tests/rag regression sets (Plan Phases 3, 5) | Completed | 2026-12-16 | 2026-12-16 | AC-5, AC-7 deletion in commit b4b1aec61, replacement tests in commit 0fdfcfe25; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261214-204008_piprev008_unread-cross-run-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-101408_piprev008_unread-cross-run-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-000651
- **Related target files**: `tests/rag/test_rag_pipeline.py`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD 7bf09298c: `_make_pipeline_cfg` is a module-level function at `:421` (record `:383-412`; it shifted when piprev001 phase 4 landed), `TestGetDiagnostics` at `:453` with `_make_pipeline` at `:454-455`, `TestPipelineLastOutcome` at `:501` with its `_run` driver (`patch("rag.stages.search._search_all_queries", new_callable=AsyncMock, return_value=([hits], diagnostics))` + `await pipeline.run("query", MagicMock())`) at `:504-519` and the `_diagnostics` builder at `:522-536`; `SearchDiagnostics` imported at `:14`, `RawHit` at `:29`.
- Count correction (AC-5): the file collects 56 at HEAD, not the Plan's recorded 55 - the gated `piprev001` phase 4 test already landed - so after this row it collects 57, and `tests/rag` lands at 1072, not 1054.
- The `_run` driver is the executed shape the Assumptions endorse (no DB patch for `run()`); for two runs use `side_effect=[([hits1], diag1), ([hits2], diag2)]` on the same AsyncMock patch context or two sequential patch blocks - both keep the first run's non-zero values proven.
