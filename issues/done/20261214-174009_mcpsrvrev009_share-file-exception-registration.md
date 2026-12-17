# Register the file exception handlers once instead of three times

## Priority
Medium

## Summary
`file/read_server.py`, `file/write_server.py`, and `file/delete_server.py` each import `_on_auth_error`, `_on_not_found`, and `_on_validation_error` from `scripts/mcp_servers/file/common.py` and each call the same three `app.add_exception_handler()` lines. Move the registration into one function in `file/common.py`, matching the `setup_exception_handlers(app)` shape the github and cicd servers already use, and fix the stale "400 or 422" error-mapping claim in `docs/22_mcp/mcp_04_01_web-search-file-read-github.md:80`.

## Background
Shared handlers (`scripts/mcp_servers/file/common.py:214-226`, module 8824 B):

```python
# ── Common exception handlers and health endpoint ─────────────────────────────

def _make_error_handler(status_code: int):
    async def handler(_req: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=status_code)

    return handler


_on_auth_error = _make_error_handler(403)
_on_not_found = _make_error_handler(404)
_on_validation_error = _make_error_handler(422)
```

Each of the three servers imports those three private names and registers them identically:
- `scripts/mcp_servers/file/read_server.py:31-33` (import block) and `:104-106` (registration);
- `scripts/mcp_servers/file/write_server.py:44-46` and `:120-122`;
- `scripts/mcp_servers/file/delete_server.py:44-46` and `:122-124`.

All nine registration lines are byte-identical pairs:

```python
app.add_exception_handler(FileAuthorizationError, _on_auth_error)
app.add_exception_handler(FileNotFoundError, _on_not_found)
app.add_exception_handler(FileValidationError, _on_validation_error)
```

`file/common.py` itself registers nothing: `rg -n "add_exception_handler" scripts/mcp_servers/file` returns nine matches, all three in each of the three server modules and none in `common.py`.

The other server families already keep registration inside the handler module:
- `scripts/mcp_servers/github/exception_handlers.py:27` `def setup_exception_handlers(app: FastAPI) -> None:`, called once from `scripts/mcp_servers/github/github_server.py:189`;
- `scripts/mcp_servers/cicd/exception_handlers.py:64` `def setup_exception_handlers(app: FastAPI) -> None:`, which loops over a `_HANDLER_STATUS_CODES` mapping (`:66-68`), called from `scripts/mcp_servers/cicd/cicd_server.py:241`.

So the file family is the only one where the registration step itself is duplicated, and the only one where the handler objects cross a module boundary as private names (`_on_*` imported by three modules).

Existing test coverage: `tests/mcp_servers/file/test_file_common.py` imports the three handler objects (`:16-18`) and asserts their status codes and bodies in `class TestExceptionHandlers` (`:241-262`): `test_on_auth_error_returns_403` (403, body contains `denied`), `test_on_not_found_returns_404` (404), `test_on_validation_error_returns_422` (422). No test imports the three names from a server module (`rg -n "_on_auth_error|_on_not_found|_on_validation_error" tests` matches only `test_file_common.py`), so the registration sites are covered only indirectly, through request-level tests such as `tests/mcp_servers/file/test_file_server_auth.py`.

Documentation state:
- `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:24` and `:49` both state "Error mapping: 403 `FileAuthorizationError`, 404 `FileNotFoundError`, 422 `FileValidationError`", which matches the code.
- `docs/22_mcp/mcp_04_01_web-search-file-read-github.md:80` states "Error mapping: `FileAuthorizationError` 403, `FileNotFoundError` 404, `FileValidationError` 400 or 422 (as registered by the server's validation-error handler)." The 400 branch does not exist in the file family: the only validation handler registered is `_on_validation_error = _make_error_handler(422)`, and 400 is the *github* validation status (`scripts/mcp_servers/github/exception_handlers.py:44-48` returns `JSONResponse(status_code=400, ...)` for `GitHubValidationError`). `git log -S "_make_error_handler(400)" -- scripts/mcp_servers/file/` returns no commit, so no 400 handler for `FileValidationError` has ever existed in that package.
(Explicit in code, Confidence: High.)

## Problem
Three servers duplicate a mapping that has one owner. Adding a fourth file-domain exception, changing the error body shape, or reordering registrations now requires editing three modules, and the compiler cannot tell you which one you missed: the three blocks are independent statements, not a shared call. The duplication is also why the private `_on_*` names are part of three modules' import lists (`read_server.py:31-33`, `write_server.py:44-46`, `delete_server.py:44-46`), which makes a rename of a shared handler a four-file change with no single point of truth.

The docs clause is the concrete defect this review found while mapping the duplication. `mcp_04_01:80` promises "400 or 422" for `FileValidationError` and attributes it to "the server's validation-error handler" - i.e. to the per-server registration this issue consolidates. Because each of the three servers re-states the mapping separately, the document's "as registered by the server" phrasing invites exactly the reading that produced the 400 claim: a reader who compared the file servers with the github handler list (`400` for validation) and assumed the same status. After consolidation, the mapping has one place to describe, and one status per exception.

## Reason for Change
The repository already has a naming and structure convention for this: `setup_exception_handlers(app)` inside the domain handler module (`github/exception_handlers.py:27`, `cicd/exception_handlers.py:64`), with exactly one call site in the server module. The file family is the exception to that convention, and the deviation is what keeps nine lines and three private cross-module imports in sync by hand. Consolidating also removes the ambiguity that let a false status code enter the document.

This is not a cross-family merge: the file handlers stay in `file/common.py` and the github and cicd handlers stay where they are, because the exception types are domain-specific (see Out of Scope).

## Implementation Intent
- Add `def setup_exception_handlers(app: FastAPI) -> None:` to `scripts/mcp_servers/file/common.py`, registering the three pairs (`FileAuthorizationError` / 403, `FileNotFoundError` / 404, `FileValidationError` / 422), named and documented like `cicd/exception_handlers.py:64`.
- Replace the three registration blocks in `read_server.py:104-106`, `write_server.py:120-122`, and `delete_server.py:122-124` with a single `setup_exception_handlers(app)` call in the same position (after `attach_auth_middleware(...)`, before the endpoint definitions).
- Drop `_on_auth_error`, `_on_not_found`, `_on_validation_error` from the three servers' import lists; the names remain in `file/common.py` so `tests/mcp_servers/file/test_file_common.py` keeps its current assertions, or move them behind the new function and relocate those three tests into a registration test. State which one the implementation picked.
- Rewrite `docs/22_mcp/mcp_04_01_web-search-file-read-github.md:80` to "403 / 404 / 422" with no 400 branch, matching `mcp_04_02:24` and `:49`.

## Target Files or Areas
- `scripts/mcp_servers/file/common.py` (`:214-226`)
- `scripts/mcp_servers/file/read_server.py` (`:31-33`, `:104-106`)
- `scripts/mcp_servers/file/write_server.py` (`:44-46`, `:120-122`)
- `scripts/mcp_servers/file/delete_server.py` (`:44-46`, `:122-124`)
- `tests/mcp_servers/file/test_file_common.py` (`:16-18`, `:241-262`)
- `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` (`:80`)

## Required Changes
- Exactly one `add_exception_handler` (or `exception_handler`) call site per file server, and it calls a shared function rather than naming three handlers.
- `rg -n "_on_auth_error|_on_not_found|_on_validation_error" scripts/mcp_servers/file` reports matches only inside `common.py`.
- `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` states one status code per file-domain exception, consistent with `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`.

## Constraints
- Behavior must not change: the three status codes (403, 404, 422) and the body shape `{"detail": str(exc)}` (`common.py:219`) stay byte-for-byte identical. This issue consolidates registration, not the error contract.
- Registration must stay after `require_auth_token(...)` and `attach_auth_middleware(...)` in each server (`read_server.py:101-102`, `write_server.py:117-118`, `delete_server.py:119-120`), because `tests/mcp_servers/file/test_file_server_auth.py:71-78` locks the auth behavior of the same endpoints.
- `FileNotFoundError` is the builtin exception type, not a file-domain class; the mapping must keep using the builtin name so `common.py:60` (`require_file`) and `:68` (`require_dir`) keep producing 404.
- Keep the handler factories (`_make_error_handler`) or their three results reachable to `tests/mcp_servers/file/test_file_common.py::TestExceptionHandlers`, or move those three assertions in the same commit; do not silently drop status-code coverage.
- Do not unify the file handlers with `github/exception_handlers.py` or `cicd/exception_handlers.py`: the exception classes differ (`FileAuthorizationError` vs `GitHubAuthorizationError` vs the cicd mapping), and github's validation status is 400 while file's is 422. That difference is the point, not drift.
- Module-size gate: `file/common.py` is 8824 B and the three servers are 9784 / 13442 / 13673 B against the 32768 B limit (`tools/check_module_size.py:43 DEFAULT_LIMIT = 32768`); the change shrinks the servers and grows `common.py` by a few lines, so `uv run python tools/check_module_size.py` must still report ALL OK.
- No `tools/check_docstrings_baseline.txt` line changes are expected (no file is deleted); the four modules already carry baseline entries (`:128`, `:132`, `:137` for the servers; `common.py` has none) and this issue must not alter them.

## Acceptance Criteria
- `rg -n "add_exception_handler" scripts/mcp_servers/file` reports three matches total (one per server), all pointing at the shared function, or zero in the servers if the registration moves entirely into `common.py::setup_exception_handlers`.
- `rg -n "setup_exception_handlers" scripts/mcp_servers` matches the github, cicd, and file families: `file/common.py` (definition) plus three call sites.
- `rg -n "400 or 422" docs/22_mcp` reports no match.
- `uv run mypy scripts`, `uv run ruff check scripts`, and `uv run python tools/check_module_size.py` clean, with no new suppression.

## Testing Expectations
- `uv run pytest tests/mcp_servers/file/test_file_common.py` first (the handler factories), then `uv run pytest tests/mcp_servers/file`, then `uv run pytest tests/mcp_servers -k "file or tool_server_layer"`.
- Add one registration test per family behavior: build the app (or import the server module) and assert that raising `FileAuthorizationError` from a route yields 403, `FileNotFoundError` yields 404, and `FileValidationError` yields 422 - the assertion `TestExceptionHandlers` makes today at the function level, asserted at the app level once, for one server.
- `tests/mcp_servers/test_tool_server_layer_consistency.py` must keep passing: it inspects cross-server wiring, and the file servers' handler wiring is part of what it compares.
- Static gates: `uv run ruff check scripts tests`, `uv run mypy scripts`, `uv run python tools/check_docstrings.py`.

## Documentation Impact
`docs/22_mcp/mcp_04_01_web-search-file-read-github.md:80` must be edited: drop the "400 or" branch and the "as registered by the server's validation-error handler" phrasing, and describe the mapping as registered by `file/common.py`. `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:24` and `:49` already match the code and need no change unless the implementation re-homes the registration, in which case the sentence should name `file/common.py::setup_exception_handlers` the way `mcp_04_01:126` names `exception_handlers.py` for github. Run `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` for each document edited, per `rules/tool-gates.md`.

## Out of Scope
- Merging the file, github, and cicd handler modules into one shared registry: the exception types are domain-specific and their status codes intentionally differ (file validation 422, github validation 400).
- Changing the error body (`{"detail": str(exc)}`) or whether exception text may be echoed to the client (a separate security question; the github handlers use the same shape).
- The github docs router clause in the same document (`issues/20261214-174007_mcpsrvrev007_delete-empty-github-routers.md`).
- The `_FastAPIApp` cast used one line above each registration block (`issues/20261214-174011_mcpsrvrev011_remove-fastapiapp-cast-shim.md`).
- `/health` construction in `file/common.py:228` (`_health`), which is shared through a function call already.

## Dependencies
- Independent of other `mcpsrvrev` items, but it edits the three file server modules that `mcpsrvrev001` also edits (`_enforce_posture_gate` at `read_server.py:221`, `write_server.py:328`, `delete_server.py:329`) and that `mcpsrvrev015` edits (their logger lines at `:51`, `:67`, `:70`). Land it in a separate commit from those two to keep a registration regression separable from a posture-gate regression.
- `mcpsrvrev007` edits the same `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` (at `:126`, a different paragraph). If both land, order them or land the two sentence edits together and run the document gates once.

## Unresolved Questions
- Needs confirmation: whether `_on_auth_error`, `_on_not_found`, and `_on_validation_error` are meant to stay importable from `file/common.py`. `tests/mcp_servers/file/test_file_common.py:16-18` imports them today, and they are private-named but cross-module (`不明` intended public surface).
- Needs confirmation: whether `FileValidationError` was ever intended to answer 400 on some path, which would make the `mcp_04_01:80` claim a missing behavior rather than stale prose. No code, test, or commit supports a 400 branch in the file family (`不明` whether 400 was ever intended; `git log -S` finds nothing).
- Needs confirmation: whether the cicd dict-driven style (`cicd/exception_handlers.py:66-68`) or the github decorator style (`github/exception_handlers.py:29-48`) is the convention the file family should copy (`不明` preferred shape).

## AI Implementation Instruction
Add `setup_exception_handlers(app)` to `file/common.py`, replace the three identical registration blocks with one call each, drop the three private handler imports from the server modules, and rewrite only the `mcp_04_01:80` sentence. Do not change any status code or body shape, and do not touch the github or cicd handler modules.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174009
- **Related target files**: `scripts/mcp_servers/file/common.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `tests/mcp_servers/file/test_file_common.py`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`
