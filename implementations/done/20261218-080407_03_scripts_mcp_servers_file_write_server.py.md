# Implementation Procedure: `scripts/mcp_servers/file/write_server.py`

## Goal

Replace the three-line `app.add_exception_handler` block in `scripts/mcp_servers/file/write_server.py` with one `setup_exception_handlers(app)` call and remove the private `_on_*` imports (Plan REQ-002, REQ-003).

## Scope
**Release unit**: common.py + three servers + test file (+ docs in the same commit)

- Import-block edit plus three-lines-to-one-line swap; position preserved after `attach_auth_middleware(...)` and before the `# Endpoints` section comment.

## Assumptions

- Plan correction (verified, recorded in the Plan's Assumptions addendum): REQ-003's parenthetical "used in the servers' `except` paths" holds here only for `FileAuthorizationError` (`except FileAuthorizationError:` at `:283`); `FileValidationError` appears solely in the import block (`:41`) and the removed registration line (`:120`) — `git log -S "except FileValidationError"` over `scripts/mcp_servers/file/` is empty. Keeping it would fail `ruff check` (F401), which REQ-006 forbids without new suppression. Correction applied: this document drops `FileValidationError` in addition to the three `_on_*` names, and keeps `FileAuthorizationError`.
- Anchors re-derived by token from the post-001/004/011/015 file state: import block `:39-47`, registration block `:118-120`, auth lines `:115-116` (bare `attach_auth_middleware(app, ...)` — cast shim already removed by `mcpsrvrev011`).

## Design decisions

- Position preserved verbatim (Plan Design decision 4): the single call replaces the three lines in place, keeping `test_file_server_auth.py` middleware-first assumptions.

## Alternatives considered

- Keeping `FileValidationError` imported with a noqa suppression: rejected — REQ-006 forbids new suppression and the name is provably unused after the swap.

## Implementation
### Target file
`scripts/mcp_servers/file/write_server.py`

### Procedure

1. In the `from mcp_servers.file.common import (...)` block (`:39-47`): drop `FileValidationError`, `_on_auth_error`, `_on_not_found`, `_on_validation_error`; keep `FileAuthorizationError` (used at `:283`), `_health`, and `availability_flags`; add `setup_exception_handlers` after `availability_flags` (lowercase alphabetical tail).
2. Replace the three `app.add_exception_handler(...)` lines (`:118-120`) with `setup_exception_handlers(app)`, keeping the surrounding blank lines.

### Method

- Token anchors: `from mcp_servers.file.common import (` for the import block; `app.add_exception_handler(FileAuthorizationError` for the swap target.
- Do not touch: `require_auth_token(...)`/`attach_auth_middleware(...)` lines, `except FileAuthorizationError:` at `:283`, posture-gate bodies (`mcpsrvrev001` region), `SERVER_NAME`/logger lines (`mcpsrvrev015` region).

### Details

- Import order after the edit: `FileAuthorizationError`, `_health`, `availability_flags`, `setup_exception_handlers` — verify with `uv run ruff check scripts/mcp_servers/file/write_server.py` (isort-clean).

## Compatibility considerations

- No behavioral change: same handler objects registered on the same app; only statement count changes (3 -> 1).

## Security considerations

- N/A: registration statements move; no status code or body shape changes.

## Rollback considerations

- N/A: revert the single 009 commit.

## Validation plan

- `rg -n "add_exception_handler|_on_auth_error|_on_not_found|_on_validation_error|FileValidationError" scripts/mcp_servers/file/write_server.py` -> 0 matches.
- `rg -n "setup_exception_handlers" scripts/mcp_servers/file/write_server.py` -> 2 matches (import block entry + one call).
- `rg -n "attach_auth_middleware" scripts/mcp_servers/file/write_server.py -A 2` -> the call line directly followed by `setup_exception_handlers(app)`.
- `rg -n "except FileAuthorizationError" scripts/mcp_servers/file/write_server.py` -> 1 (the `:283` usage keeping the import justified).
- `uv run pytest tests/mcp_servers/file/test_file_server_auth.py -q` — pass unchanged.
- `uv run ruff check scripts/mcp_servers/file/write_server.py`; `uv run mypy scripts/mcp_servers/file/write_server.py`.

## Completion criteria

- The module contains exactly one registration statement in the preserved position, imports no `_on_*`/`FileValidationError` names, keeps the `except FileAuthorizationError` path intact, and the auth subprocess tests still build and wire the app.

## Out of Scope

- The function definition (procedure 01), the other two servers (02, 04), test and docs changes (05-06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-081607 | 20261218-081630 | REQ-002, REQ-003 Files: scripts/mcp_servers/file/write_server.py; FileAuthorizationError import kept (except :283) |
| 2 | Run `test_file_server_auth.py` + `test_file_common.py` as wiring/object witnesses | Completed | — | 20261218-081630 | New tests land in procedure 05 residue rg 0; auth witness 15 passed; ruff/mypy green |
| 3 | Static gates covered by the end-of-unit run after procedure 05 | Completed | 20261218-085602 | 20261218-085602 | End-of-unit run: same gate set as procedure 02; run_validation_gates --full Pass (transient pre-commit Fail on first run re-ran green, no hook file changes); baselines unchanged |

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
- **Requirement ID**: REQ-002 (one registration statement per server), REQ-003 (private names contained in `common.py`)
- **Source issue**: `issues/20261214-174009_mcpsrvrev009_share-file-exception-registration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-081630_mcpsrvrev009_share-file-exception-registration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-080407
- **Related target files**: `scripts/mcp_servers/file/write_server.py`
