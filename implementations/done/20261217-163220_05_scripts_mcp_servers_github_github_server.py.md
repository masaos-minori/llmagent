## Goal

Remove the `_include_routers()` function and its import-time call from `github_server.py` — the
sole consumer of the four deleted github domain router stubs — and drop the now-stale "register
routers" half of the section comment above it (mcpsrvrev007 REQ-001).

## Scope
**Release unit**: four stubs + consumer block + four baseline rows + docs clause + test docstring

Commit together with the other seven Scope paths of this Plan (Plan `## Release units`): this file
imports the four stub modules, so keeping this block after deleting them breaks the app import;
keeping it while deleting the stubs is also impossible. The docs/test sentences are true only
together with the deletion.

- In scope (this document): the block `github_server.py:189-203` at the revalidation HEAD
  (`def _include_routers():` at `:190` through the `_include_routers()` call at `:203`, blank
  lines included) and the section comment at `:184`.
- Out of this document: the four stub file deletions (documents seq 01-04), the four baseline row
  removals (seq 06), the `mcp_04_01` docs clause rewrite (seq 07), and the
  `test_github_server_endpoints.py` docstring fix (seq 08).

## Assumptions

- Anchors revalidated at HEAD `1065c92a8` (Plan Assumptions revalidation note): the block is
  `def _include_routers():` at `:190` (four `from mcp_servers.github.github_server_* import router
  as ...` imports and four `app.include_router(...)` calls, `:192-200`) plus the call
  `_include_routers()` at `:203`; the section comment "# Domain exception handlers + register
  routers" is at `:184`, and `setup_exception_handlers(app)` sits at `:187` directly above the
  block. The original-HEAD anchors (`:191-205`, comment `:186`) are superseded; locate the block
  by the `def _include_routers` token, never a number.
- The deletion region is strictly between `setup_exception_handlers(app)` (`:187`) and the route
  definitions (`@app.get("/health")` `:211` onward); every surviving statement — three routes
  (`:211/:284/:316`), `_security_posture` construction (`:139`), `_enforce_posture_gate`
  (`:397`-def, `:409` call under `__main__`) — stays byte-identical (Plan Design decision 3).
- This file is also touched by `mcpsrvrev001` (`:397-415`, landed) and `mcpsrvrev015` (`:90`,
  pending): disjoint regions, and 007 must not share a commit with 015 (Plan Dependencies).

## Design decisions

- Delete the registrar, do not keep an empty hook: `_include_routers()` exists only to register
  the four empty routers; with the stubs gone it registers nothing and its own docstring would be
  a lie (Plan Problem; delete-don't-consolidate).
- Comment half-fix, not comment removal: the "Domain exception handlers" half stays true
  (`setup_exception_handlers(app)` at `:187` survives); only "register routers" is dropped
  (REQ-001, Plan verification correction).

## Alternatives considered

- Keeping `_include_routers()` as a no-op for future routers: rejected — it would import four
  nonexistent modules (ImportError at startup) or become dead scaffolding contradicting REQ-005's
  `rg -n "_include_routers" ... empty` acceptance.

## Implementation
### Target file
`scripts/mcp_servers/github/github_server.py`
### Procedure
1. Delete the whole block from the blank line after `setup_exception_handlers(app)` through the
   line `_include_routers()` inclusive (`:189-203` at HEAD `1065c92a8`: the `def _include_routers():`
   statement with its docstring, four imports, four `app.include_router(...)` calls, and the
   import-time call), leaving no double blank line between `setup_exception_handlers(app)` and
   the next section comment.
2. Edit the section comment at `:184` from "# Domain exception handlers + register routers" to
   "# Domain exception handlers"; change nothing else in the file.
### Method
Contiguous block deletion anchored on tokens (`def _include_routers` through the matching call)
plus a one-line comment edit; no other line of the 500+-line file changes.
### Details

- After the edit, `rg -n "include_router" scripts/mcp_servers/github/github_server.py` is empty
  and `rg -n "_include_routers" scripts tests docs tools` is empty (REQ-005).
- Startup order is preserved structurally: the deleted block sat strictly between
  `setup_exception_handlers(app)` (`:187`) and the routes; the module-level `_security_posture`
  construction (`:139`) and the `__main__` posture-gate call (`:409`) are outside the deleted
  region and keep their relative order (AC-1 static check).

## Compatibility considerations

- Zero runtime behavior change: the four routers registered zero routes, so the FastAPI app's
  route set (`/health`, `/v1/tools`, `/v1/call_tool`) is byte-identical before and after; the
  62-collected acceptance suite pins this (AC-4).
- Deploy note: `deploy/deploy.sh` rsyncs `scripts/` with `--delete`; the next deploy ships this
  edited file and removes the deleted stubs, with no extra step (Plan Background).

## Security considerations

- N/A with a check: the security posture gate (`_build_security_posture` `:120`, `_security_posture`
  `:139`, `_enforce_posture_gate` `:397/:409`) and the auth middleware (`:180`) stay
  byte-identical; AC-1 re-checks their presence and order.

## Rollback considerations

- N/A: revert the single 007 commit; a partial revert (stub deletion without this block) breaks
  the app import at startup by design (Plan Design decision 2).

## Validation plan

- Scoped, after all eight release-unit edits are in the working tree: `rg -n
  "github_server_file|github_server_issues|github_server_repository|github_server_pull_requests|_include_routers" scripts tests docs tools` empty; `rg -n "include_router"
  scripts/mcp_servers/github/github_server.py` empty; `rg -n
  "setup_exception_handlers\(app\)|@app\.(get|post)|_security_posture|_enforce_posture_gate" scripts/mcp_servers/github/github_server.py`
  shows all present in the same relative order (AC-1).
- Batch gates at end of the release unit (run once for the unit): the 62-collected acceptance run
  (`test_github_server_endpoints.py` + `test_github_server_auth.py` +
  `test_github_exception_handlers.py`), `uv run pytest
  tests/mcp_servers -k "github or tool_server_layer" -q` (865 collected at the revalidation HEAD),
  `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`, `uv run pytest
  tests/mcp_servers -q`, the full marker-filtered suite, `uv run ruff check scripts tests`, `uv
  run mypy scripts`, and `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- `github_server.py` contains no `_include_routers` or `include_router` token, the comment reads
  "# Domain exception handlers", and `setup_exception_handlers(app)`, the three `@app.` routes,
  module-level `_security_posture`, and the `__main__` `_enforce_posture_gate()` call all remain
  in unchanged relative order (AC-1).
- `git diff` on this file shows exactly the block deletion plus the one comment line (AC-3 diff
  scope: the commit touches exactly the eight Scope paths).
- The three acceptance test files pass unchanged (62 collected; AC-4).

## Out of Scope

- The sibling Scope files (four stubs, baseline rows, docs clause, test docstring — documents seq
  01-04 and 06-08).
- Every other line of `github_server.py`: routes `:211/:284/:316`, `Validation error` return
  `:349`, posture gate `:397-415`, cast `:180`, logger `:90`, `get_dispatch_table()` `:269`, and
  the regions owned by `mcpsrvrev001` (landed) and `mcpsrvrev015` (pending).
- `github/exception_handlers.py` (the surviving docs branch) and `github_server_main.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-170546 | 20261217-170546 | Block deleted token-located (def _include_routers through call); comment fixed to Domain exception handlers; surviving statements verified in order |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (Plan Tests section); the 62-collected acceptance files already pin behavior |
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
- **Source issue**: issues/20261214-174007_mcpsrvrev007_delete-empty-github-routers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-075815_mcpsrvrev007_delete-empty-github-routers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-163220
- **Related target files**: `scripts/mcp_servers/github/github_server.py`
