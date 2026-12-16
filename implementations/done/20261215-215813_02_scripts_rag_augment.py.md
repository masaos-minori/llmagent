## Goal
- Delete the `search_diagnostics` parameter, field, reset line, getter and setter and the unused `last_stage_results` setter from `AugmentRefiner`, drop the now-unused `SearchDiagnostics` import, and update the import, call, and `Module layout` docstring for the renamed refiner function (REQ-002, REQ-003, REQ-005).

## Scope
**Release unit**: dead-refiner-state removal

## Assumptions
- Verified at HEAD 146f02001: `:23` is `from rag.models_result import SearchDiagnostics`; `:24` imports `RefineResult, refine_context`; `:42` is the `search_diagnostics: SearchDiagnostics | None = None,` parameter; `:48` is `self._search_diagnostics = search_diagnostics or SearchDiagnostics()`; `:52-55` is the `last_stage_results` property; `:57-59` the setter; `:61-71` the `reset_request_state` docstring including "Assigns fresh objects rather than clearing the existing list, so a list previously handed to ``RagPipeline.last_stage_results`` is never mutated in place."; `:70` the `SearchDiagnostics()` reassignment; `:73-80` the getter/setter pair; `:91` the `refine_context(` call; `:96-98` the three budget kwargs; `:104-111` the `StageResult` append. All match the Plan's recorded evidence exactly.
- `rg -n "_augment_refiner\.[a-z_]+" scripts` at HEAD returns exactly `pipeline.py:217` (`reset_request_state`), `:249` (`run_refiner`), `:255` (`last_stage_results` read) - no production reader or writer of `search_diagnostics` and no caller of the deleted setter (AC-1 gate, re-run after the edit).
- The constructor-argument removal (this document, Plan Phase 2) breaks the `_make_refiner` helpers in both augment test files, so seq 06-07 land in the same release unit (Plan Release unit 1).

## Design decisions
- `reset_request_state()` keeps assigning a fresh `_last_stage_results` list rather than clearing it (REQ-002): that is the non-mutation guarantee seq 05's characterization test pins and the guarantee `pipeline.py:254-256` relies on; the `SearchDiagnostics()` reassignment at `:70` is deleted together with the collaborator, the fresh-list line stays.
- The `last_stage_results` property (`:52-55`) and the `append` at `:104` stay (REQ-003): `scripts/rag/pipeline.py:255` reads the list; only the never-called setter is dead.

## Alternatives considered
- Keeping a refiner diagnostics accessor - rejected by the Plan: `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:68` already records the accessor as "Functionally inert", `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:47` names `RagPipeline.get_diagnostics()` as the surface, and diagnostics ownership belongs to the piprev008 review unit.

## Implementation
### Target file
`scripts/rag/augment.py`

### Procedure
1. Delete the `search_diagnostics` parameter at `:42`, the field assignment at `:48`, the reassignment at `:70`, and the getter/setter at `:73-80`, then delete the `SearchDiagnostics` import at `:23` (it becomes unused; the `StageResult` import it shares must stay because `:104-111` uses it).
2. Delete the `last_stage_results` setter at `:57-59`; keep the property at `:52-55`.
3. Update `:24` and `:91` to the renamed `refine_reranked_chunks` and the `Module layout` line at `:9` (`rag/pipeline_refiner.py — RefineResult, refine_reranked_chunks`) in the rename commit (Plan Phase 4).
4. Keep `run_refiner`'s body, the `ValueError` at `:88-89`, the budget kwargs at `:96-98`, and the `StageResult` record at `:104-111` (`stage_name=PipelineStageName.REFINER.value`, `fallback_reason=refined.reason`) byte-identical (REQ-010, AC-5).

### Method
- Phase 2 commit removes the dead state; the Phase 4 commit carries the rename; the import-line edits keep both commits independently green with the sibling test updates (Plan Release units 1 and 2).

### Details
- After the deletions the constructor signature is `cfg`, `on_status`, `llm` only; constructor injection itself stays (Plan consumer scan: `AugmentRefiner` is constructed only at `pipeline.py:132` and via the unused `:94` injection parameter).
- `uv run mypy scripts` catches any remaining writer of the deleted setter or reader of the deleted property (Plan Risk 6 mitigation).

## Compatibility considerations
- The construction site argument at `scripts/rag/pipeline.py:135` (seq 03) is removed in the same commit as this document's Phase-2 edits; the two `_make_refiner` helpers (seq 06-07) are updated in the same release unit.
- Dropping the `SearchDiagnostics` import removes the `rag.augment` -> `rag.models_result` edge (Plan Architecture analysis): no new edge, no cycle; `lint-imports` keeps 10 contracts.

## Security considerations
- N/A: the diagnostics counters and reason strings live in `scripts/rag/diagnostics.py` and `scripts/rag/stage.py`, which this document does not touch (REQ-010 keeps `PipelineContext.search_diagnostics`).

## Rollback considerations
- N/A: revert the commit; no data or config state is involved.

## Validation plan
- `rg -n "search_diagnostics" scripts/rag/augment.py`: no match; `rg -n "search_diagnostics" scripts/rag`: matches only in `pipeline.py`, `stage.py`, `stage_lifecycle.py`, `diagnostics.py`, `stages/search.py` (AC-1).
- `uv run pytest tests/rag/test_augment_refiner.py tests/rag/test_augment_integration.py -q`: passes with the seq 06-07 updates.
- `uv run mypy scripts`: reports any residual assignment to the deleted property (Plan Validation plan).
- Executed 2026-12-16: `mypy` clean, no residual writer. As a derived detail of the collaborator deletion, the class docstring "status callback, diagnostics, and RagLLM" phrasing and the `reset_request_state()` docstring "carry stale diagnostics" phrasing were removed; the non-mutation guarantee sentence was kept.

## Completion criteria
- `AugmentRefiner` has no diagnostics collaborator, no unused setter, and imports the renamed function; the stage-record append and constructor injection are unchanged (REQ-002, REQ-003, REQ-005, REQ-010; AC-1, AC-4).

## Out of Scope
- The construction-site edit (seq 03), the two test files' helper edits (seq 06-07), the function definition rename (seq 01), and the `PipelineContext.search_diagnostics` field (`scripts/rag/stage.py:53-55`, REQ-010).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the diagnostics collaborator, the setter, and the unused import (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-002, REQ-003; lands with seq 03 and seq 06-07 |
| 2 | Update the import, call, and `Module layout` line for the renamed function (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | REQ-005; lands with seq 01, 04, 05 |
| 3 | Run the AC-1 `rg` checks, the two augment test files, and mypy (Plan Phase 2-3) | Completed | 2026-12-16 | 2026-12-16 | AC-1, AC-8 |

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
- **Requirement ID**: REQ-002, REQ-003, REQ-005, REQ-010
- **Source issue**: issues/20261214-204003_piprev003_refiner-concern-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-075115_piprev003_refiner-concern-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-215813
- **Related target files**: `scripts/rag/augment.py`
