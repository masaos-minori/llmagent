## Goal
Assert the shell code set as a subset of the registry and one case per code, so the vocabulary row 3 declares is proven against the contract registry (REQ-009, REQ-015).

## Scope
**Release unit**: Outcome vocabulary and mapping
One new test file for row 3's module. The assertions test the vocabulary and the exception-to-code step only.

## Assumptions
- No test covers the shell code vocabulary today: `tests/mcp_servers/shell/` has 9 test files (`test_shell_command_arg_contract.py`, `test_shell_command_env.py`, `test_shell_config_baseline.py`, `test_shell_health_posture.py`, `test_shell_mcp_service.py`, `test_shell_security_validation.py`, `test_shell_server_auth.py`, `test_shell_server_endpoints.py`, `test_subprocess_runner.py`) and none asserts a code set.
- The comparable pattern is `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py:66-82`: `test_vocabulary_is_closed` (`:66`) asserts the set equality, and `test_every_mapped_code_is_in_the_closed_set` (`:80`) asserts the subset relation against `ERROR_CODES`. This file follows that shape for the shell set.
- `tests/mcp_servers` outside `tests/mcp_servers/mdq` is not in `CLASSIFIED_AREAS` (`tools/check_test_taxonomy.py:66-70`: `tests/agent`, `tests/shared`, `tests/mcp_servers/mdq`), so no taxonomy marker is required by the gate; the new cases carry `@pytest.mark.contract` with the requirement citation, matching the sibling module's `pytestmark` at `tests/mcp_servers/shell/test_shell_mcp_service.py:47`, so they appear in the CI contract section (`rules/toolchain.md` section 6).
- The subset relation is asserted against `ERROR_CODES` as the plan states, so the assertion reads the live set from `scripts/shared/error_codes.py` (plan amendment row 35, the source `scripts/audit_store/events.py` derives from) rather than a copied list; the codes row 2 adds are read through the same import.

## Design decisions
- Assert the subset relation and the set equality separately: the subset proves the shell set is inside the registry, and the equality pins that no code is added silently.
- One case per code through a parametrized mapping call, so each name is asserted individually rather than by iterating the set, which would let a code with no mapping pass.
- The parametrized cases cover only the codes a reason code can produce. The three member-only codes have no reason-code source, so their case is membership in the shell set; inventing a reason code for them would assert a vocabulary entry `SECURITY_REASON_CODES` does not have.
- The test does not assert message text, because REQ-009 states that the code replaces message parsing; an assertion on text would re-introduce the dependency this Plan removes.

## Alternatives considered
- Assert the subset only through the existing mdq test: rejected, because the mdq test asserts the mdq set, and AC-8 requires every shell code to have a case.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_error_codes.py` (new)
### Procedure
1. Create the module with the file-name and docstring shape of the sibling shell test modules, stating the requirement source (REQ-009, AC-5, AC-8).
2. Add `test_shell_subset_of_registry` (new): every member of `SHELL_DOMAIN_ERROR_CODES` is in `ERROR_CODES` as read from `scripts/shared/error_codes.py` (plan amendment row 35; the same set `scripts/audit_store/events.py:64` derives).
3. Add the set-equality case for the shell vocabulary, following `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py:66-78`.
4. Add one parametrized case per code asserting `code_for_exception()` returns that name for the reason code that resolves through `REASON_CODE_TO_DOMAIN_CODE`, following the coverage assertion pattern at `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py:80-82`. Only the codes the mapping can produce from a reason code are parametrized; `environment_not_allowed`, `sandbox_unavailable`, and `idempotency_key_required` have no reason-code source (procedure 03, owner decision 2026-12-08), so they are asserted as members of the shell set, not as mapping results.
5. Add the case for the caller-named condition: `REASON_SYMLINK_ESCAPE` with `condition="command_not_allowed"` and with `condition="cwd_not_allowed"` returns each name, the mapping returns `unexpected_error` for a shared reason code when the caller names no condition, and a `condition` outside the shell set or a condition passed on a `ShellValidationError` raises `ValueError`.

### Method
Test-only change in one new file; existing helper style, no new fixture, no mock patch beyond the exception objects the module builds.

### Details
- The process-result codes (`timeout`, `termination_unconfirmed`, `resource_limit_exceeded`, `spawn_failed`, `nonzero_exit`) are asserted through the mapping test in Plan row 19, because row 3's module maps exceptions only; this file asserts that those names are members of the shell set.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is itself a test-only row with no companion.

## Compatibility considerations
- The file is new, so no existing assertion changes; `tests/mcp_servers/shell` must keep passing at its current baseline of 197 tests until the file lands (the plan's recorded 147 is stale).
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` is unaffected: no tool, field, or dispatch key changes.

## Security considerations
- The subset assertion is what prevents a shell code from being added outside the closed registry, which is the condition AC-5 protects.

## Rollback considerations
N/A: delete the new file together with row 3's module, which it tests.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_error_codes.py -q`.
- `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_mock_patch_targets.py` for any new patch, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The shell set is asserted as a subset of `ERROR_CODES`, the equality is pinned, and every shell code has one case (REQ-009, REQ-015, AC-5, AC-8, AC-12).

## Out of Scope
- The mapping from a process result to a code (row 4, asserted by Plan row 19).
- The codes row 2 adds to the registry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-203000 | 20261208-204500 | Executed in the amended order because procedures 20 and 21 unblock rows 6 and 7. Created tests/mcp_servers/shell/test_shell_error_codes.py with pytestmark contract and the requirement citation, the subset assertion against scripts/shared/error_codes.py, the set equality for the fifteen shell codes, the three member-only codes asserted as members, the process-result codes asserted as members, coverage of every entry of the shared reason-code table, and one parametrized case per code. The caller-named condition cases assert REASON_SYMLINK_ESCAPE with command_not_allowed and cwd_not_allowed, the unclassified fallback, and the two ValueError refusals. Message text is not asserted. |
| 2 | Add or update tests per Validation plan | N/A | — | — | This row is itself the test row, so the validation plan is the run of the new file, which is step 3. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-204500 | 20261208-205000 | ruff format --check and ruff check pass on the new file, check_docstrings, check_test_taxonomy, check_mock_patch_targets, check_module_size, and generate_reference_table_check pass, and the CI mypy invocation reports no issues in 721 source files. The new file passes 19 tests, and tests/mcp_servers/shell reports 195 passed with 24 failures that are the pins procedures 20 and 21 replace, so the recorded baseline of 197 is reached only when those procedures land. run_validation_gates reports one finding, new_target_exists on this document, which is the expected post-execution state of a procedure whose target file it creates. Full suite and diff-cover run once at the end of the release unit. |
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
- **Requirement ID**: REQ-009, REQ-015
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `tests/mcp_servers/shell/test_shell_error_codes.py`
