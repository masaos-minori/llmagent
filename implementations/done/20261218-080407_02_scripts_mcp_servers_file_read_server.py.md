# Implementation Procedure: `scripts/mcp_servers/file/read_server.py`

## Goal

Replace the three-line `app.add_exception_handler` block in `scripts/mcp_servers/file/read_server.py` with one `setup_exception_handlers(app)` call and remove the private `_on_*` imports (Plan REQ-002: one registration statement per server; REQ-003: no private handler names crossing the module boundary).

## Scope
**Release unit**: common.py + three servers + test file (+ docs in the same commit)

- Import-block edit plus three-lines-to-one-line swap; position preserved after `attach_auth_middleware(...)` and before the `# Endpoints` section comment.

## Assumptions

- Plan correction (verified, recorded in the Plan's Assumptions addendum): REQ-003's "the `FileAuthorizationError`/`FileValidationError` imports stay (they are used in the servers' `except` paths)" is false for this file at HEAD `4cfb1ebab` and was already false at the evidence revision `377f13fd7` — `git log -S "except FileValidationError"` over `scripts/mcp_servers/file/` is empty, and `read_server.py` has no `except` usage of either name; both appear only in the import block (`:27-28`) and the registration lines (`:102`, `:104`). Keeping either import after the swap would be an unused import failing `ruff check` (F401), which REQ-006 forbids without new suppression. Correction applied: this document drops `FileAuthorizationError` and `FileValidationError` from the import block in addition to the three `_on_*` names. AC-2 (private-name containment) is unaffected.
- Anchors re-derived by token from the post-001/004/011/015 file state: import block `:26-34`, registration block `:102-104`, auth lines `:99-100` (bare `attach_auth_middleware(app, ...)` — the `cast` shim was already removed by `mcpsrvrev011`, so REQ-002's "cast line untouched" is moot).

## Design decisions

- Position preserved verbatim (Plan Design decision 4): the single call sits where the three lines were — after `attach_auth_middleware(app, _cfg.auth_token)`, before the `# Endpoints` section — keeping `test_file_server_auth.py` middleware-first assumptions and the diff review-local.

## Alternatives considered

- Keeping the exception-name imports with a noqa suppression: rejected — REQ-006 forbids new suppression and the names are provably unused.

## Implementation
### Target file
`scripts/mcp_servers/file/read_server.py`

### Procedure

1. In the `from mcp_servers.file.common import (...)` block (`:26-34`): drop `FileAuthorizationError`, `FileValidationError`, `_on_auth_error`, `_on_not_found`, `_on_validation_error`; keep `_health` and `availability_flags`; add `setup_exception_handlers` after `availability_flags` (lowercase alphabetical tail).
2. Replace the three lines `app.add_exception_handler(FileAuthorizationError, _on_auth_error)` / `(FileNotFoundError, _on_not_found)` / `(FileValidationError, _on_validation_error)` (`:102-104`) with `setup_exception_handlers(app)`, keeping the surrounding blank lines.

### Method

- Token anchors: the import block starts at `from mcp_servers.file.common import (`; the swap target starts at `app.add_exception_handler(FileAuthorizationError`. `FileNotFoundError` needs no handling — it only appears in the removed lines.
- Do not touch: `require_auth_token(...)`/`attach_auth_middleware(...)` lines, the `# Endpoints` section, posture-gate bodies and `SecurityCheckStatus` imports (`mcpsrvrev001` region), `SERVER_NAME`/logger lines (`mcpsrvrev015` region).

### Details

- Import order after the edit: `_health`, `availability_flags`, `setup_exception_handlers` — verify with `uv run ruff check scripts/mcp_servers/file/read_server.py` (isort-clean).

## Compatibility considerations

- No behavioral change: the same three handler objects get registered on the same app in the same order; only the statement count changes (3 -> 1).

## Security considerations

- N/A: registration statements move; no status code or body shape changes.

## Rollback considerations

- N/A: revert the single 009 commit.

## Validation plan

- `rg -n "add_exception_handler|_on_auth_error|_on_not_found|_on_validation_error|FileValidationError" scripts/mcp_servers/file/read_server.py` -> 0 matches.
- `rg -c "setup_exception_handlers" scripts/mcp_servers/file/read_server.py` -> 1 (the call; import name counted at `:26` block -> the import line plus call = 2 matches of the token, 1 call-site statement).
- `rg -n "attach_auth_middleware" scripts/mcp_servers/file/read_server.py -A 2` -> the call line directly followed by `setup_exception_handlers(app)`.
- `uv run pytest tests/mcp_servers/file/test_file_server_auth.py -q` — pass unchanged (subprocess builds the real app: import+wiring witness).
- `uv run ruff check scripts/mcp_servers/file/read_server.py`; `uv run mypy scripts/mcp_servers/file/read_server.py`.

## Completion criteria

- The module contains exactly one registration statement (`setup_exception_handlers(app)`) between the auth middleware call and the `# Endpoints` section, imports no `_on_*`/`FileValidationError`/`FileAuthorizationError` names, and the auth subprocess tests still build and wire the app.

## Out of Scope

- The function definition (procedure 01), the other two servers (03-04), test and docs changes (05-06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-081536 | 20261218-081607 | REQ-002, REQ-003 Files: scripts/mcp_servers/file/read_server.py; call at :98 after attach_auth_middleware :96 |
| 2 | Run `test_file_server_auth.py` + `test_file_common.py` as wiring/object witnesses | Completed | — | 20261218-081607 | New tests land in procedure 05 residue rg 0 matches; auth witness 15 passed; ruff/mypy green |
| 3 | Static gates covered by the end-of-unit run after procedure 05 | Completed | 20261218-085602 | 20261218-085602 | End-of-unit run: AC-1 rg 0 registrations outside common.py; -k file/tool_server_layer 926 collected green; ruff/mypy green; strict/bandit findings only pre-existing outside changed lines |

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
- **Related target files**: `scripts/mcp_servers/file/read_server.py`
