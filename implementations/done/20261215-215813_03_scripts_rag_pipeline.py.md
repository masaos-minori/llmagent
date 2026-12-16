## Goal
- Drop the `search_diagnostics` argument at the `AugmentRefiner` construction site and rename the function named in the `augment()` fallback-chain docstring (REQ-002, REQ-009).

## Scope
**Release unit**: dead-refiner-state removal

## Assumptions
- `Gated`: this document is gated on `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 3 - that Plan edits this file's `:44-46` (the `_format_chunks` import alias) and `:194-197` (the fallback-chain docstring), so the construction site and the docstring chain must be re-located by content after its edits land, not by the line numbers recorded here (Plan Depends-on and Assumptions).
- Verified at HEAD 146f02001 (pre-piprev001 baseline): `:129-137` is the `AugmentRefiner(cfg=..., on_status=..., search_diagnostics=self.last_search_diagnostics, llm=self._llm)` construction with the argument at `:135`; `:194-197` is the "Fallback chain" docstring whose step 2 line reads "2. Refiner: ``refine_context()`` -> refined text (final) or None (fallback)"; `:217` `reset_request_state()`, `:249-251` `run_refiner`, `:254-256` the `last_stage_results` merge, and `:105` `self.last_stage_results: tuple[StageResult, ...] = ()` all stay unchanged (Plan row "unchanged reads").
- `self.last_search_diagnostics` remains a `RagPipeline` attribute used by other call sites after the argument is dropped - this document only removes the argument, not the pipeline-side diagnostics plumbing.

## Design decisions
- N/A (mechanical row): the Plan fixes both edits; the construction site is the only production writer of the deleted parameter.

## Alternatives considered
- N/A: the Plan fixes the edits (REQ-002, REQ-009).

## Implementation
### Target file
`scripts/rag/pipeline.py`

### Procedure
1. Delete the `search_diagnostics=self.last_search_diagnostics,` line at the construction site (`:135`), landing in the same commit as seq 02's `AugmentRefiner` deletions (Plan Phase 2).
2. In the documentation phase (Plan Phase 8), rewrite the fallback-chain docstring line that names ``refine_context()`` as chain step 2 to name `refine_reranked_chunks` with its owning file (`scripts/rag/pipeline_refiner.py`) (REQ-009; AC-7).
3. Keep `:217`, `:249-256`, and `:105` byte-identical (REQ-010; the stage-record merge is the consumer of the non-mutation guarantee seq 05 pins).

### Method
- Two disjoint edits in one file, landing in two different Plan phases (2 and 8); each is located by content because the gating Plan rewrites this region first.

### Details
- The docstring rewrite keeps the three-step chain structure (search / refiner / raw chunks) and only replaces the step-2 name and adds the owning file (Plan Documentation Impact: no doc page covers this docstring).
- The injection parameter at `:94` (`augment_refiner` optional) is not touched - constructor injection stays (Plan consumer scan: no test uses it).

## Compatibility considerations
- `tests/rag/test_stage_observability.py` and `tests/rag/test_pipeline_outcomes.py` gate the construction change (Plan Validation plan): construction succeeds without the deleted argument and the `last_stage_results` assertions pass unchanged.
- After seq 02 drops `SearchDiagnostics` from `augment.py`, the only remaining `search_diagnostics` matches in `scripts/rag` are in `pipeline.py`, `stage.py`, `stage_lifecycle.py`, `diagnostics.py`, `stages/search.py` (AC-1).

## Security considerations
- N/A: the pipeline-side diagnostics path (`PipelineContext.search_diagnostics`, `get_diagnostics()`) is untouched (REQ-010).

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `rg -n "search_diagnostics" scripts/rag`: only the five permitted files match (AC-1).
- `uv run pytest tests/rag/test_stage_observability.py tests/rag/test_pipeline_outcomes.py -q`: passes unchanged (Plan Validation plan).
- After Phase 8: `rg -n "refine_context()" scripts/rag/pipeline.py`: no match (docstring names the renamed function; AC-2, AC-7).
- Gate resolved (2026-12-16): piprev001 phase 3 landed in commit bca9ac43a; located by content at execution, the construction argument sat at `:132` and the docstring step-2 line at `:193` (both shifted from the frozen `:135` / `:194-197` baseline). The reset comment's "carries stale diagnostics" phrasing was removed as a derived detail of the collaborator deletion.

## Completion criteria
- The construction site carries no `search_diagnostics` argument and the fallback-chain docstring names the renamed function with its owning file, with the stage-record reads unchanged (REQ-002, REQ-009; AC-1, AC-7).

## Out of Scope
- The `AugmentRefiner` deletions (seq 02), the pipeline-side diagnostics attributes, the `last_stage_results` merge logic, and the docs pages (seq 08-09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Drop the constructor argument at the `AugmentRefiner` construction site (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-002; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 3 - that Plan edits this file's :44-46 and :194-197, so the site is re-located by content after its edits land |
| 2 | Rename the function named in the fallback-chain docstring (Plan Phase 8) | Completed | 2026-12-16 | 2026-12-16 | REQ-009; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 3 - that Plan rewrites the same docstring region first |
| 3 | Run the AC-1 `rg` check and the pipeline construction tests (Plan Phase 2, 9) | Completed | 2026-12-16 | 2026-12-16 | AC-1, AC-7, AC-8; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 3 - that Plan edits this file first |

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
- **Requirement ID**: REQ-002, REQ-009
- **Source issue**: issues/20261214-204003_piprev003_refiner-concern-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-075115_piprev003_refiner-concern-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-215813
- **Related target files**: `scripts/rag/pipeline.py`
