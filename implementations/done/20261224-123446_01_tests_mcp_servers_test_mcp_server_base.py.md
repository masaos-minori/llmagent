## Goal
Add a test that the tool-auth middleware paths leave no log record carrying the token (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The `TestAttachAuthMiddleware` class, after `test_wrong_token_returns_401`.

## Assumptions
- `_make_test_app(token)` builds a FastAPI app with `attach_auth_middleware` and returns a TestClient (read at plan time).

- The tool-auth middleware writes no log line on the auth path (read in Step 3), so the new test records current behavior.
- Node ids used in the documents: `tests/shared/test_logger.py::TestAttachRedactionFilter::test_attached_filter_redacts_registered_secret`, `tests/shared/test_logger.py::TestExceptionRedaction::test_registered_secret_in_exception_text_is_redacted_plain`, `tests/integration/test_production_security_regression.py::test_mcp_auth_token_redacted_in_logs`, and the new `tests/mcp_servers/test_mcp_server_base.py::TestAttachAuthMiddleware::test_auth_paths_do_not_log_the_token`.

## Design decisions
- Send three requests (no header, a wrong token, the correct token) with `caplog` at DEBUG on the root logger and assert the token is absent from the captured text.

## Alternatives considered
- Registering the server-side tool token with the redaction filter now: rejected in the Plan Design (a code change without an owner request; recorded as the unverified scope).

## Implementation
### Target file
`tests/mcp_servers/test_mcp_server_base.py`

### Procedure
- Add to `TestAttachAuthMiddleware`, directly after `test_wrong_token_returns_401`, a method `test_auth_paths_do_not_log_the_token(self, caplog: pytest.LogCaptureFixture) -> None` with a docstring naming ADR-017 INV-04.
- Body: `import logging`; `token = "tok-adr017-inv04-do-not-log"`; `client = _make_test_app(token)`; inside `with caplog.at_level(logging.DEBUG):` send `client.get("/ping")`, `client.get("/ping", headers={"Authorization": "Bearer wrong-value"})`, and `client.get("/ping", headers={"Authorization": f"Bearer {token}"})`; then `assert token not in caplog.text` and `assert token not in "\n".join(caplog.messages)`.

### Method
- Use Edit anchored on the end of `test_wrong_token_returns_401`; read the method first to copy its indentation and style.

### Details
- Read `test_wrong_token_returns_401` first; the new method follows it. Keep the import of `logging` local to the method as the file already does elsewhere.
- Run `uv run pytest tests/mcp_servers/test_mcp_server_base.py -q`, `uv run ruff check tests/mcp_servers/test_mcp_server_base.py`, and `uv run mypy tests/mcp_servers/test_mcp_server_base.py`.

## Compatibility considerations
- A test and documentation only; the middleware, log formats, and the redaction mechanism are unchanged. Invariant IDs and Approval Records are untouched.

## Security considerations
N/A: no behavior change; the test only observes that no log record carries the token.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_mcp_server_base.py -q`
- `uv run ruff check tests/mcp_servers/test_mcp_server_base.py`
- `uv run mypy tests/mcp_servers/test_mcp_server_base.py`

## Completion criteria
- The test passes on current code and asserts the token is absent from captured log text.

## Out of Scope
- Production code.

- Middleware behavior, log formats, server-side redaction registration, ADR-017 Decision Details (companion Plan), and Approval Record bullets.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Applied; test, ADR checkers and gates pass |
| 2 | Run the checks named in `rules/tool-gates.md` and the targeted tests | Completed | — | — | Applied; test, ADR checkers and gates pass |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-122333_adrimp001_adr017-inv04-verification.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-122653_adrimp001_adr017-inv04-verification.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-123446
- **Related target files**: `tests/mcp_servers/test_mcp_server_base.py`
