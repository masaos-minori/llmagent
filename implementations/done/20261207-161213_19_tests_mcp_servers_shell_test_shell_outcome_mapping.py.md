## Goal
Assert the mapping table, the conservative rule, the audit-outcome derivation, and the resource-cleanup check, so the single decision point row 4 creates is proven by cases rather than by inspection (REQ-002, REQ-003, REQ-006, REQ-011, REQ-015).

## Scope
**Release unit**: Outcome vocabulary and mapping
One new test file for row 4's module. The assertions cover the mapping and the leak check; the runner's own paths are covered by Plan row 20.

## Assumptions
- `tests/mcp_servers/shell/` has no mapping or leak test today (9 test files: `test_shell_command_arg_contract.py`, `test_shell_command_env.py`, `test_shell_config_baseline.py`, `test_shell_health_posture.py`, `test_shell_mcp_service.py`, `test_shell_security_validation.py`, `test_shell_server_auth.py`, `test_shell_server_endpoints.py`, `test_subprocess_runner.py`), so nothing is replaced; every assertion here is added.
- No test asserts that a completed non-zero exit is not `confirmed_not_applied`; that is the conservative-rule case this file adds (REQ-006, AC-3).
- Nothing proves pipe and task release today (UNK-03): `asyncio` closes pipe transports only when the process exits, so the leak case must run a real subprocess rather than a mock, and it carries `@pytest.mark.integration` so the coverage run and the full-suite selection treat it as the plan's `-m "not integration"` exclusion (`rules/toolchain.md` sections 6 and 7). The guard in `tests/conftest.py` is not triggered, because the case opens no production path.
- `tests/mcp_servers` outside `tests/mcp_servers/mdq` is not in `CLASSIFIED_AREAS` (`tools/check_test_taxonomy.py:66-70`: `tests/agent`, `tests/shared`, `tests/mcp_servers/mdq`), so no taxonomy marker is required by the gate; the cases carry `@pytest.mark.contract` with the requirement citation, matching the sibling module's `pytestmark` at `tests/mcp_servers/shell/test_shell_mcp_service.py:47`.
- `tests/mcp_servers/shell/test_shell_mcp_service.py` asserts the mapping's values through the service, so the mapping module's inputs are built from the typed process record (row 5), not from the four-value tuple.

## Design decisions
- Assert the table by constructing the process record for each terminal result and asserting the three returned values, so the table is read as data and a case that is added later cannot be missed.
- The conservative rule is asserted as a negative case as well as a positive one: a completed non-zero exit is `partially_applied` and is never `confirmed_not_applied`, which is the assertion the plan names as missing.
- The derivation rule is asserted through `scripts/shared/error_codes.py` (plan amendment row 35, `derive_audit_outcome()`), from the code alone, with no `is_error` input, so the test proves the rule does not read the wire flag (`scripts/agent/tool_audit.py:485` is the behavior this separates). The shell mapping module (row 4) is only a caller of the rule, so the assertion names the shared module that owns it.
- The leak case asserts three facts at the end of one call: no child process remains, the pipe transports are closed, and no pending task remains, rather than asserting the code path that performs the cleanup.

## Alternatives considered
- Assert pipe and task release through mock call counts: rejected, because a mock records an intended call, not a released resource, and AC-7 asks for a case that proves nothing remains.
- Put the mapping assertions in `tests/mcp_servers/shell/test_shell_mcp_service.py`: rejected, because that file is row 21 and asserts the service's shape; the mapping module has its own row and its own file.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_outcome_mapping.py` (new)
### Procedure
1. Create the module with the sibling shell test docstring shape, stating the requirement source (REQ-002, REQ-003, REQ-006, REQ-011, AC-2, AC-3, AC-7, AC-8).
2. Add one case per terminal result in the mapping table: zero exit, non-zero exit, signal exit, timeout, attributable resource-limit kill, spawn failure, unconfirmed termination.
3. Add the conservative-rule case: a completed non-zero exit after spawn maps to `partially_applied`, and `confirmed_not_applied` is asserted only for a failure proven before spawn (REQ-006, AC-3).
4. Add the derivation cases: a pre-spawn refusal code yields `rejected`, a post-spawn failure code yields `error`, a completed call yields `ok` (REQ-011, AC-3).
5. Add the attribution case for `resource_limit_exceeded` (the CPU-time and file-size signals). Per UNK-01 (resolved by the owner 2026-12-08), the unattributable case is asserted as termination kind `signal_exit` with code `unexpected_error`; no new code name is asserted, because REQ-009's fifteen-code set is unchanged.
6. Add `test_leak_check` (new) marked `integration`: after one call on the timeout path, no process, pipe, or task remains (REQ-003, AC-7).

### Method
Test-only change in one new file; one real-subprocess case for the leak check, the rest built from the typed process record.

### Details
- The attribution case is asserted as the owner resolved it (UNK-01, 2026-12-08): the two named signals produce `resource_limit_exceeded`, and an unattributable `RLIMIT_AS` death reports `signal_exit` with `unexpected_error`.
- If a `patch()` is added for the resource-limit signal, `tools/check_mock_patch_targets.py` must pass for it.
- The leak case keeps `@pytest.mark.integration` and is excluded from the local coverage selection; it is run once explicitly without the `-m "not integration"` filter (`uv run pytest tests/mcp_servers/shell/test_shell_outcome_mapping.py -q -k leak`) and that single run is recorded in the Execution Status notes.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is itself a test-only row with no companion.

## Compatibility considerations
- The file is new, so no existing assertion changes; `tests/mcp_servers/shell` must keep passing at its current baseline of 197 tests until the file lands (the plan's recorded 147 is stale).
- The leak case is excluded from the local coverage selection (`-m "not integration"`), so the module's coverage contribution is reported separately from the diff-cover run.

## Security considerations
- The conservative-rule case is the test that prevents a partially applied run from being recorded as proof that nothing happened, which is the safety property AC-3 states.

## Rollback considerations
N/A: delete the new file together with row 4's module, which it tests.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_outcome_mapping.py -q`.
- `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_mock_patch_targets.py` for any new patch, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.
- `uv run lint-imports` is unaffected by this row; the import-layer finding is recorded in row 15.

## Completion criteria
- Every terminal result and every code has an asserted case, the conservative rule is asserted as both a positive and a negative case, the derivation is asserted from the code, and the leak check proves no process, pipe, or task remains (REQ-002, REQ-003, REQ-006, REQ-011, REQ-015, AC-2, AC-3, AC-7, AC-8, AC-12).

## Out of Scope
- The runner's own termination paths (Plan row 20).
- The service's handler shape and audit record (Plan row 21).
- The response and transport assertions (Plan rows 23, 24).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-210000 | 20261208-212000 | Executed in the amended order. Created tests/mcp_servers/shell/test_shell_outcome_mapping.py with pytestmark contract and the requirement citation: one parametrized case per terminal result of the table read as data, the caller-recorded code read before the table, the conservative rule as a positive and a negative case, side_effect_applied asserted as spawn evidence with the unconfirmed termination excluded from the evidence set, the derivation cases read through scripts/shared/error_codes.py with no is_error input, and the attribution case asserting the two limit signals against SubprocessRunner.RESOURCE_LIMIT_SIGNALS plus the unattributable death as signal_exit with unexpected_error. The leak case asserts three facts at the end of one real-subprocess timeout call: the child is gone, the file-descriptor count returns to the baseline, and no pending task remains. |
| 2 | Add or update tests per Validation plan | N/A | — | — | This row is itself the test row, so the Validation plan is the run of the new file, recorded in step 3. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-212000 | 20261208-213000 | ruff format --check and ruff check pass on the new file; the CI mypy invocation reports no issues in 721 source files; check_docstrings, check_module_size, check_test_taxonomy, check_mock_patch_targets, generate_reference_table_check, and import-linter (10 kept, 0 broken) pass. The file passes 19 tests, and the leak case was run once explicitly without the -m filter (uv run pytest tests/mcp_servers/shell/test_shell_outcome_mapping.py -q -k leak: 1 passed, 18 deselected), then the whole file again with the same result, so the case is not flaky on two runs. run_validation_gates reports one finding, new_target_exists on this document, which is the expected post-execution state of a procedure whose target file it creates. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is rows 29 and 30 of the Plan, which have their own procedure documents. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | The unattributable resource-limit case could not be asserted with a code name: the plan's proposed signal-exit name was outside `ERROR_CODES`, so a case that asserted it would fail `validate_event()`. | Yes (2026-12-08) | Resolved by the owner (plan UNK-01): no new code; the unattributable death reports `signal_exit` with `unexpected_error`, a member of the unchanged fifteen-code set. |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-002, REQ-003, REQ-006, REQ-011, REQ-015
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `tests/mcp_servers/shell/test_shell_outcome_mapping.py`
