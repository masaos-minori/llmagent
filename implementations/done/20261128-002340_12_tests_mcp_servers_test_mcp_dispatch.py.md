# Implementation Procedure — tests/mcp_servers/test_mcp_dispatch.py

## Goal

Move the injected mdq policies to `never` and add the store-failure refusal cases for both MDQ write
tools, so the overlay path mirrors the new class (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-005. Acceptance criterion: AC-3.

## Assumptions
- Lightweight fill: the change is confined to one fixture and two added cases, with no production
  behavior change in this file.
  (Corrected 20261129: the fixture change does change behavior for the existing mdq case in the same
  file. The case at 232-257 asserted that a keyed mdq duplicate is served from the overlay, which
  only holds while the tools are retryable. With `never` the degraded path refuses before the overlay
  comparison, so that case was flipped to `test_keyed_mdq_call_is_refused_in_the_degraded_path`
  (232-257). See Blocker Log row 1, which records the previous name in plain text.)
- The fixture injects `index_paths` and `refresh_index` as `same_logical_call_only` (lines 161-162) to
  mirror the real declarations, so the fixture must move with row 4.
- This row gets its own document because no other row names it in `Related Tests`.
- The fail-closed path is already proven generically by
  `test_store_error_retryable_proceeds_non_retryable_fails_closed` (line 977, was 974 at planning time);
  the new cases run the same boundary for the mdq tools.

## Design decisions
- Use the existing `durable` fixture and the existing refusal assertions; no new fixture or helper.

## Alternatives considered
- Rely on the generic case and change only the fixture: rejected by the Plan's Tests section, which
  names store-failure refusal for both write tools.

## Implementation
### Target file
`tests/mcp_servers/test_mcp_dispatch.py`

### Procedure
- Change the injected values at lines 161-162 to `never`.
  (Verified 20261129: the fixture lines are 161-162 and both now read `never`.)
- Add one case per mdq write tool asserting refusal with the non-retryable error type when the store
  is unavailable.
  (Applied 20261129 as `test_store_failure_refuses_index_paths` (1010-1032) and
  `test_store_failure_refuses_refresh_index` (1034-1056) in `TestDurableDedup` (415), using the `durable`
  fixture with `try_acquire_execution` failing.)

### Method
- Assert `error_type == "dedup_store_error"` as the existing cases do.
  (Verified 20261129: the generic case `test_store_error_retryable_proceeds_non_retryable_fails_closed` is
  at 977, its refusal assertion at 1007. The new cases use the same assertion through the `durable`
  fixture.)

### Details
- No change to the other injected policies in the fixture.
  (Verified 20261129: `write_file` stays `same_logical_call_only` at 160.)

## Compatibility considerations
- `tests/agent/test_tool_approval_paths.py`, `tests/agent/test_tool_approval_repos.py`, and
  `tests/agent/test_tool_runner.py` build their own fixtures and do not read the mdq declarations, so
  they are unaffected.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- Both mdq write tools are refused when the dedup store is unavailable (AC-3).

## Out of Scope
- The declarations (row 4); the reference data (row 5); the drift check (row 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-100316 | 20261129-100316 | The fixture's injected policies for the two tools at 161-162 changed to `never` (verified against the current file). Added test_store_failure_refuses_index_paths (1010-1032) and test_store_failure_refuses_refresh_index (1034-1056) in TestDurableDedup (415), using the `durable` fixture with try_acquire_execution failing. Deviation in the Blocker Log: the fixture change also flipped the existing overlay case, which is now test_keyed_mdq_call_is_refused_in_the_degraded_path (232-257). |
| 2 | Add or update tests per Validation plan | Completed | 20261129-100316 | 20261129-100316 | Test classification recorded in Execution Status because `templates/execution-status.md` has no section for it: the two store-failure cases are new behavior; test_keyed_mdq_call_is_refused_in_the_degraded_path is a characterization flip forced by the fixture change, since its previous assertions characterized the retryable behavior. check_test_taxonomy reports no finding. 173 passed for the file. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-100316 | 20261129-100316 | Fast gates pass (module size, mock patch targets, docstrings, taxonomy, ruff). Targeted run: 173 passed. End of batch 20261129: run_validation_gates.py --full pass; full suite 16468 passed, 4 skipped; diff-cover 95% (gate 90%). check_procedure_pass.py: pass for this document after the flipped case is named by its current symbol. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: docs task-scope mapping handled by the plan's doc procedure (row 13, `docs/22_mcp/mcp_04_04_mdq.md`). The plan notes the fail-open/fail-closed docs need no edit because only the declared value changes. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The fixture change is not behavior-neutral in this file: the existing case at 232-255 asserted overlay serving that only holds while the mdq tools are retryable, so it failed once the injected value moved to `never`. Flipped to `test_keyed_mdq_call_is_refused_in_the_degraded_path` (232-255) as the intended behavior. | Yes | 20261129 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
|  | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-005
- **Source issue**: `issues/20261119-142127_mdqmcp005_mdq-transaction-atomicity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-171503_mdqmcp005_mdq-transaction-atomicity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-002340
- **Related target files**: `tests/mcp_servers/test_mcp_dispatch.py`