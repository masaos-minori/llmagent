# Remove the _FastAPIApp cast the ten MCP servers do not need

## Priority
Medium

## Summary
Every production MCP server calls `attach_auth_middleware(cast(_FastAPIApp, app), ...)` and imports `_FastAPIApp` to do it, although `app` is already a `FastAPI` instance that satisfies the protocol. The cast is a no-op: removing it leaves mypy clean. Delete the ten casts and the ten imports, and decide whether the protocol itself (and its verbatim duplicate `_ControlApp`) should stay.

## Background
The protocol (`scripts/mcp_servers/server.py:79-83`):

```python
class _FastAPIApp(Protocol):
    """Minimal FastAPI app interface for middleware attachment."""

    def middleware(self, middleware_type: str) -> Callable[[Callable], Callable]:
        """Attach a middleware function to the FastAPI application."""
        ...
```

Its only annotation use is the parameter of `attach_auth_middleware` (`scripts/mcp_servers/server.py:121-124`), and `server.py` deliberately avoids a module-level `fastapi` import: its top-level ASGI import is `from starlette.requests import Request` (`:27`), while `from fastapi import Request  # noqa: F401 - used in closure type annotations below` and `from fastapi.responses import JSONResponse` are function-local (`:149-150`).

The ten cast sites (`rg -n "cast\(_FastAPIApp" scripts/mcp_servers`):

| module | import line | cast call |
|---|---|---|
| `shell/shell_server.py` | `:58` | `:237` |
| `mdq/mdq_server.py` | `:67` | `:580` |
| `git/git_server.py` | `:79` | `:301` |
| `file/write_server.py` | `:59` | `:118` |
| `file/read_server.py` | `:44` | `:102` |
| `cicd/cicd_server.py` | `:238` (multi-line call, `:236-241`) | `:238` |
| `file/delete_server.py` | `:62` | `:120` |
| `web_search/web_search_server.py` | `:40` (multi-line call, `:120-124`) | `:122` |
| `github/github_server.py` | `:83` | `:182` |
| `rag_pipeline/rag_pipeline_server.py` | `:54` (multi-line call, `:138-141`) | `:140` |

Each of the ten also imports `_FastAPIApp` inside its `from mcp_servers.server import (...)` block, and each already has `from typing import Any, cast` at its top (`shell_server.py:20`, `mdq_server.py:20`, `git_server.py:26`, `github_server.py:40`, `write_server.py:17`, `read_server.py:16`, `rag_pipeline_server.py:19`, `delete_server.py:17`, `web_search_server.py:13`, `cicd_server.py:29`).

Verified: the cast is unnecessary. Two checks were run.

1. Structural check. A standalone probe reproducing the pattern (the same `_FastAPIApp` protocol, `def attach(app: _FastAPIApp) -> None:`, `app = FastAPI()`, `attach(app)`, no cast) type-checked with no assignment error from `uv run mypy`.
2. Real-file check. A copy of `scripts/mcp_servers/file/read_server.py` with `attach_auth_middleware(cast(_FastAPIApp, app), _cfg.auth_token)` changed to `attach_auth_middleware(app, _cfg.auth_token)` produced `Success: no issues found` from `uv run mypy scripts/mcp_servers/file/_probe_read_server.py`, and `uv run ruff check` reported exactly one finding for that file: `Remove unused import: mcp_servers.server._FastAPIApp`. That is the whole diff the change needs. (The probe file was a temporary copy and was deleted; it is not part of the tree.)

Tests already call the function without a cast, which is why the shim's absence is not noticed: `tests/mcp_servers/test_mcp_server_base.py:229`, `tests/mcp_servers/test_call_state_api.py:67`, and `tests/agent/test_http_lifecycle_health_check.py:298` all pass a plain `FastAPI()` app, and tests are outside the `uv run mypy scripts` scope.

The sibling protocol is an exact duplicate. `scripts/mcp_servers/control_api.py:134-143` declares:

```python
class _ControlApp(Protocol):
    """Minimal app surface the control middleware needs.

    Mirrors `server._FastAPIApp` rather than importing it: the control module must
    not depend on `server.py` (row 09), and the protocol keeps the graph acyclic.
    """

    def middleware(self, middleware_type: str) -> Callable[[Callable], Callable]:
```

with the same single method and the same docstring line as `_FastAPIApp`. `server.py` imports `control_api` function-locally (`:216`, `:432`, `:460`) and passes its own `_FastAPIApp`-typed `app` to `attach_control_api(app)` at `:218` with no cast, so protocol-to-protocol assignment already works unaided. `attach_control_api` has no cast at any of its call sites.
(Explicit in code, Confidence: High; the two probe results are reproducible from the commands quoted above.)

## Problem
Ten modules import a private protocol and wrap an already-typed value in `cast()` for one call each. The cast is not decorative - it silences the one check that would catch the drift it is protecting against. `cast(_FastAPIApp, app)` accepts any object at that argument position, so if a server ever passes something that is not an app, or if FastAPI's `middleware()` signature changes so the protocol no longer describes it, mypy stays silent at all ten sites and the failure appears at runtime inside middleware registration.

The protocol is also a hand-copied signature with no guard. `_FastAPIApp.middleware` returns `Callable[[Callable], Callable]`, which does not describe what `attach_auth_middleware` actually does with it: the two real decorators at `server.py:165-166` and `:201-202` are `@app.middleware("http")` over `async def _idempotency_key_middleware(request, call_next)` and `async def _auth_middleware(request, call_next)`, each carrying `# noqa: ANN001,ANN202 - FastAPI middleware protocol`. So the protocol is loose enough that the code needs two suppressions to use it, and nothing - no test, no contract - verifies the copied signature against FastAPI. `.importlinter` does not help here either: its contracts are cross-package forbids (`rg -n "mcp_servers" .importlinter` lists only `mcp_servers-no-agent` and the four "must not import from mcp_servers" contracts), so nothing checks the intra-package claim in `_ControlApp`'s docstring that importing `server._FastAPIApp` would create a cycle.

Finally, the duplicate protocol compounds the maintenance cost: the same signature now lives in two files, and a fix to it (for example matching FastAPI's real decorator type and dropping the two `noqa`s) must be applied twice, in modules that cannot import each other.

## Reason for Change
The batch is consolidating places where one concept has several owners and where a type-level workaround stands in for a checked contract. The probe evidence makes this the cheapest item in the batch to justify: the shim can be deleted with no other code change, no behavior change, and no new suppression, and the deletion removes 20 lines of ceremony across ten modules plus the silent-cast failure mode. The duplicate-protocol question is recorded here rather than in a separate issue because the same signature is the thing being reviewed and the cycle claim is the only argument for keeping two copies.

## Implementation Intent
Path A (recommended, verified): delete the ten `cast(_FastAPIApp, app)` wrappers so each site reads `attach_auth_middleware(app, ...)`, and delete `_FastAPIApp` from the ten server import blocks. Keep `_FastAPIApp` in `server.py` as the parameter type at `:122`. This is exactly the shape the probe verified.

Path B (larger, needs an owner decision): additionally delete `_FastAPIApp` and type the parameter as `app: FastAPI` with a module-level `from fastapi import FastAPI` in `server.py`. Precedent exists in the same package: `github/exception_handlers.py:27` and `cicd/exception_handlers.py:64` both take `app: FastAPI`. This removes the hand-copied signature and would let the two `# noqa: ANN001,ANN202` suppressions at `server.py:166` and `:202` be re-tested for removal, but it changes `server.py`'s deliberate "no module-level fastapi import" shape and pulls `fastapi` into every importer of `server.py` at import time.

Record which path was taken. Do not mix the two in one commit.

## Target Files or Areas
- `scripts/mcp_servers/server.py` (`:79-83` protocol, `:121-124` signature)
- `scripts/mcp_servers/shell/shell_server.py` (`:58`, `:237`)
- `scripts/mcp_servers/mdq/mdq_server.py` (`:67`, `:580`)
- `scripts/mcp_servers/git/git_server.py` (`:79`, `:301`)
- `scripts/mcp_servers/file/read_server.py` (`:44`, `:102`)
- `scripts/mcp_servers/file/write_server.py` (`:59`, `:118`)
- `scripts/mcp_servers/file/delete_server.py` (`:62`, `:120`)
- `scripts/mcp_servers/cicd/cicd_server.py` (`:238` region)
- `scripts/mcp_servers/web_search/web_search_server.py` (`:40`, `:122`)
- `scripts/mcp_servers/github/github_server.py` (`:83`, `:182`)
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` (`:54`, `:140`)
- `scripts/mcp_servers/control_api.py` (`:134-143`, only if the duplicate-protocol decision is taken here)

## Required Changes
- No `cast(_FastAPIApp` occurrence remains anywhere in `scripts/`.
- `_FastAPIApp` is imported only where it is used (Path A: `server.py` only; Path B: nowhere, and the name does not exist).
- Every `attach_auth_middleware` call site in `scripts/mcp_servers` passes the app directly.

## Constraints
- Keep `from typing import Any, cast` in all ten server modules: each has additional `cast(` uses that remain (`rg -c "cast\("` per module: `shell_server.py` 2, `mdq_server.py` 2, `git_server.py` 5, `github_server.py` 2, `rag_pipeline_server.py` 2, `write_server.py` 3, `read_server.py` 2, `delete_server.py` 3, `web_search_server.py` 2, `cicd_server.py` 2), so removing one cast never empties the `cast` import.
- Do not reorder middleware registration. `server.py:160-164` records that the idempotency boundary is registered before auth so auth runs outermost, and `attach_control_api` is called at `:218` for that same ordering reason; the change must not move any call.
- Do not delete `attach_auth_middleware`'s fail-closed behavior or its `ALL_SIDE_EFFECTING_TOOLS` guard (`server.py:138-146`): `tests/mcp_servers/test_mcp_server_base.py:303-313` asserts no accept-all opt-out exists.
- Path B only: confirm `uv run python tools/check_docstrings.py` and the module-size gate stay green after adding a top-level import (`server.py` has a baseline entry at `tools/check_docstrings_baseline.txt:190	missing separator`, which must not change), and re-run `uv run ruff check scripts` to see whether the two `# noqa: ANN001,ANN202` suppressions at `:166` and `:202` become removable - removing a suppression requires no justification note, adding one does (`rules/toolchain.md`).
- Do not touch `attach_control_api`'s signature while `_ControlApp` exists: `server.py:218` relies on protocol-to-protocol structural compatibility, which the probe pattern already shows works without a cast.
- Behavior is unchanged: `attach_auth_middleware` does not inspect the app's type at runtime, so no runtime path is affected.

## Acceptance Criteria
- `rg -n "cast\(_FastAPIApp" scripts tests` reports no match.
- `rg -n "_FastAPIApp" scripts` reports, after Path A, only `server.py` (the protocol and its use at `:122`); after Path B, no match.
- `uv run mypy scripts` reports `Success: no issues found`, and `uv run ruff check scripts` reports no unused-import finding in the ten server modules.
- `uv run python tools/check_module_size.py` reports ALL OK (each of the ten modules shrinks).

## Testing Expectations
- `uv run pytest tests/mcp_servers/test_mcp_server_base.py` first (it is the auth-middleware contract), then `uv run pytest tests/mcp_servers/test_call_state_api.py` (auth plus control-API ordering), then `uv run pytest tests/agent/test_http_lifecycle_health_check.py` (a cross-package consumer of `attach_auth_middleware`).
- `uv run pytest tests/mcp_servers -k "auth or middleware or posture"` and then the full `uv run pytest tests/mcp_servers`, then full `uv run pytest`.
- Static gates: `uv run ruff check scripts`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports` (must stay 10 kept / 0 broken - Path A removes no import edge, Path B adds a `fastapi` edge which import-linter does not constrain).
- No new test is needed: no behavior changes.

## Documentation Impact
No document names `_FastAPIApp` (`rg -n "_FastAPIApp" docs registry` returns no match), so no prose change is expected. `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` documents the auth middleware's behavior, not its parameter typing, and is not expected to change. Run the `rules/tool-gates.md` doc gates only if a document is actually edited.

## Out of Scope
- The auth semantics of `attach_auth_middleware` and its fail-closed empty-token rule (`docs/10_adr/adr_02_03_017_mcp-authentication.md`).
- The middleware registration order and the idempotency-key boundary (`REQ-004`, `server.py:160-164`).
- Re-typing the two `@app.middleware("http")` closures or removing their `noqa` suppressions, except as a follow-on measurement under Path B.
- Consolidating `_ControlApp` and `_FastAPIApp` into one protocol in a leaf module: that requires a decision about the `control_api` must-not-import-`server` rule ("row 09"), which this issue records as a question rather than answers.
- The posture-gate getattr in the same file (`issues/20261214-174001_mcpsrvrev001_consolidate-posture-gate-bodies.md`).

## Dependencies
- Independent of other `mcpsrvrev` items, but it edits all ten server modules, so it must not share a commit with `mcpsrvrev001` (rewrites `_enforce_posture_gate` in the same ten modules) or `mcpsrvrev015` (their logger lines). Ordering those three as separate commits keeps an auth-regression, a posture-gate regression, and a logging change individually bisectable.
- `mcpsrvrev009` edits three of these modules' handler blocks; keep them in separate commits.

## Unresolved Questions
- Needs confirmation: whether `server.py` is meant to avoid a module-level `fastapi` import as a design rule. The function-local `from fastapi import Request  # noqa: F401` at `:149` suggests it is deliberate, but `github/exception_handlers.py:12` and `cicd/exception_handlers.py:14` already import `FastAPI` at module level inside the same package (`不明` which is intended; it decides Path A versus Path B).
- Needs confirmation: whether `_FastAPIApp` exists to allow a non-FastAPI app (a plain ASGI app or a test double) to reach `attach_auth_middleware`. No call site in `scripts/` or `tests/` passes anything other than `FastAPI()` (`不明` whether such a consumer is planned; if none is planned, Path B is the honest shape).
- Needs confirmation: whether the `_ControlApp` / `_FastAPIApp` duplication should be resolved by moving the protocol to a leaf module both can import, or kept because `control_api` must not import `server.py`. The stated reason is a cycle (`control_api.py:137-138`), and `server.py:216` confirms `server.py` imports `control_api` (`不明` intended resolution; `.importlinter` does not cover this intra-package edge).

## AI Implementation Instruction
Apply Path A first: delete the ten `cast(_FastAPIApp, ...)` wrappers and the ten `_FastAPIApp` imports, then run mypy, ruff, the auth tests, and lint-imports. Do not touch the protocol, the middleware order, or `_ControlApp` in that commit. Report the Path A result before proposing Path B.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174011
- **Related target files**: `scripts/mcp_servers/server.py`, `scripts/mcp_servers/control_api.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/web_search/web_search_server.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
