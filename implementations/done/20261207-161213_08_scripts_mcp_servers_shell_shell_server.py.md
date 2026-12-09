## Goal
Report the stable code in the shell's error envelope, so the code the exception carries survives to the response boundary instead of being reduced to message text (REQ-009, REQ-010).

## Scope
**Release unit**: Code carrier and audit derivation
One server module: the two exception handlers. The response body shape is stated by the transport document (row 31); the code vocabulary is row 3.

## Assumptions
- The handlers build `{"detail": str(exc)}` today, so the code is lost at the boundary even though the exception carries the existing reason code (row 5).
- `_on_shell_auth_error` is `scripts/mcp_servers/shell/shell_server.py:171-174`.
- `_on_shell_validation_error` is `scripts/mcp_servers/shell/shell_server.py:177-182`.
- UNK-04 was resolved by the owner on 2026-12-07: `error_type` mirrors the existing field name the Agent already reads, `detail` stays the display reason, and no other server's error envelope shape is affected.
- `error_type` is the carrier name the plan keeps: it mirrors the field name the Agent already reads (`scripts/shared/transport_dto.py:63`).
- `detail` as a transport DTO field is `scripts/shared/transport_dto.py:127`.
- `detail` stays the display reason because the transport parses it (`scripts/shared/http_transport.py:184-186`).
- The code value is a registry member, so the handler passes the exception's existing reason code mapped to a REQ-009 domain code, not a name it invents; an exception with no code recorded falls back to the existing transport `tool` value (row 14).
- HTTP status codes stay unchanged: 403 for the authorization handler at `scripts/mcp_servers/shell/shell_server.py:173` and 422 for the validation handler at `scripts/mcp_servers/shell/shell_server.py:182`, because this row changes the body, not the status mapping.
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
1. In `_on_shell_auth_error` and `_on_shell_validation_error` (`scripts/mcp_servers/shell/shell_server.py:171-182`), add the code the exception carries to the response body under the existing carrier field name, keeping `detail` as the display reason.
2. The carrier field name is `error_type`, the field the Agent already reads (`scripts/shared/transport_dto.py:63`).
3. Keep the status codes and the existing body keys unchanged.
4. Write no code when the exception has none, so the transport's `tool` fallback (row 14) still applies.

### Method
Response-body addition in the two exception handlers; no status mapping change, no new module.

### Details
- The handlers read the existing `code` attribute, which row 5 keeps, so this row lands after rows 3 and 5 in the same release unit.
- No generated block carries the error envelope shape, so nothing here is a generated aggregate (`docs/22_mcp/mcp_02_01_endpoints-and-transport.md:72-75`).

### Companion test files
- `tests/mcp_servers/shell/test_shell_server_endpoints.py` (Plan row 22)
  - Procedure: add the code assertion to the error-envelope cases. `is_error` is pinned at `tests/mcp_servers/shell/test_shell_server_endpoints.py:141` and at 222, so the code assertion is added beside the existing pins.
  - The file has no `detail` assertion today, so the assertion is added rather than replaced; build a request that raises `ShellAuthorizationError` with a recorded code so the asserted value comes from the exception, not from the test.
  - Step 3b (2026-12-08): the file has no error-envelope case for either handler, so the cases are new, not extensions of existing ones. The authorization handler is reachable through `POST /v1/call_tool`, because `ShellAuthorizationError` is a `RuntimeError` (`scripts/mcp_servers/shell/shell_models.py:50`) and `dispatch_tool` re-raises it (`scripts/mcp_servers/dispatch.py:636-643`). The validation handler is not reachable through that endpoint, because `ShellValidationError` is a `ValueError` (`scripts/mcp_servers/shell/shell_models.py:65`) and `dispatch_tool` converts it to its own result before the exception handler runs (`scripts/mcp_servers/dispatch.py:619-634`, reporting `validation_error`), so that case calls the handler directly.
  - Step 3b (2026-12-08): the exact-shape response-body pin at `tests/mcp_servers/shell/test_shell_server_endpoints.py:168-176` is this row's work, because plan row 9 added `error_type` with the empty default, so the pinned body gained `"error_type": ""`.
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q`.

## Compatibility considerations
- The endpoint tests currently assert `status_code == 200` for dispatched calls at `tests/mcp_servers/shell/test_shell_server_endpoints.py:93,132,159,198,212`; those assertions stay valid because the status mapping is unchanged.
- `is_error` is asserted at 134, 214, and 237 in the same file, for tool errors and the disabled gate.
- `tests/mcp_servers/shell/test_shell_server_auth.py:39-46` asserts status codes only, so it is unaffected.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-190000 | 20261208-192000 | Implemented: _error_body at shell_server.py:173-186 builds the envelope with detail as the display reason and error_type as the code only when the exception carries one, so an error with no recorded reason keeps the current body shape and the transport fallback; the handlers read the code through code_for_exception and the field name through EXCEPTION_CODE_FIELD from scripts/shared/error_codes.py, so the server holds no code table. Statuses stay 403 at 187-191 and 422 at 193-197. Step 3b finding recorded before implementation: dispatch_tool intercepts a ValueError at dispatch.py:619-634, so the validation handler cannot be reached through POST /v1/call_tool and the endpoint reports the dispatcher's validation_error value instead; the authorization handler is reachable because ShellAuthorizationError is a RuntimeError that dispatch re-raises at 636-643. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-202202 | 20261208-192000 | Plan row 22's file gained TestErrorEnvelope at tests/mcp_servers/shell/test_shell_server_endpoints.py:226 with three contract cases: the reachable authorization envelope asserts cwd_not_allowed for the reason code the exception carries, the validation handler is called directly for argument_shape_not_allowed because the endpoint path cannot reach it, and an exception with no recorded code keeps the body as detail only. The exact-shape body pin at 168-176 gained error_type with the empty default, which plan row 9 added. New cases carry @pytest.mark.contract with the requirement citation; the is_error pins stay at 141 and 222. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-202202 | 20261208-192500 | ruff format --check and ruff check pass on both files; the CI mypy invocation (scripts/, tests/eventbus, tools) reports no issues in 721 source files, and the only error from checking the test file directly is a pre-existing tests/conftest.py:364 assignment outside the CI scope. import-linter reports 10 kept 0 broken, check_test_taxonomy and check_mock_patch_targets report no findings, and run_validation_gates passes. tests/mcp_servers/shell/test_shell_server_endpoints.py passes 11 tests. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 31 of the Plan, which has its own procedure document. |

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
