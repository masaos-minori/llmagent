## Goal
- Delete the no-op `cast(_FastAPIApp, app)` wrapper at all ten production MCP server call sites of `attach_auth_middleware` and delete the `_FastAPIApp` import line from those ten modules' `from mcp_servers.server import (...)` blocks (Path A), keeping the `_FastAPIApp` protocol in `server.py` as the parameter type, `_ControlApp` untouched, and behavior byte-identical; verify with mypy, ruff, the auth tests, and lint-imports, and record that Path B was not taken.

## Priority
Medium

## Scope
- **In-Scope**: in each of the ten server modules (`shell/shell_server.py`, `mdq/mdq_server.py`, `git/git_server.py`, `file/read_server.py`, `file/write_server.py`, `file/delete_server.py`, `cicd/cicd_server.py`, `web_search/web_search_server.py`, `github/github_server.py`, `rag_pipeline/rag_pipeline_server.py`): delete the single `_FastAPIApp,` line inside its `from mcp_servers.server import (...)` block (HEAD `shell:58`, `mdq:67`, `git:79`, `read:44`, `write:59`, `delete:62`, `cicd:86`, `web_search:40`, `github:83`, `rag_pipeline:54`) and unwrap the cast at its `attach_auth_middleware` call (`shell:237`, `mdq:580`, `git:301`, `read:102`, `write:118`, `delete:120`, `cicd:238`, `web_search:122`, `github:182`, `rag_pipeline:140` — four sites are multi-line calls where only the `cast(_FastAPIApp, app),` line becomes `app,`). One commit, Path A exactly as the Issue's probe verified.
- **Out-of-Scope**: Path B (deleting `_FastAPIApp`, typing the parameter `app: FastAPI` with a module-level import in `server.py`, and re-testing the two `# noqa: ANN001,ANN202` suppressions at `server.py:166`/`:202`) — needs the owner decision recorded in the Issue's Unresolved Questions; the Issue's AI Implementation Instruction mandates reporting the Path A result before proposing Path B. `_FastAPIApp` itself (`server.py:79-83`) and `attach_auth_middleware`'s signature (`:121-124`) stay byte-identical. `_ControlApp` (`control_api.py:134-143`) and `attach_control_api` (`:146`, called cast-free at `server.py:218`) untouched. Middleware registration order (`server.py:160-164` REQ-004 comment, `:218`), the fail-closed empty-token behavior and `ALL_SIDE_EFFECTING_TOOLS` guard (`:138-146`), the `from typing import Any, cast` lines (each module keeps at least one remaining `cast(` use), the posture-gate getattr (`server.py:378`, Frozen Plan `mcpsrvrev001`), and consolidating the duplicate protocol into a leaf module (Issue Out of Scope).
- **Dependencies**: independent of other `mcpsrvrev` items, but it touches all ten server modules, so per the Issue it must not share a commit with `mcpsrvrev001` (posture gates in the same ten modules), `mcpsrvrev009` (file-server handler blocks), `mcpsrvrev015` (their logger lines), or `mcpsrvrev004` (`shell:55-57`/`mdq:64-66`/`github:80-82`/`cicd:84+`/`rag:51+`/`read:41+`/`write:56+`/`delete:59+` — 004 drops `ToolArgs` from the same `from mcp_servers.server import (...)` blocks in eight of these ten modules; different lines of the same block). Memo1 order lands 001 -> 004 -> 009 before 011; 011 re-derives every anchor by token (`_FastAPIApp,` inside the `from mcp_servers.server import (` block; `attach_auth_middleware(cast(_FastAPIApp, app)` or `cast(_FastAPIApp, app),` at the call site) from the post-previous-commit file state — all those anchors are unique strings per module.

## Background
- All Issue claims verified at HEAD `377f13fd7` with four anchor corrections. `server.py`: `_FastAPIApp` Protocol at `:79-83` with the quoted single `middleware` method verbatim; its only annotation use is `attach_auth_middleware(app: _FastAPIApp, token: str)` at `:121-124`; top-level ASGI import is `from starlette.requests import Request` at `:27`; `from fastapi import Request  # noqa: F401 — used in closure type annotations below` and `from fastapi.responses import JSONResponse` are function-local at `:149-150`; the fail-closed `ALL_SIDE_EFFECTING_TOOLS` guard (raise `RuntimeError` on a non-set/empty constant) sits at `:138-146`; the REQ-004 middleware-order comment is at `:160-164`; the two `@app.middleware("http")` closures carrying `# noqa: ANN001,ANN202` are at `:165-166` and `:201-202`; `attach_control_api(app)` (no cast) at `:218` under a function-local import at `:216`.
- Cast sites verified verbatim (the Issue's table minus corrections): single-line calls at `shell:237`, `mdq:580`, `github:182`, `read:102`, `write:118`, `delete:120` (all exactly `attach_auth_middleware(cast(_FastAPIApp, app), _cfg.auth_token)`); multi-line calls at `git:300-303`, `rag_pipeline:138-141`, `web_search:120-124`, `cicd:236-240` where the cast sits alone on its own line before a `require_auth_token(...)` argument. Import lines verified: `shell:58`, `mdq:67`, `git:79`, `read:44`, `write:59`, `delete:62`, `web_search:40`, `github:83`, `rag_pipeline:54`, and `cicd:86` (correction 1: the Issue's table lists cicd's import as "`:238` (multi-line call, `:236-241`)" — `:238` is the cast line; the `_FastAPIApp,` import is at `:86`). `from typing import Any, cast` verified at exactly the ten cited lines (`shell:20`, `mdq:20`, `git:26`, `github:40`, `write:17`, `read:16`, `rag_pipeline:19`, `delete:17`, `web_search:13`, `cicd:29`), and the per-module `cast(` counts verified at exactly the Issue's numbers (`shell` 2, `mdq` 2, `git` 5, `github` 2, `rag_pipeline` 2, `write` 3, `read` 2, `delete` 3, `web_search` 2, `cicd` 2) — removing one leaves at least one live `cast(` in every module, so the Constraint holds.
- Tests already call the function cast-free: `test_mcp_server_base.py:229` (41 collected), `test_call_state_api.py:67` attach plus `:69` `control_api.attach_control_api(app)` (23 collected), `tests/agent/test_http_lifecycle_health_check.py:299` (correction 2: the Issue cites `:298`; 30 collected). `test_mcp_server_base.py:303-313` verified: it asserts 401 on both with/without-token requests and scans `server.py`'s source for `"accept_all"` absence — untouched by this Plan.
- `_ControlApp` verified verbatim at `control_api.py:134-143` (same single method, same docstring line, "row 09" cycle rationale at `:137-138`); `attach_control_api(app: _ControlApp)` at `:146`; its only scripts call site (`server.py:218`) already relies on structural protocol compatibility with no cast — the exact mechanism Path A bets on for `FastAPI` -> `_FastAPIApp`.
- Docs verified: `rg -n "_FastAPIApp" docs registry` returns no match. `.importlinter` (correction 3): it defines 10 contracts, several naming `mcp_servers` (`shared/db/rag/eventbus/audit_store must not import ... mcp_servers`, `mcp_servers must not import from agent`, the config-models contract, the `mdq`<->`rag_pipeline` pair, `agent must not import from mcp_servers.mdq`) — the Issue's "only ... four" list is understated, but its substantive claim holds: no contract covers the `control_api` <-> `server` intra-package edge; `PYTHONPATH=scripts uv run lint-imports` at HEAD reports "Contracts: 10 kept, 0 broken".
- Baseline verified: `tools/check_docstrings_baseline.txt:187` is `mcp_servers/server.py	missing separator` (correction 4: the Issue cites `:190`; the constraint applies only to Path B anyway — Path A edits no module's docstring, so no baseline row changes at all; execution-time position note: plans 005/006/007 delete six rows above `:187` — `:147`, `:156`, `:157-160` — so the row sits at `:181` by 011's execution).

## Problem
- Ten modules import a private protocol and wrap an already-typed `FastAPI` app in `cast()` for one call each. `cast(_FastAPIApp, app)` accepts any object at that argument position, so the one mypy check that would catch a wrong argument or a drifted `middleware()` signature is silenced at all ten sites; a failure would surface only at runtime inside middleware registration. The protocol is a hand-copied signature with no contract guarding it: `Callable[[Callable], Callable]` is loose enough that `server.py` itself needs two `# noqa: ANN001,ANN202` suppressions (`:166`, `:202`) to use it, and the duplicate `_ControlApp` copies the same unguarded signature into a second file that cannot import the first.
- The shim is measurably unnecessary: the Issue's two probes (standalone protocol pattern; a `read_server.py` copy with the cast removed — `Success: no issues found` from mypy, ruff flagging exactly the newly-unused `_FastAPIApp` import) plus `server.py:218`'s existing cast-free protocol-to-protocol call and the three cast-free test call sites all show the type-checker accepts plain `app` today.

## Reason for Change
- The batch consolidates places where a type-level workaround stands in for a checked contract (mcpsrvrev009 removed cross-module private-name imports; mcpsrvrev010 replaces private-name getattrs with an accessor). This is the batch's cheapest deletion: 20 lines of ceremony across ten modules, no behavior change, no new suppression, and it restores the static check the cast currently suppresses on the auth path — the same auth path whose fail-closed behavior the test suite pins at `test_mcp_server_base.py:303-313`.

## Implementation Intent
- Implement Path A exactly as the Issue's Implementation Intent and AI Implementation Instruction state: unwrap the ten casts (`attach_auth_middleware(app, ...)`, multi-line sites keep their line structure with `app,` alone), delete the ten `_FastAPIApp,` import lines, and change nothing else in that commit — not the protocol, not `attach_auth_middleware`'s signature or behavior, not `_ControlApp`, not middleware order. Report the Path A result (mypy/ruff/tests/lint-imports output) before any Path B proposal; Path B is an owner decision the Plan records in Unknowns and does not execute.

## Requirements
- `REQ-001`: no `cast(_FastAPIApp` occurrence remains anywhere in `scripts/` or `tests/`; every `attach_auth_middleware` call site in `scripts/mcp_servers` passes `app` directly, keeping each site's other arguments (`_cfg.auth_token` or the `require_auth_token(...)` call) byte-identical (Issue Required Changes bullets 1, 3).
- `REQ-002`: `_FastAPIApp` remains defined in `server.py` (`:79-83`, byte-identical) and is used only there (as the `:122` parameter annotation); after the change `rg -n "_FastAPIApp" scripts` matches `server.py` only (Issue Required Changes bullet 2 Path A, Acceptance bullet 2).
- `REQ-003`: each of the ten modules' `from typing import Any, cast` line survives (verified: every module retains at least one other `cast(` use after the deletion) and no other import in any module changes (Issue Constraints bullet 1).
- `REQ-004`: behavior and ordering byte-identical: middleware registration order (`server.py:160-164`, `:218`), `attach_auth_middleware`'s fail-closed empty-token behavior and `ALL_SIDE_EFFECTING_TOOLS` guard (`:138-146`), `_ControlApp`, `attach_control_api`, and all four multi-line call shapes are untouched (Issue Constraints bullets 2, 3, 5, 6).
- `REQ-005`: static gates pass with zero new suppressions: `uv run mypy scripts` reports `Success: no issues found`, `uv run ruff check scripts` reports no unused-import finding in the ten modules, `uv run python tools/check_module_size.py` ALL OK (each module shrinks), `PYTHONPATH=scripts uv run lint-imports` stays 10 kept / 0 broken (Issue Acceptance bullets 3-4, Testing Expectations bullet 3).
- `REQ-006`: no docs or baseline churn: no document is edited (none names `_FastAPIApp`), `tools/check_docstrings_baseline.txt` diff is empty, and no test file changes (Issue Testing Expectations bullet 4 "No new test is needed", Documentation Impact).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/shell/shell_server.py` | Modify: delete `_FastAPIApp,` import line; unwrap cast | Remove no-op cast ceremony | REQ-001, REQ-002, REQ-003 | `:58`, `:237` verified verbatim | `test_mcp_server_base.py`, `tests/mcp_servers/shell` | Verified |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify: delete import line; unwrap cast | Same | REQ-001, REQ-002, REQ-003 | `:67`, `:580` verified verbatim | `test_mcp_server_base.py`, `tests/mcp_servers/mdq` | Verified |
| `scripts/mcp_servers/git/git_server.py` | Modify: delete import line; unwrap multi-line-call cast | Same | REQ-001, REQ-002, REQ-003 | `:79`, `:300-303` verified | `test_mcp_server_base.py`, `tests/mcp_servers/git` | Verified |
| `scripts/mcp_servers/file/read_server.py` | Modify: delete import line; unwrap cast | Same | REQ-001, REQ-002, REQ-003 | `:44`, `:102` verified verbatim | `test_mcp_server_base.py`, `tests/mcp_servers/file` | Verified |
| `scripts/mcp_servers/file/write_server.py` | Modify: delete import line; unwrap cast | Same | REQ-001, REQ-002, REQ-003 | `:59`, `:118` verified verbatim | `test_mcp_server_base.py`, `tests/mcp_servers/file` | Verified |
| `scripts/mcp_servers/file/delete_server.py` | Modify: delete import line; unwrap cast | Same | REQ-001, REQ-002, REQ-003 | `:62`, `:120` verified verbatim | `test_mcp_server_base.py`, `tests/mcp_servers/file` | Verified |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify: delete import line (`:86`); unwrap multi-line-call cast | Same; Issue's import anchor corrected to `:86` | REQ-001, REQ-002, REQ-003 | `:86`, `:236-240` verified | `test_mcp_server_base.py`, `tests/mcp_servers/cicd` | Verified |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify: delete import line; unwrap multi-line-call cast | Same | REQ-001, REQ-002, REQ-003 | `:40`, `:120-124` verified | `test_mcp_server_base.py`, `tests/mcp_servers/web_search` | Verified |
| `scripts/mcp_servers/github/github_server.py` | Modify: delete import line; unwrap cast | Same | REQ-001, REQ-002, REQ-003 | `:83`, `:182` verified verbatim | `test_mcp_server_base.py`, `tests/mcp_servers/github` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify: delete import line; unwrap multi-line-call cast | Same | REQ-001, REQ-002, REQ-003 | `:54`, `:138-141` verified | `test_mcp_server_base.py`, `tests/mcp_servers/rag_pipeline` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/server.py` | `:79-83` protocol and `:121-124` signature stay byte-identical (Path A); `:27`/`:149-150` import shape, `:138-146` guard, `:160-164` order, `:218` cast-free protocol call are the constraints | REQ-002, REQ-004 |
| `scripts/mcp_servers/control_api.py` | `:134-143` `_ControlApp` (untouched); `:146` signature — the Constraint forbids touching it while the duplicate exists | REQ-004, Out-of-Scope |
| `tests/mcp_servers/test_mcp_server_base.py` | auth-middleware contract: `:229` cast-free call, `:303-313` fail-closed + accept-all-absence assertions | REQ-004, REQ-006 |
| `tests/mcp_servers/test_call_state_api.py` | `:67`/`:69` cast-free attach + control-API ordering | REQ-004 |
| `tests/agent/test_http_lifecycle_health_check.py` | `:299` cross-package cast-free consumer | REQ-001 |
| `.importlinter` | 10 contracts, none covering `control_api`<->`server`; must stay 10 kept / 0 broken | REQ-005 |
| `tools/check_docstrings_baseline.txt` | row `:187` (`server.py` — Path A does not edit it); Path A changes no baseline row | REQ-006 |
| `docs/10_adr/adr_02_03_017_mcp-authentication.md` | auth semantics named in Out of Scope; unchanged | Out-of-Scope |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-002): `rg -n "cast\(_FastAPIApp" scripts tests` empty; `rg -n "attach_auth_middleware(" scripts/mcp_servers` shows ten sites passing `app` (or `app,`) with unchanged remaining arguments; `rg -n "_FastAPIApp" scripts` reports matches only in `server.py` (`:79` class line and `:122` annotation).
- AC-2 (REQ-003): `rg -n "from typing import Any, cast" scripts/mcp_servers --glob "*_server.py"` still reports ten lines, and `rg -c "cast\("` per module reports the HEAD count minus exactly one (>= 1 each).
- AC-3 (REQ-004): `git diff` contains only the ten import-line deletions and ten cast-unwrap edits; `server.py` and `control_api.py` diffs empty; `uv run pytest tests/mcp_servers/test_mcp_server_base.py` (41), `uv run pytest tests/mcp_servers/test_call_state_api.py` (23), `uv run pytest tests/agent/test_http_lifecycle_health_check.py` (30) pass unchanged.
- AC-4 (REQ-005): `uv run mypy scripts` -> `Success: no issues found`; `uv run ruff check scripts` clean; `uv run python tools/check_module_size.py` ALL OK; `PYTHONPATH=scripts uv run lint-imports` -> "Contracts: 10 kept, 0 broken".
- AC-5 (REQ-006): `git diff --stat` lists exactly the ten Scope files; `git diff tools/check_docstrings_baseline.txt docs` empty; `uv run pytest tests/mcp_servers` and the full marker-filtered suite pass at their execution-time baselines.

## Tests
- No test added, removed, or edited: no behavior changes (Issue Testing Expectations bullet 4). Run order per the Issue: `uv run pytest tests/mcp_servers/test_mcp_server_base.py` (41), `tests/mcp_servers/test_call_state_api.py` (23), `tests/agent/test_http_lifecycle_health_check.py` (30), then `uv run pytest tests/mcp_servers -k "auth or middleware or posture"` (461 collected at HEAD), then `uv run pytest tests/mcp_servers`, then the full marker-filtered suite.

## Documentation Impact
No document edited: `rg -n "_FastAPIApp" docs registry` returns no match (re-verified at HEAD), and `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` documents the auth middleware's behavior, not its parameter typing. No doc gates beyond the standard validation-gate run.

## Assumptions
- Owner-confirmation items proceeded with the recommended option, recorded for override: (1) Issue Question 1 (is the no-module-level-`fastapi`-import shape a design rule — Path A vs Path B): proceed with Path A, the Issue's own recommended and verified path, and the path its AI Implementation Instruction mandates applying first; Path B remains a recorded question, not this Plan's work. (2) Issue Question 2 (is a non-FastAPI app intended to reach `attach_auth_middleware`): moot under Path A — the protocol stays as the parameter type, so any structural app remains acceptable; recorded because a future Path B decision hinges on it. (3) Issue Question 3 (resolve the `_ControlApp`/`_FastAPIApp` duplication via a leaf module or keep both): no action (Issue Out of Scope); Path A leaves both protocols byte-identical, and the duplication cost is now bounded because the casts that made them load-bearing are gone.
- Verification corrections recorded against the Issue: cicd `_FastAPIApp` import is at `cicd_server.py:86` (the Issue's table conflates it with the `:238` cast line); the `test_http_lifecycle_health_check.py` call is at `:299` (Issue cites `:298`); the baseline `server.py` row is `check_docstrings_baseline.txt:187` (Issue cites `:190`; the cited constraint is Path-B-only anyway); the `.importlinter` contract census is broader than "only mcp_servers-no-agent and four" (10 contracts, several naming `mcp_servers`), but no contract covers the `control_api`<->`server` edge as claimed, and lint-imports reports 10 kept / 0 broken at HEAD. All substantive claims (ten cast/import sites and their `typing` lines and cast counts, cast-free test call sites, `_ControlApp` verbatim, `:218` cast-free protocol call, docs silence, probe reproducibility) re-verified and hold.
- Step 8b overlap judgment (see post-freeze scan record in Design): the ten server modules are shared with Frozen Plan `mcpsrvrev001` (gate bodies + `SecurityCheckStatus` imports — disjoint lines), eight with `mcpsrvrev004` (drops `ToolArgs` from the same `from mcp_servers.server import` blocks — same block, different token lines), the three file servers with `mcpsrvrev009` (common-import block + `add_exception_handler` lines adjacent to but not on the attach line), and `github_server.py` with `mcpsrvrev007` (whose existing forward-exclusion note already anticipates 011 at `:182`). All compatible: separate commits, memo1 order (001 -> 004 -> ... -> 007 -> 009 -> 011), token-based re-derivation. `mcpsrvrev015` (log paths in the same ten modules) is a recorded forward exclusion, not yet frozen. Later judgment (2026-12-17, after `mcpsrvrev015` froze): `plans/20261217-091541_mcpsrvrev015_centralize-server-log-paths.md` confirms the exclusion — it edits only each module's `from shared.logger import Logger` line (extending it with `server_log_path`), the module-level `logger = Logger(...)` line, the `SERVER_NAME` constant inserted immediately above it, and the `server_name = ...` class attribute; none of these is a cast wrapper or an `_FastAPIApp,` import line, so all ten of this Plan's unwrap pairs stay disjoint; no contradiction; 011 lands first (memo1 order), separate commits, and 015 re-derives its anchors by token from the post-011 file state. Later judgment (2026-12-17, after `mcpsrvrev017` froze): `plans/20261217-100327_mcpsrvrev017_drop-cicd-aggregation-shim.md` also targets `cicd/cicd_server.py` — only the `:60` aggregator import line and the `cicd_service_init` insertion between the `cicd_service_guards` block and `cicd_tools`, regions neither this Plan's `:86` `_FastAPIApp,` line nor its `:236-240` cast unwrap reaches; no contradiction; 011 lands first (memo1 order), separate commits, and 017 re-derives its anchors by token from the post-previous-commit file state.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether `server.py` is meant to avoid a module-level `fastapi` import as a design rule (Path A vs Path B; Issue Question 1) | No maintainer statement; `github/exception_handlers.py` and `cicd/exception_handlers.py` already import `FastAPI` at module level in the same package | Proceed with Path A; after the Path A commit lands and reports green, present Path B (typed `app: FastAPI`, `noqa` re-test) for owner decision as a separate item | False |
| UNK-02 | Whether a non-FastAPI app (test double, plain ASGI) is a planned consumer of `attach_auth_middleware` (Issue Question 2) | No maintainer statement; every call site in `scripts/` and `tests/` passes `FastAPI()` | Moot under Path A (protocol retained); a future Path B decision needs the answer | False |
| UNK-03 | Whether `_ControlApp`/`_FastAPIApp` should merge into a leaf-module protocol, and whether the "row 09" no-import rule behind the duplication is enforced anywhere (`control_api.py:137-138`; `.importlinter` does not cover the edge) | No maintainer statement; the rule's source ("row 09") is not machine-checked | No action (Issue Out of Scope); if a future item consolidates them, it must resolve the cycle rule first | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/shell/shell_server.py` | Modify | tool-computed | 9 | High (95% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify | tool-computed | 6 | High (95% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/git/git_server.py` | Modify | tool-computed | 10 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/read_server.py` | Modify | tool-computed | 1 | High (95% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/write_server.py` | Modify | tool-computed | 4 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_server.py` | Modify | tool-computed | 5 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify | tool-computed | 6 | High (94% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify | tool-computed | 6 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_server.py` | Modify | tool-computed | 7 | High (95% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify | tool-computed | 6 | High (96% single author) | not applicable (rsynced) |

## Design

This task is classified as **Path A** (small task): ten modules, two deleted lines each, zero logic change, zero test change, zero doc change — the Issue's two probes already verified the end state type-checks clean. Path B machinery (owner decision, module-level `fastapi` import, `noqa` re-testing) is deliberately deferred per the Issue's own instruction to report the Path A result first.

Key design decisions:
1. **Path A only** (Issue Implementation Intent): the protocol stays as the parameter type, so the change is pure import-list and call-expression cleanup; mypy does the verification (its structural typing accepts `FastAPI` at the `_FastAPIApp` parameter — already proven in production by `server.py:218`'s cast-free protocol-to-protocol call and by the three cast-free test sites).
2. **Multi-line call sites keep their shape**: at `git`/`rag_pipeline`/`web_search`/`cicd`, only the lone `cast(_FastAPIApp, app),` line becomes `app,`; the `attach_auth_middleware(` / `require_auth_token(...)` lines are byte-identical, so diffs stay two-line-per-module and bisectable.
3. **Commit isolation**: one commit touching exactly the ten modules, separate from 001/004/009/015 per the Issue's Dependencies bullets — an auth-typing regression must not mix with posture-gate, import-re-pointing, handler-wiring, or logging changes.
4. **Path B kept as a reported question, not work**: the `github`/`cicd` exception-handler precedent for `app: FastAPI` is recorded in Assumptions/UNK-01; the Plan implements no part of it, and the Issue forbids mixing the paths in one commit.

Historical analysis: `_FastAPIApp` was introduced so `server.py` could type the middleware parameter without importing `fastapi` at module level (its ASGI surface is `starlette.requests.Request` at `:27`; fastapi imports are function-local); `_ControlApp` mirrors it to keep `control_api` off `server.py`. The casts were belt-and-braces added when servers passed their locally-built `app` — the probes show they stopped being necessary the moment FastAPI's `middleware()` matched the protocol shape. Churn/bus-factor values are tool-computed in the Affected areas table.

Validation quality analysis: no coverage is removed; the auth contract stays pinned by `test_mcp_server_base.py` (41 tests, including the accept-all-absence source scan) and the ordering tests in `test_call_state_api.py`. Mutation direction: the change *adds* static checking — a future call-site mistake (wrong object, renamed app variable) that the cast would have hidden becomes a mypy error at that site. The deletion itself is guarded by mypy (unused-import check would catch a missed import removal; assignment errors would catch an over-deletion).

Operational dependency inspection: `deploy/deploy.sh` rsyncs `scripts/`; all ten MCP server services and the agent must be restarted after deploy to load the updated modules. `/health` output, auth behavior, middleware order, and the control API are byte-identical; no config key, DB, manifest, or contract-format change; no user-visible change.

Persisted schema check: N/A. No table, index, or stored-format change.

## Implementation steps
1. **Phase 1: Path A deletion commit (one commit, ten files)**
   - [ ] In each of the ten server modules: delete the `_FastAPIApp,` line from the `from mcp_servers.server import (` block and replace the `cast(_FastAPIApp, app)` argument with `app` (single-line sites: `attach_auth_middleware(cast(_FastAPIApp, app), <arg>)` -> `attach_auth_middleware(app, <arg>)`; multi-line sites: `    cast(_FastAPIApp, app),` -> `    app,`). Run `rg -n "cast\(_FastAPIApp" scripts tests` (empty), `rg -n "_FastAPIApp" scripts` (server.py only), `uv run mypy scripts` (Success), `uv run ruff check scripts` (clean), `uv run python tools/check_module_size.py` (ALL OK), and the Issue's test order: `test_mcp_server_base.py` (41), `test_call_state_api.py` (23), `test_http_lifecycle_health_check.py` (30), `tests/mcp_servers -k "auth or middleware or posture"` (461). (REQ-001 to REQ-005)
2. **Phase 2: regression suite, gate run, Path A report**
   - [ ] Run `uv run pytest tests/mcp_servers` and the full marker-filtered suite at execution-time baselines, `PYTHONPATH=scripts uv run lint-imports` (10 kept / 0 broken), AC-2/AC-5 statics (`git diff --stat` = exactly ten files; baseline/docs diffs empty), then `uv run python tools/run_validation_gates.py --full`. Report the Path A result and the UNK-01 Path B question for owner decision; do not implement Path B. (REQ-004, REQ-005, REQ-006)

### Release units
**Unit**: ten server modules | **Phases**: 1 | **Reason**: import removal and cast unwrap in the same module must land together — deleting only the import leaves an undefined name, unwrapping only the cast leaves an unused import (ruff finding); the whole Path A shape is one atomic compile-clean change. Separate commits from 001/004/009/015 per the Issue's Dependencies rule.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Static) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Cast removal | Static | `rg -n "cast\(_FastAPIApp" scripts tests` | Empty (AC-1) |
| Import census | Static | `rg -n "_FastAPIApp" scripts` | server.py only (`:79`, `:122`) (AC-1) |
| typing-import retention | Static | `rg -n "from typing import Any, cast" scripts/mcp_servers --glob "*_server.py"`; per-module `rg -c "cast\("` | Ten lines; each count = HEAD - 1, >= 1 (AC-2) |
| Auth contract | Unit | `uv run pytest tests/mcp_servers/test_mcp_server_base.py -q` | 41 pass unchanged (AC-3) |
| Ordering contract | Unit | `uv run pytest tests/mcp_servers/test_call_state_api.py -q` | 23 pass unchanged (AC-3) |
| Cross-package consumer | Unit | `uv run pytest tests/agent/test_http_lifecycle_health_check.py -q` | 30 pass unchanged (AC-3) |
| Typing | Static | `uv run mypy scripts` | Success: no issues found (AC-4) |
| Lint | Static | `uv run ruff check scripts tests` | Clean, no unused import (AC-4) |
| Import graph | Static | `PYTHONPATH=scripts uv run lint-imports` | 10 kept / 0 broken (AC-4) |
| Size gate | Static | `uv run python tools/check_module_size.py` | ALL OK (each module shrinks) (AC-4) |
| Filtered + whole suite | Unit | `uv run pytest tests/mcp_servers -k "auth or middleware or posture"`; `uv run pytest tests/mcp_servers`; marker-filtered suite | 461 collected pass; execution-time baselines green (AC-3, AC-5) |
| Diff scope + baseline | Static | `git diff --stat`; `git diff tools/check_docstrings_baseline.txt docs` | Exactly ten files; baseline/docs diffs empty (AC-5) |
| Whole batch | Static + Unit | `uv run python tools/run_validation_gates.py --full` | Green |

## Risks
- **Risk**: mypy rejects `FastAPI` at the `_FastAPIApp` parameter in a real file despite the probes. **Mitigation**: the Issue's `read_server.py` copy probe already ran the exact production file shape (`Success: no issues found`), and `server.py:218` proves protocol compatibility in production; AC-4 runs real-file mypy. Attempt limit applies: a failure means rollback (`git checkout` the ten files) and escalation, not iteration.
- **Risk**: deleting the `_FastAPIApp,` line accidentally deletes a neighbor line in the multi-line import block (ten different block shapes). **Mitigation**: edit anchored on the exact `_FastAPIApp,` token line; AC-2's per-module `cast` census and AC-1's census catch over- and under-deletion; ruff's unused-import rule catches the inverse error.
- **Risk**: drift from the four earlier plans that already touched eight of these modules (001 gates, 004 import blocks, 007 `_include_routers`, 009 handler wiring) shifts line anchors. **Mitigation**: every 011 anchor is a token-unique string per module (`_FastAPIApp,`; `cast(_FastAPIApp, app)`), re-derived from the post-previous-commit file state; line numbers in this Plan are HEAD evidence only.
- **Risk**: an unguarded Path B temptation (adding `app: FastAPI` "while we are here"). **Mitigation**: Constraint — Paths A and B must not mix in one commit; server.py diff must be empty (AC-3).
- **Residual**: UNK-01/UNK-02/UNK-03 stay open owner questions; Path A does not foreclose Path B — it removes the casts first exactly as the Issue instructs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Path A deletion commit (ten modules) | Pending | — | — | REQ-001 to REQ-005 |
| 2 | Regression suite, gate run, Path A report | Pending | — | — | REQ-004 to REQ-006 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261214-174011_mcpsrvrev011_remove-fastapiapp-cast-shim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-082842
- **Evidence revision**: 377f13fd739dfc2f0e57f2fb5a521d7c2c6914d7 — the 40-hex HEAD at which the evidence was verified
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/web_search/web_search_server.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Validation Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes bullets 1, 3 | all ten server modules | 1 | AC-1 | Cast removal row | Explicit in issue |
| REQ-002 | Issue Required Changes bullet 2 (Path A), Acceptance bullet 2 | all ten server modules (import blocks) | 1 | AC-1 | Import census row | Explicit in issue |
| REQ-003 | Issue Constraints bullet 1 (per-module cast counts verified) | all ten server modules | 1 | AC-2 | typing-import retention row | Explicit in issue |
| REQ-004 | Issue Constraints bullets 2, 3, 5, 6 | targets; `server.py`/`control_api.py` diffs empty | 1, 2 | AC-3 | Auth + ordering contract rows | Explicit in issue |
| REQ-005 | Issue Acceptance bullets 3-4, Testing Expectations bullet 3 | all ten server modules | 1, 2 | AC-4 | Typing / Lint / Import graph / Size rows | Explicit in issue |
| REQ-006 | Issue Testing Expectations bullet 4, Documentation Impact | no file outside Scope | 2 | AC-5 | Diff scope + baseline row | Explicit in issue (baseline anchor corrected `:190` -> `:187`) |
