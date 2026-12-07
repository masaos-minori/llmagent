## Goal
Assert code propagation, the typed handler result, and the outcome passed to the dedup finalize, so the carrier row 10 builds is proven from the handler through the response (REQ-004, REQ-008, REQ-010, REQ-012).

## Scope
**Release unit**: Code carrier and audit derivation
One existing test file, reached through row 10's dispatcher. This row is generated as its own document because it is the test row for three code rows (9, 10, 12), so it cannot be a companion of any one of them.

## Assumptions
- `tests/mcp_servers/test_mcp_dispatch.py:193-197` pins the pair normalization and the outcome reaching the response (`write_outcome == APPLIED_AUDIT_FAILED`); the pair form stays accepted, so this assertion is not replaced, and the code assertion is added beside it (REQ-010).
- `tests/mcp_servers/test_mcp_dispatch.py:195-255` pins `write_outcome` propagation and the outcome-based refusal; the finalize assertion is extended to the outcome argument row 10 passes (REQ-012).
- `tests/mcp_servers` is outside the classified areas (`tools/check_test_taxonomy.py` classifies `tests/agent` and `tests/shared` only), so no taxonomy marker is required by the gate; the added cases carry `@pytest.mark.contract` with the requirement citation.
- The `side_effect_applied` assertion is read from the typed result's execution evidence, so the case builds a handler result that carries spawn evidence rather than relying on the tool entry's side-effect flag (`scripts/mcp_servers/dispatch.py:616`).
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
2. Add the assertion that the outcome reaches `_finalize_dedup` (`scripts/mcp_servers/dispatch.py:394-419`) and is persisted through `result_code` (row 11).
3. Add the failed-row case: the recorded value is the registry code the mapping produces, and the exception-class-name fallback is asserted for an exception with no code (`scripts/mcp_servers/dispatch.py:587-592`).
4. Add the `side_effect_applied` case from execution evidence (REQ-008).
5. Keep the pair-normalization pins at `tests/mcp_servers/test_mcp_dispatch.py:193-197` unchanged.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on rows 9, 10, and 11 in the same release unit. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is itself the test row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 32 of the Plan. |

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
