## Goal
Assert the normalized vector across the service stages and replace the assertions that preserve the removed behaviors (REQ-001, REQ-002, REQ-007, REQ-008, REQ-014).

## Scope
**Release unit**: normalized input form
One test file, reached through row 5's service. This row is generated as its own document because the plan lists two test rows for row 5 and this one carries its own design decisions: the cross-stage equality assertions and the replacement of three behavior-preserving tests.

## Assumptions
- The module carries `pytestmark = pytest.mark.contract` (`tests/mcp_servers/shell/test_shell_mcp_service.py:39`), so the replaced assertions become contract assertions, which `rules/toolchain.md` section 6 treats as blocking in CI.
- `test_no_filters_returns_env_unchanged` (`tests/mcp_servers/shell/test_shell_mcp_service.py:118-119`) is marked `@pytest.mark.characterization` and keeps its marker: it asserts environment pass-through for a request with no filters, which this Plan does not remove, and the plan cites it as pass-through in the module docstring (`:7`) without a requirement source. Plan 001 REQ-006 does not contradict this test's assertion for its input.
- `TestInitSandbox` (`tests/mcp_servers/shell/test_shell_mcp_service.py:234-250`) already asserts the `none` backend rejection, so the aligned backend set from row 2 does not change this file; the plan's step 3 cites it through that class.
- The plan's step 4 cites rows 5, 16, 18 for the replacements; row 18 is the cross-stage equality and the three replaced tests.
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- Assert stage equality through the same request object rather than reconstructing the vector at each stage, so a stage that re-derives the vector from a string is caught by the test rather than by inspection.
- Replace, not extend, the three behavior-preserving tests: keeping them alongside the fail-closed assertions would pin both the old and the new behavior.

## Alternatives considered
- Mark this module `characterization` because its docstring describes observed wiring: rejected, since the module already carries the contract marker and the replaced assertions state the plan's required behavior, not observed behavior.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_mcp_service.py`
### Procedure
1. Add the cross-stage equality test: the normalized vector read at preview, approval, policy, audit identity, and execution is the same object for the same request (REQ-001, AC-1).
2. Replace `TestResolveCwd.test_none_without_default_returns_none` (`tests/mcp_servers/shell/test_shell_mcp_service.py:197`) with the required-CWD assertion.
3. Replace `TestCheckCommand.test_invalid_command_string_raises_400` (`tests/mcp_servers/shell/test_shell_mcp_service.py:294`) with the argv-only cases, since `command` no longer parses.
4. Replace `test_nonroot_execution_user_logs_warning` (`tests/mcp_servers/shell/test_shell_mcp_service.py:520`) with the identity-failure assertion (fail closed, no warning-and-continue).
5. Update the 10 `ShellRunRequest(command=...)` constructions (`tests/mcp_servers/shell/test_shell_mcp_service.py:290-697`) to `argv`.

### Method
Test-only change in one file; existing fixture and helper style, no new fixture. The file is 35,697 B, so the change is line-level, not structural.

### Details
- `TestInitSandbox` is left unchanged; it is the existing assertion of the accepted backend set.
- If a `patch()` is added for the identity failure, `tools/check_mock_patch_targets.py` must pass for it.

### Companion test files
N/A: this row is itself a test-only row with no companion.

## Compatibility considerations
- The 10 constructions are the module's own helpers, so no other test file is affected by the change.
- `tests/mcp_servers/shell/test_shell_command_arg_contract.py` is row 16 and has its own coverage through row 5's document.

## Security considerations
- The cross-stage equality assertion is what prevents a stage from re-deriving the vector from a raw string after the model removes `command`, which is the divergence AC-1 closes.

## Rollback considerations
N/A: revert the commit together with row 5, which defines the behavior these tests assert.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the recorded baseline of 147 passed.
- `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_mock_patch_targets.py` for any new patch, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The cross-stage equality test passes, the three preserved behaviors are asserted as fail-closed, and no test in this file asserts a `command` string input (REQ-001, REQ-002, REQ-007, REQ-008, REQ-014, AC-1, AC-4, AC-5, AC-9).

## Out of Scope
- The service implementation of the denials (row 5).
- The environment pass-through test, which keeps its characterization marker.
- The argument-contract test file (row 16).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; this row is itself a test row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - documentation is out of scope for this row (rows 25-29 own it). |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-007, REQ-008, REQ-014 (the normalized vector, required CWD, fail-closed identity, and the replaced assertions)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `tests/mcp_servers/shell/test_shell_mcp_service.py`
