## Goal
- Delete `_audit_write()`, its call, the two imports, and the `op` parameter of `_gate_write()`, and update the three docstrings. Reason: The gateway emits a second, unjoinable completion record.

## Scope
**Release unit**: gateway-audit
- One file: `scripts/agent/repository_gateway.py`.

## Assumptions
- Repository evidence (from the Plan): `scripts/agent/repository_gateway.py` `self._audit_write(ctx, tool_name, op, result)`, `def _audit_write`, `from agent.tool_audit import append_event, build_event`; `op` is read only by `_audit_write` (checked in Step 2).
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
`scripts/agent/repository_gateway.py`
### Procedure
- Delete `_audit_write()` and its call in `_gate_write()`.
- Delete the `append_event` / `build_event` import and the `op` parameter of `_gate_write()`.
- Update the module, class and `__init__` docstrings.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- `_gate_write()` returns the executor result directly; `execute()` calls it without `op` but with `context=`.
- Keep `ctx` (read by `check_preflight()`) and the `OperationType` import (compared in `execute()`).
- Docstrings: remove the audit-emission step from the numbered module list and the audit-logging wording from the class docstring; state that the completion record is written by the runner (`record_tool_exec()`).

### Companion test files
- `tests/agent/test_repository_gateway.py`
  - Procedure: Replace `TestAudit::test_audit_emitted_on_write` with a case asserting that the gateway appends no audit event; add a gateway grant-mismatch denial case driven through `execute_one_tool_call()` that asserts one denied record, and a case where the completion append fails after dispatch and the outcome is `applied_audit_failed` with `dispatch_stage="response"`.
  - Validation: `uv run pytest tests/agent/test_repository_gateway.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
Removes only a duplicate, unjoinable completion record. The runner's mandatory completion record and every denial record stay.

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_repository_gateway.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` report nothing.
- `PYTHONPATH=scripts uv run lint-imports` reports 0 broken contracts.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-1` (`REQ-001`, `REQ-002`): `scripts/agent/repository_gateway.py` imports neither `append_event` nor `build_event`, has no `_audit_write`, and no docstring in it lists audit emission as a gateway step.

## Out of Scope
- The audit event contract in `scripts/audit_store`; the runner's emission; how `_recorded_call()` renders a failed completion append; the context forwarding itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-130156 | 20261223-131315 | Gated: plans/20261223-011849_mcpcallref001_gateway-drops-execution-context.md phase all - the gateway signature must already require `context` Gate cleared: mcpcallref001 (094225_01) is implemented, so RepositoryGateway.execute() requires context. Removed _audit_write(), its call, the append_event/build_event imports and the op parameter of _gate_write(); updated the module, class, __init__, execute() and _gate_write() docstrings. Fail-before evidence: with the emission re-inserted, test_gateway_write_emits_no_audit_event and test_completion_append_failure_after_response_is_applied_audit_failed both fail. Targeted pytest (test_repository_gateway.py, test_tool_runner.py, test_tool_approval_preflight.py) 237 passed; ruff check and format clean; mypy 710 files clean; lint-imports 10 kept 0 broken; fast run_validation_gates.py Pass. |
| 2 | Add or update tests per Validation plan | Completed | 20261223-130156 | 20261223-131315 | Gated: plans/20261223-011849_mcpcallref001_gateway-drops-execution-context.md phase all - the gateway signature must already require `context` Gate cleared: mcpcallref001 (094225_01) is implemented, so RepositoryGateway.execute() requires context. Removed _audit_write(), its call, the append_event/build_event imports and the op parameter of _gate_write(); updated the module, class, __init__, execute() and _gate_write() docstrings. Fail-before evidence: with the emission re-inserted, test_gateway_write_emits_no_audit_event and test_completion_append_failure_after_response_is_applied_audit_failed both fail. Targeted pytest (test_repository_gateway.py, test_tool_runner.py, test_tool_approval_preflight.py) 237 passed; ruff check and format clean; mypy 710 files clean; lint-imports 10 kept 0 broken; fast run_validation_gates.py Pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-130156 | 20261223-131315 | Gated: plans/20261223-011849_mcpcallref001_gateway-drops-execution-context.md phase all - the gateway signature must already require `context` Gate cleared: mcpcallref001 (094225_01) is implemented, so RepositoryGateway.execute() requires context. Removed _audit_write(), its call, the append_event/build_event imports and the op parameter of _gate_write(); updated the module, class, __init__, execute() and _gate_write() docstrings. Fail-before evidence: with the emission re-inserted, test_gateway_write_emits_no_audit_event and test_completion_append_failure_after_response_is_applied_audit_failed both fail. Targeted pytest (test_repository_gateway.py, test_tool_runner.py, test_tool_approval_preflight.py) 237 passed; ruff check and format clean; mypy 710 files clean; lint-imports 10 kept 0 broken; fast run_validation_gates.py Pass. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261223-003810_mcpcallref002_gateway-duplicate-audit-record.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-012232_mcpcallref002_gateway-duplicate-audit-record.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094257
- **Related target files**: `scripts/agent/repository_gateway.py`, `tests/agent/test_repository_gateway.py`
