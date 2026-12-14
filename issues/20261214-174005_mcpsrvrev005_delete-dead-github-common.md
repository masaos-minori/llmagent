# Delete github_server_common.py, which no production code imports

## Priority
Medium

## Summary
`scripts/mcp_servers/github/github_server_common.py` (836 B) provides `_get_service()` and `_info()`, and its only remaining reference in the repository is its own characterization test. Delete the module and its test file, and remove the matching `check_docstrings_baseline.txt` line.

## Background
Module content (`scripts/mcp_servers/github/github_server_common.py`, 836 B, 27 lines):

```python
def _get_service() -> GitHubService:
    """Dependency that returns the singleton GitHubService instance."""
    from mcp_servers.github.github_server import _service
    return _service


def _info(msg: str, **kwargs: Any) -> None:
    """Log a structured info message with kv-log formatting."""
    from shared.formatters import fmt_kvlog
    from mcp_servers.github.github_server import logger
    logger.info(fmt_kvlog(msg, **kwargs))
```

References across the repository (`rg -n "github_server_common" scripts tests`), five matches total:
- `scripts/mcp_servers/github/github_server_common.py:2` (its own docstring);
- `tests/mcp_servers/github/test_server_common.py:3,7,19` (its characterization test's docstring and its import).

Production importers: zero. `_get_service` has no consumer: `rg -n "_get_service" scripts tests` matches only this module and its test, and a FastAPI dependency is only reachable through a route - `scripts/mcp_servers/github/github_server.py` defines three routes (`:213 @app.get("/health")`, `:286 @app.get("/v1/tools")`, `:318 @app.post("/v1/call_tool", response_model=CallToolResponse)`), none of which uses `Depends(_get_service)`. `_info` likewise has no consumer; the server logs through its own module-level `logger` (`github_server.py:92` `logger = Logger(__name__, "/opt/llm/logs/github-mcp.log")`), and `github_server.py` reads the service singleton directly (`:95 _service: GitHubService = build_service(_cfg)`, `:271 _service.get_dispatch_table()`).

The test's own justification is now false. `tests/mcp_servers/github/test_server_common.py:5-7` states the helpers "are consumed by all four domain server modules (server_file.py, server_issues.py, server_pull_requests.py, server_repository.py) via `from mcp_servers.github.github_server_common import _get_service, _info`". Those four modules today contain only an empty `APIRouter` and no import of `github_server_common`: `github_server_file.py` 447 B, `github_server_issues.py` 452 B, `github_server_repository.py` 482 B, `github_server_pull_requests.py` 521 B, each 14-15 lines whose only executable statement is `router = APIRouter()` (that stub pair is the subject of `issues/20261214-174007_mcpsrvrev007_delete-empty-github-routers.md`).

Baseline entry: `tools/check_docstrings_baseline.txt:159 mcp_servers/github/github_server_common.py	empty description`. No entry exists in `tools/check_module_size_baseline.txt` (that file is 0 bytes) or in any `registry/manifests/*.yaml` (`rg -n "github_server_common" registry/manifests` returns nothing), and no document under `docs/` names the module (`rg -l "github_server_common" docs` returns nothing).
(Explicit in code, Confidence: High.)

## Problem
The module is a FastAPI-dependency layer for routes that no longer exist. Its two helpers also encode a fragile access pattern: both reach into `mcp_servers.github.github_server` module globals (`_service`, `logger`) through function-local imports, which is only needed because a route handler needed them. With no route consumers, the module is dead weight that keeps a cross-module private-name coupling alive, and its test locks that coupling: `test_server_common.py:30` asserts `result is github_server._service`, so any future change to how the service singleton is built fails a test that protects no production path.

The stale docstring is the more immediately damaging part. `test_server_common.py:5-7` tells a maintainer that four modules depend on these helpers. A reader who trusts it will not delete the module, and may re-add empty route modules on the same assumption. That statement is checkably false today.

## Reason for Change
The repository's convention is that a module with zero production consumers is removed together with its tests and its baseline line, rather than kept as a placeholder - the same rule this batch applied to `agent/shared/enums.py` and `agent/shared/exceptions.py` signposts in `issues/20261214-141010_mcprev010_fold-shared-signpost-modules.md`. Here the placeholder is larger and its justification text is actively wrong, so keeping it costs more than deleting it. There is also a concrete safety argument for deletion rather than reuse: `_get_service` returns the singleton without any auth or readiness check, so if a future domain route were added on top of it, it would bypass the `call_tool` path that carries the audit and allowlist guards (`docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:76`).

## Implementation Intent
- Delete `scripts/mcp_servers/github/github_server_common.py`.
- Delete `tests/mcp_servers/github/test_server_common.py` (5 tests: `TestGetService::test_returns_the_module_singleton_instance`, `TestGetService::test_returned_object_is_a_github_service`, `TestInfo::test_logs_message_with_kv_formatted_kwargs`, `TestInfo::test_logs_message_with_no_kwargs`, `TestInfo::test_none_valued_kwargs_are_omitted`).
- Delete `tools/check_docstrings_baseline.txt:159`.
- Do not re-home `_info`: the same kv-log behavior is already available through `shared/formatters.fmt_kvlog` plus each module's own `Logger`, which is what `github_server.py` uses today.

## Target Files or Areas
- `scripts/mcp_servers/github/github_server_common.py` (delete)
- `tests/mcp_servers/github/test_server_common.py` (delete)
- `tools/check_docstrings_baseline.txt` (remove line `:159`)

## Required Changes
- `rg -n "github_server_common" scripts tests tools` reports no match.
- `tools/check_docstrings_baseline.txt` has no entry for a deleted file (the checker reports baseline entries whose module no longer exists, so the line must be removed in the same commit).
- `tests/mcp_servers/github/` keeps its 19 remaining test files unchanged.

## Constraints
- File deletion and its baseline line deletion must land in the same commit: `tools/check_docstrings.py` fails on a baseline entry that names a missing module (the same coupling recorded for the `mcprev010` deletion in `issues/20261214-141010_mcprev010_fold-shared-signpost-modules.md`).
- Do not delete or edit `github_server.py`'s `_service` singleton (`:95`) or its `logger` (`:92`): they are used by `github_server.py` itself and by `github_service_init.py`.
- Do not touch `scripts/mcp_servers/github/github_service_dispatch.py` (the module the deleted file imported `GitHubService` from) - the deleted file imported it, nothing else.
- `tests/mcp_servers/github/test_github_server_endpoints.py` must keep passing unchanged; it exercises the three real routes, not the deleted helpers.
- No `docs/` or manifest change is required because nothing names the module (see Background); if that changes during implementation, run the `rules/tool-gates.md` doc gates.

## Acceptance Criteria
- `rg -n "github_server_common|_get_service" scripts tests tools` returns no match.
- `rg -n "github_server_common" tools/check_docstrings_baseline.txt` returns no match.
- `uv run python tools/check_docstrings.py` reports no new failure, and `uv run python tools/check_module_size.py` reports ALL OK.
- `uv run pytest tests/mcp_servers/github` passes with 19 test files (one fewer than today).

## Testing Expectations
- Run `uv run pytest tests/mcp_servers/github` before and after, and confirm the only difference is the removed file: `uv run pytest tests/mcp_servers/github -q` collects 5 fewer tests.
- Then `uv run pytest tests/mcp_servers` and the static gates `uv run ruff check scripts tests`, `uv run mypy scripts`, `uv run python tools/check_docstrings.py`.
- No new test is needed: deleting a module and its own tests does not remove coverage of any reachable behavior.

## Documentation Impact
None expected: `rg -l "github_server_common" docs` is empty today. If the sibling deletion in `issues/20261214-174007_mcpsrvrev007_delete-empty-github-routers.md` rewrites the `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` router paragraph, that document's gate run belongs to that issue, not this one. Run `check_docs_quality.py`, `check_docs_structure.py <glob>`, and `check_docs_content_policy.py` only if a document is actually edited (`rules/tool-gates.md`).

## Out of Scope
- The four empty `APIRouter` modules and `_include_routers()` (`issues/20261214-174007_mcpsrvrev007_delete-empty-github-routers.md`), which is the reason this module lost its consumers.
- `scripts/mcp_servers/github/formatter.py` (`issues/20261214-174006_mcpsrvrev006_delete-dead-github-formatter.md`).
- The github exception handlers (`github/exception_handlers.py`, 3478 B), which are live and registered at `github_server.py:189`.
- Any change to the github service singleton or its construction.

## Dependencies
- Independent of, but adjacent to, `mcpsrvrev007`: that issue deletes the four router stubs this module was written for. Either order works, because today nothing imports this module; landing 005 first makes 007's "no consumers" claim easier to verify.
- No dependency on the agent side.

## Unresolved Questions
- Needs confirmation: whether the four planned domain route groups (file / issues / repository / pull_requests) are meant to return as FastAPI routes someday, in which case `_get_service` was reserved for them. Nothing in `docs/`, `registry/`, or the tests records such a plan (`不明` intended end state; `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` documents github tools only through `/v1/call_tool`).
- Needs confirmation: whether `_info`'s `fmt_kvlog` wording ("op=... key=value") is a log-format contract that should be documented instead of deleted. The same format appears in other servers' logger calls, so the helper is duplicated rather than unique (`不明`).

## AI Implementation Instruction
Delete the module, its characterization test file, and the single `check_docstrings_baseline.txt` line in one commit. Do not migrate the helpers anywhere. Verify with `rg` and `tools/check_docstrings.py`.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174005
- **Related target files**: `scripts/mcp_servers/github/github_server_common.py`, `tests/mcp_servers/github/test_server_common.py`, `tools/check_docstrings_baseline.txt`, `scripts/mcp_servers/github/github_server.py`
