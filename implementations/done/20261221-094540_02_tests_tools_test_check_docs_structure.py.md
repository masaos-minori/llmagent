## Goal
- Replace the three literal ADR file-count assertions in `tests/tools/test_check_docs_structure.py:336`, `:338`, `:339` with the single derived count from `docs/10_adr/adr_01_index.md`, keeping the id-uniqueness behavior assertion (REQ-001 index-derived expectations; REQ-002 empty-glob guard).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `docs/10_adr/adr_01_index.md` is the canonical ADR inventory and the ADR workflow lands a new ADR file together with its index row (Plan Assumptions; evidence `c3ed60da0`).
- Caveat (Plan Unknowns UNK-01, non-blocking): the derived-from-index floor is the recorded recommendation (the Issue prefers it over a new constant); the owner can override at review.

## Design decisions
- Private helper `_adr_names_from_index` (new) in this test file, the same ~6-line shape as in procedure 01's target file: it reads the index text and returns the set of names matched by the pattern `10_adr/(adr_02_\d\d_\d{3}_[a-z0-9-]+\.md)`; duplication per file matches repository practice (Plan Design).
- The three literals collapse to one derived count `n = len(derived)` compared against `len(files)`, `len(ids)`, `len(set(ids))` (Plan Design, row 2).

## Alternatives considered
- Constant floor (e.g. `>= 17`): rejected — re-encodes a hand-maintained number and tolerates a silently deleted ADR (Plan Design).

## Implementation
### Target file
`tests/tools/test_check_docs_structure.py`

### Procedure
1. Add `_adr_names_from_index` (new) module-level private helper.
2. In `test_real_adr_files_give_unique_ids`, replace `assert len(files) == 18` (`tests/tools/test_check_docs_structure.py:336`), `assert len(ids) == 18` (`:338`), and `assert len(set(ids)) == 18` (`:339`) with comparisons against `n = len(derived)`; keep the `check_unique_adr_ids(files) == []` assertion unchanged.

### Method
- Helper body: read `Path(__file__).resolve().parents[2] / "docs" / "10_adr" / "adr_01_index.md"`, apply `re.findall` with the Plan regex, return the result as a set, and assert the set is non-empty inside the helper so an index-format change that matches nothing fails instead of passing vacuously (REQ-002 guard).
- `n` is computed once at the top of the test; the three length assertions compare against `n`. With an index present and an empty `docs/10_adr` glob, `files` is empty while `n` is 18, so the test fails (AC-3).

### Details
- Add `import re` to the imports block (`tests/tools/test_check_docs_structure.py:12` region); `ADR_ID_RE` and `check_unique_adr_ids` are already imported from `tools.check_docs_structure` (`:19`-`:20` block; `check_unique_adr_ids` is `tools/check_docs_structure.py:269`).
- The `ADR_ID_RE` id extraction line and the `check_unique_adr_ids` behavior check are untouched.

## Compatibility considerations
- Consequence: the test now enforces index/directory count consistency (Plan Design consequence); `tools/check_docs_structure.py` itself is untouched.

## Security considerations
- N/A: test-only change reading two repository text files.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_check_docs_structure.py` | Unit | `uv run pytest tests/tools/test_check_docs_structure.py -q` | All pass, including `test_real_adr_files_give_unique_ids` |
| Scratch scenario (AC-2, AC-3) | Integration, throwaway git worktree under /tmp/opencode (never committed) | With procedure 01's target also updated: add a stub `adr_02_01_020_*.md` plus its index row and run the three pinned tests across both files; then remove only the `adr_02_*.md` files and re-run; remove the worktree | First run passes (19 derived names); second run fails with a count/set mismatch naming the missing files |
| `tests/tools/test_check_docs_structure.py` | Static analysis | `uv run ruff format`, `uv run ruff check`, `uv run mypy tests/tools/test_check_docs_structure.py` | Clean (mypy invoked explicitly per `rules/coding.md`) |
| Test taxonomy | Static | `uv run python tools/check_test_taxonomy.py` | No findings |
| Cycle scope | Static | `uv run python tools/select_cycle_tests.py` | Cycle scope covers the two test files |
| Default selection (AC-4, whole-Plan check run once after both procedures are implemented) | Integration | `uv run pytest --junitxml=/tmp/opencode/adrpin001.xml` then `uv run python tools/compare_test_baseline.py /tmp/opencode/adrpin001.xml` | No new failure versus the known-failure baseline; the three pinned tests are not in the failing set |

## Completion criteria
- No literal 18 remains at the three sites; the test passes at HEAD with `n` derived; the uniqueness assertion is unchanged; the scratch scenarios pass the add-an-ADR case and fail the empty-glob case (AC-1, AC-2, AC-3); the whole-Plan baseline comparison reports no new failure (AC-4).

## Out of Scope
- No edit to `docs/10_adr/`, `tools/check_docs_structure.py`, `tools/check_adr_structure.py`, procedure 01's target file, or `tests/test_run_cited_adr_tests.py` (the report-only count pin recorded in the Plan REQ-003 stays as-is).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_adr_names_from_index` and replace the three literal count assertions (`:336`, `:338`, `:339`) per Procedure/Method/Details | Completed | 2026-12-21 | 2026-12-21 | Step 2 stale check clean; freshness exit 1 re-verified (archived source issue; `adr_02_01_019` note edits only). `n = len(_adr_names_from_index())` replaces the three 18 literals; `check_unique_adr_ids` assertion unchanged. Files: `tests/tools/test_check_docs_structure.py` |
| 2 | Run the scratch add-an-ADR and empty-glob scenarios (AC-2, AC-3) in a throwaway worktree | Completed | 2026-12-21 | 2026-12-21 | `git worktree add --detach /tmp/opencode/adrpin_scratch2 HEAD` with both edited test files copied in. AC-2: added `adr_02_01_020_scratch-adr.md` plus its index row — all three pinned tests passed (19 derived names). AC-3: moved all `adr_02_*.md` out — all three tests failed with count/set mismatch. Worktree removed after |
| 3 | Run the validation sequence (`rules/toolchain.md`): pytest this file, ruff format/check, mypy, `tools/check_test_taxonomy.py`, `tools/select_cycle_tests.py`, then the whole-Plan baseline comparison (AC-4) | Completed | 2026-12-21 | 2026-12-21 | pytest 82 passed; ruff format reformatted 1 file, ruff check clean; mypy clean; taxonomy no findings; `select_cycle_tests.py` selection run 20262 passed / 1 skipped; whole-Plan default-selection junit run (`/tmp/opencode/adrpin001.xml`): 20408 passed / 10 skipped / 0 failures, `compare_test_baseline.py` reports known failures: 0 — no new failure, the three pinned tests not in any failing set (AC-4) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: no documentation change in scope |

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
- **Requirement ID**: REQ-001 (index-derived expectations), REQ-002 (empty-glob guard)
- **Source issue**: `issues/20261220-120055_adrpin001_adr-count-pins-fail.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-193603_adrpin001_adr-count-pins-fail.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-094540
- **Related target files**: `tests/tools/test_check_docs_structure.py`
