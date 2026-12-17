## Goal

Remove the single `tools/check_docstrings_baseline.txt` row for the module deleted in the same
commit, so the docstrings checker never sees a baseline entry naming a missing module
(mcpsrvrev006 REQ-002: the baseline edit and the module deletion are one atomic change).

## Scope
**Release unit**: module + test + baseline row

Commit together with the two deleted paths of this Plan (Plan `## Release units`): a commit that
deletes the module while keeping this row (or keeps the module while dropping the row) breaks
`tools/check_docstrings.py`, which fails on baseline entries naming missing modules.

- In scope (this document): the one row `mcp_servers/github/formatter.py` with its
  `missing separator` status in `tools/check_docstrings_baseline.txt`.
- Out of this document: the module deletion (document seq 01) and the test deletion (document
  seq 02) that this row's removal must land with; every other baseline row.

## Assumptions

- Row position revalidated at HEAD `6d83ce535`: the row is at `:146` (it was `:147` at the
  Plan's original HEAD `377f13fd7`; the 017 commit `6d8aa4f64` removed one row above it), the
  file totals 250 rows after mcpsrvrev005's removal, and the row's exact content is the module
  path, a TAB, and the status `missing separator`. The row is located by its module-path token,
  not by hard-coded line number (Plan Risks mitigation): sibling Plans that also delete rows of
  this file (`mcpsrvrev007` the four stub rows at `:155-158`, `mcpsrvrev008` the
  `shared/action_result.py` row at `:230`, `mcpsrvrev016` the two `mcp_servers/file/` formatter
  rows, `crawlrev011`, `flowrev020`) edit mutually distinct rows and land as separate commits
  (Plan Assumptions Step 8b judgment + revalidation note), so a shifted position never
  invalidates the lookup.
- The adjacent rows that must stay byte-identical at HEAD: `mcp_servers/file/write_formatter.py`
  (`:131`) and `mcp_servers/file/delete_formatter.py` (`:122`) — both contain the token
  `formatter` and must survive (Plan REQ-004, AC-2); the file is kept in its existing order
  (Plan Design decision 3).

## Design decisions

- Row deletion only: no status changes, no re-sorting, no regeneration of the baseline — the
  remaining 249 rows stay byte-identical and in order (Plan Design decision 3, AC-2).

## Alternatives considered

- N/A: one-row deletion of a checker baseline. The delete-don't-consolidate design questions are
  decided once for the Plan (its Design section, document seq 01).

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`
### Procedure
1. Delete exactly the line whose first TAB-delimited field is
   `mcp_servers/github/formatter.py` (status `missing separator`; `:146` at HEAD `6d83ce535`),
   leaving no blank line in its place.
2. Confirm the file still has 249 rows in the original order with the
   `mcp_servers/file/write_formatter.py` and `mcp_servers/file/delete_formatter.py` rows intact,
   and run `uv run python tools/check_docstrings.py` (clean) and `uv run python
   tools/check_module_size.py` (ALL OK).
### Method
Token-anchored single-line deletion: match the row by its module-path string, not by line
number; the file shrinks by exactly one line (250 -> 249 at HEAD `6d83ce535`).
### Details

- Only this one row is removed; every other row, including the two neighbor `*formatter.py`
  rows under `mcp_servers/file/`, is byte-identical (REQ-004 diff-scope proof: `git diff` shows
  a one-line removal for this file).
- The status label on the removed row (`missing separator`) is the checker's label for a module
  docstring without the path/title separator; the finding leaves the baseline only because the
  module itself is gone in the same commit (document seq 01).

## Compatibility considerations

- `tools/check_docstrings_baseline.txt` is a checker baseline under `tools/`, not deployed by
  `deploy/deploy.sh` (Affected areas: "not rsynced"); no config key or service behavior change.
- `tools/check_docstrings.py` keeps passing: with the module gone and the row gone in the same
  commit, no baseline entry names a missing module and no surviving module gains or loses a
  baseline row (AC-2).

## Security considerations

- N/A: baseline row deletion only; no checker logic or security code changes.

## Rollback considerations

- N/A: revert the single 006 commit (module + test + baseline row roll back together; a partial
  revert breaks `tools/check_docstrings.py` by design — Plan Design decision 2).

## Validation plan

- Contract test first (Plan Design decision 4): `uv run pytest
  tests/mcp_servers/test_dry_run_contract.py -q` (12 collected) passes before the scoped checks.
- Scoped, after all three release-unit edits are in the working tree: `rg -n
  "mcp_servers/github/formatter.py" tools/check_docstrings_baseline.txt` empty; `wc -l
  tools/check_docstrings_baseline.txt` = 249 (down from 250 at HEAD `6d83ce535`); the two
  neighbor `mcp_servers/file/*formatter.py` rows still present; `uv run python
  tools/check_docstrings.py` exits clean with no baseline-entries-for-missing-modules failure
  (AC-2); `uv run python tools/check_module_size.py` ALL OK.
- Batch gates at end of the release unit (run once for the unit): `uv run pytest
  tests/mcp_servers/github -q` (647 collected), `uv run pytest tests/mcp_servers -q`, the full
  marker-filtered suite, `uv run ruff check scripts tests`, `uv run mypy scripts`, and `uv run
  python tools/run_validation_gates.py --full` — the `tests/tools` docstrings-checker tests and
  the docs consistency gates run inside the full gates.

## Completion criteria

- The baseline file holds 249 rows in original order, names no `github/formatter.py` row, keeps
  the two neighbor `file/*formatter.py` rows, and `uv run python tools/check_docstrings.py` exits
  clean (AC-2).
- `git diff --stat` shows exactly a one-line removal for this file, alongside the two staged
  deletions of the sibling Scope paths (AC-1, AC-3).

## Out of Scope

- The module and test deletions (Plan rows 1-2, documents seq 01-02) — this document edits no
  source or test file.
- Every other row of `tools/check_docstrings_baseline.txt`, including the neighbor
  `mcp_servers/file/write_formatter.py` and `mcp_servers/file/delete_formatter.py` rows and rows
  other sibling Plans remove in their own commits (`mcpsrvrev007`, `mcpsrvrev008`,
  `mcpsrvrev016`, `crawlrev011`, `flowrev020`).
- All docs files: mcpsrvrev006 Documentation Impact is none (the baseline is a `tools/` file,
  not a docs file).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-162314 | 20261217-162314 | Baseline row removed at :146 (token-located) at 2026-12-17; file 250 -> 249 rows; neighbor file/*formatter.py rows intact; check_docstrings.py clean |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (Plan Tests section); the `tests/tools` checker tests already pin the coupling |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-162314 | 20261217-162314 | Contract test first (12 passed); scoped checks + end-of-unit gates passed 2026-12-17: tests/mcp_servers/github 647 passed (delta -4); tests/mcp_servers 4787 passed + 4 skipped; full suite 19994 passed + 10 skipped; run_validation_gates.py --full all Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: Documentation Impact is none |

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
- **Requirement ID**: REQ-002, REQ-004
- **Source issue**: issues/20261214-174006_mcpsrvrev006_delete-dead-github-formatter.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-075234_mcpsrvrev006_delete-dead-github-formatter.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154018
- **Related target files**: `tools/check_docstrings_baseline.txt`
