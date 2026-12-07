## Goal
Pass the code and the derived outcome from the typed result into the audit record, so the consumer forwards decided values instead of the wire flag that the record's outcome was derived from (REQ-011).

## Scope
**Release unit**: Code carrier and audit derivation
One Agent-side consumer. It carries values; the outcome decision stays in the derivation rule (row 15).

## Assumptions
- `record_tool_exec()` already forwards `result.error_type` and `result.write_outcome` (`scripts/agent/tool_result_audit.py:100-106`), so the code path exists; what changes is that the value handed to the writer is the derived outcome rather than `result.is_error`.
- The writer's entry point is `audit_tool_exec()` in `scripts/agent/tool_audit.py` (`scripts/agent/tool_result_audit.py:101`), so this row and row 15 are one change seen from two sides; the rule is called once, in the writer.
- `ToolCallResult.error_type` is the carrier the DTO validates (row 13), so the value reaching this consumer is already registry-conformant and no check is added here.
- The dispatch-stage fallback at `scripts/agent/tool_result_audit.py:90` (`APPLIED_AUDIT_FAILED` or `OUTCOME_UNKNOWN`) stays as it is: it is the transport-failure case, where no process result exists, so the mapping does not apply.
- Plan row 28 is the test row shared by rows 15 and 16, so it is covered by its own document rather than as a companion here.
- Import direction: this module reads `shared/transport_dto.py` and `shared/write_outcome.py` (`scripts/agent/tool_result_audit.py:22-28`) and `agent/tool_audit.py` (`:29`); the derivation placement finding recorded in row 15 applies to the same rule, so the two rows must be written from one owner decision.

## Design decisions
- The consumer does not derive anything: it hands the code to the writer, which applies the rule. A second derivation point here would reproduce the defect REQ-011 closes.
- `is_error` keeps its current meaning on the wire and is still passed to the writer for the response-side behavior; the outcome argument is what the rule decides (`scripts/agent/tool_audit.py:485`).
- The transport-failure path is left out of the rule, because a call that never reached a server has no code from the shell mapping.

## Alternatives considered
- Derive the outcome in this consumer from `result.write_outcome`: rejected, because `write_outcome` cannot express a pre-spawn refusal, and the plan names one rule for both writers.
- Stop passing `is_error`: rejected, because the flag is the response shape the writer already uses for non-shell calls and the plan keeps it unchanged.

## Implementation
### Target file
`scripts/agent/tool_result_audit.py`
### Procedure
1. Pass the code to the writer so the record's outcome comes from the derivation rule (`scripts/agent/tool_result_audit.py:100-106`).
2. Keep `write_outcome`, `dedup_state`, `source`, `request_id`, and `idempotency_key` forwarding unchanged.
3. Leave `record_transport_failure()` unchanged, since it reports a transport failure with no process result.

### Method
Call-site change in one consumer; no new data structure, no new module.

### Details
- The docstring rule at `scripts/agent/tool_result_audit.py:95-98` is updated to state that the outcome comes from the code, so the reader of the consumer sees the derivation, not a local decision.
- The blast radius is one call site: `audit_tool_exec()` in `scripts/agent/tool_audit.py` (row 15), in the same release unit.

### Companion test files
N/A: Plan row 28 (`tests/agent/test_tool_audit.py`) carries its own document, so this row has no companion.

## Compatibility considerations
- `tests/agent/test_tool_audit.py` asserts the record through the shared audit-client fixture (`tests/agent/test_tool_audit.py:735-744`, `:218-224`); the pre-spawn and post-spawn cases are asserted there (row 28).
- `tests/agent/test_tool_models.py` (Plan row 27) is row 13's companion and asserts the DTO side, so no assertion is added to this consumer's tests beyond the outcome case in row 28.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

## Security considerations
- The record is the evidence a later reconciliation reads; a value derived from the code rather than from a response flag is what keeps a partially applied run from being recorded as `ok` (AC-3).

## Rollback considerations
N/A: revert the commit; the consumer reads the rule from row 15 and the code from rows 9, 10, and 14, so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/agent/tool_result_audit.py`, `uv run mypy scripts/agent/tool_result_audit.py`.
- `uv run pytest tests/agent/test_tool_audit.py -q`.
- `uv run lint-imports` (10 kept contracts; re-run after the placement decision recorded in row 15's Assumptions).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The consumer passes the code and the derived outcome, the transport-failure path is unchanged, and the pre-spawn and post-spawn cases assert `rejected` and `error` (REQ-011, AC-3, AC-4, AC-5).

## Out of Scope
- The derivation rule and the mapping table (row 4, row 15).
- The DTO field and its validation (row 13).
- The documented rule statement, which is row 30.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on row 15, whose derivation-rule placement is pending owner confirmation. Not blocking for this row. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Plan row 28 has its own procedure document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 30 of the Plan. |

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
- **Requirement ID**: REQ-011
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/agent/tool_result_audit.py`
