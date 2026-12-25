# Decide the mypy scope for test files

## Priority
Low

## Summary
CI type-checks only `scripts/`, `tests/eventbus`, and `tools`, so mypy errors in other test files go unseen. Decide whether `tests/` joins the gate or the gap is recorded, and clear the errors in the files measured below.

## Background
`.github/workflows/ci.yml:27` runs `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `rules/toolchain.md` documents the same invocation. The errors below appeared while adding tests in the 2026-12-25 cycle.

## Problem
Measured 2026-12-25 with `uv run mypy <file>` per file: `tests/rag/ingestion/test_chunk_splitter.py` 20 errors (`_merge_ja_sentence_pairs` argument types at 478, 494, 508, 526; `list[Never]` assignments to `str | None`; `object` arguments at 1438-1441); `tests/rag/test_rag_stages.py` 2 errors (`:399` index of `object`, `:1616` `RawHit` title `str | None`); `tests/conftest.py:411` 1 assignment error. The total for `tests/` as a whole is unknown.

Type errors in tests are invisible to CI, so new ones accumulate and the tests lose the value of the types they use.

## Reason for Change
The cost of enabling the gate grows with the number of hidden errors.

## Implementation Intent
Measure the whole-`tests/` mypy count, then choose: bring `tests/` (or a subset) into the CI invocation after clearing the errors, or record the exclusion and its reason in `rules/toolchain.md`. Recommended: extend in steps, starting with the files above.

## Target Files or Areas
- `.github/workflows/ci.yml`, `.pre-commit-config.yaml`, `rules/toolchain.md`
- the three files named above

## Required Changes
- Measure `uv run mypy --no-namespace-packages tests/` and record the count.
- Record the owner decision.
- Fix the errors in the files named above, or the whole set if the gate is extended.

## Constraints
- Do not add `type: ignore` without a justification (`rules/coding.md`).

## Acceptance Criteria
- The decision is recorded in `rules/toolchain.md`.
- The three named files report no mypy error.
- If the gate is extended, CI runs it green.

## Testing Expectations
`uv run mypy --no-namespace-packages` over the chosen scope; the validation gates.

## Documentation Impact
`rules/toolchain.md` mypy line.

## Out of Scope
Changing production code to satisfy test types.

## Dependencies
N/A: none

## Unresolved Questions
Whether `tests/` as a whole should be type-checked (owner decision).

## AI Implementation Instruction
Measure first; decide the scope before editing. Run the validation gates before committing.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan; found during the 2026-12-25 test-pinning cycle
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164932
- **Related target files**: `.github/workflows/ci.yml`, `rules/toolchain.md`, `tests/rag/ingestion/test_chunk_splitter.py`, `tests/rag/test_rag_stages.py`, `tests/conftest.py`
