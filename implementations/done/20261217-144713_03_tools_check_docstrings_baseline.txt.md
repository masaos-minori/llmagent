## Goal

Remove the single `tools/check_docstrings_baseline.txt` row for the module deleted in the same
commit, so the docstrings checker never sees a baseline entry naming a missing module
(mcpsrvrev005 REQ-002: the baseline edit and the module deletion are one atomic change).

## Scope
**Release unit**: module + test + baseline row

Commit together with the two deleted paths of this Plan (Plan `## Release units`): a commit that
deletes the module while keeping this row (or keeps the module while dropping the row) breaks
`tools/check_docstrings.py`, which fails on baseline entries naming missing modules.

- In scope (this document): the one row `mcp_servers/github/github_server_common.py` with its
  `empty description` status in `tools/check_docstrings_baseline.txt`.
- Out of this document: the module deletion (document seq 01) and the test deletion (document
  seq 02) that this row's removal must land with; every other baseline row.

## Assumptions

- Row position revalidated at HEAD `f6b52ff6c`: the row is at `:155` (it was `:156` at the
  Plan's original HEAD `377f13fd7`; the 017 commit `6d8aa4f64` removed one row above it), the
  file totals 251 rows, and the row's exact content is the module path, a TAB, and the status
  `empty description`. The row is located by its module-path token, not by hard-coded line
  number (Plan Risks mitigation): sibling Plans that also delete rows of this file
  (`mcpsrvrev006` the `mcp_servers/github/formatter.py` row, `mcpsrvrev007` the four stub rows,
  `mcpsrvrev008` the `shared/action_result.py` row, `mcpsrvrev016` the two `mcp_servers/file/`
  formatter rows, `crawlrev011`, `flowrev020`) edit mutually distinct rows and land as separate
  commits (Plan Assumptions Step 8b judgment + 016's sweep), so a shifted position never
  invalidates the lookup.
- The adjacent rows that must stay byte-identical at HEAD: the row above
  `mcp_servers/github/github_server.py` (`:154`) and the row below
  `mcp_servers/github/github_server_file.py` (`:156`); the file is kept in its existing order
  (Plan Design decision 4).

## Design decisions

- Row deletion only: no status changes, no re-sorting, no regeneration of the baseline — the
  remaining 250 rows stay byte-identical and in order (Plan Design decision 4, AC-2).

## Alternatives considered

- N/A: one-row deletion of a checker baseline. The delete-don't-reserve design questions are
  decided once for the Plan (its Design section, document seq 01).

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`
### Procedure
1. Delete exactly the line whose first TAB-delimited field is `mcp_servers/github/github_server_common.py`
  (status `empty description`; `:155` at HEAD `f6b52ff6c`), leaving no blank line in its place.
2. Confirm the file still has 250 rows in the original order and run `uv run python
   tools/check_docstrings.py` (clean) and `uv run python tools/check_module_size.py` (ALL OK).
### Method
Token-anchored single-line deletion: match the row by its module-path string, not by line
number; the file shrinks by exactly one line (251 -> 250 at HEAD `f6b52ff6c`).
### Details

- Only this one row is removed; every other row, including the adjacent `github_server.py` and
  `github_server_file.py` rows, is byte-identical (REQ-004 diff-scope proof: `git diff` shows a
  one-line removal for this file).
- The status label on the removed row (`empty description`) is the checker's label for a module
  docstring that is only the path line; the checker finding stays out of the baseline only
  because the module itself is gone in the same commit (document seq 01).

## Compatibility considerations

- `tools/check_docstrings_baseline.txt` is a checker baseline under `tools/`, not deployed by
  `deploy/deploy.sh` (Affected areas: "not rsynced"); no config key or service behavior change.
- `tools/check_docstrings.py` keeps passing: with the module gone and the row gone in the same
  commit, no baseline entry names a missing module and no surviving module gains or loses a
  baseline row (AC-2).

## Security considerations

- N/A: baseline row deletion only; no checker logic or security code changes.

## Rollback considerations

- N/A: revert the single 005 commit (module + test + baseline row roll back together; a partial
  revert breaks `tools/check_docstrings.py` by design — Plan Design decision 3).

## Validation plan

- Scoped, after all three release-unit edits are in the working tree: `rg -n
  "github_server_common" tools/check_docstrings_baseline.txt` empty; `wc -l
  tools/check_docstrings_baseline.txt` = 250 (down from 251 at HEAD `f6b52ff6c`); `uv run python
  tools/check_docstrings.py` exits clean with no baseline-entries-for-missing-modules failure
  (AC-2); `uv run python tools/check_module_size.py` ALL OK.
- Batch gates at end of the release unit (run once for the unit): `uv run pytest
  tests/mcp_servers/github -q` (651 collected), `uv run pytest tests/mcp_servers -q`, the full
  marker-filtered suite, `uv run ruff check scripts tests`, `uv run mypy scripts`, and `uv run
  python tools/run_validation_gates.py --full` — the `tests/tools` docstrings-checker tests and
  the docs consistency gates run inside the full gates.

## Completion criteria

- The baseline file holds 250 rows in original order, names no `github_server_common` row, and
  `uv run python tools/check_docstrings.py` exits clean (AC-2).
- `git diff --stat` shows exactly a one-line removal for this file, alongside the two staged
  deletions of the sibling Scope paths (AC-1, AC-3).

## Out of Scope

- The module and test deletions (Plan rows 1-2, documents seq 01-02) — this document edits no
  source or test file.
- Every other row of `tools/check_docstrings_baseline.txt`, including rows other sibling Plans
  remove in their own commits (`mcpsrvrev006`, `mcpsrvrev007`, `mcpsrvrev008`, `mcpsrvrev016`,
  `crawlrev011`, `flowrev020`).
- All docs files: mcpsrvrev005 Documentation Impact is none (the baseline is a `tools/` file,
  not a docs file).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-153254 | 20261217-153254 | Baseline row removed at :155 (token-located) at 2026-12-17; file 251 -> 250 rows; check_docstrings.py clean |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (Plan Tests section); the `tests/tools` checker tests already pin the coupling |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-153254 | 20261217-153254 | Scoped checks + end-of-unit gates passed 2026-12-17: tests/mcp_servers/github 651 passed; tests/mcp_servers 4791 passed + 4 skipped; full suite 19986 passed + 10 skipped; run_validation_gates.py --full all Pass |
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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261214-174005_mcpsrvrev005_delete-dead-github-common.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-074829_mcpsrvrev005_delete-dead-github-common.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-144713
- **Related target files**: `tools/check_docstrings_baseline.txt`
