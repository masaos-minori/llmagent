# Delete the four empty github domain routers and the docs claim that depends on them

## Priority
Medium

## Summary
`github_server_file.py`, `github_server_issues.py`, `github_server_repository.py`, and `github_server_pull_requests.py` (447-521 B each) contain only `router = APIRouter()` with zero routes, and their only consumer is `_include_routers()` in `github_server.py`. Delete the four modules, that function, and the four baseline lines, and fix the `docs/22_mcp/mcp_04_01` sentence that says "the domain routers answer the same domain error type with HTTP 400" - a statement no route can support.

## Background
Each of the four files is 14-15 lines whose only executable content is `router = APIRouter()`:
- `scripts/mcp_servers/github/github_server_file.py` 447 B (`:12 from fastapi import APIRouter`, `:14 router = APIRouter()`)
- `scripts/mcp_servers/github/github_server_issues.py` 452 B (`:14 router = APIRouter()`)
- `scripts/mcp_servers/github/github_server_repository.py` 482 B (`:14 router = APIRouter()`)
- `scripts/mcp_servers/github/github_server_pull_requests.py` 521 B (`:15 router = APIRouter()`)

Each module's own docstring states the situation: "tools are handled by `github_server.py`'s shared dispatch table; this module keeps an empty APIRouter so github_server.py's `_include_routers()` registers it unchanged" (`github_server_file.py:8-9`, and the equivalent wording in the other three).

Only consumer (`rg -n "_include_routers|github_server_file|github_server_issues|github_server_repository|github_server_pull_requests" scripts tests docs`): `scripts/mcp_servers/github/github_server.py:192-205`:

```python
def _include_routers():
    """Register all domain routers on the FastAPI application at startup."""
    from mcp_servers.github.github_server_file import router as file_router
    from mcp_servers.github.github_server_issues import router as issues_router
    from mcp_servers.github.github_server_pull_requests import router as pr_router
    from mcp_servers.github.github_server_repository import router as repo_router

    app.include_router(repo_router)
    app.include_router(file_router)
    app.include_router(issues_router)
    app.include_router(pr_router)


_include_routers()
```

plus each file's own docstring. No test references them; `docs/` does not name them.

The github server's real routes are three (`github_server.py:213 @app.get("/health")`, `:286 @app.get("/v1/tools")`, `:318 @app.post("/v1/call_tool", response_model=CallToolResponse)`), and all tool work goes through the dispatch table (`:271 _service.get_dispatch_table()`). Registering an empty router adds no path: `app.routes` gains nothing from a router with no route decorators.

Two documents and one test docstring assert behavior that depends on those routers existing:
- `docs/22_mcp/mcp_04_01_web-search-file-read-github.md:126`: "... and the domain routers answer the same domain error type with HTTP 400." No domain router defines a route, so no request can reach a router-level handler and the clause is unfalsifiable in the negative sense: it promises a behavior no code can produce. The same sentence's first half is true and must survive: the mapping is registered in `github/exception_handlers.py` (`setup_exception_handlers(app)` at `github_server.py:189`), and `/v1/call_tool` answers local argument rejection with an error result (`is_error: true`, HTTP 200).
- `tests/mcp_servers/github/test_github_server_endpoints.py:4-5`: the docstring excludes "the included domain routers, which have their own test files". They have no test files of their own; the only github test file that touches router-adjacent helpers is `tests/mcp_servers/github/test_server_common.py`, which tests `github_server_common.py` instead (`issues/20261214-174005_mcpsrvrev005_delete-dead-github-common.md`).

Baseline entries: `tools/check_docstrings_baseline.txt:160-163` (`mcp_servers/github/github_server_file.py`, `_issues.py`, `_pull_requests.py`, `_repository.py`, all "missing separator"). No manifest entry (`rg -n "github_server_file" registry/manifests` empty) and no generated-docs row.
(Explicit in code, Confidence: High.)

## Problem
Four modules exist only to satisfy each other. Their docstrings explain the emptiness rather than a responsibility, and `_include_routers()` exists only to register four no-op registrations at import time, which also forces an import-time side effect in `github_server.py` (`:205`) - a module-level call that imports four modules, each importing FastAPI, on every github server start.

The docs clause is the concrete harm. `mcp_04_01:126` is the document an integrator reads to learn how a github argument error surfaces, and it promises a second HTTP 400 path "the domain routers" provide. Because the routers carry no routes, the only real answer for a rejected argument is the `is_error: true` / HTTP 200 result the same sentence already describes, so the documented contract has a phantom branch: an integrator who codes against HTTP 400 for argument rejection gets HTTP 200 instead.

## Reason for Change
The repository's sub-2KB consolidation rule and its dead-code rule both point the same way here: four modules totaling 1902 B with a single self-referential consumer. Unlike the surviving small modules in the same package (`github_models_base.py` 801 B with five consumers, `github_tools.py` 969 B, `github_service_init.py` 1910 B), these have no consumer other than the registration function that exists to hold them. Deleting them removes an import-time side effect, four baseline debt entries, and one false documentation branch in one change.

## Implementation Intent
- Delete the four router modules.
- Delete `_include_routers()` and its call site (`github_server.py:192-205`).
- Delete the four baseline lines `tools/check_docstrings_baseline.txt:160-163`.
- Rewrite `docs/22_mcp/mcp_04_01_web-search-file-read-github.md:126` to describe only the two paths that exist: the domain exception mapping registered in `exception_handlers.py`, and the `/v1/call_tool` error result for local argument rejection. Keep the existing HTTP status claims for the mapped domain exceptions (404/403/409/400/422/502, 500 audit, 504 outcome-unknown) unchanged.
- Correct `tests/mcp_servers/github/test_github_server_endpoints.py:4-5` so the exclusion sentence no longer claims the routers have their own test files.

## Target Files or Areas
- `scripts/mcp_servers/github/github_server_file.py`, `github_server_issues.py`, `github_server_repository.py`, `github_server_pull_requests.py` (delete)
- `scripts/mcp_servers/github/github_server.py` (`:192-205`)
- `tools/check_docstrings_baseline.txt` (`:160-163`)
- `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` (`:126`)
- `tests/mcp_servers/github/test_github_server_endpoints.py` (`:4-5`, docstring only)

## Required Changes
- `rg -n "github_server_file|github_server_issues|github_server_repository|github_server_pull_requests|_include_routers" scripts tests docs tools` returns no match.
- `github_server.py` registers no router and keeps its three routes plus `setup_exception_handlers(app)`.
- `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` contains no claim about domain routers answering HTTP 400.

## Constraints
- Keep `setup_exception_handlers(app)` (`github_server.py:189`) and `github/exception_handlers.py` (3478 B) untouched: they are the live error mapping, and the surviving half of the docs sentence depends on them.
- Deleting a file and its `check_docstrings_baseline.txt` line must happen in the same commit; the four lines are contiguous (`:160-163`) but `:150` and `:159` belong to `mcpsrvrev006` and `mcpsrvrev005`, so do not remove them here.
- Do not change `/v1/call_tool` behavior or `CallToolResponse`: this issue changes which modules are imported at startup, not what any endpoint returns.
- Startup order must not shift: `_include_routers()` currently runs at import time before the route definitions (`:213` onward). Removing it must not move `setup_exception_handlers(app)` (`:189`) or the `_security_posture` construction (`:141`), because the posture gate reads module state established before `__main__` runs (`:419 _enforce_posture_gate()`).
- Confirm no test asserts `len(app.routes)` or a route listing for github (`rg -n "app.routes|routes" tests/mcp_servers/github` currently matches only the three method names listed in Background).

## Acceptance Criteria
- `rg -n "def _include_routers" scripts` reports no match, and `rg -n "router = APIRouter()" scripts/mcp_servers` reports no match inside `scripts/mcp_servers/github/`.
- `rg -n "include_router" scripts/mcp_servers/github/github_server.py` reports no match.
- `uv run python tools/check_docstrings.py` reports no new failure and the baseline no longer names the four deleted modules.
- The github route count is unchanged where it matters: `uv run pytest tests/mcp_servers/github/test_github_server_endpoints.py tests/mcp_servers/github/test_github_server_auth.py tests/mcp_servers/github/test_github_exception_handlers.py` passes unchanged.

## Testing Expectations
- `uv run pytest tests/mcp_servers/github` first, then `uv run pytest tests/mcp_servers -k "github or tool_server_layer"`, then full `uv run pytest tests/mcp_servers`.
- `tests/mcp_servers/test_tool_server_layer_consistency.py` is the cross-server wiring check; confirm it still passes, since it inspects server modules' structure.
- Static gates: `uv run ruff check scripts tests`, `uv run mypy scripts`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`.
- Docs gates for the edited document: `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`.

## Documentation Impact
`docs/22_mcp/mcp_04_01_web-search-file-read-github.md:126` must be edited, which is the documentation half of this issue: the sentence keeps the exception-mapping branch and the `/v1/call_tool` error-result branch and drops the router branch. No manifest change is needed (`rg -n "github_server_file" registry/manifests` is empty). If a generated reference table gains or loses a module row, regenerate with `uv run python tools/generate_reference_table.py --manifests --type agent` and then `--check`.

## Out of Scope
- `github_server_common.py` and `formatter.py` (`issues/20261214-174005_mcpsrvrev005_delete-dead-github-common.md`, `issues/20261214-174006_mcpsrvrev006_delete-dead-github-formatter.md`), which are the other two dead files in the same package.
- Adding real routes for the github domains, which no document requests.
- The exception-handler registration style across servers (`issues/20261214-174009_mcpsrvrev009_share-file-exception-registration.md`), which is a different problem in a different package.
- The `_FastAPIApp` cast in the same file (`issues/20261214-174011_mcpsrvrev011_remove-fastapiapp-cast-shim.md`).

## Dependencies
- Pairs naturally with `mcpsrvrev005` and `mcpsrvrev006` (same package, and 005's stale test docstring describes these four modules), but each is independently valid and each must remove only its own baseline lines.
- It edits `github_server.py`, so it must not share a commit with `mcpsrvrev001` (which rewrites `_enforce_posture_gate` in the same file, `github_server.py:399-417`) or `mcpsrvrev015` (its logger line at `:92`).

## Unresolved Questions
- Needs confirmation: whether the four routers are reserved for a planned per-domain HTTP surface (file / issues / repository / pull_requests endpoints). No manifest, ADR, or document requests such routes, and every github tool currently reaches the server through `/v1/call_tool` (`不明` intended end state).
- Needs confirmation: whether the HTTP 400 claim in `mcp_04_01:126` describes a real intended behavior that should be implemented instead of deleted - that is, whether domain argument errors should answer HTTP 400 rather than `is_error: true` (`不明`, and the answer changes this issue into an implementation issue).

## AI Implementation Instruction
Delete the four stub modules, the `_include_routers()` function and its call, and the four baseline lines; then rewrite only the router clause in `mcp_04_01:126` and the stale exclusion sentence in `test_github_server_endpoints.py:4-5`. Verify the github endpoint, auth, and exception-handler tests are unchanged.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174007
- **Related target files**: `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/github/github_server_file.py`, `scripts/mcp_servers/github/github_server_issues.py`, `scripts/mcp_servers/github/github_server_repository.py`, `scripts/mcp_servers/github/github_server_pull_requests.py`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, `tools/check_docstrings_baseline.txt`
