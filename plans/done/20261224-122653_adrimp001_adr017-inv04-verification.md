## Goal
- Make the verification of ADR-017 INV-04 truthful: cite the existing log-redaction mechanism and its tests, add a middleware-path test that no log record carries the token, and record the server-side residual gap as Partial.

## Priority
Medium

## Scope
- **In-Scope**: One new test, the ADR-017 Verification row for INV-04, the index row for INV-02 and INV-04 (split into two rows), and the regenerated invariant coverage manifest.
- **Out-of-Scope**: Middleware behavior, log formats, adding server-side redaction code, and ADR-017 Decision Details (companion Plan).
- **Dependencies**: The ADR-017 Decision Detail Plan edits the same ADR file and is applied after this one.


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
Cite what exists: `shared.logger.register_secret()` and its filter, with `tests/shared/test_logger.py` and `tests/integration/test_production_security_regression.py::test_mcp_auth_token_redacted_in_logs`. Add one behavior test over the tool-auth middleware (no header, wrong token, correct token) asserting the configured token is absent from captured log records. Split the index row so INV-02 stays Confirmed and INV-04 is Partial, naming the unverified scope: the server process does not register its own tool token with the redaction filter, so protection relies on no code logging it.

## Requirements
- `REQ-001`: A test shows that requests through `attach_auth_middleware()` (no header, wrong token, correct token) leave no captured log record containing the token.
- `REQ-002`: The ADR-017 Verification section and the index cite the redaction mechanism's tests and the new test for INV-04, and state INV-04 as Partial with the unverified scope.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/test_mcp_server_base.py` | Modify by adding one test to the `TestAttachAuthMiddleware` class. | No test captures logs on the middleware path. | `REQ-001`, `AC-1` | The class exists near line 258 and builds an app with `attach_auth_middleware` (checked in Step 3); the middleware emits no log on the auth path | itself | Verified |
| `docs/10_adr/adr_02_03_017_mcp-authentication.md` | Modify the Verification Automated Tests row for INV-02 and INV-04 (split INV-04 into its own row). | The row verifies only the exception wording. | `REQ-002`, `AC-2` | Verification table (checked in Step 3) | `tests/shared/test_logger.py` | Verified |
| `docs/10_adr/adr_01_index.md` | Modify the `ADR-017 INV-02, INV-04` row at line 257 (split into an INV-02 row and an INV-04 row). | The row marks INV-04 Confirmed. | `REQ-002`, `AC-2` | Line 257; the ADR-008 INV-19 row shows the Partial row format (checked in Step 3) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `registry/manifests/invariant_coverage.yaml` | Modify by regeneration with `uv run python tools/generate_reference_table.py --manifests`. | The manifest mirrors the index row and the commit hook rejects a stale one. | `REQ-002`, `AC-2` | The hook failure seen in the earlier ADR change (checked in Step 3) | N/A: generated | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/logger.py` | `register_secret()` and the redaction filter that INV-04 relies on. | `REQ-002` |
| `scripts/shared/mcp_config.py` | Registers every resolved auth token at config build (lines 419, 426). | `REQ-002` |
| `tests/integration/test_production_security_regression.py` | `test_mcp_auth_token_redacted_in_logs`, cited as redaction evidence. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the new test passes on current code and fails if a log call writes the token (checked by reading the middleware, not by mutating production code); `uv run pytest tests/mcp_servers/test_mcp_server_base.py -q` passes.
- `AC-2` (`REQ-002`): ADR-017 and the index cite the redaction tests and the new test for INV-04 with node ids that exist; INV-04 is Partial with the unverified scope; `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/check_adr_reference.py`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`: one test in `tests/mcp_servers/test_mcp_server_base.py` with three requests (no header, wrong token, correct token) and `caplog` at DEBUG on the root logger; run `uv run pytest tests/mcp_servers/test_mcp_server_base.py -q`.
- `REQ-002`: the matrix checker resolves each cited node id.

## Documentation Impact
- ADR-017 Verification section, the index, and the regenerated manifest (`REQ-002`); no Decision Detail or Approval text changes.

## Assumptions
- The tool-auth middleware writes no log line (Explicit in code), so the new test records current behavior.
- The Decision Detail Plan for ADR-017 follows this Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the server configuration loader registers the tool token with the redaction filter. | `register_secret` is not called in `scripts/mcp_servers/server.py`; the server config loader was not traced. | The implementer traces it in Step 3; the result decides the wording of the unverified scope. | False |
| UNK-02 | Whether the owner wants a code change registering the server-side token. | No owner statement. | Out of scope; file a follow-up if wanted. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/test_mcp_server_base.py` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_02_03_017_mcp-authentication.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_01_index.md` | Modify | Low | N/A | N/A | none |
| `registry/manifests/invariant_coverage.yaml` | Modify | Low | N/A | N/A | none |

## Design
- Decision: cite and test what exists; keep the code unchanged. Rejected: adding redaction registration now (a code change without an owner request).
- Path A: one test and three documentation or generated files; no interface change (checked in Step 3).
- Consumer scan: not applicable.

## Implementation steps
1. **Phase 1: Test**
   - [ ] Update `TestAttachAuthMiddleware` by adding the no-token-in-logs test (`REQ-001`; `tests/mcp_servers/test_mcp_server_base.py`).
2. **Phase 2: Documentation**
   - [ ] Update the INV-04 Verification row of ADR-017 (`REQ-002`; `docs/10_adr/adr_02_03_017_mcp-authentication.md`).
   - [ ] Update the index row, split into INV-02 and INV-04 (`REQ-002`; `docs/10_adr/adr_01_index.md`).
3. **Phase 3: Manifest and verification**
   - [ ] Update the manifest by running `uv run python tools/generate_reference_table.py --manifests`, then run the ADR checkers and `uv run python tools/run_validation_gates.py`; no deploy step (a test and documentation only; `REQ-002`; `registry/manifests/invariant_coverage.yaml`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/mcp_servers/test_mcp_server_base.py` | Unit | `uv run pytest tests/mcp_servers/test_mcp_server_base.py -q` | passes with the new test | Not run on host: the new test does not exist at plan time; hand off to code-implementation |
| ADR-017, index, manifest | Documentation checks | `uv run python tools/check_adr_invariant_matrix.py` and `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the new test passes trivially because nothing logs → **Mitigation**: it records current behavior and guards against a future log line; the Partial status states the residual gap.
- **Risk**: the split index row breaks the matrix checker format → **Mitigation**: copy the Partial row format of the ADR-008 INV-19 row and run the checker.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the middleware log test | Completed | — | 20261224-125409 |  |
| 2 | Update the ADR-017 and index verification | Completed | — | 20261224-125409 |  |
| 3 | Regenerate the manifest and verify | Completed | — | 20261224-125409 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-123446_01_tests_mcp_servers_test_mcp_server_base.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-123446_02_docs_10_adr_adr_02_03_017_mcp-authentication.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-123446_03_docs_10_adr_adr_01_index.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-123446_04_registry_manifests_invariant_coverage.yaml.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-122333_adrimp001_adr017-inv04-verification.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-122653
- **Evidence revision**: af41dd46631491d4377fb29676a384aab2b6549c
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes, Testing Expectations | `tests/mcp_servers/test_mcp_server_base.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Documentation Impact | `docs/10_adr/adr_02_03_017_mcp-authentication.md` | 2 | AC-2 | `tests/shared/test_logger.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Documentation Impact | `docs/10_adr/adr_01_index.md` | 2 | AC-2 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Documentation Impact | `registry/manifests/invariant_coverage.yaml` | 3 | AC-2 | N/A: documentation only | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-123446 -->
