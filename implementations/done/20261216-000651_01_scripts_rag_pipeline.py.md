## Goal
- Delete the pipeline-level cumulative search-failure pair from `scripts/rag/pipeline.py`: the `:110` comment and the `stat_search_embed_failed` and `stat_search_fts_errors` declarations at `:111-112`, and the two `+=` writes at `:170-171`, while keeping the `if lifecycle.last_search_diagnostics is not None:` guard and its single rebind (REQ-002).

## Scope
**Release unit**: counter removal

## Assumptions
- Verified at HEAD 146f02001: `:110` "# Cumulative search failure counters across all run() calls on this instance", `:111` `self.stat_search_embed_failed: int = 0`, `:112` `self.stat_search_fts_errors: int = 0`; `:168-169` the guard and rebind, `:170-171` the two `+=` writes; `:217` `self._augment_refiner.reset_request_state()`; `:254-256` the refiner stage-record read; `:268-282` `get_diagnostics()` with `search_diagnostics=self.last_search_diagnostics` at `:276`; file size 11993 B. Matches the Plan's recorded evidence.
- Baselines recorded before the edit (REQ-001): `rg -n "stat_search_embed_failed|stat_search_fts_errors" scripts tests` returns 17 matches (8 under `scripts/`, 9 under `tests/`); `rg -n "last_search_diagnostics" scripts/rag/pipeline.py` returns 7 matches at HEAD (`:109`, `:135`, `:168`, `:169`, `:174`, `:259`, `:276`); `uv run mypy scripts` is clean over 513 files; `uv run python tools/check_docstrings.py` reports 256 grandfathered rows.
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 11 (its phases 3 and 11 edit this file) and `plans/done/20261215-075115_piprev003_refiner-concern-split.md` phase 2 (its `REQ-003` deletes the pipeline-side `search_diagnostics` argument at `:135`). Both Plans are Frozen and archived but their phases are unexecuted, so every cited region is re-located by content and the expected `last_search_diagnostics` count after `piprev003` phase 2 is 6 (`:109`, `:168`, `:169`, `:174`, `:259`, `:276`) (Plan `Depends on` bullets, AC-2).

## Design decisions
- Delete in the same commit as the lifecycle pair and the two field-reading tests (Plan Phase 2, Assumptions): a source-only commit leaves `tests/rag/test_stage_lifecycle.py:168,169,173,174` reading removed attributes and breaks `uv run pytest tests/rag -q` with `AttributeError` (Plan Risks, mitigation).
- Keep the guard at `:168` with exactly one assignment: it is the per-run diagnostics hand-off the `RagPipelineStageLifecycle` two-stage-fetch path depends on (REQ-002; AC-2).

## Alternatives considered
- Keep the fields and expose them through `get_diagnostics()` (the Issue's Option B) - rejected: `get_diagnostics()` has no production caller, the rag-pipeline MCP server exposes only `/health`, `/v1/tools`, `/v1/call_tool`, and `RagPipelineLike` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:37-52`) does not declare the counters, so the keys would be unreachable (Plan Design decision 1).
- Delete the guard together with the counters - rejected: the guard and rebind at `:168-169` carry `last_search_diagnostics` into the pipeline payload and `derive_outcome` inputs (REQ-002, REQ-008).

## Implementation
### Target file
`scripts/rag/pipeline.py`

### Procedure
1. Plan Phase 2 (commit 1): after the gated `piprev001` phase 11 and `piprev003` phase 2 land, re-read the constructor and the post-run copy block and locate the "Cumulative search failure counters" comment and the two declarations by content; delete the comment and both declarations (REQ-002).
2. In the same commit, locate the `if lifecycle.last_search_diagnostics is not None:` block and delete only the two `+=` lines, keeping the guard and its single assignment (REQ-002).
3. Confirm `reset_request_state()` call, the refiner stage-record read, the `derive_outcome` calls, and `get_diagnostics()` (including `search_diagnostics=self.last_search_diagnostics`) are byte-identical (REQ-008).
4. Run `uv run mypy scripts` as the reachability proof, then `uv run ruff check .` and `uv run pytest tests/rag/test_stage_lifecycle.py tests/rag/test_diagnostics.py tests/rag -q` (Plan Phase 2; the two test files are edited in the same commit by seq 03 and seq 04).

### Method
- Content-anchored deletion; the reachability proof is mypy listing no remaining reference (Issue AI Implementation Instruction, AC-2), followed by `rg -n "stat_search_embed_failed|stat_search_fts_errors" scripts/rag/pipeline.py` returning no match.

### Details
- The `SearchDiagnostics` import stays used by the `last_search_diagnostics` initialization; do not touch it (REQ-008).
- The neighbouring `# Search diagnostics from the most recent run() call` comment above `last_search_diagnostics` stays (REQ-002).

## Compatibility considerations
- Four public instance attributes in total disappear from the rag layer (two here, two in `scripts/rag/stage_lifecycle.py`); no consumer exists in `scripts/`, `docs/`, `tools/`, or `config/` (Plan Design decision 1, Compatibility impact). UNK-01 (out-of-repo readers) is resolved by the owner's Option A decision recorded in the plan.
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:115` is the only production construction and the `RagPipelineLike` protocol omits the counters, so the MCP service needs no edit (REQ-008).
- The same regions are edited earlier by the Frozen `piprev001` (phases 3, 11) and `piprev003` (phase 2); this row lands after both per the execution order (Plan Step 8b overlap judgment).

## Security considerations
- N/A: no input handling, no privilege boundary, no serialization surface changes.

## Rollback considerations
- Two declarations and two `+=` lines restore the state in one revert; the reintroduction guard (seq 05) then fails and must be removed with the revert (Plan Reversibility).

## Validation plan
- `uv run mypy scripts` clean over 513 files, then `rg -n "stat_search_embed_failed|stat_search_fts_errors" scripts/rag/pipeline.py` returns no match (Plan Validation plan; AC-1, AC-2).
- `rg -n "last_search_diagnostics" scripts/rag/pipeline.py` returns exactly 6 matches after the gated `piprev003` edit (`:109`, `:168`, `:169`, `:174`, `:259`, `:276`), with the guard body holding exactly one assignment (AC-2).
- `uv run pytest tests/rag -q` green at 1054 after all phases complete (AC-7).
- `uv run python tools/check_module_size.py`: this file under 11993 B after the deletions (AC-7).

## Completion criteria
- Both declarations, the comment, and both `+=` writes are gone; the guard, rebind, `reset_request_state()` call, refiner stage read, and `get_diagnostics()` are unchanged; mypy is clean and the counter-name scan finds no match in the file (REQ-002; AC-1, AC-2).

## Out of Scope
- The `AugmentRefiner` `search_diagnostics` plumbing owned by the Frozen `piprev003` (`scripts/rag/augment.py`, the pipeline-side argument); the lifecycle-level pair (seq 02); the replacement tests and guard (seq 03, 05, 06); the documentation sentence (seq 07).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the REQ-001 baselines before any edit (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | REQ-001 executed in commit b4b1aec61; gates green at Plan Phase 5 |
| 2 | Delete the comment, two declarations, and two writes in the commit-1 commit after the gated landings (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-002, REQ-008; AC-1, AC-2; Gated: plans/done/20261215-070915_piprev001_augment-stage-output-unread.md phase 11 - edits this file in its phases 3, 11 and shifts the cited lines; plans/done/20261215-075115_piprev003_refiner-concern-split.md phase 2 - deletes the pipeline-side argument at :135 and shifts the line numbers executed in commit b4b1aec61; gates green at Plan Phase 5 |
| 3 | Run mypy as the reachability proof, then ruff and the tests/rag regression set (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | AC-1, AC-2 executed in commit b4b1aec61; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-002, REQ-008
- **Source issue**: issues/20261214-204008_piprev008_unread-cross-run-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-101408_piprev008_unread-cross-run-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-000651
- **Related target files**: `scripts/rag/pipeline.py`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD 7bf09298c (post piprev001-007): the gated landings have landed - `rg -n "search_diagnostics" scripts/rag/augment.py` is empty, and `last_search_diagnostics` shows exactly the six matches AC-2 expects after `piprev003` phase 2 (`:106`, `:164`, `:165`, `:170`, `:259`, `:276`). The `Gated` assumption is satisfied; proceed.
- Anchor correction (content anchors hold, numbers shifted): comment at `:107`, declarations at `:108-109` (record was `:110-112`), guard `:164`, rebind `:165`, two `+=` writes `:166-167` (record was `:168-171`). File size 12022 B (record 11993 B), gate 32768 B unchanged.
- REQ-001 scan re-measured at HEAD: 17 matches (8 under `scripts/` at `pipeline.py:108,109,166,167` and `stage_lifecycle.py:53,54,152,153`, 9 under `tests/`), zero under `docs/`, `tools/`, `config/`, `deploy/`, `.github/`.
- Vacuity probe recorded: `test_cumulative_counters_increment` and `test_cumulative_counters_excluded` pass at HEAD (2 passed in 0.28s).
- The neighbouring comment `# Search diagnostics from the most recent run() call` (`:105`) is byte-identical and stays; `derive_outcome` call at `:168-172` reads `self.last_search_diagnostics` at `:170` - unaffected by the deletions.
