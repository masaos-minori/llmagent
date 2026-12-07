## Goal
Assert the mapping table, the conservative rule, the audit-outcome derivation, and the resource-cleanup check, so the single decision point row 4 creates is proven by cases rather than by inspection (REQ-002, REQ-003, REQ-006, REQ-011, REQ-015).

## Scope
**Release unit**: Outcome vocabulary and mapping
One new test file for row 4's module. The assertions cover the mapping and the leak check; the runner's own paths are covered by Plan row 20.

## Assumptions
- `tests/mcp_servers/shell/` has no mapping or leak test today (8 files: `test_shell_command_arg_contract.py`, `test_shell_command_env.py`, `test_shell_health_posture.py`, `test_shell_mcp_service.py`, `test_shell_security_validation.py`, `test_shell_server_auth.py`, `test_shell_server_endpoints.py`, `test_subprocess_runner.py`), so nothing is replaced; every assertion here is added.
- No test asserts that a completed non-zero exit is not `confirmed_not_applied`; that is the conservative-rule case this file adds (REQ-006, AC-3).
- Nothing proves pipe and task release today (UNK-03): `asyncio` closes pipe transports only when the process exits, so the leak case must run a real subprocess rather than a mock, and it carries `@pytest.mark.integration` so the coverage run and the full-suite selection treat it as the plan's `-m "not integration"` exclusion (`rules/toolchain.md` sections 6 and 7). The guard in `tests/conftest.py` is not triggered, because the case opens no production path.
- `tests/mcp_servers` is outside the classified areas (`tools/check_test_taxonomy.py` classifies `tests/agent` and `tests/shared` only), so no taxonomy marker is required by the gate; the cases carry `@pytest.mark.contract` with the requirement citation, matching the sibling `tests/mcp_servers/shell/test_shell_mcp_service.py:39`.
- `tests/mcp_servers/shell/test_shell_mcp_service.py` asserts the mapping's values through the service, so the mapping module's inputs are built from the typed process record (row 5), not from the four-value tuple.

## Design decisions
- Assert the table by constructing the process record for each terminal result and asserting the three returned values, so the table is read as data and a case that is added later cannot be missed.
- The conservative rule is asserted as a negative case as well as a positive one: a completed non-zero exit is `partially_applied` and is never `confirmed_not_applied`, which is the assertion the plan names as missing.
- The derivation rule is asserted from the code alone, with no `is_error` input, so the test proves the rule does not read the wire flag (`scripts/agent/tool_audit.py:485` is the behavior this separates).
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
5. Add the attribution case for `resource_limit_exceeded` (the CPU-time and file-size signals). The unattributable case is not asserted with a code, because the plan's proposed name for it is not a registry member (UNK-01, Blocker Log); the test asserts only the evidence the parent has.
6. Add `test_leak_check` (new) marked `integration`: after one call on the timeout path, no process, pipe, or task remains (REQ-003, AC-7).

### Method
Test-only change in one new file; one real-subprocess case for the leak check, the rest built from the typed process record.

### Details
- The attribution case is asserted only after UNK-01 is confirmed by the owner; until then the case asserts the two named signals as the documented condition, which is what row 4 implements.
- If a `patch()` is added for the resource-limit signal, `tools/check_mock_patch_targets.py` must pass for it.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is itself a test-only row with no companion.

## Compatibility considerations
- The file is new, so no existing assertion changes; `tests/mcp_servers/shell` must keep passing at the recorded baseline of 147 tests until the file lands.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | The attribution case depends on UNK-01 being confirmed by the owner; not blocking for the other cases. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is itself the test row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is rows 29 and 30 of the Plan. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | The unattributable resource-limit case cannot be asserted with a code name until the owner decides it: the plan's proposed signal-exit name is outside `ERROR_CODES`, so a case that asserts it would fail `validate_event()`. This document asserts only the evidence the parent has for that case. | No | — |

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
