## Goal
Assert that the reported `result_code` is a registry code rather than an exception class name, so the value the API reports matches the ledger rule row 10 and row 11 implement (REQ-012).

## Scope
**Release unit**: Code carrier and audit derivation
One existing test file, reached through row 10's dispatcher and row 11's ledger. The API's own vocabulary is not changed by this row.

## Assumptions
- `tests/mcp_servers/test_call_state_api.py:213-218` pins a failed row through `store.record_failed("call-failed", "TimeoutError", OWNER)` and asserts `body["result_code"] == "TimeoutError"` (`:218`); the asserted value becomes the registry code, so the seed call must pass a code the mapping produces, not the class name (REQ-012, AC-5).
- `error_code` on the same response is `handler_failed` (`:219`), which comes from `CONTROL_ERROR_CODES` (`scripts/shared/mcp_call_state_contract.py:34-44`) and not from `ERROR_CODES`; the two vocabularies are separate, so this row changes only `result_code` and the `error_code` assertion stays unchanged.
- `result_class == "replay_unavailable"` (`:217`) stays, because the storage classification rule is not redefined here (row 11's Assumptions).
- `tests/mcp_servers` is outside the classified areas (`tools/check_test_taxonomy.py` classifies `tests/agent` and `tests/shared` only), so no taxonomy marker is required by the gate; the added case carries `@pytest.mark.contract` with the requirement citation.
- The code asserted here must be the same one Plan row 23 asserts, so the two files state the rule from different layers and must name the same value.

## Design decisions
- Assert a code that is a registry member, so the test proves the boundary rule rather than restating the seed value; the asserted name is chosen from the codes row 2 registers (`timeout` is already a registry member at `scripts/audit_store/events.py:91`).
- Add a case for a completed row that stores the write outcome, so the assertion covers REQ-012's completed-row half from the API side, not only the failed-row half.

## Alternatives considered
- Change the test to accept any string: rejected, because the plan's rule is that the stored value is inside the closed vocabulary, and an unconstrained assertion would pass the current class-name behavior.

## Implementation
### Target file
`tests/mcp_servers/test_call_state_api.py`
### Procedure
1. Change the seed call for the failed-row case to pass a registry code (`tests/mcp_servers/test_call_state_api.py:214`) and change the assertion at `:218` to that code (REQ-012, AC-5).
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on rows 10 and 11 in the same release unit. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is itself the test row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 33 of the Plan. |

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
