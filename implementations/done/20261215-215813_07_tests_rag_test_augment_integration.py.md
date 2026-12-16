## Goal
- Apply the same four `search_diagnostics` edits to the duplicated helper and constructor class in `tests/rag/test_augment_integration.py` (REQ-004).

## Scope
**Release unit**: dead-refiner-state removal

## Assumptions
- Verified at HEAD 146f02001: `:59` is `search_diagnostics = kwargs.pop("search_diagnostics", SearchDiagnostics())` inside `_make_refiner` and `:64` passes `search_diagnostics=search_diagnostics`; `:85-88` is `test_last_stage_results_returns_empty_when_no_diagnostics`; `:90-97` is `test_search_diagnostics_property`; the `TestAugmentRefinerConstructor` class at `:72-104` duplicates `tests/rag/test_augment_refiner.py:79-111`. All match the Plan's recorded evidence exactly, including the byte-identical pair of edits confirmed by spot diff at HEAD.
- The Issue omits this file; the Plan's Step 2 verification found the duplicate and made these edits mandatory: leaving them would keep calls to a deleted constructor parameter and fail the build (Plan Requirements Traceability).
- Merging the duplicated class is explicitly out of scope (Plan Out-of-Scope: "merging the duplicated `TestAugmentRefinerConstructor` class in the two augment test files").

## Design decisions
- N/A (test row): the Plan mirrors REQ-004's four edits into this file; no design choice is left to this document.

## Alternatives considered
- Leaving this file untouched - rejected by the Plan: the helper calls the constructor parameter that seq 02 deletes, so the file cannot keep compiling after that commit.

## Implementation
### Target file
`tests/rag/test_augment_integration.py`

### Procedure
1. Drop the `search_diagnostics` pop (`:59`) and constructor kwarg (`:64`) from `_make_refiner`, and delete the now-unused `SearchDiagnostics` import if the file no longer uses it after the test deletions.
2. Delete `test_search_diagnostics_property` (`:90-97`).
3. Rewrite `test_last_stage_results_returns_empty_when_no_diagnostics` (`:85-88`) so it calls the helper with no diagnostics argument and still asserts `last_stage_results == []`, with the docstring's stale "search_diagnostics" phrasing removed.
4. Keep every other test in the file unchanged.

### Method
- In-place edits mirroring seq 06 exactly; keep the two files' duplicated class byte-identical to each other after both edits so the known duplication stays recognizable (Plan Out-of-Scope keeps the merge for a future unit).

### Details
- The class name, fixtures, and remaining cases are untouched; this file's other tests do not reference the refiner transport, so the rename (seq 01-05) needs no change here.

## Compatibility considerations
- AC-6 gate: `rg -n "search_diagnostics" tests/rag/test_augment_refiner.py tests/rag/test_augment_integration.py` returns no match across both files, and no assertion outside the six listed edits was removed or weakened.
- Lands in the same commit as seq 02/03/06 (Plan Release unit 1: "Phase 2 without Phase 3 leaves two test modules calling a parameter that no longer exists").

## Security considerations
- N/A: no security-adjacent assertion exists in this file's edited region; the remaining integration cases stay intact.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_augment_integration.py -q`: all remaining cases pass (Plan Validation plan).
- `rg -n "search_diagnostics" tests/rag/test_augment_integration.py`: no match (AC-6).
- Executed 2026-12-16: the four edits mirror seq 06 exactly and the `SearchDiagnostics` import was removed; the duplicated class stays byte-identical to `tests/rag/test_augment_refiner.py`'s.

## Completion criteria
- Both files' helpers construct `AugmentRefiner` without diagnostics arguments, both property tests are gone, and both rewritten empty-list cases pass (REQ-004; AC-1, AC-6).

## Out of Scope
- The production deletions (seq 02), the sibling file's identical edits (seq 06), merging the duplicated class, and all rename consumers (seq 01/04/05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit `_make_refiner`, delete the property test, rewrite the empty-list case (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-004; lands with seq 02/03/06 |
| 2 | Run this suite and the two-file AC-6 `rg` check (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | AC-1, AC-6 |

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
- **Related target files**: `tests/rag/test_augment_integration.py`
