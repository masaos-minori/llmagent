## Goal
- Add one case that runs a gated write through `_execute_with_dag()` with a real gateway and counts the intent and completion records. Reason: No test counts the records of one gated write across the runner and the gateway.

## Scope
**Release unit**: gateway-audit
- One file: `tests/agent/test_tool_runner.py`.

## Assumptions
- Repository evidence (from the Plan): `tests/agent/test_tool_runner.py` `def _state_ctx`, `class FakeRecorder`, `test_ungranted_write_denied_at_gateway` (checked in Step 3).
- The overlap with the mcpcallref001 Plan on `scripts/agent/repository_gateway.py` and the two test modules is a sequencing dependency, not a conflict: that Plan changes call arguments, this one removes the audit method.

## Design decisions
- Path A: three files; only a private method signature changes.
- Every denial path still records: the runner's own grant denial, the gateway grant denial, and the preflight denial all return a `ToolCallResult` that `execute_one_tool_call()` passes to `record_tool_exec()`.
- `ctx` stays a parameter of `_gate_write()`: `check_preflight()` reads it. `OperationType` stays imported: `execute()` compares with it.
- No reader filters on `source="gateway"` (`rg` over `scripts/`, `tests/`, `docs/`).

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/agent/test_tool_runner.py`
### Procedure
- Add one case that runs a gated write through `_execute_with_dag()` with a real `RepositoryGateway` and counts records.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- Reuse `_state_ctx` and `FakeRecorder`; wire the real gateway as in the existing gateway cases.
- Assert exactly one intent record and exactly one completion record for the call.
- Use the `context`-aware gateway signature of the preceding Plan.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_tool_runner.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check tests/` reports nothing.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-3` (`REQ-004`): One applied gated write leaves exactly one intent record and one completion record.

## Out of Scope
- The audit event contract in `scripts/audit_store`; the runner's emission; how `_recorded_call()` renders a failed completion append; the context forwarding itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-130156 | 20261223-131315 | Gated: plans/20261223-011849_mcpcallref001_gateway-drops-execution-context.md phase all - the gateway signature must already require `context` Added TestGatewayAuditRecordCount::test_applied_gated_write_leaves_one_intent_and_one_completion_record through _execute_with_dag() with a real RepositoryGateway. Fail-before evidence: with the gateway emission re-inserted the case reports ['allowed', 'ok', 'ok'] (two completion records). Targeted pytest 237 passed; ruff check and format clean; fast run_validation_gates.py Pass. |
| 2 | Add or update tests per Validation plan | Completed | 20261223-130156 | 20261223-131315 | Gated: plans/20261223-011849_mcpcallref001_gateway-drops-execution-context.md phase all - the gateway signature must already require `context` Added TestGatewayAuditRecordCount::test_applied_gated_write_leaves_one_intent_and_one_completion_record through _execute_with_dag() with a real RepositoryGateway. Fail-before evidence: with the gateway emission re-inserted the case reports ['allowed', 'ok', 'ok'] (two completion records). Targeted pytest 237 passed; ruff check and format clean; fast run_validation_gates.py Pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-130156 | 20261223-131315 | Gated: plans/20261223-011849_mcpcallref001_gateway-drops-execution-context.md phase all - the gateway signature must already require `context` Added TestGatewayAuditRecordCount::test_applied_gated_write_leaves_one_intent_and_one_completion_record through _execute_with_dag() with a real RepositoryGateway. Fail-before evidence: with the gateway emission re-inserted the case reports ['allowed', 'ok', 'ok'] (two completion records). Targeted pytest 237 passed; ruff check and format clean; fast run_validation_gates.py Pass. |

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
- **Requirement ID**: `REQ-004`, `REQ-005`
- **Source issue**: issues/20261223-003810_mcpcallref002_gateway-duplicate-audit-record.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-012232_mcpcallref002_gateway-duplicate-audit-record.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094257
- **Related target files**: `tests/agent/test_tool_runner.py`
