## Goal
Cite the redaction tests for INV-04 and state INV-04 as partially verified (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- The Verification section: the Automated Tests table (after the INV-02, INV-04 row) and one note line after the table.

## Assumptions
- The INV-02, INV-04 row stays as is; it verifies the exception wording.

- The tool-auth middleware writes no log line on the auth path (read in Step 3), so the new test records current behavior.
- Node ids used in the documents: `tests/shared/test_logger.py::TestAttachRedactionFilter::test_attached_filter_redacts_registered_secret`, `tests/shared/test_logger.py::TestExceptionRedaction::test_registered_secret_in_exception_text_is_redacted_plain`, `tests/integration/test_production_security_regression.py::test_mcp_auth_token_redacted_in_logs`, and the new `tests/mcp_servers/test_mcp_server_base.py::TestAttachAuthMiddleware::test_auth_paths_do_not_log_the_token`.

## Design decisions
- Add one table row for INV-04 with the redaction and middleware tests, and a note stating the unverified scope.

## Alternatives considered
- Registering the server-side tool token with the redaction filter now: rejected in the Plan Design (a code change without an owner request; recorded as the unverified scope).

## Implementation
### Target file
`docs/10_adr/adr_02_03_017_mcp-authentication.md`

### Procedure
- After the table row beginning `| An empty token raises, the message names the server and variable`, insert one row: `| A registered token is redacted from log output, including exception text and the Bearer header form, and the tool-auth middleware paths leave no log record carrying the token | INV-04 | Unit | Yes | ` followed by the four node ids listed in Assumptions, each in backticks and comma separated, then ` |`.
- After the last table row of Automated Tests, add the line: `INV-04 is partially verified: the server process does not register its own tool token with the redaction filter, so protection in server-side logs relies on no server code logging it (see the INV-04 row of the ADR index).`

### Method
- Use Edit; each insertion anchors on the unique row text.

### Details
- Do not edit the Invariants, Decision Details, or Approval Record. Keep the table column count (Test, Verifies, Type, Blocking, Implementation).

## Compatibility considerations
- A test and documentation only; the middleware, log formats, and the redaction mechanism are unchanged. Invariant IDs and Approval Records are untouched.

## Security considerations
N/A: no behavior change; the test only observes that no log record carries the token.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_invariant_matrix.py`
- `uv run python tools/check_adr_structure.py`

## Completion criteria
- The Verification section cites the four node ids and states the partial status.

## Out of Scope
- Decision Details 1 to 6 and INV statements.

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261224-122333_adrimp001_adr017-inv04-verification.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-122653_adrimp001_adr017-inv04-verification.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-123446
- **Related target files**: `docs/10_adr/adr_02_03_017_mcp-authentication.md`
