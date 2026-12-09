## Goal
Assert code propagation, the typed handler result, and the outcome passed to the dedup finalize, so the carrier row 10 builds is proven from the handler through the response (REQ-004, REQ-008, REQ-010, REQ-012).

## Scope
**Release unit**: Code carrier and audit derivation
One existing test file, reached through row 10's dispatcher. This row is generated as its own document because it is the test row for three code rows (9, 10, 12), so it cannot be a companion of any one of them.

## Assumptions
- `tests/mcp_servers/test_mcp_dispatch.py:186-201` (`test_pair_handler_carries_the_outcome`) pins the pair normalization and the outcome reaching the response (`write_outcome == APPLIED_AUDIT_FAILED` at `:198`, the response assertion at `:201`); the pair form stays accepted, so this assertion is not replaced, and the code assertion is added beside it (REQ-010).
- `tests/mcp_servers/test_mcp_dispatch.py:186-255` pins `write_outcome` propagation through the plain-text default (`:210`), the preview branch (`:229`), and the degraded replay (`:247`), and the outcome-based refusal is pinned by `test_attempt_cap_outcome_unknown_matrix` at `:1008-1070`; the finalize assertion is extended to the outcome argument row 10 passes (REQ-012).
- `tests/mcp_servers` outside `tests/mcp_servers/mdq` is not in `CLASSIFIED_AREAS` (`tools/check_test_taxonomy.py:66-70`: `tests/agent`, `tests/shared`, `tests/mcp_servers/mdq`), so no taxonomy marker is required by the gate; the added cases carry `@pytest.mark.contract` with the requirement citation.
- The `side_effect_applied` assertion is read from the typed result's execution evidence, so the case builds a handler result that carries spawn evidence rather than relying on the tool entry's side-effect flag (`scripts/mcp_servers/dispatch.py:670`).
- The failed-row assertion is added for a handler exception that carries a code, following the shape `tests/mcp_servers/test_mcp_dispatch.py` already uses for the `record_failed` call, so the asserted value comes from the exception, not from the test.

## Design decisions
- Add rather than replace: the plain-text handler form stays valid under row 10, so the existing pair pins keep passing and a new case asserts the typed form. Keeping both is what proves the dispatcher accepts both shapes.
- The code assertion is checked on the constructed response, not on the handler's return value, so the test proves the carrier reaches the boundary.
- `side_effect_applied` is asserted against evidence recorded by the handler result, so a case where the handler returns a value without having spawned asserts false (REQ-008).

## Alternatives considered
- Assert the code through the display text: rejected, because `detail` is display text and REQ-004 separates it from the code; a text assertion would pass when the machine-readable field is empty.

## Implementation
### Target file
`tests/mcp_servers/test_mcp_dispatch.py`
### Procedure
1. Add the typed-handler-result case: a handler result carrying text, outcome, code, and spawn evidence reaches the response with the code on `error_type` (`scripts/mcp_servers/models.py` field added by row 9).
2. Add the assertion that the outcome reaches `_finalize_dedup` (`scripts/mcp_servers/dispatch.py:441-470`) and is persisted through `result_code` (`scripts/shared/mcp_dedup_ledger.py:54-100`, row 11).
3. Add the failed-row case: the recorded value is the code the shared table produces (`code_for_reason_code` at `scripts/shared/error_codes.py:142-149`, `error_class` at `scripts/mcp_servers/dispatch.py:639`), so the dispatcher reads `shared` and not a per-server module (plan amendment decision on 2026-12-08); the exception-class-name fallback is asserted for an exception with no code (`scripts/mcp_servers/dispatch.py:323-335`), and `unexpected_error` (`scripts/shared/error_codes.py:123-149`) is asserted for a code the table does not name.
4. Add the `side_effect_applied` case from execution evidence (REQ-008).
5. Keep the pair-normalization pins at `tests/mcp_servers/test_mcp_dispatch.py:186-201` unchanged.

### Method
Test-only change in one file; existing handler and store fixtures, no new fixture.

### Details
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` builds the dispatch table and the registry key set; neither changes, so it must keep passing.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for three code rows, so it carries its own document rather than being a companion.

## Compatibility considerations
- The pair-form pins must keep passing, so row 10 cannot make the typed result the only accepted shape.
- `tests/mcp_servers/test_call_state_api.py` (Plan row 26) asserts the same persisted value through the API, so the two files assert the same rule from different layers and must agree on the asserted code.

## Security considerations
- The code assertion is what keeps raw exception text out of the response and the ledger row, which is the trust-boundary rule AC-5 states.

## Rollback considerations
N/A: revert the commit together with rows 9, 10, and 12, which define the behaviors these tests assert.

## Validation plan
- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q`.
- `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_mock_patch_targets.py` for any new patch, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The typed handler result, the code on the response, the outcome passed to the finalize, the registry code on the failed row, and the evidence-derived `side_effect_applied` are asserted, and the pair-form pins still pass (REQ-004, REQ-008, REQ-010, REQ-012, AC-4, AC-5, AC-6).

## Out of Scope
- The transport parser assertions (Plan row 24).
- The Agent-side derivation assertions (Plan row 28).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-233000 | 20261208-234500 | Executed in the amended order. Step 3b recorded before implementation: citations corrected, the pair pin stays at tests/mcp_servers/test_mcp_dispatch.py:186-201, the write_outcome pins at :186-255, _finalize_dedup is at scripts/mcp_servers/dispatch.py:441-470 not 398-423, the evidence flag is read at :670 not :620, error_class at :639 reads _failed_row_code at :323-335 through code_for_reason_code in scripts/shared/error_codes.py:142-149 per the plan amendment. Added cases: the typed handler result reaches the response with the code on error_type; the pair form keeps no code beside the unchanged pin; side_effect_applied is the handler's evidence in both directions, so a side-effecting entry with no evidence reports false and a read-only entry with evidence reports true; the outcome the finalize receives is captured through the store's own record_completed and equals the persisted result_code; the failed row records the code the shared table produces, the exception class name when the exception carries no code, and unexpected_error for a reason code the table does not name. No existing pin was replaced. |
| 2 | Add or update tests per Validation plan | N/A | — | — | This row is itself the test row, so the Validation plan is the run of the file, recorded in step 3. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-234500 | 20261208-235500 | The file passes 187 tests, and three consecutive runs returned the same result. tests/mcp_servers/cicd/test_tool_server_layer_consistency.py passes 62 tests, so the dispatch table and the registry key set are unchanged. ruff format --check, ruff check, check_docstrings, check_test_taxonomy, check_mock_patch_targets, and run_validation_gates pass; mypy on the file reports no error of its own, only the pre-existing tests/conftest.py:364 assignment error outside the CI scope. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 32 of the Plan, which has its own procedure document. |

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
- **Requirement ID**: REQ-004, REQ-008, REQ-010, REQ-012
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `tests/mcp_servers/test_mcp_dispatch.py`
