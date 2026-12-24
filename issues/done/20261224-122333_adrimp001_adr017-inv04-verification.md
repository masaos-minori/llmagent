# Verify that MCP tokens never reach logs or audit records (ADR-017 INV-04)

## Priority
Medium

## Summary
ADR-017 INV-04 states that a token value never appears in log output or audit records, but the only verification asserts the wording of the `require_auth_token()` exception. Add a test of the log and audit paths, or record INV-04 as partially verified.

## Background
- ADR-017 INV-04: "A token value MUST NOT appear in log output or audit records; startup failure messages name only the server and the variable."
- The Verification table maps INV-02 and INV-04 to `tests/mcp_servers/test_require_auth_token.py` (`test_message_names_the_server_and_variable` and three siblings), which check the exception message only (Explicit in code: `rg -n "INV-04" docs/10_adr/adr_02_03_017_mcp-authentication.md`).
- No test captures logs while a request with a Bearer header passes the middleware; the only `caplog` use near the middleware tests (`tests/mcp_servers/test_mcp_server_base.py`, the SystemExit test) is unrelated (Explicit in code).
- A scan for logger calls that mention a token or the Authorization header under `scripts/mcp_servers`, `scripts/agent/startup_validation.py`, and the agent config modules found none (`rg -n "logger\.\w+\(.*(token|Authorization)"`); that is a grep, not a proof, so the absence of a leak is Needs confirmation.
- The ADR-017 Known Deviations section says "Not applicable".
- Adversarial verification (2026-12-24, issue-to-plan): the claim is partly refuted. A log redaction mechanism exists: `shared.logger.register_secret()` and the redaction filter; `scripts/shared/mcp_config.py` registers every resolved `auth_token` and control token (lines 419 and 426), `scripts/shared/http_transport.py` and `scripts/mcp_servers/control_api.py` register theirs, and tests exist: `tests/shared/test_logger.py` (redaction of registered secrets, including exception text) and `tests/integration/test_production_security_regression.py::test_mcp_auth_token_redacted_in_logs` (Explicit in code: `rg -n "register_secret" scripts tests`). ADR-017 neither cites this mechanism nor those tests.
- The tool-auth middleware itself writes no log line and no audit record (`scripts/mcp_servers/server.py` `_auth_middleware` returns 401 or calls `call_next`; the only logger call in that function group is the idempotency warning, which names the tool, not a header) (Explicit in code).
- Residual gap (Strongly implied by code): the server process reads its own token through the server configuration and `require_auth_token()`; `scripts/mcp_servers/server.py` does not call `register_secret()` for the tool token, so redaction of the tool token in server-side logs relies on no code logging it. Needs confirmation whether the server configuration loader registers it.

## Problem
INV-04 is verified only by the exception wording, while an existing redaction mechanism and its tests are not cited; the server-side tool token may not be registered with the redaction filter, so a future log line in a server process could leak it.

## Reason for Change
INV-04 is a security statement. The gap costs one test or one honest status word; no time pressure, but the exposure grows with every new log line in the request path.

## Implementation Intent
First cite the existing redaction mechanism and tests in INV-04's verification. Then decide the residual gap: either register the server-side tool token with the redaction filter (a code change) or add a behavior test that sends authorized and unauthorized requests through the middleware with a known token and asserts that no captured log record contains it. If the owner prefers not to add a test now, record INV-04 as partially verified in the ADR and the index row.

## Target Files or Areas
- `docs/10_adr/adr_02_03_017_mcp-authentication.md`
- `docs/10_adr/adr_01_index.md` (INV-04 row of ADR-017)
- `tests/mcp_servers/test_mcp_server_base.py` (new test, or a new file next to `tests/mcp_servers/test_require_auth_token.py`)

## Required Changes
- Add a log-capture test over the middleware path (success, 401, empty-token startup failure) asserting the token value is absent.
- Add the audit-record assertion only if an audit record is produced on that path (Needs confirmation: read the audit client use in `scripts/mcp_servers/server.py`).
- Update the INV-04 verification text in the ADR and the index row to cite the new test, or mark the status Partial with the missing scope named.

## Constraints
- Do not change middleware behavior; the test records current behavior.
- The ADR change is a Verification-section edit, not Approval text.

## Acceptance Criteria
- A test fails if a logger call or audit record contains the configured token value on the middleware paths.
- INV-04 cites a test that exercises logs, or is marked Partial with the gap named.
- `uv run python tools/check_adr_invariant_matrix.py` and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
`uv run pytest tests/mcp_servers -q`; ruff and mypy on the touched test file.

## Documentation Impact
ADR-017 Verification table and the index row; invariant coverage manifest regenerated with `uv run python tools/generate_reference_table.py --manifests`.

## Out of Scope
- Changing log formats or adding redaction code.
- The Decision Details of ADR-017 (see the companion issue).

## Dependencies
- N/A: none (sibling check: `uv run python tools/view_workitem.py list --dir all --since 20261124 --grep "auth_token|ADR-017"` found no open item).

## Unresolved Questions
- Whether an audit record is written on the middleware path is Needs confirmation.
- Whether other modules log request headers (for example uvicorn access logs) is 不明.

## AI Implementation Instruction
Test behavior only; do not modify production code. Stop and report if a leak is found (that becomes a High defect issue).

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-122333
- **Related target files**: `docs/10_adr/adr_02_03_017_mcp-authentication.md`, `docs/10_adr/adr_01_index.md`, `tests/mcp_servers/test_require_auth_token.py`
