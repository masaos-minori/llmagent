# ADR file-count pins in three tests fail after ADR-019 was added

## Priority
Medium

## Summary
Three tests pin the number of files in `docs/10_adr/` as a literal (17 files, 19 documents). ADR-019 was added in commit `c3ed60da0`, so the count is now 18 files and 20 documents, and the three tests fail deterministically. Make the tests stop depending on a hand-maintained count, so that adding an ADR no longer breaks them.

## Background
- Plan `plans/done/20261220-004357_filemerge001_small-file-merge-policy.md` created `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` and edited `docs/10_adr/adr_01_index.md` (its Target rows 46 and 47). It was implemented by procedures `implementations/done/20261220-082417_01_*` and `_02_*`, and landed in `c3ed60da0` (2026-12-20).
- Fact: at `c3ed60da0^` the three tests pass (checked with `tools/run_tests_at_ref.py`); at `c3ed60da0` and later they fail.
- Fact: the Plan does not mention these tests or any pinned count. `skills/issue-to-plan/workflow-edge.md` has a "Pinned counts" check (search `tests/` for the changed list) that was not applied, or not applied to this change.
- The three failures were found in the full-suite baseline taken for Plan `toolretire001` (7 failing tests; 4 other failures belong to issue `20261220-110343_mdqcap001_mdq-capacity-test-failures.md`). They are not caused by that work.

## Problem
Failing tests (all in the default selection):
- `tests/tools/test_check_adr_structure.py::TestAdrFileNamePattern::test_every_real_adr_file_matches` - `assert len(names) == 17` (line 299), actual 18 (`adr_02_*.md`).
- `tests/tools/test_check_adr_structure.py::TestCheckDecisionIdentifiers::test_current_repository_has_no_identifier_and_no_finding` - `assert len(docs) == 19` (line 755), actual 20 (all files discovered in `docs/10_adr`).
- `tests/tools/test_check_docs_structure.py::TestCheckUniqueAdrIds::test_real_adr_files_give_unique_ids` - `len(files) == 17`, `len(ids) == 17`, `len(set(ids)) == 17` (lines 336, 338, 339), actual 18.

Each test also checks real behavior (file-name pattern, no decision identifier in the ADRs, unique ADR ids) over the real directory; the literal count only guards against the glob matching nothing. Every future ADR will break the same lines again.

## Reason for Change
The default test selection has a deterministic failure unrelated to any code defect, which hides real regressions in the failing-set comparison (`tools/compare_test_baseline.py`) and recurs with each new ADR.

## Implementation Intent
Replace the literal counts with a floor that still catches an empty glob (for example `>= 17`, or the count of files named in the `adr_01_index.md` index), keeping the behavior assertions untouched. Prefer deriving the expected count from the index over a new constant.

## Target Files or Areas
- `tests/tools/test_check_adr_structure.py` (lines 299, 755)
- `tests/tools/test_check_docs_structure.py` (lines 336, 338, 339)
- Unknown: whether other tests pin ADR counts (search in the Plan step).

## Required Changes
- Change the five literal assertions above so they do not fail when an ADR is added.
- Search `tests/` for other literal ADR or `docs/10_adr` counts and report them (fix only those that fail now).
- Keep the checks of file-name pattern, identifier absence, and id uniqueness unchanged.

## Constraints
- Test-only change; do not edit `docs/10_adr/` or the ADR checkers (`tools/check_adr_structure.py`, `tools/check_docs_structure.py`).
- Tests must keep their isolation from the production state roots.

## Acceptance Criteria
- The three tests pass at HEAD.
- Adding a further ADR file to `docs/10_adr/` (checked in a scratch copy, not committed) does not make them fail.
- An empty `docs/10_adr` glob still fails the tests.
- The default selection has no new failure compared with the baseline of `tools/compare_test_baseline.py`.

## Testing Expectations
- Run the two test files; run `uv run python tools/select_cycle_tests.py` for the cycle scope.
- `ruff format`, `ruff check`, and `mypy` on the two test files.
- `uv run python tools/check_test_taxonomy.py` (no findings).

## Documentation Impact
Not required beyond the tests. Optional: a one-line note in the Plan step of `skills/issue-to-plan/workflow-edge.md` "Pinned counts" if the review shows why it was missed (separate issue if so).

## Out of Scope
- Why the Plan `filemerge001` did not apply the pinned-count check (propose a separate issue if wanted).
- The mdq and eventbus failures (issues `mdqcap001` and `ebhealth001`).

## Dependencies
- Related: Plan `plans/done/20261220-004357_filemerge001_small-file-merge-policy.md` (source of the change that exposed the pins).

## Unresolved Questions
- Unknown: whether the maintainer wants the floor to be a constant or derived from `adr_01_index.md`.

## AI Implementation Instruction
Edit only the two test files. Do not weaken the behavior assertions. Verify with the three failing tests and the two files in full, then the default selection comparison.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-120055
- **Related target files**: `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_docs_structure.py`
