## Goal

Fix the stale exclusion sentence in `tests/mcp_servers/github/test_github_server_endpoints.py`'s
docstring: it claims the file tests "not the included domain routers, which have their own test
files", but this Plan deletes those routers and their (nonexistent) test files, and the sentence
was already false — no test files existed for them (mcpsrvrev007 REQ-004).

## Scope
**Release unit**: four stubs + consumer block + four baseline rows + docs clause + test docstring

Commit together with the seven other Scope paths of this Plan (Plan `## Release units`): the
docstring sentence names the deleted modules and is true only after the deletion lands in the
same commit (Plan Release units rationale).

- In scope (this document): the docstring lines `:3-5` of `tests/mcp_servers/github/test_github_server_endpoints.py`
  only.
- Out of this document: the four stub deletions (documents seq 01-04), the `github_server.py`
  block deletion (seq 05), the four baseline row removals (seq 06), and the `mcp_04_01` docs
  clause rewrite (seq 07); every test body, fixture, and import in this file.

## Assumptions

- The docstring is verbatim at HEAD `1065c92a8` (reverified in Step 3a): `:3-5` read
  "Characterization tests for scripts/mcp_servers/github/github_server.py's own FastAPI wiring
  (not the included domain routers, which have their own test\nfiles):" — the parenthetical claims
  per-router test files that do not exist (`rg` for a domain-router test file finds none; Plan
  Problem), and `router = APIRouter()` never generated routes to test.
- The file collects 62 tests today and after the change; the docstring is metadata pytest does
  not execute, so test bodies staying byte-identical guarantees unchanged behavior (AC-4).
- The two error paths the rest of the file pins — `/v1/call_tool` `is_error: true` / HTTP 200
  error result (`:848`) and the unknown-tool path — are unaffected.

## Design decisions

- Docstring-only edit: delete the parenthetical exclusion so the header reads "Characterization
  tests for scripts/mcp_servers/github/github_server.py's own FastAPI wiring:" and the bullet
  list survives untouched (REQ-004; Plan verification correction "the stale 'their own test
  files' exclusion").

## Alternatives considered

- Deleting the whole docstring: rejected — the remaining lines accurately describe what the file
  tests (routes, audit field order, error paths); only the exclusion is false (Plan Problem).

## Implementation
### Target file
`tests/mcp_servers/github/test_github_server_endpoints.py`
### Procedure
1. In the module docstring, delete the parenthetical " (not the included domain routers, which
   have their own test\nfiles)" so line 3-4 end with "...github_server.py's own FastAPI wiring:"
   (the colon and the bullet list below stay; re-wrap the sentence only as needed to keep the
   file lint-clean).
2. Change nothing else: imports, fixtures, and all test bodies stay byte-identical. Run `git diff`
   on the file and confirm it touches only the docstring (AC-3).
### Method
Docstring-only edit inside the module header; zero executable-code change.
### Details

- After the edit the file no longer names the deleted modules anywhere: `rg -n
  "github_server_file|github_server_issues|github_server_repository|github_server_pull_requests|_include_routers" scripts tests docs tools`
  stays empty with this file's contribution removed by this edit (REQ-005 sweep).
- The file's 62-collected run (`uv run pytest tests/mcp_servers/github/test_github_server_endpoints.py
  tests/mcp_servers/github/test_github_server_auth.py tests/mcp_servers/github/test_github_exception_handlers.py`)
  is unchanged by a docstring edit (AC-4).

## Compatibility considerations

- Tests only: no runtime or deploy impact (`tests/` is not rsynced; Plan Background).
- No other test file references the deleted routers (sweep Assumption), so this is the only test
  wording fix the Plan needs.

## Security considerations

- N/A: docstring wording fix; the auth and exception-handler tests in the same directory run
  unchanged.

## Rollback considerations

- N/A: revert the single 007 commit; a partial revert (routers deleted, docstring kept) leaves the
  test file naming deleted modules by design (Plan Release units).

## Validation plan

- Scoped, after all eight release-unit edits are in the working tree: `git diff` on this file shows
  a docstring-only change (AC-3); the 62-collected acceptance run passes unchanged (AC-4).
- Batch gates at end of the release unit (run once for the unit): `uv run pytest
  tests/mcp_servers -k "github or tool_server_layer" -q` (865 collected at the revalidation HEAD),
  `uv run pytest tests/mcp_servers -q`, the full marker-filtered suite
  (`rules/toolchain.md` section 7), `uv run ruff check scripts tests` (lints the edited docstring),
  and `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- The docstring no longer claims per-router test files or names the deleted modules; `git diff`
  touches only the docstring lines (AC-3, REQ-004).
- `uv run pytest` on the three acceptance files passes unchanged (62 collected; AC-4).
- The REQ-005 sweeps over `tests/` are empty (AC-1).

## Out of Scope

- The sibling Scope files (four stubs, `github_server.py`, baseline rows, docs clause — documents
  seq 01-07).
- Every test body, fixture, helper, and import in this file (byte-identical, REQ-004).
- `tests/mcp_servers/github/test_github_server_auth.py` and
  `tests/mcp_servers/github/test_github_exception_handlers.py` (run unchanged as validators).
- All docs files: the docs edit is Plan row 7 (document seq 07).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-170546 | 20261217-170546 | Docstring parenthetical removed at 2026-12-17; git diff touches only the docstring; test bodies byte-identical |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (Plan Tests section); the 62-collected run is the validator |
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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261214-174007_mcpsrvrev007_delete-empty-github-routers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-075815_mcpsrvrev007_delete-empty-github-routers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-163220
- **Related target files**: `tests/mcp_servers/github/test_github_server_endpoints.py`
