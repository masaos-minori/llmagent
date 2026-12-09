## Goal
Assert that the reported `result_code` is a registry code rather than an exception class name, so the value the API reports matches the ledger rule row 10 and row 11 implement (REQ-012).

## Scope
**Release unit**: Code carrier and audit derivation
One existing test file, reached through row 10's dispatcher and row 11's ledger. The API's own vocabulary is not changed by this row.

## Assumptions
- `tests/mcp_servers/test_call_state_api.py:210-219` (`test_failed_row_reports_handler_failed`) pins a failed row through `store.record_failed("call-failed", "TimeoutError", OWNER)` (`:213`) and asserts `body["result_code"] == "TimeoutError"` (`:218`); the asserted value becomes the code from `scripts/shared/error_codes.py`, so the seed call must pass a code the mapping produces, not the class name (REQ-012, AC-5).
- `error_code` on the same response is `handler_failed` (`:219`), which comes from `CONTROL_ERROR_CODES` (`scripts/shared/mcp_call_state_contract.py:34-44`) and not from `ERROR_CODES`; the two vocabularies are separate, so this row changes only `result_code` and the `error_code` assertion stays unchanged.
- `result_class == "replay_unavailable"` (`:217`) stays, because the storage classification rule is not redefined here (row 11's Assumptions).
- `tests/mcp_servers` outside `tests/mcp_servers/mdq` is not in `CLASSIFIED_AREAS` (`tools/check_test_taxonomy.py:66-70`: `tests/agent`, `tests/shared`, `tests/mcp_servers/mdq`), so no taxonomy marker is required by the gate; the added case carries `@pytest.mark.contract` with the requirement citation.
- The code asserted here must be the same one Plan row 23 asserts, so the two files state the rule from different layers and must name the same value.

## Design decisions
- Assert a code that is a registry member, so the test proves the boundary rule rather than restating the seed value; the asserted name is chosen from the codes row 2 registers (`timeout` is a member of the vocabulary at `scripts/shared/error_codes.py:68`; `scripts/audit_store/events.py:92` is the entry inside the derived set, not the vocabulary source — Step 3b correction, plan amendment row 35).
- `record_failed()` binds the value it is given into `result_code` without checking the vocabulary (`scripts/shared/mcp_dedup_ledger.py:107-125`), so this file cannot prove the rule from the store alone. The case asserts membership in `ERROR_CODES` as the rule, and keeps the equality to the code it seeded, so the assertion is not a restatement of the seed (Step 3b).
- Add a case for a completed row that stores the write outcome, so the assertion covers REQ-012's completed-row half from the API side, not only the failed-row half.

## Alternatives considered
- Change the test to accept any string: rejected, because the plan's rule is that the stored value is inside the closed vocabulary, and an unconstrained assertion would pass the current class-name behavior.

## Implementation
### Target file
`tests/mcp_servers/test_call_state_api.py`
### Procedure
1. Change the seed call for the failed-row case to pass a vocabulary code (`tests/mcp_servers/test_call_state_api.py:213`) and change the assertion at `:218` to that code (REQ-012, AC-5).
2. Add the completed-row case: `store.record_completed()` with an outcome stores it in `result_code`, and the API reports it (row 11).
3. Keep `result_class` and `error_code` assertions unchanged (`:217,219`), and keep the pinned-value style of the surrounding tests.

### Method
Test-only change in one file; existing `_setup()` and `_seed()` helpers, no new fixture.

### Details
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is itself a test-only row with no companion.

## Compatibility considerations
- `tests/shared/test_mcp_dedup.py` (Plan row 25) asserts the same persisted values through the storage layer, so the two files must agree.
- Plan row 25 has no procedure document in this plan, and procedure 11 recorded its test step as `N/A` on the assumption that row 25 carries one, so the completed-row change that procedure 11's companion section describes (`tests/shared/test_mcp_dedup.py:947`) had not been executed. Reported to the owner as 不明 on 2026-12-08; resolved the same day by the owner's decision to execute it under this row's agreement note. Executed on 2026-12-09: the completed-row case `tests/shared/test_mcp_dedup.py:965-976` asserts the persisted write outcome as a member of the vocabulary read from its source, and the existing pin at `:961` keeps `NULL` for an unclassified outcome; the failed-row case `:1012-1022` asserts membership in `ERROR_CODES` alongside the seeded code, which is the same rule this row asserts from the API side. The module carries `pytestmark = pytest.mark.characterization` at `:52` with the REQ-012 citation, and its entry in `tools/test_taxonomy_baseline.txt` was removed in the same change. Both files pass together, 121 tests, three consecutive runs.
- `tests/shared/test_mcp_dedup_identity.py` pins the column inventory and must pass unchanged (`rules/toolchain.md` predictable fallout).

## Security considerations
- A closed-vocabulary code in a reported field is what keeps implementation detail and secrets out of the record AC-5 protects.

## Rollback considerations
N/A: revert the commit together with rows 10 and 11, which define the reported value.

## Validation plan
- `uv run pytest tests/mcp_servers/test_call_state_api.py -q`.
- `uv run python tools/check_test_taxonomy.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The reported `result_code` is a registry code on the failed row and the write outcome on a completed row, and the separate `CONTROL_ERROR_CODES` assertion is unchanged (REQ-012, AC-5, AC-10).

## Out of Scope
- The `CONTROL_ERROR_CODES` vocabulary and the reconcile endpoint.
- The documented column semantics, which is Plan row 33.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-233500 | 20261208-234500 | Step 3b recorded before implementation. Citations verified: the case is tests/mcp_servers/test_call_state_api.py:210-219, the seed call at :213, result_code at :218, error_code at :219, CONTROL_ERROR_CODES at scripts/shared/mcp_call_state_contract.py:34-44. Two corrections recorded in Design decisions: scripts/audit_store/events.py:92 is an entry inside the derived set, so the vocabulary source named is scripts/shared/error_codes.py (timeout at :68, derived ERROR_CODES at scripts/audit_store/events.py:64, plan amendment row 35); and record_failed() binds the value it is given with no vocabulary check (scripts/shared/mcp_dedup_ledger.py:107-125), so the case asserts membership in ERROR_CODES as the rule and keeps the equality to the code it seeded. Implemented: the seed passes timeout, and the completed-row case asserts the persisted write outcome. Post-execution positions: the failed-row case is :212-227 with the seed at :220 and the membership assertion at :225, the new case is :229-240, so the document's pre-execution citations drifted by two lines as expected after execution. |
| 2 | Add or update tests per Validation plan | N/A | — | — | This row is itself the test row, so the change described in step 1 is the test. Both cases carry @pytest.mark.contract with the REQ-012 citation, and the module is outside CLASSIFIED_AREAS (tools/check_test_taxonomy.py:66-70), so no module-level marker is required by the gate. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-234500 | 20261208-235500 | ruff format --check and ruff check pass after the import block was sorted, and the file reports no mypy findings from the added lines: the six union-attr findings in this file are at :271 and later, all outside the edited range and outside the CI mypy scope (rules/toolchain.md line 60). check_test_taxonomy reports no findings, check_mock_patch_targets no findings, import-linter 10 kept 0 broken, run_validation_gates pass. tests/mcp_servers/test_call_state_api.py passes 20 tests (19 plus the added case), and with tests/shared/test_mcp_dedup.py it passes 120 three consecutive runs, so the two files agree. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 33 of the Plan, which has its own procedure document. |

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
- **Requirement ID**: REQ-012
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `tests/mcp_servers/test_call_state_api.py`
