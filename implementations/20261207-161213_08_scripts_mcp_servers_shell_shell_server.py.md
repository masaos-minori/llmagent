## Goal
Report the stable code in the shell's error envelope, so the code the exception carries survives to the response boundary instead of being reduced to message text (REQ-009, REQ-010).

## Scope
**Release unit**: Code carrier and audit derivation
One server module: the two exception handlers. The response body shape is stated by the transport document (row 31); the code vocabulary is row 3.

## Assumptions
- The handlers build `{"detail": str(exc)}` today (`scripts/mcp_servers/shell/shell_server.py:130-141`), so the code is lost at the boundary even though the exception carries it (row 5).
- `error_type` is the carrier name the plan keeps (UNK-04, design decision): the error body mirrors the field name the Agent already reads (`scripts/shared/transport_dto.py:63`), and `detail` stays as the display reason because the transport reads it (`scripts/shared/http_transport.py:184-186`). Needs confirmation that no other server's error envelope shape is affected; no other server is changed by this row.
- The code value is a registry member, so the handler passes the exception's code and not a name it invents; an exception with no code recorded falls back to the existing transport `tool` value (row 14).
- HTTP status codes stay unchanged: 403 for the authorization handler and 422 for the validation handler (`scripts/mcp_servers/shell/shell_server.py:133,141`), because this row changes the body, not the status mapping.
- Plan row 22 lists the endpoint test file as this row's companion.

## Design decisions
- `detail` and the code are separate fields: `detail` is display text, the code is the closed vocabulary value. That is the REQ-004 rule applied at the response boundary.
- The handlers read the code from the exception, so the mapping module stays the only place codes are named; the server does not hold a code table.
- The code is only written when the exception carries one, so an error with no recorded condition keeps the current body shape and the transport's `tool` fallback.

## Alternatives considered
- Put the code inside `detail` as a prefix: rejected, because the Agent parses `detail` as the reason (`scripts/shared/http_transport.py:184-186`) and a code inside display text is not a closed vocabulary value.
- Add a separate error-envelope key for the code: rejected as the plan's design decision, because `error_type` is already the carrier the transport and the Agent read, and a second name would need its own validation rule.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_server.py`
### Procedure
1. In `_on_shell_auth_error` (`scripts/mcp_servers/shell/shell_server.py:130-133`) and `_on_shell_validation_error` (`:136-141`), add the code the exception carries to the response body as `error_type`, keeping `detail` as the display reason.
2. Keep the status codes and the existing body keys unchanged.
3. Write no code when the exception has none, so the transport's `tool` fallback (row 14) still applies.

### Method
Response-body addition in the two exception handlers; no status mapping change, no new module.

### Details
- The handlers read the code attribute added by row 5, so this row lands after row 5 in the same release unit.
- No generated block carries the error envelope shape, so nothing here is a generated aggregate (`docs/22_mcp/mcp_02_01_endpoints-and-transport.md:72-75`).

### Companion test files
- `tests/mcp_servers/shell/test_shell_server_endpoints.py` (Plan row 22)
  - Procedure: add the code assertion to the error-envelope cases. The file pins the response body and `is_error` at `tests/mcp_servers/shell/test_shell_server_endpoints.py:108-124` and `:198-210` and has no `detail` assertion today, so the assertion is added rather than replaced. Build a request that raises `ShellAuthorizationError` with a recorded code so the asserted value comes from the exception, not from the test.
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q`.

## Compatibility considerations
- The endpoint tests currently assert `status_code == 200` for dispatched calls and `is_error` for tool errors (`:83,122,151,192,208`); those assertions stay valid because the status mapping is unchanged.
- `tests/mcp_servers/shell/test_shell_server_auth.py` asserts status codes only (`:39-46`), so it is unaffected.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

## Security considerations
- The code is a stable name from the closed registry; keeping raw exception text out of the machine-readable field is what keeps secrets out of the response and the audit record (`docs/91_security/security_01_architecture-and-trust-boundaries.md`, REQ-009, AC-5).

## Rollback considerations
N/A: revert the commit; the response shape is read by the transport parser (row 14), so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_server.py`, `uv run mypy scripts/mcp_servers/shell/shell_server.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q`.
- `uv run lint-imports` (10 contracts kept).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The error envelope carries the stable code for both shell handlers, `detail` stays the display reason, and the test asserts the code for one case per handler (REQ-009, REQ-010, AC-5).

## Out of Scope
- The code vocabulary and the exception-to-code mapping (row 3).
- The transport parser that validates the code against the registry (row 14).
- The documented response-body shape (row 31).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | UNK-04 (envelope key name) is the design decision recorded in Assumptions; needs confirmation that no other server's envelope shape is affected. Not blocking. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Companion is Plan row 22. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 31 of the Plan. |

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
- **Requirement ID**: REQ-009, REQ-010
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`, `tests/mcp_servers/shell/test_shell_server_endpoints.py`
