## Goal

- Rename the writer half of the refiner-name coupling in `scripts/rag/augment.py`: the import at `:21` and the refiner record's `stage_name` write at `:106` move from `PipelineStageName` to `RefinerStageName`, keeping the record's status, elapsed, and reason fields unchanged (REQ-003).

## Scope

**Release unit**: honest stage-name vocabulary

## Assumptions

- Verified at HEAD 146f02001: `scripts/rag/augment.py:21` reads `from rag.enums import PipelineStageName, StageStatus`; `:106` reads `stage_name=PipelineStageName.REFINER.value` inside the `:104-111` `last_stage_results` append; the record's status is derived at `:100-103` (using bare `StageStatus` at `:102`) and the fallback log at `:112-116` is independent of the name; file size 3914 B against the 32768 B gate. Matches the Plan's recorded evidence.
- `Gated`: `plans/done/20261215-075115_piprev003_refiner-concern-split.md` phases 2, 4, 5, 6 - that Plan deletes the `search_diagnostics` parameter (`scripts/rag/augment.py:42`), field assignment (`:48`), reset reassignment (`:70`), getter and setter (`:57-59`), renames the policy-layer function, and requires the budgets from the caller; those commits move the line numbers of this row's cited sites, so the anchors are the `stage_name=` write and the `rag.enums` import line, both of which survive the piprev003 edits and are re-located by content after they land (Plan Assumptions 5, Risks 3; the surviving merge anchor is `scripts/rag/pipeline.py`'s `last_stage_results` statement).
- The `StageStatus` and `StageResult` imports in this module stay used after the rename (`StageStatus` at `:102`, `StageResult` at `:22`), so nothing is stranded by the import-line edit (Plan Predictable fallout check).

## Design decisions

- Both halves of the coupling change in the commit that renames the declaration (Plan Implementation Intent): the writer (`:106`) and the reader (`scripts/rag/diagnostics.py:42`, seq 02) must move together with the class (seq 01), or collection breaks.
- The refiner record itself is not touched: only the name expression changes; `StageResult.stage_name` stays `str` and the append keeps the same field values (Plan Design decision 4, REQ-008).

## Alternatives considered

- Editing this file's line numbers literally at `:106` without content re-location: rejected - the `piprev003` edits move the record block, so the Plan mandates content anchors (Plan Risks 3).
- Renaming only this site while leaving `scripts/rag/diagnostics.py` on the old name: impossible by construction - the old class name ceases to exist in the same commit (seq 01), and mypy fails on the stale import.

## Implementation

### Target file
`scripts/rag/augment.py`

### Procedure

1. After the gated `piprev003` Phase 2, 4, 5, 6 commits have landed, re-locate by content: the `rag.enums` import line containing `PipelineStageName`, and the `stage_name=PipelineStageName.REFINER.value` line inside the `last_stage_results` append of the augment path (Plan Phase 1).
2. Rename both sites to `RefinerStageName`, keeping the `.value` form and the record's status, elapsed, and `fallback_reason` fields byte-identical (Plan Phase 2, REQ-003).
3. Land step 2 in the same commit as seq 01-02 and seq 04-05, then run `uv run mypy scripts`, the AC-1 `rg` pair, and `uv run pytest tests/rag/test_augment_refiner.py tests/rag/test_augment_integration.py tests/rag/test_pipeline_refiner_fallback_counters.py -q` (Plan Phase 2).

### Method

- Two name substitutions; the value-preservation proof is the refiner-fallback counter suite (`tests/rag/test_pipeline_refiner_fallback_counters.py`: `:95,124,153,182,212,229` literal `"refiner"` selectors and four counter assertions) rather than diff review (row Related Tests).

### Details

- If `piprev013`'s future Plan merges modules (UNK-02), re-verify this file's path before the rename commit; do not pre-emptively move code between modules - the Issue Constraint forbids module merges here.
- The `fallback_reason` strings (`refiner_returned_empty`, `refiner_exception:*`) are payload-observable and must stay byte-identical (REQ-008).
- `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:78` already names the `refiner` stage name and stays unchanged (REQ-008).

## Compatibility considerations

- The only production consumer of stage vocabulary downstream is `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:222`, which reads `pipeline.last_timings` values, not names; the deployed rag-pipeline MCP service's responses are unchanged and no restart beyond the normal rsync is required (Plan Operational dependency inspection).
- `tests/rag/test_augment_refiner.py` and `tests/rag/test_augment_integration.py` are also edited by the Frozen `piprev003` Plan (its procedures `implementations/20261215-215813_06,07`); this row runs them after its own commit without editing them (Gated ordering above).

## Security considerations

- No new input handling; the refiner record carries the same values as before (AC-2).

## Rollback considerations

- Part of Plan commit 1 together with the declaration rename (seq 01) and the reader rename (seq 02); a revert restores all three at once, and the `piprev003` edits are unaffected either way.

## Validation plan

- `rg -n "PipelineStageName" scripts tests docs config registry tools` no match; `rg -n "RefinerStageName" scripts tests` shows exactly the eleven renamed sites (AC-1).
- `uv run pytest tests/rag/test_augment_refiner.py tests/rag/test_augment_integration.py tests/rag/test_pipeline_refiner_fallback_counters.py -q` green with every `"refiner"` selector and counter assertion unchanged (AC-2, row Related Tests).
- `uv run mypy scripts` clean; `uv run python tools/check_module_size.py` `ALL OK` (this file stays near 3914 B).

## Completion criteria

- Both sites name `RefinerStageName` with `.value` kept, the refiner record's field values are unchanged, the augment and fallback-counter suites pass unchanged, and mypy is clean (REQ-003; AC-1, AC-2).

## Out of Scope

- The `search_diagnostics` collaborator removal, the setter deletion, and the policy-function rename - those belong to the Frozen `piprev003` Plan (its procedures `implementations/20261215-215813_01-03,06,07`); the refiner budget plumbing; the counter tests (seq 04); the docs sentences (seq 07-08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import line and the `stage_name=` write by content after the gated piprev003 commits landed (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | re-located: import :21, write at :89 after the landed piprev003 edits, recorded drift |
| 2 | Rename both sites to `RefinerStageName` keeping `.value` and the record fields byte-identical (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | executed in Commit 1 5e3756f56 |
| 3 | Run mypy, the rename `rg` pair, and the augment plus fallback-counter suites (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | mypy clean; augment and fallback-counter suites green in the 427-passed run |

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
- **Related target files**: `scripts/rag/augment.py`

## Execution Result (2026-12-16)
- Verification at HEAD e76862bbe: the import matched at `:21`, but the `stage_name=` write sits at `:89`, not `:106` - the gated piprev003 phases 2/4/5/6 landed and moved the record block exactly as the Plan's Assumption 5 predicted; the content anchor (`stage_name=PipelineStageName.REFINER.value` in the `last_stage_results` append) was unique and used.
- Executed in Commit 1 (5e3756f56): both sites renamed with `.value` kept and the record's status/elapsed/reason fields byte-identical; `tests/rag/test_augment_refiner.py`, `tests/rag/test_augment_integration.py`, and `tests/rag/test_pipeline_refiner_fallback_counters.py` (its six literal `"refiner"` selectors) passed unchanged in the 427-passed run, proving value preservation.
