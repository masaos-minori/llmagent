## Goal

- Rename the four `PipelineStageName` sites in `tests/rag/test_rag_quality_regression.py` - the import at `:13` and the three fixture `stage_name=` writes at `:264,305,346` - with every expected counter value unchanged (REQ-004).

## Scope

**Release unit**: honest stage-name vocabulary

## Assumptions

- Verified at HEAD 146f02001: `:13` reads `from rag.enums import PipelineStageName`; `:264`, `:305`, `:346` each read `stage_name=PipelineStageName.REFINER.value` inside fixture-built `stage_results`; the counter assertions at `:282-284` and `:323-325` are value assertions on the diagnostics dict; module collects 14 tests. Matches the Plan's recorded evidence.
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 6 - that Plan's Phase 6 ("Remaining mock updates") edits this file before this row's line references remain valid (Plan Scope `Depends on` bullets; its procedure `implementations/20261215-212855_06_tests_rag_test_rag_quality_regression.py.md` lands first).
- The fixture builds the payload the counters read, so a rename that misses these sites is a collection failure (`NameError` at import, a mypy error statically), not a silent pass (row Reason for Modification).

## Design decisions

- No expectation may move: the rename is provably value-preserving because the three fixture-construction tests keep their expected counter values (`:282-284`, `:323-325`, and the no-retry case at `:327-364`) (REQ-004).

## Alternatives considered

- Replacing the fixture `stage_name=PipelineStageName.REFINER.value` expressions with the plain string `"refiner"` to reduce coupling: rejected - the row's mandate is a rename of the same enum use, and the fixture is one of the sites AC-1 counts among the eleven renamed sites; converting to a literal would leave a name vocabulary unpinned by the enum.

## Implementation

### Target file
`tests/rag/test_rag_quality_regression.py`

### Procedure

1. After the gated `piprev001` Phase 6 commit has landed, re-locate by content: the `from rag.enums import PipelineStageName` import and the three `stage_name=PipelineStageName.REFINER.value` fixture lines (Plan Phase 1).
2. Rename all four sites to `RefinerStageName` (`from rag.enums import RefinerStageName`; `stage_name=RefinerStageName.REFINER.value`), keeping every counter expectation byte-identical (Plan Phase 2, REQ-004).
3. Land step 2 in the same commit as seq 01-03 and 04, then run `uv run pytest tests/rag/test_rag_quality_regression.py -q` plus the counter regression set and `uv run mypy scripts` (Plan Phase 2).

### Method

- Four mechanical name substitutions in one module; the regression proof is the unchanged counter assertions (`:282-284`, `:323-325`) and the three existing refiner diagnostics tests passing with their expected values (row Related Tests).

### Details

- Keep the import position and the fixture dict key order unchanged so the diff is name-only (AC-2 payload neutrality extends to the fixture payload construction).
- The no-retry case (`:327-364`) keeps its behavior assertions untouched.

## Compatibility considerations

- The module collects 14 before and after this row; the collected-count baseline is stated against the post-`piprev001` landed state (Gated bullet).
- `tests/rag/test_pipeline_refiner_fallback_counters.py` is edited by the Frozen `piprev001` Plan (its Phase 5) and run unchanged by this Plan as the payload-value regression set (Reference Files).

## Security considerations

- None new; the file builds in-memory fixtures.

## Rollback considerations

- Part of Plan commit 1 together with the declaration rename; reverting commit 1 restores the four sites with the old class name (Plan Implementation Intent).

## Validation plan

- `rg -n "PipelineStageName" scripts tests docs config registry tools` no match; the four sites appear under `rg -n "RefinerStageName" scripts tests` (AC-1).
- `uv run pytest tests/rag/test_rag_quality_regression.py -q` green at 14 collected with all counter expectations unchanged (row Evidence, AC-2).
- `uv run mypy scripts` clean (Validation plan).

## Completion criteria

- Import and three fixture sites name `RefinerStageName`, the three refiner diagnostics tests pass with unchanged expected values, and the module still collects 14 (REQ-004; AC-1, AC-2).

## Out of Scope

- The mock updates themselves (Frozen `piprev001` Plan phase 6, procedure `implementations/20261215-212855_06_tests_rag_test_rag_quality_regression.py.md`); the counter tests (seq 04); the guard function (seq 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import and the three fixture sites after the gated piprev001 edit landed (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | import :13 matched; fixtures at :264/:306/:348 after the landed piprev001 edit, recorded drift; collected 14 |
| 2 | Rename the four sites keeping every counter expectation byte-identical (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | executed in Commit 1 5e3756f56 |
| 3 | Run the module suite, the counter regression set, and mypy (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | module passed 14 inside the 427-passed run; mypy clean |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/done/20261214-204010_piprev010_stage-name-vocabulary-mix.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-113740_piprev010_stage-name-vocabulary-mix.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-015113
- **Related target files**: `tests/rag/test_rag_quality_regression.py`

## Execution Result (2026-12-16)
- Verification at HEAD e76862bbe: the import matched at `:13`; the three fixture writes sit at `:264`, `:306`, `:348` (the plan cites `:264,305,346`; the gated piprev001 phase 6 edit shifted the last two); the module collected 14 as predicted.
- Executed in Commit 1 (5e3756f56): all four sites renamed with every counter expectation byte-identical; the module passed 14 inside the 427-passed run.
