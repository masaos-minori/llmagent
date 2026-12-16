## Goal

- Add four tests to `TestSearchStage` in `tests/rag/test_rag_stages.py` - two coverage-boundary tests, one declared-set membership test, one sync-invariant test - so the retrieval-leg catch boundary is pinned from both sides and changes to `_LEG_ERRORS` become a visible decision (REQ-005).

## Scope

**Release unit**: taxonomy pinned by tests

## Assumptions

- Verified at HEAD 146f02001: `uv run pytest tests/rag/test_rag_stages.py -q --collect-only` reports 76 collected; the 9 leg-injection sites are at `:215,314,340,456,486,489,521,595,671` (the `:486` site injects `ValueError`, the rest inject `sqlite3.OperationalError`; all nine types are in the caught set); `test_vector_error_still_returns_fts_hits` starts at `:440` (`:440-470`) and `test_both_legs_fail_counts_two_errors` at `:472` (`:472-505`); `rg -c "\"rag.stages.search.RagRepository\""` reports 17; file size 50952 B.
- The escape tests' "no counter moved" assertion is well-defined because `PipelineContext.search_diagnostics` defaults to a fresh `SearchDiagnostics` (`scripts/rag/stage.py:52-53`, re-confirmed at HEAD).
- The four tests pass against HEAD as well as after the extraction - the probe already ran them successfully against pre-change source - so the extraction commit and the test commit can land in either order without a red intermediate state (Plan Assumptions), while the Plan's commit-structure requirement (REQ-009) still orders extraction first.
- `Gated`: `plans/done/20261215-094805_piprev007_single-source-rrf-k.md` phase 3 - that Plan adds `test_fusion_stage_requires_rrf_k` (new) to this file, moving the collected baseline from 76 to 77, and its phase 5 pass rewrites nine `FusionStage(` sites here; and `Gated`: `plans/done/20261215-120829_piprev011_false-lazy-import-claims.md` phase 3 - that Plan adds `test_search_resolves_get_embedding_from_rag_llm_client_at_call_time` to `TestSearchStage`, moving the baseline to 78; both shift the line numbers this document cites, so re-locate by content (the `TestSearchStage` class body, `test_vector_error_still_returns_fts_hits`'s patch shape, and `test_both_legs_fail_counts_two_errors`, all preserved by those Plans).

## Design decisions

- Add no lifecycle test: `tests/rag/test_stage_lifecycle.py`'s `TestRunStageDirect::test_absorbed_exceptions_record_failure` (`:535-554`, parametrizes exactly the five lifecycle tuple members) and `test_unlisted_exception_propagates_without_result` (`:556-566`) already pin both sides of that boundary, which is why the Issue's coverage-boundary criterion needs no new lifecycle test (Plan AC-3, Design decision 2).
- Assert the full context facts on a propagating leg - `pytest.raises`, `vector_errors == 0`, `fts_errors == 0`, and `search_results == []` - so the test proves both "no leg swallowed it" and "no counter moved" (Plan AC-3).
- Follow `test_vector_error_still_returns_fts_hits`'s shape verbatim: `patch("rag.llm_client.get_embedding", new_callable=AsyncMock)` with `return_value=[0.1, 0.2, 0.3]`, `patch("rag.stages.search.RagRepository")`, `cfg = SimpleNamespace(top_k_search=10)`, `stage = SearchStage(cfg)`, one query in `mock_context.queries` (Plan Tests).

## Alternatives considered

- Injecting a rag-layer class in the escape tests: rejected - `ValueError`-mixin rag classes are absorbed by the caught set (the probe's finding), and the pinned names use the two measured escapes `sqlite3.DatabaseError` and `TypeError`; the rag-layer escape family is asserted by the docs pages instead (Plan Design decision 1, `piprev004` overlap).
- Changing `test_both_legs_fail_counts_two_errors` to inject one type on both legs: rejected - REQ-005 forbids touching existing tests, and the new `test_both_legs_degrade_for_the_same_exception_type` (new) adds the proof additively (Plan Tests).

## Implementation

### Target file
`tests/rag/test_rag_stages.py`

### Procedure

1. Re-locate by content (after the closed `piprev007` and `piprev011` Plans land): the `TestSearchStage` class body, `test_vector_error_still_returns_fts_hits`'s patch shape, and `test_both_legs_fail_counts_two_errors` (Plan Phase 1).
2. Append four tests (new) to `TestSearchStage` in the commit after the extraction commit (Plan Phase 3, REQ-005, REQ-009 commit structure):
   - `test_vector_leg_database_error_propagates_without_counter` (new): `vector_search.side_effect = sqlite3.DatabaseError("corrupt fts index")`, `fts_search.return_value` a hit list, `with pytest.raises(sqlite3.DatabaseError)` around `await stage.run(mock_context, db=mock_db)`, then assert `vector_errors == 0`, `fts_errors == 0`, `search_results == []`.
   - `test_fts_leg_type_error_propagates_without_counter` (new): the mirror with `TypeError("floats_to_blob: not a list")` on `fts_search`, asserting the same three context facts.
   - `test_leg_catch_set_is_one_declared_tuple` (new): assert `rag.stages.search._LEG_ERRORS == (sqlite3.OperationalError, RuntimeError, ValueError, OverflowError, struct.error)` and that the module has no other tuple of exception types.
   - `test_both_legs_degrade_for_the_same_exception_type` (new): one run, one query, `vector_search.side_effect = fts_search.side_effect = sqlite3.OperationalError("DB error")`, assert `vector_errors == 1`, `fts_errors == 1`, and `degraded is True`.
3. Run `uv run pytest tests/rag/test_rag_stages.py -q --collect-only`, then `uv run pytest tests/rag/test_rag_stages.py -q`, then the impact set, and confirm the 9 injection sites and the 17 `RagRepository` patch strings are unchanged (Plan Phase 3).

### Method

- Four additive test functions in `TestSearchStage`; `git diff -- tests/rag/test_rag_stages.py` must show exactly four added functions and no changed test body, assertion, or patch string (REQ-005, AC-3).

### Details

- The four test names are the literals `test_vector_leg_database_error_propagates_without_counter` (new), `test_fts_leg_type_error_propagates_without_counter` (new), `test_leg_catch_set_is_one_declared_tuple` (new), and `test_both_legs_degrade_for_the_same_exception_type` (new) (Plan REQ-005).
- `tests/rag` is outside mypy's scope (`pyproject.toml:127`), so the tests need no type-level companion (Plan Assumptions, shared with the `piprev011` cycle).
- `TestRunStageDirect` in `tests/rag/test_stage_lifecycle.py` stays at 42 collected with no new test (Plan AC-3).

## Compatibility considerations

- The 9 existing leg-injection sites and the whole `TestSearchStage` / `TestSearchDiagnostics` classes must pass unchanged (Plan Tests).
- `tests/rag/test_pipeline_refiner_fallback_counters.py`'s `refiner_exception: ` expectations stay green with no edit (Plan Tests).

## Security considerations

- No new input handling; the tests inject exception objects into in-process mocks only.

## Rollback considerations

- Reverting the test commit deletes exactly four test functions and restores the sequenced collected baseline (78 after the closed `piprev007` and `piprev011` guards); production code is untouched by this row (REQ-009 commit structure).

## Validation plan

- `uv run pytest tests/rag/test_rag_stages.py -q --collect-only` reports 82 (76 at HEAD, 77 after the closed `piprev007` guard test, 78 after the closed `piprev011` seam test, 82 after this Plan), and all four new tests pass (AC-3).
- `git diff -- tests/rag/test_rag_stages.py` adds only the four functions; the 9 injection sites and the 17 `"rag.stages.search.RagRepository"` patch strings are unchanged; `uv run pytest tests/rag/test_stage_lifecycle.py -q` still collects 42 with no new test (AC-3).
- The impact set `uv run pytest tests/rag/test_rag_stages.py tests/rag/test_stage_lifecycle.py tests/rag/test_diagnostics.py tests/rag/test_rag_pipeline.py tests/rag/test_pipeline_outcomes.py -q` passes at its step 1 baseline plus four (211 collected at HEAD 146f02001: 76 + 42 + 29 + 55 + 9; re-captured in Plan Phase 1) (Plan Validation plan).

## Completion criteria

- `TestSearchStage` holds the four new tests, each asserting its AC-3 contract, the collected count is the sequenced baseline plus exactly four, no existing test, assertion, or patch string changed, and `TestRunStageDirect` remains the lifecycle boundary's only pin (REQ-005; AC-3).

## Out of Scope

- The `_LEG_ERRORS` declaration itself (seq 01); the two documentation rewrites (seq 03, seq 04); any new lifecycle test; any change to the 9 existing injection sites (Plan Out-of-Scope, `UNK-01`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate `TestSearchStage`, `test_vector_error_still_returns_fts_hits`'s patch shape, and `test_both_legs_fail_counts_two_errors` by content (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev012 commits 41f0652cb 9a6075e11 75449514f 22d6b1fb5 |
| 2 | Append the four tests (new) to `TestSearchStage` in the commit after the extraction commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev012 commits 41f0652cb 9a6075e11 75449514f 22d6b1fb5 |
| 3 | Run the collected, pass, and impact-set runs and confirm the 9 injection sites and 17 patch strings unchanged (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev012 commits 41f0652cb 9a6075e11 75449514f 22d6b1fb5 |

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
- **Requirement ID**: REQ-005, REQ-009
- **Source issue**: issues/done/20261214-204012_piprev012_leg-failure-taxonomy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-125921_piprev012_leg-failure-taxonomy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-024429
- **Related target files**: `tests/rag/test_rag_stages.py`

## Execution Result (2026-12-16)
- Verification at HEAD 41f0652cb: `TestSearchStage` at `:71`, `test_vector_error_still_returns_fts_hits` at `:470` and `test_both_legs_fail_counts_two_errors` at `:501` - the four new tests were inserted between that test and the following `test_fts_error_keeps_vector_hits`; collected 78 and the impact set collected 216 at the re-captured baseline (the plan's cited 76 / 211 are the pre-`piprev007` HEAD values).
- Executed in Commit 2 (9a6075e11, the commit after the extraction commit per REQ-009): `test_vector_leg_database_error_propagates_without_counter` (sqlite3.DatabaseError on `vector_search` raises out of `SearchStage.run`, counters and `search_results` untouched), `test_fts_leg_type_error_propagates_without_counter` (TypeError mirror on `fts_search`), `test_leg_catch_set_is_one_declared_tuple` (`_LEG_ERRORS` equals the five members in order, and an `ast.walk` of the module asserts every `ExceptHandler.type` is the Name `_LEG_ERRORS`), and `test_both_legs_degrade_for_the_same_exception_type` (one `sqlite3.OperationalError` on both legs: `vector_errors == 1`, `fts_errors == 1`, `degraded is True`). The diff is 130 added lines with zero deletions; collected 78 to 82, 82 passed; impact set collected 216 to 220 (= baseline + 4), 220 passed; `tests/rag/test_stage_lifecycle.py` stays 42 collected with no new test (AC-3).
- Implementation notes: the two propagation tests pre-seed `mock_context.search_diagnostics = SearchDiagnostics()` because `SearchStage.run` assigns context fields only after `_search_all_queries` returns, so the zero-counter assertions after `pytest.raises` verify the run stored nothing. The AST guard first failed on `ExceptHandler.test` (the attribute is `type`); corrected in one retry. Its loudness was verified out-of-band: an inlined-tuple sample flipped the guard assertion to `False`.
- Count drift recorded, same wording note as the `piprev011` record: the 17 cited `"rag.stages.search.RagRepository"` sites are byte-identical (zero deletions in the diff); the file-level count is 18 to 21 because the `piprev011` seam test and the three new tests patch the same namespace.
