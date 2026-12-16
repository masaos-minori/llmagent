## Goal

- Rename the reader half of the refiner-name coupling in `scripts/rag/diagnostics.py`: the import at `:10` and the refiner-selector comparison at `:42` move from `PipelineStageName` to `RefinerStageName` with every counter, status filter, and payload key byte-identical (REQ-003).

## Scope

**Release unit**: honest stage-name vocabulary

## Assumptions

- Verified at HEAD 146f02001: `:10` reads `from rag.enums import PipelineStageName, StageStatus`; `:42` reads `if r.get("stage_name") == PipelineStageName.REFINER.value` inside the refiner counter block (`:39-55`); `:36` reads `degraded = [r for r in stage_results if r.get("status") == StageStatus.DEGRADED]`, a bare-member comparison this row must not touch; file size 2836 B; `radon cc -n B` reports `PipelineDiagnostics` and `PipelineDiagnostics.to_dict` as rank C, and no function body changes here, so the ranks are unchanged.
- Behavior probes re-run at HEAD against `PipelineDiagnostics(search_diagnostics=SearchDiagnostics(), stage_results=(...))`: one degraded record named `"AugmentRefiner"` yields `refiner_fallback_count = 0`, `refiner_returned_empty = 0`, `refiner_exception_count = 0`, `fallback_count = 1`, `fallback_reasons = ["refiner_returned_empty"]`; a degraded `"SearchStage"` record plus a degraded `"refiner"` record yields `refiner_fallback_count = 1`, `refiner_returned_empty = 1`, `fallback_count = 2`, `fallback_reasons = ["search leg failure", "refiner_returned_empty"]`. The `:42` selector matches only the exact `"refiner"` string, so the rename changes no counter value.
- No cross-plan `Gated` overlap applies: none of the four Frozen Plans (`piprev001`, `piprev003`, `piprev004`, `piprev008`) has a target row for `scripts/rag/diagnostics.py` - their target rows cover `scripts/rag/models_result.py`, `scripts/rag/models_data.py`, `scripts/rag/types.py`, `scripts/rag/enums.py`, `scripts/rag/exceptions.py`, `scripts/rag/pipeline_refiner.py`, `scripts/rag/augment.py`, `scripts/rag/pipeline.py`, `scripts/rag/stage_lifecycle.py`, test modules, and docs pages (Plan Assumptions, step 8b overlap judgment: seven overlaps, none here).

## Design decisions

- Keep the `.value` form at both renamed sites (REQ-003): the stored field is `str` (`scripts/rag/stage.py:34`), and `.value` states that the stored value is the enum string.
- The row is a pure name substitution: the counters are protected only by tests (`seq 04`), not by the type system, because `scripts/rag/diagnostics.py:39-44` filters on the stage name before status (Plan Design decision 3).

## Alternatives considered

- Tightening the selector so class-named records also feed the refiner counters: rejected - that is Decision B's payload-vocabulary change, rejected with evidence in Plan Design decision 1; the split is pinned as intended behavior by the `seq 04` silent-zero contract test instead.
- Normalizing the `.value`-versus-bare-member style mix in this file (`:36,43` bare, `:42` `.value`): deferred - recorded as the `piprev014`-class hygiene item in `REQ-009` (UNK-04), not edited in this row.

## Implementation

### Target file
`scripts/rag/diagnostics.py`

### Procedure

1. Re-locate by content (after the Frozen Plans' landed edits): the `rag.enums` import line containing `PipelineStageName`, and the refiner-selector comparison line `r.get("stage_name") == PipelineStageName.REFINER.value` inside the `PipelineDiagnostics.to_dict` counter block (Plan Phase 1).
2. Rename both sites to `RefinerStageName`, keeping the `.value` form, the three counters (`refiner_fallback_count`, `refiner_returned_empty`, `refiner_exception_count`), the status filters, and every payload key byte-identical (Plan Phase 2, REQ-003).
3. Land step 2 in the same commit as seq 01 and seq 03-05, then run `uv run mypy scripts`, the AC-1 `rg` pair, and the counter regression set `uv run pytest tests/rag/test_diagnostics.py tests/rag/test_pipeline_refiner_fallback_counters.py tests/rag/test_rag_quality_regression.py -q` (Plan Phase 2).

### Method

- Two name substitutions; payload neutrality is proven by the AC-2 suites and the zero-diff check on `scripts/rag/stage_lifecycle.py`, `scripts/rag/pipeline.py`, and `scripts/rag/stage.py`, not by diff review.

### Details

- Do not touch `StageStatus` at `:36` and `:43`, the `StageResult` import at `:13`, or the `SearchDiagnostics` typing - all stay used after the rename (Plan Predictable fallout check).
- The six bare-member `StageStatus` sites (`scripts/rag/diagnostics.py:36,43`, `scripts/rag/stage_lifecycle.py:104,140,154`, `scripts/rag/pipeline.py:67,74`) stay untouched (REQ-003).
- The counter key set is the settled `issues/done/20261110-170709_rmcompat002_rag-diagnostics-model.md` design; no key may be added, removed, or reordered.

## Compatibility considerations

- `scripts/rag/pipeline.py:278` constructs `PipelineDiagnostics` and `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:222` consumes stage values, not names; both are unchanged by this row (Affected areas: Low blast radius).
- `tests/rag/test_diagnostics.py` (seq 04) and `tests/rag/test_rag_quality_regression.py` (seq 05) are the test-side consumers renamed in the same commit.

## Security considerations

- No new input handling; the selector reads recorded payload strings exactly as before (AC-2).

## Rollback considerations

- Part of Plan commit 1; reverting commit 1 restores the old name at this file's two sites together with the declaration and every other consumer (Plan Implementation Intent).

## Validation plan

- `rg -n "PipelineStageName" scripts tests docs config registry tools` no match; `rg -n "RefinerStageName" scripts tests` returns exactly the eleven renamed sites (AC-1).
- `uv run pytest tests/rag/test_diagnostics.py tests/rag/test_pipeline_refiner_fallback_counters.py tests/rag/test_rag_quality_regression.py -q` green, and `tests/rag/test_pipeline_refiner_fallback_counters.py` keeps its six `"refiner"` selectors and four counter assertions unchanged (AC-2, Validation plan).
- `uv run mypy scripts` clean (Validation plan: rename completeness).

## Completion criteria

- Both sites name `RefinerStageName` with the `.value` form kept, the counter block and payload keys are byte-identical, the counter regression suites pass unchanged, and mypy is clean (REQ-003; AC-1, AC-2).

## Out of Scope

- The two new counter tests (`seq 04`); the guard function (`seq 06`); `.value`-style normalization (`REQ-009` piprev014 item); the MCP timings fixture mismatch (`REQ-009` follow-up issue); the ingestion and git MCP `stage_name` vocabularies (REQ-008).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import line and the refiner selector by content (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | sites re-located at :10 and :42 byte-identical |
| 2 | Rename both sites to `RefinerStageName` keeping `.value` and the counter code byte-identical (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | executed in Commit 1 5e3756f56 |
| 3 | Run mypy, the rename `rg` pair, and the counter regression suites (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | mypy clean, zero payload diff, 427 passed in the counter regression set |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/done/20261214-204010_piprev010_stage-name-vocabulary-mix.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-113740_piprev010_stage-name-vocabulary-mix.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-015113
- **Related target files**: `scripts/rag/diagnostics.py`

## Execution Result (2026-12-16)
- Verification at HEAD e76862bbe: the import at `:10` and the refiner-selector comparison at `:42` were byte-identical to the record, and the no-gate claim held (no Frozen Plan target row lists this file).
- Executed in Commit 1 (5e3756f56): both sites renamed with the `.value` form kept and the counter block byte-identical; `git diff --stat scripts/rag/stage_lifecycle.py scripts/rag/pipeline.py scripts/rag/stage.py` showed zero diff (AC-2), and the counter regression suites (`test_diagnostics.py`, `test_pipeline_refiner_fallback_counters.py`, `test_rag_quality_regression.py`) passed inside the 427-passed rename-commit run.
