## Goal

Remove the single `tools/check_docstrings_baseline.txt` row for the module deleted in the same
commit, so the docstrings checker never sees a baseline entry naming a missing module
(mcpsrvrev008 REQ-002: the baseline edit and the module deletion are one atomic change).

## Scope
**Release unit**: module + test + two baseline rows + two docs edits

Commit together with the other five Scope paths of this Plan (Plan `## Release units`):
`tools/check_docstrings.py` fails on baseline entries naming missing modules, so a commit that
deletes the module while keeping this row (or keeps the module while dropping the row) ships a
checker-breaking intermediate state.

- In scope (this document): the one row `shared/action_result.py` with its `missing separator`
  status in `tools/check_docstrings_baseline.txt`.
- Out of this document: the module and test deletions (documents seq 01-02), the
  `tools/test_taxonomy_baseline.txt` row removal (document seq 04), and the two `docs/40_shared/`
  edits (seq 05-06); every other baseline row.

## Assumptions

- Row position revalidated at HEAD `632771286` (Plan Assumptions revalidation note): the row sits
  at `:225` (it was `:232` at the Plan's original HEAD `377f13fd7`; the landed Plans
  017/005/006/007 removed six rows above it), the file totals 245 rows, and the row's exact content
  is the module path, a TAB, and the status `missing separator`. Locate the row by its module-path
  token, not by hard-coded line number (Plan Risks mitigation: `crawlrev011` and `flowrev020` also
  remove rows of this file in their own commits).
- The row is distant from the github rows the landed github Plans removed (`:147`/`:156`/`:157-160`
  era anchors); no other row of this file may change (REQ-004 diff-scope proof).

## Design decisions

- Row deletion only: no status changes, no re-sorting, no regeneration of the baseline — the
  remaining 244 rows stay byte-identical and in order (Plan Design decisions 3/5).

## Alternatives considered

- N/A: one-row deletion of a checker baseline. The delete-don't-consolidate design questions are
  decided once for the Plan (its Design section, documents seq 01-02).

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`
### Procedure
1. Delete exactly the line whose first TAB-delimited field is `shared/action_result.py` (status
   `missing separator`; `:225` at HEAD `632771286`), leaving no blank line in its place.
2. Confirm the file still has 244 rows in the original order and run `uv run python
   tools/check_docstrings.py` (clean) and `uv run python tools/check_module_size.py` (ALL OK).
### Method
Token-anchored single-line deletion: match the row by its module-path string, not by line number;
the file shrinks by exactly one line (245 -> 244 at HEAD `632771286`).
### Details

- Only this one row is removed; every other row is byte-identical (`git diff` shows a one-line
  removal for this file, AC-2 exact -1 delta).
- The status label on the removed row (`missing separator`) is the checker's label for a module
  docstring without the path/title separator; the finding leaves the baseline only because the
  module itself is gone in the same commit (document seq 01).

## Compatibility considerations

- `tools/check_docstrings_baseline.txt` is a checker baseline under `tools/`, not deployed by
  `deploy/deploy.sh`; no config key or service behavior change.
- `tools/check_docstrings.py` keeps passing: with the module gone and the row gone in the same
  commit, no baseline entry names a missing module and no surviving module gains or loses a
  baseline row (AC-2).

## Security considerations

- N/A: baseline row deletion only; no checker logic or security code changes.

## Rollback considerations

- N/A: revert the single 008 commit; a partial revert breaks `tools/check_docstrings.py` by design
  (Plan Design decision 3).

## Validation plan

- Scoped, after all six release-unit edits are in the working tree: `rg -n "action_result"
  tools/check_docstrings_baseline.txt` empty; `wc -l tools/check_docstrings_baseline.txt` = 244
  (down from 245 at HEAD `632771286`); `uv run python tools/check_docstrings.py` exits clean with
  no baseline-entries-for-missing-modules failure; `uv run python tools/check_module_size.py` ALL
  OK (AC-2).
- Batch gates at end of the release unit (run once for the unit): the full marker-filtered suite,
  `uv run ruff check scripts tests`, `uv run mypy scripts`, and `uv run python
  tools/run_validation_gates.py --full` — the `tests/tools` docstrings-checker tests run inside the
  full gates.

## Completion criteria

- The baseline file holds 244 rows in original order, names no `shared/action_result.py` row, and
  `uv run python tools/check_docstrings.py` exits clean (AC-2).
- `git diff --stat` shows exactly a one-line removal for this file, alongside the two staged
  deletions and three edits of the sibling Scope paths (AC-1, AC-4).

## Out of Scope

- The module and test deletions (documents seq 01-02) and the taxonomy-baseline edit (document seq
  04) — this document edits no source or test file and no other baseline file.
- Every other row of `tools/check_docstrings_baseline.txt`, including rows other sibling Plans
  remove in their own commits (`crawlrev011`, `flowrev020`).
- All docs files: the docs edits are Plan rows 5-6 (documents seq 05-06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-180511 | 20261217-180511 | Removed the one row shared/action_result.py (status missing separator) token-anchored; file 245 -> 244 rows |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (Plan Tests section); the `tests/tools` checker tests already pin the coupling |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-180511 | 20261217-180511 | Scoped validation 2026-12-17: rg action_result on the baseline empty, wc -l 244, check_docstrings.py clean (244 grandfathered), check_module_size.py ALL OK, tests/tools 3668 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: the docs edits are Plan rows 5-6 (documents seq 05-06) |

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
- **Requirement ID**: REQ-002, REQ-005
- **Source issue**: issues/20261214-174008_mcpsrvrev008_delete-unwired-action-result.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-080758_mcpsrvrev008_delete-unwired-action-result.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-171516
- **Related target files**: `tools/check_docstrings_baseline.txt`
