## Goal
Assert that the handler result carries the typed outcome, that the display text stays separate from the code, and that the audit record reports the derived outcome and code instead of the fixed `ok` (REQ-004, REQ-006, REQ-011).

## Scope
**Release unit**: Outcome vocabulary and mapping
One existing test file, reached through row 7's service. The mapping's own cases are Plan row 19; the response-envelope code assertion is Plan row 22.

## Assumptions
- The module carries `pytestmark = pytest.mark.contract` (`tests/mcp_servers/shell/test_shell_mcp_service.py:47`), so the added assertions are contract assertions, which `rules/toolchain.md` section 6 treats as blocking in CI.
- `tests/mcp_servers/shell/test_shell_mcp_service.py:868-884` (`test_fmt_run_command_formats_success_result`, `ShellRunResponse` at `:869`) pins the plain-text handler result; those assertions stay valid, because row 7 adds the pair without changing the formatted text. The pair form is asserted as an added case, not as a replacement.
- The audit-record test at `tests/mcp_servers/shell/test_shell_mcp_service.py:340-356` (`TestWriteAuditLog`, `:339`) asserts `details_json` keys only (`:350`), so the outcome and code assertions are added rather than replaced (REQ-011).
- The audit record is read through the shared audit-client fixture (`tests/mcp_servers/shell/test_shell_mcp_service.py:52-67`), so the assertion is on the contract event fields (`outcome`, `error_code`), not on the detail payload.
- `tests/mcp_servers/shell/test_shell_mcp_service.py:318-322` and `:324-328` are the `ShellValidationError` cases, which reach the service before spawn (`:294-299` is the firejail case, not a validation-denied case); under the derivation rule those records are `rejected`, so the outcome assertion for them is the pre-spawn case this row adds (REQ-011, AC-3). Each case keeps its existing `exc.value.code` reason-code assertion (`:321`, `:327`); the REQ-009 domain code is the mapped value, asserted as an added case.
- The current baseline for `tests/mcp_servers/shell` is 197 passed (the plan's recorded 147 is stale); the typed-record return shape (rows 5 and 6) must land in the same release unit, so this file cannot pass before all three land.
- Step 3b (2026-12-08): after rows 6 and 7 landed, 17 of this file's pins fail, and they are this row's work, not a regression to fix elsewhere. `timed_out` is no longer a `TimeoutError` branch in the service; it is the record's termination kind, so the timeout pins assert the termination kind the mapping reads, and `truncated` is the flag `truncate_output` recorded on the record. The pins are reworked to the new shape; the asserted facts stay.
- Step 3b (2026-12-08), pre-spawn case: the two validation-denial pins call `_check_command`, which raises before the plan is built, so no audit record exists for them and the added assertion is the mapped REQ-009 code and the derived outcome at the decision point, not a written event. The written record for a denied call is the emission path's, asserted in `tests/mcp_servers/shell/test_shell_server_endpoints.py` (Plan row 22).
- Step 3b (2026-12-08), display pins: the pins that read the value `fmt_run_command` returns read the typed result's `text` field, since row 7 changed the handler return to `HandlerExecutionResult`; the pinned text itself is unchanged.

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
1. Add the handler typed-result case: the result is the typed handler result row 10 defines (`HandlerExecutionResult`, `scripts/mcp_servers/dispatch.py:69-82`), its `text` field equals the format pinned at `tests/mcp_servers/shell/test_shell_mcp_service.py:868-884`, and the outcome, code, and execution evidence are asserted as separate fields (Step 3b 2026-12-08; the pins at `:868-884` assert plain text returned by a side-effecting tool entry, so they are not replaced).
2. Add the audit-record assertions for `outcome` and `error_code` to the existing record test (`tests/mcp_servers/shell/test_shell_mcp_service.py:340-356`), keeping the `details_json` key assertions.
3. Add the pre-spawn case for the validation denial (`tests/mcp_servers/shell/test_shell_mcp_service.py:318-322`, `:324-328`) asserting the derived outcome `rejected`.
4. Add the post-spawn case for a completed non-zero exit asserting `error` and `nonzero_exit`, and the no-code case for the audit-persist failure asserting `audit_persist_failed` with the response unchanged (REQ-011, AC-3).
5. Add the `side_effect_applied` case from spawn evidence: preview false, applied true (REQ-008, AC-6).
6. Rework the pins the executed rows 6 and 7 break (Step 3b 2026-12-08, 17 pins). Two causes:
   - `_write_audit_log` now takes the process record and the mapping result (`scripts/mcp_servers/shell/shell_service.py:442-496`), so the three calls in `TestWriteAuditLog` (`:340-356`, `:358-372`, `:374-385`) must pass a `ShellProcessResult`; the assertions on the record fields stay.
   - The runner awaits the stream reads (`scripts/mcp_servers/shell/subprocess_runner.py:274-286`), so a mock process built as a bare `MagicMock` with only `communicate` cannot be awaited. Add one helper that builds a mock process with awaitable stream readers, and use it in `TestRunCommandAuditLog` (`:393-411`, `:433-452`), `TestOutputTruncation` (`:460-481`), `TestExitCodeResolution` (`:488-502`, `:505-520`), `TestKillPolicy` (`:668-690`, `:693-719`), `TestSingleNormalizedPlan` (`:722-748`), and `TestDryRun` (`:822-839`, `:841-865`, `:868-884`, `:886-900`, `:903-915`); the assertions themselves do not change, only the mock shape.

### Method
Test-only change in one file; existing fixture and helper style, no new fixture. The file is large, so the change is line-level, not structural.

### Details
- The `TestKillPolicy` class is unaffected by row 7's wrapper removal, because it exercises the policy-aware path that stays.
- Step 3b (2026-12-08): the helper is two functions, `_make_stream` for the awaitable reader and `_make_mock_proc` for the process, plus `_pending_read` for the state the timeout pins need. A pending reader must use an async side_effect, because a non-async side_effect that returns a coroutine is not awaited by `AsyncMock`.
- If a `patch()` is added for the audit client, `tools/check_mock_patch_targets.py` must pass for it.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is itself a test-only row with no companion.

## Compatibility considerations
- The `details_json` allow-list does not change (`scripts/audit_store/events.py:116`), so the `details_json` assertions in `tests/mcp_servers/shell/test_shell_mcp_service.py:340-356` stay valid; the outcome and code are contract fields, not detail keys.
- `tests/mcp_servers/shell/test_shell_server_endpoints.py` (Plan row 22) asserts the response body and `is_error`; those assertions stay valid, and the code assertion is added there.
- `tests/mcp_servers/shell` must keep passing at its current baseline of 197 tests once rows 5, 6, and 7 land (the plan's recorded 147 is stale).

## Security considerations
- The audit-record assertion is what prevents a completed run that failed in its own terms from being recorded as `ok`, which is the record-level safety property AC-3 states.

## Rollback considerations
N/A: revert the commit together with row 7, which defines the behaviors these tests assert.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the current baseline of 197 passed (the plan's recorded 147 is stale).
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-223000 | 20261208-231000 | Executed in the amended order. Added: the handler typed-result case that asserts text, outcome, code, and side_effect_applied as separate fields and that the code is not embedded in the text; the audit-record outcome and error_code assertions on the existing record test; the post-spawn nonzero-exit case asserting error and nonzero_exit; the audit-persist-failure cases asserting audit_persist_failed with the response unchanged; the pre-spawn denial case asserting the mapped code and the derived outcome rejected; and the side_effect_applied cases, preview false from no spawn and applied true from execution evidence. Reworked the 17 pins: the three TestWriteAuditLog calls pass a ShellProcessResult and the mapping result, and the mock processes are built with awaitable stream readers through the new helpers. The display pins read the typed result's text field. The pre-spawn assertion is the derived outcome at the decision point because _check_command raises before the plan is built, so no record exists for it. |
| 2 | Add or update tests per Validation plan | N/A | — | — | This row is itself the test row, so the Validation plan is the run of the file, recorded in step 3. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-231000 | 20261208-232500 | The file passes 60 tests, and three consecutive runs returned the same result. tests/mcp_servers/shell passes 242 with 6 integration cases deselected, which clears procedure 07 step 3. ruff format --check, ruff check, check_docstrings, check_module_size, check_test_taxonomy, check_mock_patch_targets, and run_validation_gates pass; mypy on the file reports no error of its own, only the pre-existing tests/conftest.py:364 assignment error outside the CI scope. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is rows 29 and 30 of the Plan, which have their own procedure documents. |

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
