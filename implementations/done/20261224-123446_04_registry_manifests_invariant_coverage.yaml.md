## Goal
Regenerate the invariant coverage manifest from the index (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- The generated manifest; no hand edit.

## Assumptions
- The manifest is generated from the index rows; the commit hook rejects a stale one.

- The tool-auth middleware writes no log line on the auth path (read in Step 3), so the new test records current behavior.
- Node ids used in the documents: `tests/shared/test_logger.py::TestAttachRedactionFilter::test_attached_filter_redacts_registered_secret`, `tests/shared/test_logger.py::TestExceptionRedaction::test_registered_secret_in_exception_text_is_redacted_plain`, `tests/integration/test_production_security_regression.py::test_mcp_auth_token_redacted_in_logs`, and the new `tests/mcp_servers/test_mcp_server_base.py::TestAttachAuthMiddleware::test_auth_paths_do_not_log_the_token`.

## Design decisions
- Run the generator; do not edit the file by hand.

## Alternatives considered
- Registering the server-side tool token with the redaction filter now: rejected in the Plan Design (a code change without an owner request; recorded as the unverified scope).

## Implementation
### Target file
`registry/manifests/invariant_coverage.yaml`

### Procedure
- Run `uv run python tools/generate_reference_table.py --manifests` after document 03 is applied.

### Method
- Run the command and review `git diff registry/manifests/invariant_coverage.yaml`.

### Details
- The diff must show only the split INV-02 and INV-04 entries.

## Compatibility considerations
- A test and documentation only; the middleware, log formats, and the redaction mechanism are unchanged. Invariant IDs and Approval Records are untouched.

## Security considerations
N/A: no behavior change; the test only observes that no log record carries the token.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --manifests` (second run produces no diff)
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The manifest matches the index and the gates pass.

## Out of Scope
- Any other manifest.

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
- **Related target files**: `registry/manifests/invariant_coverage.yaml`
