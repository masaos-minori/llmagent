# Implementation Procedure: `scripts/mcp_servers/file/common.py`

## Goal

Add the shared registration owner `setup_exception_handlers` (new) to `scripts/mcp_servers/file/common.py` so the three file servers stop registering the 403/404/422 handlers themselves (Plan REQ-001: single owner for the registration, handler objects byte-identical).

## Scope
**Release unit**: common.py + three servers + test file (+ docs in the same commit)

- One new function plus one import extension in `common.py`; the `_make_error_handler` factory and the three `_on_*` assignments stay byte-identical.
- Companion sibling procedures (own documents, earlier/later seq): the three servers (02-04), `test_file_common.py` (05), the docs sentence (06).

## Assumptions

- Plan correction (verified): REQ-002's "the `cast(_FastAPIApp, app)` middleware line stays untouched" is moot — Frozen Plan `mcpsrvrev011` already landed; the servers now call bare `attach_auth_middleware(app, _cfg.auth_token)` (read `:100`, write `:116`, delete `:118` at HEAD `4cfb1ebab`). The auth lines stay untouched either way.
- Plan Assumptions Q1/Q3 stand: `_on_*` stay importable from `common.py`; cicd-style `app.add_exception_handler` registration reusing the module-level handler objects (not github decorator style).
- Anchors re-derived from HEAD `4cfb1ebab` (001/004/007/011/015 landed): fastapi import `:19`, handler section `# ── Common exception handlers and health endpoint ──`, `_on_*` assignments `:224-226`, `_health` at `:229`.

## Design decisions

- Reuse the existing `_on_*` handler objects (Plan Design decision 1): the function only moves the registration statements; no handler coroutine, closure, or `{"detail": str(exc)}` body is rewritten.
- Definition placed directly after the `_on_validation_error` assignment (`:226`) and before `_health` (`:229`), matching the Plan's existing-section ordering; name, signature `(app: FastAPI) -> None`, and one-line docstring mirror `cicd/exception_handlers.py:64` ("Register domain exception handlers on the FastAPI app."), extended to name the 403/404/422 mapping per Plan step 1.

## Alternatives considered

- New `file/exception_handlers.py` module: rejected (Plan Design decision 2 — the handlers already live in `common.py` and the Issue's Out-of-Scope keeps module boundaries).
- github decorator style (`@app.exception_handler` defining three coroutines inside the function): rejected (Plan Assumptions Q3 — duplicates `_make_error_handler` results, breaks the byte-identical-handler constraint).

## Implementation
### Target file
`scripts/mcp_servers/file/common.py`

### Procedure

1. Extend the `fastapi` import at `:19` to include `FastAPI` alongside `Request`.
2. After the `_on_validation_error = _make_error_handler(422)` line (`:226`) insert `def setup_exception_handlers(app: FastAPI) -> None:` (new) with a docstring naming the shared 403/404/422 registration, and three calls: `app.add_exception_handler(FileAuthorizationError, _on_auth_error)`, `(FileNotFoundError, _on_not_found)`, `(FileValidationError, _on_validation_error)`.

### Method

- `FileAuthorizationError`/`FileValidationError` are defined in this module; `FileNotFoundError` is the builtin — no new type imports needed.
- Token-anchored edits only: locate the import line by `from fastapi import Request` and the insertion point by `_on_validation_error = _make_error_handler(422)`; never by raw line numbers (015 already shifted this file by one line).

### Details

- Expected result: `rg -c "add_exception_handler" scripts/mcp_servers/file/common.py` = 3; `rg -n "_make_error_handler\(4|_on_auth_error = |_on_not_found = |_on_validation_error = "` lines byte-identical to HEAD; module size 8824 B -> ~9.3 KB (limit 32768 B, `check_module_size.py` gate unaffected).
- The function docstring is not gate-checked (`check_docstrings.py` validates module-level docstrings only); `common.py` stays baseline-free.

## Compatibility considerations

- `_on_*` names stay importable (Assumptions Q1): `tests/mcp_servers/file/test_file_common.py:16-18` keeps working unchanged; cross-module importers are removed by procedures 02-04, not here.
- Deploy note (Plan Operational dependency): the three file server services restart after deploy to pick up the rewired app construction; behavior unchanged.

## Security considerations

- N/A: no handler body, status code, or auth path changes; the error-body security question is Out-of-Scope per the Plan.

## Rollback considerations

- N/A: revert the single 009 commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_file_common.py -q` — 38 collected, all pass (existing function-level tests are the handler-object witness).
- `rg -c "add_exception_handler" scripts/mcp_servers/file/common.py` -> 3.
- `rg -n "_on_auth_error = _make_error_handler\(403\)|_on_not_found = _make_error_handler\(404\)|_on_validation_error = _make_error_handler\(422\)" scripts/mcp_servers/file/common.py` -> 3 byte-identical lines.
- `uv run ruff check scripts/mcp_servers/file/common.py`; `uv run mypy scripts/mcp_servers/file/common.py`; `uv run python tools/check_docstrings.py`; `uv run python tools/check_module_size.py`.
- Cross-file AC-1/AC-2 sweeps and the full suite run at end-of-unit (after procedure 05).

## Completion criteria

- `common.py` owns exactly three `app.add_exception_handler` calls inside `setup_exception_handlers`, the handler factory/objects are byte-identical, and all 38 existing `test_file_common.py` tests pass unchanged.

## Out of Scope

- The servers' call-site swaps (procedures 02-04), the app-level test class (procedure 05), the docs sentence (procedure 06), the posture-gate and logger regions of the servers (owned by `mcpsrvrev001`/`mcpsrvrev015`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-081508 | 20261218-081530 | REQ-001 Files: scripts/mcp_servers/file/common.py; function at :229, fastapi import :19 extended |
| 2 | Run existing `test_file_common.py` (38, unchanged) as the handler-object witness | Completed | 20261218-081530 | 20261218-081536 | New tests land in procedure 05 grep gates: add_exception_handler count 3, _on_* assignments byte-identical; test_file_common 38 passed; ruff/mypy on the file green; size 9182 B |
| 3 | Static gates covered by the end-of-unit run after procedure 05 | Completed | 20261218-085602 | 20261218-085602 | End-of-unit run: full suite 19918 passed/1 skipped; diff-cover 93%; ruff/mypy/lint-imports/docstrings/module-size green; baselines unchanged; common.py coverage 100% |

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
- **Requirement ID**: REQ-001 (single owner for the 403/404/422 registration)
- **Source issue**: `issues/20261214-174009_mcpsrvrev009_share-file-exception-registration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-081630_mcpsrvrev009_share-file-exception-registration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-080407
- **Related target files**: `scripts/mcp_servers/file/common.py`
