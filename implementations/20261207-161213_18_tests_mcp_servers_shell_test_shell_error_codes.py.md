## Goal
Assert the shell code set as a subset of the registry and one case per code, so the vocabulary row 3 declares is proven against the contract registry (REQ-009, REQ-015).

## Scope
**Release unit**: Outcome vocabulary and mapping
One new test file for row 3's module. The assertions test the vocabulary and the exception-to-code step only.

## Assumptions
- No test covers the shell code vocabulary today: `tests/mcp_servers/shell/` has 8 files and none asserts a code set (`tests/mcp_servers/shell` file list checked in Step 1).
- The comparable pattern is `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py:66-82`: `test_vocabulary_is_closed` asserts the set equality, and `test_every_mapped_code_is_in_the_closed_set` asserts the subset relation against `ERROR_CODES`. This file follows that shape for the shell set.
- `tests/mcp_servers` is outside the classified areas (`tools/check_test_taxonomy.py` classifies `tests/agent` and `tests/shared` only), so no taxonomy marker is required by the gate; the new cases carry `@pytest.mark.contract` with the requirement citation, matching the sibling module `tests/mcp_servers/shell/test_shell_mcp_service.py:39`, so they appear in the CI contract section (`rules/toolchain.md` section 6).
- The subset relation is asserted against `ERROR_CODES` as the plan states, so the assertion reads the live registry rather than a copied list; the codes row 2 adds are read through the same import.

## Design decisions
- Assert the subset relation and the set equality separately: the subset proves the shell set is inside the registry, and the equality pins that no code is added silently.
- One case per code through a parametrized mapping call, so each name is asserted individually rather than by iterating the set, which would let a code with no mapping pass.
- The test does not assert message text, because REQ-009 states that the code replaces message parsing; an assertion on text would re-introduce the dependency this Plan removes.

## Alternatives considered
- Assert the subset only through the existing mdq test: rejected, because the mdq test asserts the mdq set, and AC-8 requires every shell code to have a case.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_error_codes.py` (new)
### Procedure
1. Create the module with the file-name and docstring shape of the sibling shell test modules, stating the requirement source (REQ-009, AC-5, AC-8).
2. Add `test_shell_subset_of_registry` (new): every member of `SHELL_DOMAIN_ERROR_CODES` is in `ERROR_CODES` (`scripts/audit_store/events.py:63-101`).
3. Add the set-equality case for the shell vocabulary, following `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py:66-78`.
4. Add one parametrized case per code asserting `code_for_exception()` returns that name for the condition that produces it, following the coverage assertion pattern at `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py:80-82`.

### Method
Test-only change in one new file; existing helper style, no new fixture, no mock patch beyond the exception objects the module builds.

### Details
- The process-result codes (`timeout`, `termination_unconfirmed`, `resource_limit_exceeded`, `spawn_failed`, `nonzero_exit`) are asserted through the mapping test in Plan row 19, because row 3's module maps exceptions only; this file asserts that those names are members of the shell set.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is itself a test-only row with no companion.

## Compatibility considerations
- The file is new, so no existing assertion changes; `tests/mcp_servers/shell` must keep passing at the recorded baseline of 147 tests until the file lands.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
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
- **Requirement ID**: REQ-009, REQ-015
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `tests/mcp_servers/shell/test_shell_error_codes.py`
