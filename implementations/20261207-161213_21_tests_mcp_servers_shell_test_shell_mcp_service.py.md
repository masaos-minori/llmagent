## Goal
Assert that the handler result carries the typed outcome, that the display text stays separate from the code, and that the audit record reports the derived outcome and code instead of the fixed `ok` (REQ-004, REQ-006, REQ-011).

## Scope
**Release unit**: Outcome vocabulary and mapping
One existing test file, reached through row 7's service. The mapping's own cases are Plan row 19; the response-envelope code assertion is Plan row 22.

## Assumptions
- The module carries `pytestmark = pytest.mark.contract` (`tests/mcp_servers/shell/test_shell_mcp_service.py:39`), so the added assertions are contract assertions, which `rules/toolchain.md` section 6 treats as blocking in CI.
- `tests/mcp_servers/shell/test_shell_mcp_service.py:811-827` pins the plain-text handler result; those assertions stay valid, because row 7 adds the pair without changing the formatted text. The pair form is asserted as an added case, not as a replacement.
- The audit-record test at `tests/mcp_servers/shell/test_shell_mcp_service.py:312-329` asserts `details_json` keys only, so the outcome and code assertions are added rather than replaced (REQ-011).
- The audit record is read through the shared audit-client fixture (`tests/mcp_servers/shell/test_shell_mcp_service.py:45-57`), so the assertion is on the contract event fields (`outcome`, `error_code`), not on the detail payload.
- `tests/mcp_servers/shell/test_shell_mcp_service.py:294-299` is the `ShellValidationError` case, which reaches the service before spawn; under the derivation rule that record is `rejected`, so the outcome assertion for that case is the pre-spawn case this row adds (REQ-011, AC-3).
- The recorded baseline for `tests/mcp_servers/shell` is 147 passed; the typed-record return shape (rows 5 and 6) must land in the same release unit, so this file cannot pass before all three land.

## Design decisions
- Assert the outcome and the code as contract fields and keep the display-text pins unchanged, so the test proves the separation REQ-004 states: the text is display, the code is the machine-readable fact.
- The handler assertion checks the pair's two values independently, so a handler that embeds the code in the text fails the test rather than passing it.
- `side_effect_applied` is asserted from the mapping's spawn evidence (REQ-008), so the dry-run preview case asserts false and the applied case asserts true from execution evidence, not from the tool's declared side-effect flag.

## Alternatives considered
- Replace the plain-text pins with pair assertions: rejected, because the formatted text is a documented display shape (`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`) and the plan states the text stays unchanged.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_mcp_service.py`
### Procedure
1. Add the handler pair case: the result is the text plus the outcome, and the text equals the format pinned at `tests/mcp_servers/shell/test_shell_mcp_service.py:811-827`.
2. Add the audit-record assertions for `outcome` and `error_code` to the existing record test (`tests/mcp_servers/shell/test_shell_mcp_service.py:312-329`), keeping the `details_json` key assertions.
3. Add the pre-spawn case for the validation denial (`tests/mcp_servers/shell/test_shell_mcp_service.py:294-299`) asserting the derived outcome `rejected`.
4. Add the post-spawn case for a completed non-zero exit asserting `error` and `nonzero_exit`, and the no-code case for the audit-persist failure asserting `audit_persist_failed` with the response unchanged (REQ-011, AC-3).
5. Add the `side_effect_applied` case from spawn evidence: preview false, applied true (REQ-008, AC-6).

### Method
Test-only change in one file; existing fixture and helper style, no new fixture. The file is large, so the change is line-level, not structural.

### Details
- The `TestKillPolicy` class is unaffected by row 7's wrapper removal, because it exercises the policy-aware path that stays.
- If a `patch()` is added for the audit client, `tools/check_mock_patch_targets.py` must pass for it.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is itself a test-only row with no companion.

## Compatibility considerations
- The `details_json` allow-list does not change, so `tests/mcp_servers/shell/test_shell_mcp_service.py:322-329` stays valid; the outcome and code are contract fields, not detail keys.
- `tests/mcp_servers/shell/test_shell_server_endpoints.py` (Plan row 22) asserts the response body and `is_error`; those assertions stay valid, and the code assertion is added there.
- `tests/mcp_servers/shell` must keep passing at the recorded baseline of 147 tests once rows 5, 6, and 7 land.

## Security considerations
- The audit-record assertion is what prevents a completed run that failed in its own terms from being recorded as `ok`, which is the record-level safety property AC-3 states.

## Rollback considerations
N/A: revert the commit together with row 7, which defines the behaviors these tests assert.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the recorded baseline of 147 passed.
- `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_mock_patch_targets.py` for any new patch, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The handler pair is asserted with unchanged display text, the audit record asserts the derived outcome and the code, and `side_effect_applied` is asserted from execution evidence (REQ-004, REQ-006, REQ-011, AC-1, AC-3, AC-5, AC-6).

## Out of Scope
- The mapping table itself (Plan row 19).
- The response model and the transport parser (Plan rows 23, 24).
- The error-envelope code assertion, which is Plan row 22.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on rows 5, 6, and 7 in the same release unit. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is itself the test row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is rows 29 and 30 of the Plan. |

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
- **Requirement ID**: REQ-004, REQ-006, REQ-011
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `tests/mcp_servers/shell/test_shell_mcp_service.py`
