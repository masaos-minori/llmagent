# Implementation Procedure: `tests/mcp_servers/file/test_file_common.py`

## Goal

Add the app-level registration test class `TestSetupExceptionHandlers` (new) (3 tests) to `tests/mcp_servers/file/test_file_common.py`, proving the shared `setup_exception_handlers` answers 403/404/422 with the `{"detail": str(exc)}` body, while the existing 38 tests stay byte-identical (Plan REQ-004).

## Scope
**Release unit**: common.py + three servers + test file (+ docs in the same commit)

- One added import area plus one added test class; no existing test is removed or rewritten.

## Assumptions

- Test order dependency: this document executes after procedures 01-04 (the class calls `setup_exception_handlers`, which procedure 01 creates; sibling documents make it resolvable).
- Plan Testing design decision 5: test a synthetic `FastAPI()` app, not a real server module — the real servers' `require_auth_token` fails fast on empty env, so importing a server module here would entangle token env vars; real-server wiring stays witnessed by `test_file_server_auth.py`.
- Anchors re-derived from HEAD `4cfb1ebab`: fastapi import `:10`, common import block `:11-24` (`_on_*` at `:16-18`), `TestExceptionHandlers` `:241-262`, `TestHealth` starts at `:265`.

## Design decisions

- Class placed after `TestExceptionHandlers` (ends `:262`) and before `TestHealth` (`:265`) — registration tests sit next to the function-level handler tests they mirror.
- Sync `TestClient(app, raise_server_exceptions=False)` assertions (no asyncio mark): the app-level proof FastAPI itself performs when dispatching through the registered handlers — exactly the coverage gap the Plan's Background records (status-code assertions exist only at the function level today).

## Alternatives considered

- Asserting on `app.exception_handlers` dict contents instead of issuing requests: rejected — the Plan's AC-3 requires 403/404/422 responses with body bytes, i.e. behavior through the app, not registration bookkeeping.

## Implementation
### Target file
`tests/mcp_servers/file/test_file_common.py`

### Procedure

1. Imports: extend the `fastapi` import at `:10` to include `FastAPI`; add a `TestClient` import from `fastapi.testclient` (isort: `from fastapi import ...` then `from fastapi.testclient import ...`, both before the `from mcp_servers.file.common import (...)` block); add `setup_exception_handlers` after `resolve_safe` in the common import block (lowercase alphabetical tail).
2. Add `class TestSetupExceptionHandlers` (new) with three tests `test_auth_error_maps_to_403` (new), `test_not_found_maps_to_404` (new), `test_validation_error_maps_to_422` (new): build `app = FastAPI()`, call `setup_exception_handlers(app)`, register one route per test raising `FileAuthorizationError("denied")`, `FileNotFoundError("missing")`, `FileValidationError("bad input")` respectively, and via `TestClient(app, raise_server_exceptions=False)` assert `response.status_code` 403/404/422 and `b"denied"`/`b"missing"`/`b"bad input"` in `response.content`.

### Method

- The three existing `TestExceptionHandlers` tests (`:241-262`), the `_DUMMY_REQUEST` fixture (`:27`), and the `_on_*` imports (`:16-18`) stay byte-identical — the same names the Plan's Assumptions Q1 keep importable.
- One app per test keeps the tests independent; route closures may be plain `async def` raising the exception.

### Details

- Expected collection: 41 in this file (38 at HEAD + 3); `tests/mcp_servers/file` 489 -> 492.
- `FileNotFoundError` here is the builtin (same type the registration maps), matching the Plan's `missing` body sample.

## Compatibility considerations

- No existing assertion changes; `rg -n "status_code == 403|status_code == 404|status_code == 422" tests/mcp_servers/file` grows only within this file (still the only file with such assertions).

## Security considerations

- N/A: test-only change against a synthetic app; no auth env or production surface touched.

## Rollback considerations

- N/A: revert the single 009 commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_file_common.py -q` -> 41 collected, all pass (AC-3); `TestExceptionHandlers` lines byte-identical (`git diff` shows additions only).
- `uv run pytest tests/mcp_servers/file -q` -> 492 collected, all pass (AC-5).
- `uv run pytest tests/mcp_servers/file/test_file_server_auth.py -q` -> pass unchanged (wiring witness).
- `uv run ruff check tests/mcp_servers/file/test_file_common.py` (import-order clean).
- End-of-unit: `uv run pytest tests/mcp_servers -k "file or tool_server_layer" -q` -> 926 collected, green (Plan predicted 917 from the pre-001/004/011 state; 923 collected at HEAD `4cfb1ebab` — drift from landed plans recorded here).

## Completion criteria

- The new class proves 403/404/422 with `denied`/`missing`/`bad input` bodies through an app registered only by `setup_exception_handlers`, and all pre-existing tests in the file pass unchanged.

## Out of Scope

- The function under test (procedure 01), the servers (02-04), docs (06); `tests/mcp_servers/file/test_file_server_auth.py` (reference witness only, unchanged).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add imports and `TestSetupExceptionHandlers` per Procedure/Method/Details | Completed | — | 20261218-081857 | REQ-004; execute after procedures 01-04 Files: tests/mcp_servers/file/test_file_common.py; imports :10-26 extended, class inserted between TestExceptionHandlers and TestHealth |
| 2 | Run `test_file_common.py` (41) and `tests/mcp_servers/file` (492) | Completed | 20261218-081857 | 20261218-081910 | AC-3, AC-5 test_file_common 41 passed; tests/mcp_servers/file 492 collected (488 passed + 4 skipped); ruff green; existing lines addition-only diff |
| 3 | Static gates covered by the end-of-unit run after procedure 05 | Completed | 20261218-085602 | 20261218-085602 | End-of-unit run: full suite 19918 passed (HEAD 19915 + 3 new); -k file/tool_server_layer 922 passed + 4 skipped = 926 collected; diff-cover 93% |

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
- **Requirement ID**: REQ-004 (app-level registration proof, no coverage dropped)
- **Source issue**: `issues/20261214-174009_mcpsrvrev009_share-file-exception-registration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-081630_mcpsrvrev009_share-file-exception-registration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-080407
- **Related target files**: `tests/mcp_servers/file/test_file_common.py`
