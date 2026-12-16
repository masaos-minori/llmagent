## Goal

- Rename the three `PipelineStageName` sites in `tests/rag/test_diagnostics.py` with no assertion change, and add the two counter tests that turn the Issue's silent-zero failure mode into pinned behavior: `test_mixed_stage_name_vocabulary_counts_refiner_only` (new) and `test_class_named_refiner_record_counts_zero` (new), as methods of `TestPipelineDiagnosticsConstruction` (`:158`) (REQ-004, REQ-005).

## Scope

**Release unit**: pinned refiner observability

## Assumptions

- Verified at HEAD 146f02001: `class TestPipelineDiagnosticsConstruction` at `:158`; `test_refiner_degraded_counted_by_enum_name` at `:384-402` with the docstring `"""The refiner counter matches the PipelineStageName.REFINER value."""` at `:385`, the in-function import `from rag.enums import PipelineStageName` at `:386`, and `stage_name=PipelineStageName.REFINER.value` at `:393`; `test_disabled_and_skipped_stages_not_counted` at `:353-382` builds class-named records; module collects 29 tests; `def test_cumulative_counters_excluded` at `:250`. Matches the Plan's recorded evidence.
- `Gated`: `plans/done/20261215-101408_piprev008_unread-cross-run-counters.md` phases 2, 3 - that Plan's Phase 2 deletes `test_cumulative_counters_excluded` (`:250-262` at HEAD), so the pre-change baseline for this row is 28 collected and the final state is 30, and its Phase 3 adds tests to this module before this row's additions land (row Evidence; Plan Scope `Depends on` bullets).
- The two new tests' expectation sets are the values of the `REQ-001` probes re-run at HEAD: the mixed `"SearchStage"` + `RefinerStageName.REFINER` pair yields `refiner_fallback_count = 1`, `refiner_returned_empty = 1`, `fallback_count = 2`, `fallback_reasons = ["search leg failure", "refiner_returned_empty"]`; the `"AugmentRefiner"`-named degraded record yields `refiner_fallback_count = 0`, `refiner_returned_empty = 0`, `refiner_exception_count = 0`, `fallback_count = 1`.
- The class-name vocabulary in `:353-382` is unchanged by this Plan - those assertions are part of the AC-2 proof set.

## Design decisions

- The two tests pin the invariant and the failure mode (Plan Design decision 3): the mixed-vocabulary test pins that class-named and refiner records coexist and only the refiner record feeds the refiner counters; the silent-zero test pins the Issue's failure mode as specified behavior, so a future selector change must fail a named test rather than silently report zeros.
- `test_class_named_refiner_record_counts_zero` (new)'s docstring names the vocabulary split as the pinned contract rather than the bug (REQ-005).
- The Issue's `scripts/rag/stage_lifecycle.py:159` guard requirement is not implemented here: no test can place a refiner record on that log line because `scripts/rag/pipeline.py:166` copies the lifecycle's records before the refiner record is appended; the existing `tests/rag/test_stage_lifecycle.py:294` caplog test is the satisfied half (Plan Design decision 3, Risks 5).

## Alternatives considered

- Testing the split in `tests/rag/test_stage_lifecycle.py` with a refiner record: rejected as impossible today (Plan Risks 5) and because that file is a run-don't-edit regression set for this Plan (Reference Files).
- Asserting only `refiner_fallback_count` and skipping `fallback_reasons` order: rejected - REQ-005 fixes the full expectation set including `fallback_reasons == ["search leg failure", "refiner_returned_empty"]` in payload order, matching the settled `issues/done/20261110-170709_rmcompat002_rag-diagnostics-model.md` key design.

## Implementation

### Target file
`tests/rag/test_diagnostics.py`

### Procedure

1. After the gated `piprev008` Phase 2 and 3 commits have landed, re-locate by content the three old-name sites: the `test_refiner_degraded_counted_by_enum_name` docstring naming the enum, its in-function `from rag.enums import PipelineStageName` import, and its `stage_name=PipelineStageName.REFINER.value` record construction (Plan Phase 1).
2. Rename the three sites to `RefinerStageName` with the test's expected counter values unchanged (`refiner_fallback_count == 1`, `refiner_returned_empty == 1`), landing this rename in the same commit as seq 01-03 and 05 (Plan Phase 2, REQ-004).
3. In the next commit (Plan Phase 3, REQ-005), add to `TestPipelineDiagnosticsConstruction` (the class that already holds `test_refiner_degraded_counted_by_enum_name`): `test_mixed_stage_name_vocabulary_counts_refiner_only` (new), which builds one `StageResult` named `"SearchStage"` (degraded, reason `search leg failure`) and one named `RefinerStageName.REFINER` (degraded, reason `refiner_returned_empty`) and asserts `refiner_fallback_count == 1`, `refiner_returned_empty == 1`, `fallback_count == 2`, and `fallback_reasons == ["search leg failure", "refiner_returned_empty"]`; and `test_class_named_refiner_record_counts_zero` (new), which builds one degraded `StageResult` named `"AugmentRefiner"` and asserts `refiner_fallback_count == 0`, `refiner_returned_empty == 0`, `refiner_exception_count == 0`, and `fallback_count == 1`.
4. Record the two `REQ-001` probe results in the commit message of the commit that lands step 3 (REQ-001, AC-6).
5. Run `uv run pytest tests/rag/test_diagnostics.py -q --collect-only` (expect 30 in the final state) and `uv run pytest tests/rag/test_diagnostics.py -q` (Plan Phase 3, Validation plan).

### Method

- A three-site rename plus two additive methods constructed from the recorded probe expectations; the value-preservation proof for the rename is the existing test's unchanged expectations (`:283-284` analogues at `:396-402`), and the new tests' expectations are the HEAD probe outputs recorded in step 4.

### Details

- Build the records with `StageResult` from `rag.stage` and `search_diagnostics=SearchDiagnostics()` from `rag.models_result`, matching the existing tests in the class (`:353-402`).
- The new tests reference `RefinerStageName.REFINER` (the name seq 01 lands in the rename commit); the mixed test uses the enum member, while the `"AugmentRefiner"` and `"SearchStage"` names stay plain strings - that mixture is the vocabulary under test.
- `elapsed_seconds` values are not asserted; use short literals like the neighboring tests (`0.1`, `0.2`).

## Compatibility considerations

- The module's collected count lands at 30: 29 at HEAD, 28 after the gated `piprev008` deletion, plus these two (row Evidence, AC-3); the Plan's `tests/rag` whole-suite expectation tracks the batch's added tests (AC-7).
- `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` (seq 08) documents the vocabulary these tests pin; the tests land first (unit 2 before unit 3).

## Security considerations

- None new; the tests read in-memory payload dicts.

## Rollback considerations

- The rename (step 2) is part of Plan commit 1 and reverts with it; the two new tests are Plan commit 2, independently revertable - reverting commit 2 removes the pinning but not the rename (Plan Release units: "pinned refiner observability" is independently revertable).

## Validation plan

- `uv run pytest tests/rag/test_diagnostics.py -q --collect-only` reports 30 collected (29 at HEAD, 28 after the Frozen `piprev008` deletion, plus these two) and `uv run pytest tests/rag/test_diagnostics.py -q` is green with both new tests passing the recorded expectations (AC-3, Validation plan).
- After the rename commit, `tests/rag/test_diagnostics.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, and `tests/rag/test_rag_quality_regression.py` are green (Plan Tests, regression sets).
- The commit message of the commit landing the new tests records the two probe results (AC-6).

## Completion criteria

- Three sites renamed with assertions intact, both new tests exist in `TestPipelineDiagnosticsConstruction` with the recorded expectations and pass, the module collects 30, and the probe results are recorded in the commit message (REQ-004, REQ-005; AC-3, AC-6).

## Out of Scope

- The guard function (seq 06); the `test_cumulative_counters_excluded` deletion and the per-run invariant tests (Frozen `piprev008` Plan, procedure `implementations/20261216-000651_04_tests_rag_test_diagnostics.py.md`); edits to `tests/rag/test_stage_lifecycle.py` and `tests/rag/test_stage_observability.py` (run-only regression sets).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the three old-name sites after the gated piprev008 edits landed (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | sites at :371/:372/:379 after the landed piprev008 edits; collected 28 as planned |
| 2 | Rename the docstring, import, and record-construction sites with no assertion change (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | executed in Commit 1 5e3756f56 |
| 3 | Add `test_mixed_stage_name_vocabulary_counts_refiner_only` (new) and `test_class_named_refiner_record_counts_zero` (new) with the probe-recorded expectations and record the probes in the commit message (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | executed in Commit 2 d7337903d; probes and baselines recorded in its message, AC-6 met |
| 4 | Run collect-only (30) and the module suite (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | 30 collected, 30 passed, AC-3 met |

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
- **Requirement ID**: REQ-004, REQ-005
- **Source issue**: issues/done/20261214-204010_piprev010_stage-name-vocabulary-mix.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-113740_piprev010_stage-name-vocabulary-mix.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-015113
- **Related target files**: `tests/rag/test_diagnostics.py`

## Execution Result (2026-12-16)
- Verification at HEAD e76862bbe: the three sites re-locate at `:371` (docstring), `:372` (import), and `:379` (record), not `:385-393` - the gated piprev008 phase 2 deletion landed and the module collected 28, exactly the plan's post-piprev008 expectation; `TestPipelineDiagnosticsConstruction` sits at `:158` and `test_refiner_degraded_counted_by_enum_name` is the module's last method, so the two new methods were appended at file end inside the class. The two REQ-001 probes re-run at HEAD reproduced the plan's recorded values exactly (AugmentRefiner probe: 0/0/0 with `fallback_count = 1`; mixed probe: 1/1 with `fallback_count = 2` and the recorded reason order).
- Executed in Commit 1 (5e3756f56, rename) and Commit 2 (d7337903d, new tests): collected 28 to 30 (AC-3); both new tests pass with the probe-recorded expectations; the probe values and the collected baselines (14 `test_rag_quality_regression`, 42 `test_stage_lifecycle`, 4 `test_stage_observability`, 57 `test_rag_pipeline` against the plan's 55, drift from landed piprev001/piprev008 additions; `tests/rag` 1085 before the additions) are recorded in Commit 2's message (AC-6).
