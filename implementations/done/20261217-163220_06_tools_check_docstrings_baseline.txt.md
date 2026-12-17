## Goal

Remove the four `tools/check_docstrings_baseline.txt` rows for the github domain router stubs
deleted in the same commit, so the docstrings checker never sees baseline entries naming missing
modules (mcpsrvrev007 REQ-002: the baseline edit and the module deletions are one atomic change).

## Scope
**Release unit**: four stubs + consumer block + four baseline rows + docs clause + test docstring

Commit together with the seven other Scope paths of this Plan (Plan `## Release units`): a commit
that deletes the four modules while keeping these rows (or keeps the modules while dropping the
rows) breaks `tools/check_docstrings.py`, which fails on baseline entries naming missing modules.

- In scope (this document): the four rows `mcp_servers/github/github_server_file.py`,
  `mcp_servers/github/github_server_issues.py`, `mcp_servers/github/github_server_pull_requests.py`,
  `mcp_servers/github/github_server_repository.py` (all status `missing separator`) in
  `tools/check_docstrings_baseline.txt`.
- Out of this document: the four stub deletions (documents seq 01-04), the `github_server.py`
  block deletion (seq 05), the `mcp_04_01` docs clause rewrite (seq 07), and the
  `test_github_server_endpoints.py` docstring fix (seq 08); every other baseline row.

## Assumptions

- Row positions revalidated at HEAD `1065c92a8` (Plan Assumptions revalidation note): the four
  rows sit at `:154-157` in file order — `github_server_file.py` `:154`, `github_server_issues.py`
  `:155`, `github_server_pull_requests.py` `:156`, `github_server_repository.py` `:157` (the file
  order is not alphabetical) — after `mcpsrvrev005`/`006` removed their own rows (252 -> 251 ->
  250 -> 249, file total 249 rows). The original-HEAD anchors `:157-160` are superseded; locate
  every row by its module-path token, not by number (Plan Risks mitigation: `mcpsrvrev008`,
  `mcpsrvrev016`, `crawlrev011`, `flowrev020` also remove rows of this file in their own commits).
- The `mcp_servers/github/github_server.py` row (`:153`, status `empty description`) must stay —
  the module survives, only its `_include_routers()` block is deleted — and every other row of
  the file stays byte-identical.

## Design decisions

- Row deletion only: no status changes, no re-sorting, no regeneration of the baseline — the
  remaining 245 rows stay byte-identical and in order (Plan Design decision 3).

## Alternatives considered

- N/A: four-row deletion of a checker baseline. The delete-don't-implement design questions are
  decided once for the Plan (its Reason for Change, documents seq 01-05).

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`
### Procedure
1. Delete exactly the four lines whose first TAB-delimited field is
   `mcp_servers/github/github_server_file.py`, `mcp_servers/github/github_server_issues.py`,
   `mcp_servers/github/github_server_pull_requests.py`, and
   `mcp_servers/github/github_server_repository.py` (status `missing separator`), leaving no
   blank lines in their place.
2. Confirm the file still has 245 rows in the original order, the `mcp_servers/github/github_server.py`
   row and every other row are intact, and run `uv run python tools/check_docstrings.py` (clean)
   and `uv run python tools/check_module_size.py` (ALL OK).
### Method
Token-anchored four-line deletion: match each row by its module-path string, not by line number;
the file shrinks by exactly four lines (249 -> 245 at HEAD `1065c92a8`).
### Details

- Only these four rows are removed; `git diff` on this file shows a four-line removal and nothing
  else (REQ-002: the already-removed 005/006 rows are not touched here).
- The status label on each removed row (`missing separator`) is the checker's label for a module
  docstring without the path/title separator; the findings leave the baseline only because the
  modules themselves are gone in the same commit (documents seq 01-04).

## Compatibility considerations

- `tools/check_docstrings_baseline.txt` is a checker baseline under `tools/`, not deployed by
  `deploy/deploy.sh`; no config key or service behavior change.
- `tools/check_docstrings.py` keeps passing: with the four modules gone and the four rows gone in
  the same commit, no baseline entry names a missing module and no surviving module gains or
  loses a baseline row (AC-2).

## Security considerations

- N/A: baseline row deletion only; no checker logic or security code changes.

## Rollback considerations

- N/A: revert the single 007 commit (four stubs + consumer block + these four rows roll back
  together; a partial revert breaks `tools/check_docstrings.py` by design — Plan Design decision
  2).

## Validation plan

- Scoped, after all eight release-unit edits are in the working tree: `rg -n
  "github_server_(file|issues|pull_requests|repository)" tools/check_docstrings_baseline.txt`
  empty; `wc -l tools/check_docstrings_baseline.txt` = 245 (down from 249 at HEAD `1065c92a8`);
  `uv run python tools/check_docstrings.py` exits clean with no baseline-entries-for-missing-modules
  failure; `uv run python tools/check_module_size.py` ALL OK (AC-2).
- Batch gates at end of the release unit (run once for the unit): the 62-collected acceptance run,
  `uv run pytest tests/mcp_servers -k "github or tool_server_layer" -q` (865 collected at the
  revalidation HEAD), `uv run pytest tests/mcp_servers -q`, the full marker-filtered suite, `uv
  run ruff check scripts tests`, `uv run mypy scripts`, and `uv run python
  tools/run_validation_gates.py --full` — the `tests/tools` docstrings-checker tests and the docs
  consistency gates run inside the full gates.

## Completion criteria

- The baseline file holds 245 rows in original order, names none of the four deleted modules,
  keeps the `mcp_servers/github/github_server.py` row, and `uv run python tools/check_docstrings.py`
  exits clean (AC-2).
- `git diff --stat` shows exactly a four-line removal for this file, alongside the four staged
  deletions and three edits of the sibling Scope paths (AC-1, AC-3).

## Out of Scope

- The module deletions and the `github_server.py` edit (documents seq 01-05) — this document edits
  no source or test file.
- Every other row of `tools/check_docstrings_baseline.txt`, including rows other sibling Plans
  remove in their own commits (`mcpsrvrev008`, `mcpsrvrev016`, `crawlrev011`, `flowrev020`).
- All docs files: this document touches none (the docs edit is Plan row 7, document seq 07).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-170546 | 20261217-170546 | Four rows removed token-located at 2026-12-17; file 249 -> 245 rows; github_server.py row intact; check_docstrings.py clean |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (Plan Tests section); the `tests/tools` checker tests already pin the coupling |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-170546 | 20261217-170546 | Scoped checks + end-of-unit gates passed 2026-12-17: acceptance run 62 passed; tests/mcp_servers 4787 passed + 4 skipped; full suite 19991 passed + 10 skipped; run_validation_gates.py --full all Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: the docs edit is Plan row 7 (document seq 07) |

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
- **Source issue**: issues/20261214-174007_mcpsrvrev007_delete-empty-github-routers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-075815_mcpsrvrev007_delete-empty-github-routers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-163220
- **Related target files**: `tools/check_docstrings_baseline.txt`
