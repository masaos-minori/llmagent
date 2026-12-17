## Goal

Delete github_server_pull_requests.py outright: one of the four empty github domain router stub modules that register
nothing (mcpsrvrev007 REQ-001) — the module file itself, not its content.

## Scope
**Release unit**: four stubs + consumer block + four baseline rows + docs clause + test docstring

Commit together with the other seven Scope paths of this Plan (Plan `## Release units`): the
consumer `github_server.py._include_routers()` imports this module, so deleting one half alone
breaks the other, and `tools/check_docstrings.py` fails on any commit deleting the module while
keeping its baseline row; the docs/test sentences are true only together with the deletion.

- In scope (this document): the complete deletion of scripts/mcp_servers/github/github_server_pull_requests.py (every line of the file).
- Out of this document: the three sibling stub deletions (Plan rows 1-4, one document each), the
  `github_server.py` `_include_routers()` block deletion (document seq 05), the four baseline row
  removals (seq 06), the `mcp_04_01` docs clause rewrite (seq 07), and the
  `test_github_server_endpoints.py` docstring fix (seq 08).

## Assumptions

- Anchors revalidated at HEAD `1065c92a8` (Plan Assumptions revalidation note): the module's only
  executable statements are `from fastapi import APIRouter` and `router = APIRouter()`
  (`github_server_file.py:12/:14`; `router = APIRouter()` at `github_server_issues.py:14`,
  `github_server_repository.py:14`, `github_server_pull_requests.py:15`); zero routes are ever
  defined, and the sole consumer is the `_include_routers()` block in `github_server.py`
  (`:190-200` def + `:203` call) that this Plan deletes in the same commit.
- The sweep `rg -n "github_server_file|github_server_issues|github_server_repository|github_server_pull_requests|_include_routers" scripts tests docs tools` matches only the four stub
  docstrings, the `github_server.py` block, and the four baseline rows — no other consumer, no
  manifest, no docs file (Plan Background).
- The shipped behavior surface is untouched: all github tools travel through `/v1/call_tool` +
  `get_dispatch_table()` (`github_server.py:269`); the empty routers add no routes today.

## Design decisions

- Delete, do not implement: the test-pinned behavior for local argument rejection is the
  `CallToolResponse(is_error=True)` / HTTP 200 result (`github_server.py:349`,
  `test_github_server_endpoints.py:848`); no manifest, ADR, or document requests a per-domain
  HTTP surface, so the stubs are dead scaffolding (Plan Reason for Change; UNK-01 disposition).
- Whole-file deletion, not a content edit: the document instructs removing the file itself; the
  commit stages it as a deletion (`git rm`-equivalent) so `git status` shows it as removed (AC-1).

## Alternatives considered

- Keeping the stub for future domain endpoints: rejected — the module has zero routes, zero
  consumers beyond its own registrar, and its docstring self-describes the emptiness (Plan
  Problem; unlike the surviving small modules of the same package, all with real consumers).

## Implementation
### Target file
`scripts/mcp_servers/github/github_server_pull_requests.py`
### Procedure
1. Delete the entire file (all 14 lines of file/issues/repository, all 15 lines of
   pull_requests, whichever this document targets): remove scripts/mcp_servers/github/github_server_pull_requests.py from `scripts/` so the path no
   longer exists in the working tree.
2. Do not create any replacement, stub, or re-export, and do not edit any surviving file: this
   row's Change Responsibility is Delete with no migration (REQ-001); the consumer block is
   removed by document seq 05, the baseline row by seq 06, in the same commit.
### Method
Whole-file deletion; the path disappears rather than changing content. The commit staging uses
`git rm` (or equivalent staged deletion) so the path shows as a staged deletion (AC-1).
### Details

- Deleting the module removes one of the four `router = APIRouter()` sites; after all four stubs
  are gone, `rg -n "router = APIRouter()" scripts/mcp_servers` is empty package-wide (REQ-005).
- The module docstring's self-describing claim ("this module keeps an empty APIRouter so
  github_server.py's `_include_routers()` registers it unchanged", `github_server_file.py:8-9`)
  disappears with the file; no surviving file repeats it (sweep Assumption).

## Compatibility considerations

- Zero runtime behavior change: the routers registered zero routes, so the FastAPI app's route
  set is identical before and after (`/health`, `/v1/tools`, `/v1/call_tool`).
- `deploy/deploy.sh` rsyncs `scripts/` with `--delete`, so the deployed copy is removed
  automatically on the next deploy, with no migration or cleanup step (Plan Background).

## Security considerations

- N/A: deletion of unreachable scaffolding; the auth middleware, posture gate, and exception
  handlers stay byte-identical (document seq 05 preserves them structurally).

## Rollback considerations

- N/A: revert the single 007 commit (four stubs + consumer block + baseline rows + docs/test
  sentences roll back together; a partial revert breaks the app import or the checker by design).

## Validation plan

- Scoped, after all eight release-unit edits are in the working tree: `rg -n
  "github_server_file|github_server_issues|github_server_repository|github_server_pull_requests|_include_routers" scripts tests docs tools` empty and `rg -n "router = APIRouter()"
  scripts/mcp_servers` empty (AC-1), and `uv run pytest
  tests/mcp_servers/github/test_github_server_endpoints.py tests/mcp_servers/github/test_github_server_auth.py
  tests/mcp_servers/github/test_github_exception_handlers.py` passes at 62 collected (AC-4).
- Batch gates at end of the release unit (run once for the unit): `uv run pytest
  tests/mcp_servers -k "github or tool_server_layer" -q` (865 collected at the revalidation
  HEAD), `uv run pytest tests/mcp_servers -q`, the full marker-filtered suite
  (`rules/toolchain.md` section 7), static gates `uv run ruff check scripts tests`, `uv run mypy
  scripts`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`,
  and `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- scripts/mcp_servers/github/github_server_pull_requests.py no longer exists and appears as a staged deletion in `git status` (AC-1).
- `git diff --stat` for the commit lists exactly the eight Scope paths; `github_server.py` still
  contains `setup_exception_handlers(app)`, the three `@app.` routes in the same relative order,
  `_security_posture` at module level, and `_enforce_posture_gate()` under `__main__` (AC-1).
- The three acceptance test files pass unchanged (62 collected; AC-4).

## Out of Scope

- The sibling Scope files (the other three stubs, `github_server.py`,
  `tools/check_docstrings_baseline.txt`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`,
  `tests/mcp_servers/github/test_github_server_endpoints.py` — Plan rows 1-8, documents seq
  01-08).
- `github/exception_handlers.py` and `setup_exception_handlers(app)`, the posture gate, the auth
  middleware, the three routes, `github_server_main.py`, and every surviving package module
  (`github_models_base.py`, `github_tools.py`, `github_service_init.py`).
- All other docs files: only `mcp_04_01` changes (document seq 07); `rg -n "domain router" docs`
  must end empty.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-170546 | 20261217-170546 | File deleted via git rm at 2026-12-17; sweeps empty |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (Plan Tests section; REQ-001 forbids replacement coverage) |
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
- **Requirement ID**: REQ-001, REQ-005
- **Source issue**: `issues/20261214-174007_mcpsrvrev007_delete-empty-github-routers.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-075815_mcpsrvrev007_delete-empty-github-routers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-163220
- **Related target files**: `scripts/mcp_servers/github/github_server_pull_requests.py`
