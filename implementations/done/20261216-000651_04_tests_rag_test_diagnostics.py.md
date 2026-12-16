## Goal
- Delete `test_cumulative_counters_excluded` and its four `not in` assertions from `tests/rag/test_diagnostics.py`, moving the exclusion record to the guard module that can actually fail (REQ-006).

## Scope
**Release unit**: counter removal

## Assumptions
- Verified at HEAD 146f02001: `:250-262` the test - `:251-252` docstring naming both counter names, `:253-257` a `PipelineDiagnostics` built with only `search_diagnostics=SearchDiagnostics(embed_ok=5, embed_failed=1, fts_errors=2)`, `:259-262` the four `not in` assertions; `:198-219` `test_to_dict_shape` with its 11-key literal at `:206-218` and the exact-set assertion at `:219`; `:1-9` the module docstring declaring the file's scope as `PipelineDiagnostics` and `SearchDiagnostics` tests; the file imports no `RagPipeline`; 29 tests collected. Matches the Plan's recorded evidence.
- `scripts/rag/diagnostics.py:25-29` shows `PipelineDiagnostics`'s five fields hold no counter input, so the four assertions are true by construction and cannot fail (REQ-006; AC-5).
- The deletion lands in the commit-1 unit together with the four fields and writes (seq 01, seq 02) and the growth-test deletion (seq 03); the guard module (seq 05) carries the record in commit 2 (Plan Assumptions, Risks mitigation).

## Design decisions
- Delete rather than convert in place: the file's declared scope (`:1-9`) is the two dataclasses and it does not import `RagPipeline`, so instance-level `hasattr` guards do not belong there; the repository's precedents are separate guard modules (Plan Assumptions, Design decision 2).
- Keep `test_to_dict_shape` untouched: its exact-set assertion at `:219` already pins a payload that cannot contain the counter names (REQ-006).

## Alternatives considered
- Keep the exclusion test as documentation of the design decision - rejected: it could not fail, and the Issue's verification item 9 records exactly that vacuity; the guard's third test asserts the same absence through the real `RagPipeline.get_diagnostics()` surface (Plan Assumptions).
- Edit the 11-key pin to add cumulative keys (Issue Option B) - rejected: Option A deletes the fields, and the pin already states the key set (Plan Design decision 1).

## Implementation
### Target file
`tests/rag/test_diagnostics.py`

### Procedure
1. Plan Phase 2 (commit 1): re-locate `def test_cumulative_counters_excluded` by content in `TestPipelineDiagnosticsConstruction` and delete the test body through its final `not in` assertion, leaving the surrounding blank-line structure clean (REQ-006; AC-5).
2. Confirm `test_to_dict_shape` (`:198-219`) and every other test in the class are byte-identical (REQ-008).
3. Run `uv run pytest tests/rag/test_diagnostics.py -q` (28 collected) as part of the commit-1 checks (AC-5).

### Method
- Content-anchored deletion; verified by the collected-count check (29 to 28) and by `rg -n "stat_search_embed_failed|stat_search_fts_errors" tests` matching only the new guard file after seq 05 lands (AC-1).

### Details
- No other edit to the file: the module docstring, imports, and the 11-key literal stay as they are (REQ-008).
- Do not move the four assertions into this file in another form (Plan Assumptions).

## Compatibility considerations
- The file is a `tests/rag` leaf: no fixture or helper it defines is used elsewhere, so the deletion strands nothing (REQ-008).
- `docs/` and `tools/` contain no reference to the counter names, so no cross-tree cleanup is needed here (Plan Documentation Impact).

## Security considerations
- N/A: test-only change.

## Rollback considerations
- One test restored re-establishes a check that could not fail; reverting the whole commit series restores the pre-Plan state (Plan Reversibility).

## Validation plan
- `uv run pytest tests/rag/test_diagnostics.py -q` collects 28 (down from 29) and passes (Plan Validation plan; AC-5).
- `test_to_dict_shape`'s 11-key pin is unchanged (Plan Validation plan; AC-5).
- After seq 05 lands, `rg -n "stat_search_embed_failed|stat_search_fts_errors" tests` matches only `tests/rag/test_removed_pipeline_counters.py` (AC-1).

## Completion criteria
- `test_cumulative_counters_excluded` no longer exists in the file, `test_to_dict_shape` is unchanged, and the file collects and passes 28 tests (REQ-006; AC-5).

## Out of Scope
- The guard module that replaces the record (seq 05); the `PipelineDiagnostics` and `SearchDiagnostics` dataclasses themselves (`scripts/rag/diagnostics.py`, `scripts/rag/models_result.py` - REQ-008 preservation); the growth-test deletion (seq 03).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete test_cumulative_counters_excluded with its four assertions in the commit-1 commit (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-006; AC-5 executed in commit b4b1aec61; gates green at Plan Phase 5 |
| 2 | Run the file-level and tests/rag regression sets (Plan Phases 2, 3) | Completed | 2026-12-16 | 2026-12-16 | AC-5, AC-7 executed in commit b4b1aec61; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/20261214-204008_piprev008_unread-cross-run-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-101408_piprev008_unread-cross-run-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-000651
- **Related target files**: `tests/rag/test_diagnostics.py`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD 7bf09298c: `test_cumulative_counters_excluded` at `:250-262` with the docstring naming both counters at `:251-252` and the four `not in` assertions at `:259-262`; the neighbouring `test_to_dict_shape` 11-key pin and the rest of `TestPipelineDiagnosticsConstruction` are intact; file collects 29 (drops to 28 after the deletion).
- Vacuity probe recorded: the test passes at HEAD against a `PipelineDiagnostics` with no counter input (`scripts/rag/diagnostics.py`).
- The deletion must keep `scripts/rag/diagnostics.py` and `scripts/rag/models_result.py` untouched (REQ-008): verified neither is named in this Plan's target rows.
