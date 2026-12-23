## Goal
- Modify `_commit_intent`, `_record_pending_state`, `_finalize_state` and `_execute_prepared_call` to call the predicate with the runtime registry. Reason: These sites use two different rules.

## Scope
**Release unit**: one predicate
- One file: `scripts/agent/tool_runner.py`.

## Assumptions
- Repository evidence (from the Plan): `_side_effecting(` at three sites and `op != OperationType.READ` in `_execute_prepared_call` (checked in Step 2).
- The issue's premise that `check_write_classification()` compares only `is_write` is out of date: since commit e2d852150 it also compares `side_effect_class != "read_only"` with the same static sets. The two comparisons share one reference value, so any disagreement between the two fields already yields a finding; no source change is needed for REQ-003 and none is planned.
- An UNKNOWN name cannot reach execution (`tool_preparation` rejects it), so the stricter handling changes no production outcome.
- The `tool_runner.py` overlap with the sessref003 Plan is on other functions and is compatible.
- The issue asks to name the added comparison in ADR-003 and `mcp_03_02`; no comparison is added, so neither is edited.

## Design decisions
- Predicate: `is_side_effecting(tool_name, registry=None) -> bool` in `tool_policy`, returning `classify_operation_type(tool_name, registry) != OperationType.READ`.
- `tool_call_identity` keeps its module path (ADR-003 cites it); `tool_runner` imports the predicate from `tool_policy` directly.
- `_finalize_state()` keeps its `tool_name` default; every production caller passes the name.
- Stricter or equal: for a registered tool the predicate equals `side_effect_class != "read_only"`, which a declaration passing startup makes equal to static-set membership and `is_write`.
- Consumer scan (`_side_effecting`, `_MANDATORY_AUDIT_OP_TYPES`): used only inside the four source targets; `_is_side_effecting` in `mcp_servers/dispatch.py` is not affected: a different function on the server side.
- Trial: the change was applied to a scratch copy of the repository; in `tests/agent`, `tests/integration` and `tests/shared` the only failures it caused were in `tests/agent/test_tool_audit.py`.
- Module size: `tool_runner.py` 29060 B shrinks; no split.
- Security: every gate becomes equal or stricter; no grant, audit or intent check is removed.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/tool_runner.py`
### Procedure
- Call `is_side_effecting()` with `ctx.services_required.runtime_tools` in `_commit_intent`, `_record_pending_state`, `_finalize_state` and `_execute_prepared_call`.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- Import the predicate from `agent.tool_policy`; remove the `_side_effecting` import and any import that becomes unused.
- In `_execute_prepared_call`, replace `op = classify_operation_type(...)` / `if op != OperationType.READ` with the predicate.
- `_finalize_state()` keeps its `tool_name` default.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_tool_runner.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` report nothing.
- `PYTHONPATH=scripts uv run lint-imports` reports 0 broken contracts.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-1` (REQ-001): `is_side_effecting()` is the only definition of side-effecting in `scripts/agent`; `rg` finds no `_side_effecting(` helper or `_MANDATORY_AUDIT_OP_TYPES`.
- `AC-3` (REQ-002): Existing fail-closed tests pass; test fixtures change only to supply a registry, or, for the unknown-tool scope case, a logical call id.

## Out of Scope
- The transport and MCP server side-effect sets; `check_write_classification()` itself; `repository_gateway`, `tool_approval` and `tool_result_audit`, which already read the declared classification.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-152140 | 20261223-152141 | Four sites call the predicate with the runtime registry; classify_operation_type and OperationType imports removed as unused. _finalize_state tool_name default kept. |
| 2 | Add or update tests per Validation plan | Completed | 20261223-152140 | 20261223-152140 | Gated: plans/20261223-011849_mcpcallref001_gateway-drops-execution-context.md phase all - it changes the gateway call inside `_execute_prepared_call()` |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-152140 | 20261223-152140 | Gated: plans/20261223-011849_mcpcallref001_gateway-drops-execution-context.md phase all - it changes the gateway call inside `_execute_prepared_call()` |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261223-003813_mcpcallref005_one-side-effect-predicate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094410
- **Related target files**: `scripts/agent/tool_runner.py`
