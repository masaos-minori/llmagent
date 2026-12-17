## Goal

Remove the no-op `cast(_FastAPIApp, app)` wrapper at `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`'s `attach_auth_middleware` call site
and delete the now-unused `_FastAPIApp,` import line from that module's
`mcp_servers.server` import block (mcpsrvrev011 REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: ten server modules

Commit all ten server modules of this Plan in one commit (Plan `## Release units`): deleting only
the import leaves an undefined name, unwrapping only the cast leaves an unused import (ruff
finding). This document covers exactly one of the ten files; the other nine are covered by this
Plan's sibling procedure documents (document seq 10 here).

- In scope (this document): the single `_FastAPIApp,` import-line deletion and the multi-line-call
  cast unwrap in `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`.
- Out of this document: the nine sibling modules, and every other line of `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`.

## Assumptions

- Anchors revalidated at HEAD `6001b752a` (Plan Assumptions revalidation note); locate both edits by
  token, not by line number (Plan Dependencies: landed Plans 001-010 have already shifted these
  files once): the `_FastAPIApp,` line sits inside the `mcp_servers.server` import block, and
  this module's cast site is a multi-line call whose cast sits alone on its own line before a
  `require_auth_token(...)` argument — Plan Design decision 2 (Plan Implementation Target Files row
  carries the revalidated line range).
- `from typing import Any, cast` survives untouched: verified per-module `cast(` counts (Plan
  Background) leave at least one other live `cast(` use in `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` after this deletion (REQ-003).
- The `_FastAPIApp` protocol stays in `server.py` (`:50-55`, annotation use `:59`) as the parameter
  type; mypy's structural typing accepts the module's `FastAPI` app there — already proven by
  `server.py:155`'s cast-free protocol-to-protocol call and the three cast-free test call sites
  (Plan Background).

## Design decisions

- Path A only (Plan Design decision 1): pure import-list and call-expression cleanup; the protocol,
  `attach_auth_middleware`'s signature, and all middleware behavior stay byte-identical, so mypy
  performs the verification instead of the cast.
- The multi-line call keeps its shape (Plan Design decision 2): only the lone
  `    cast(_FastAPIApp, app),` line becomes `    app,`; the `attach_auth_middleware(` opening line
  and the `require_auth_token(...)` argument lines are byte-identical, keeping the diff two lines
  and bisectable.
- Token-anchored edits (Plan Dependencies): both anchors are unique strings in `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, so the edit
  is unambiguous regardless of the line shifts the landed batch commits introduced.

## Alternatives considered

- Keeping the cast and silencing ruff's unused-import finding: rejected — keeping the ceremony is
  the problem this Plan removes (Plan Problem).
- Collapsing the multi-line call into one line while editing it: rejected — unnecessary diff noise;
  the Plan keeps every multi-line call's shape (Plan Design decision 2).

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
### Procedure
1. Delete the `_FastAPIApp,` line from the `mcp_servers.server` import block (it is a
   lone line inside the parenthesized multi-line import; every other import line stays in place).
2. In the multi-line call, replace the lone line `    cast(_FastAPIApp, app),` with `    app,`,
   keeping the `attach_auth_middleware(` opening line, the `require_auth_token(...)` argument
   line(s), and the closing `)` byte-identical (REQ-001, Plan Design decision 2).
3. Change nothing else in `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`. Sweep: `rg -n "_FastAPIApp" scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` reports no match; the
   module's `from typing import Any, cast` line survives and `rg -c "cast\(" scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` reports the
   Plan Background count minus exactly one (AC-2).
### Method
Two deletions in one module (one import line, one wrapper expression inside a multi-line call); no
logic, docstring, or signature changes.
### Details

- Removing the cast restores the static check the wrapper silenced: a wrong object or renamed app
  variable at this call site becomes a mypy error instead of a runtime middleware-registration
  failure (Plan Problem / Validation quality analysis).
- The call keeps passing the same `FastAPI()` instance it built and the same
  `require_auth_token(...)` argument; only the type-level wrapper disappears (Plan Reason for
  Change).

## Compatibility considerations

- MCP server startup, auth behavior, middleware order, and `/health` output are byte-identical; the
  fail-closed empty-token path stays pinned by `test_mcp_server_base.py` (Plan Operational
  dependency inspection).
- `deploy/deploy.sh` rsyncs `scripts/`; this server process must restart after deploy to load the
  updated module, with no behavior change.
- The module shrinks by two lines, keeping it under the 32768 B `check_module_size.py` gate
  (REQ-005).

## Security considerations

- N/A: the auth middleware's fail-closed behavior and the `ALL_SIDE_EFFECTING_TOOLS` guard live in
  `server.py`, untouched by this document (REQ-004).

## Rollback considerations

- N/A: revert the single 011 commit; reverting only this file would break the release unit (import
  deleted without unwrap, or unused import left) by design (Plan Release units).

## Validation plan

- Scoped, after all ten release-unit files are edited in the working tree: `rg -n "_FastAPIApp"
  scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` empty; `rg -n "from typing import Any, cast" scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` still reports the line; `uv run ruff
  check scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` clean (no unused-import finding); `uv run mypy scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` clean (AC-1, AC-2, AC-4).
- Batch gates at end of the release unit (run once for the unit): `uv run mypy scripts`, `uv run
  ruff check scripts`, `uv run python tools/check_module_size.py`, `PYTHONPATH=scripts uv run
  lint-imports` (10 kept / 0 broken), `uv run pytest tests/mcp_servers/test_mcp_server_base.py`
  (29), `tests/mcp_servers/test_call_state_api.py` (23), `tests/agent/test_http_lifecycle_health_check.py`
  (30), `uv run pytest tests/mcp_servers -k "auth or middleware or posture"` (486), `uv run pytest
  tests/mcp_servers`, the full marker-filtered suite, and `uv run python
  tools/run_validation_gates.py --full`.

## Completion criteria

- `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` contains no `_FastAPIApp` occurrence and its auth call passes `app,` on its own line with
  the `require_auth_token(...)` argument unchanged (REQ-001, REQ-002).
- The module's `from typing import Any, cast` line survives with at least one remaining `cast(` use
  (REQ-003); the rest of the file shows an empty diff beyond the two deleted lines (AC-3).

## Out of Scope

- The nine sibling server modules and their cast sites (this Plan's other procedure documents).
- `server.py` and `control_api.py` (byte-identical constraints, REQ-002/REQ-004); Path B — typed
  `app: FastAPI` and the `noqa` re-test (Plan Out-of-Scope, UNK-01 owner decision).
- Any test or doc edit: none needed (Plan Tests, Documentation Impact).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-202001 | 20261217-202001 | Deleted the _FastAPIApp, import line and unwrapped the multi-line cast site leaving the remaining argument byte-identical |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no test changes (Plan Tests) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-202001 | 20261217-202001 | Scoped validation 2026-12-17: file has no _FastAPIApp occurrence, typing cast line survives with cast count rag_pipeline 2 to 1, ruff and mypy clean on scripts |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: no docs change (Plan Documentation Impact) |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: `issues/20261214-174011_mcpsrvrev011_remove-fastapiapp-cast-shim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-082842_mcpsrvrev011_remove-fastapiapp-cast-shim.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192248
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
