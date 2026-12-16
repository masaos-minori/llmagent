## Goal
- Remove the `search_diagnostics` handling from `_make_refiner` and delete the two tests that pass or read it in `tests/rag/test_augment_refiner.py` (REQ-004).

## Scope
**Release unit**: dead-refiner-state removal

## Assumptions
- Verified at HEAD 146f02001: `:66` is `search_diagnostics = kwargs.pop("search_diagnostics", SearchDiagnostics())` inside `_make_refiner` and `:71` passes `search_diagnostics=search_diagnostics` to the constructor; `:92-95` is `test_last_stage_results_returns_empty_when_no_diagnostics` (calls `_make_refiner(search_diagnostics=None)` and asserts `last_stage_results == []`); `:97-104` is `test_search_diagnostics_property` (get/set on the property pair being deleted); the `TestAugmentRefinerConstructor` class spans `:79-111`. All match the Plan's recorded evidence exactly.
- `:153,180,208,237,257,279` keep calling `RagLLM.refine_context` directly and `:292,308,327` keep assigning that method on mocks (Plan Assumptions) - the transport name is unchanged by this Plan, so the rename touches no assertion in this file outside the two deleted tests.
- The constructor parameter survives until seq 02 lands in the same release unit; this document's edits and seq 02's deletions must land together (Plan Release unit 1).

## Design decisions
- N/A (test row): the Issue's permitted test diff is exactly this file's construction helper and `test_search_diagnostics_property` (Plan Requirements Traceability); the empty-`last_stage_results` case is rewritten rather than deleted because the property and its reset behavior stay (REQ-003).

## Alternatives considered
- Deleting `test_last_stage_results_returns_empty_when_no_diagnostics` along with the diagnostics argument - rejected by the Plan: the rewritten case keeps coverage of the surviving `last_stage_results` reset guarantee (REQ-004).

## Implementation
### Target file
`tests/rag/test_augment_refiner.py`

### Procedure
1. Drop the `search_diagnostics` pop (`:66`) and constructor kwarg (`:71`) from `_make_refiner`, and delete the now-unused `SearchDiagnostics` import if the file no longer uses it after the test deletions.
2. Delete `test_search_diagnostics_property` (`:97-104`).
3. Rewrite `test_last_stage_results_returns_empty_when_no_diagnostics` (`:92-95`) so it calls the helper with no diagnostics argument and still asserts `last_stage_results == []`.
4. Keep the prompt-sanitization and marker tests at `:140-335` and `test_llm_required_for_refiner` unchanged (Plan Tests: they are the gate on the untouched transport layer).

### Method
- In-place edits within the existing class and helper; no new fixtures.

### Details
- The rewritten case's docstring must drop the stale "when search_diagnostics is None" phrasing since the parameter no longer exists.
- The duplicate class in `tests/rag/test_augment_integration.py` gets the identical four edits (seq 07); merging the duplication is out of this Plan (Plan Out-of-Scope).

## Compatibility considerations
- AC-6 gate: `rg -n "search_diagnostics" tests/rag/test_augment_refiner.py tests/rag/test_augment_integration.py` returns no match, and no assertion outside the six listed test edits (this file and seq 07) was removed or weakened.
- This file is a shared gate with the piprev002 Plan (Plan Assumptions: compatible judgment), but piprev002 does not edit it, so no ordering edge applies to this document.

## Security considerations
- N/A: the prompt-sanitization and marker tests (`:140-335`) stay byte-identical and continue to gate the transport layer's sanitization behavior (AC-5).

## Rollback considerations
- N/A: revert the commit; the deleted tests describe deleted production code and are inert without it.

## Validation plan
- `uv run pytest tests/rag/test_augment_refiner.py -q`: all remaining cases pass (Plan Validation plan).
- Executed 2026-12-16: the four edits applied; the `SearchDiagnostics` import was removed from both files (no remaining use after the test deletions) and the AC-6 `rg` check returns no match across the two files.
- `rg -n "search_diagnostics" tests/rag/test_augment_refiner.py`: no match (AC-6).
- `rg -n "test_augment_refiner|pipeline_refiner" registry docs/10_adr`: no match, re-confirmed - no ADR-cited or manifest-pinned test name changes (Plan consumer scan "not affected").

## Completion criteria
- The helper has no diagnostics kwarg, the property test is gone, the empty-list case passes without a diagnostics argument, and everything else in the file is unchanged (REQ-004; AC-1, AC-6).

## Out of Scope
- The production deletions (seq 02), the duplicated file's edits (seq 07), the rename consumers (seq 01/04/05), and merging the duplicated constructor class (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit `_make_refiner`, delete the property test, rewrite the empty-list case (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-004; lands with seq 02/03/07 |
| 2 | Run this suite and the AC-6 `rg` checks (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | AC-1, AC-6 |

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
- **Source issue**: issues/20261214-204003_piprev003_refiner-concern-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-075115_piprev003_refiner-concern-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-215813
- **Related target files**: `tests/rag/test_augment_refiner.py`
