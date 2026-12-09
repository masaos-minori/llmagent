## Goal
Pass the code and the derived outcome from the typed result into the audit record, so the consumer forwards decided values instead of the wire flag that the record's outcome was derived from (REQ-011).

## Scope
**Release unit**: Code carrier and audit derivation
One Agent-side consumer. It carries values; the outcome decision stays in the derivation rule (row 15).

## Assumptions
- `record_tool_exec()` (`scripts/agent/tool_result_audit.py:93-117`) already forwards `result.error_type` and `result.write_outcome` (the call at `:106-117`), so the code path exists and needs no change; what this row states is where the record's outcome comes from: the derived outcome is produced inside the writer by the rule (row 15), and `result.is_error` reaches the writer only as the rule's `failed` input, which the rule reads when no code is reported.
- The writer's entry point is `audit_tool_exec()` in `scripts/agent/tool_audit.py` (`:398`, called at `scripts/agent/tool_result_audit.py:106`), so this row and row 15 are one change seen from two sides; the rule is called once, in the writer.
- `ToolCallResult.error_type` is the carrier the DTO validates (row 13), so the value reaching this consumer is already registry-conformant and no check is added here.
- The dispatch-stage fallback at `scripts/agent/tool_result_audit.py:90` (`APPLIED_AUDIT_FAILED` or `OUTCOME_UNKNOWN`) stays as it is: it is the transport-failure case, where no process result exists, so the mapping does not apply.
- Plan row 28 is the test row shared by rows 15 and 16, so it is covered by its own document rather than as a companion here.
- Import direction: this module reads `shared/transport_dto.py` and `shared/write_outcome.py` (`scripts/agent/tool_result_audit.py:21-26`) and `agent/tool_audit.py` (`:29-32`); the derivation placement recorded in row 15 applies to the same rule — `scripts/shared/error_codes.py` (plan amendment row 35), which `agent` already reads — so the two rows are written from the same owner decision.

## Design decisions
- The consumer does not derive anything: it hands the code to the writer, which applies the rule. A second derivation point here would reproduce the defect REQ-011 closes.
- `is_error` keeps its current meaning on the wire and is still passed to the writer for the response-side behavior; the outcome argument is what the rule decides, at the call `derive_audit_outcome(error_type, failed=is_error)` in `scripts/agent/tool_audit.py:489` (row 15).
- The transport-failure path is left out of the rule, because a call that never reached a server has no code from the shell mapping.

## Alternatives considered
- Derive the outcome in this consumer from `result.write_outcome`: rejected, because `write_outcome` cannot express a pre-spawn refusal, and the plan names one rule for both writers.
- Stop passing `is_error`: rejected, because the flag is the response shape the writer already uses for non-shell calls and the plan keeps it unchanged.

## Implementation
### Target file
`scripts/agent/tool_result_audit.py`
### Procedure
1. The call at `scripts/agent/tool_result_audit.py:106-117` already passes `result.error_type` to the writer, so the call site needs no change (Step 3b: Already, verified 2026-12-08). State in the docstring at `:100-104` that the record's outcome comes from that code through the derivation rule in `scripts/shared/error_codes.py`, which the writer applies, so the reader of the consumer sees the derivation rather than a local decision.
2. Keep `write_outcome`, `dedup_state`, `source`, `request_id`, and `idempotency_key` forwarding unchanged.
3. Leave `record_transport_failure()` unchanged, since it reports a transport failure with no process result.

### Method
Docstring statement in one consumer; the call site already carries the code, so no behavior changes and no pin changes. No new data structure, no new module.

### Details
- The docstring rule at `scripts/agent/tool_result_audit.py:100-104` is updated to state that the outcome comes from the code, so the reader of the consumer sees the derivation, not a local decision.
- The blast radius is one call site: `audit_tool_exec()` in `scripts/agent/tool_audit.py` (`:399`, the def moved by one line when row 15 added its import), called at `scripts/agent/tool_result_audit.py:106`, in the same release unit.

### Companion test files
N/A: Plan row 28 (`tests/agent/test_tool_audit.py`) carries its own document, so this row has no companion.

## Compatibility considerations
- `tests/agent/test_tool_audit.py` asserts the record through the shared audit-client fixture (`tests/agent/test_tool_audit.py:734-742`, `:218-224`); the pre-spawn and post-spawn cases are asserted there (row 28).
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-230500 | 20261208-231200 | Step 3b recorded before implementation. Citations verified: record_tool_exec at scripts/agent/tool_result_audit.py:93-117, the forwarding call at :106-117, the docstring at :100-104, imports at :21-26 and :29-32, audit_tool_exec at scripts/agent/tool_audit.py:399 (the def moved by one line when row 15 added its import). The call already passes result.error_type, so this row is Already for the call site. Implemented the docstring statement only: the outcome is derived from the code by the writer through the rule in scripts/shared/error_codes.py, and is_error reaches the writer only as the rule's failed input. record_transport_failure() is unchanged, because a transport failure has no process result to map. |
| 2 | Add or update tests per Validation plan | N/A | — | — | No test change: the row is a docstring statement and asserts no behavior of its own. Plan row 28 owns tests/agent/test_tool_audit.py, including the pre-spawn and post-spawn cases for this release unit. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-231200 | 20261208-232500 | ruff format --check and ruff check pass, mypy reports no issues on the module and on the whole source set, import-linter reports 10 kept 0 broken, and check_docstrings, check_test_taxonomy, check_mock_patch_targets and run_validation_gates pass. tests/agent/test_tool_audit.py and tests/agent/test_repository_gateway.py pass 81 together, three consecutive runs with the same result, so the behavior is unchanged. The response key-set pins the plan did not name were fixed during the release-unit suite run and are recorded in the plan's Release-unit pin findings; they belong to row 9's added field, not to this row. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 30 of the Plan, which has its own procedure document. |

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
