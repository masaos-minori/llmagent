## Goal
- Modify the gateway call in `_execute_prepared_call()` to pass `context=pc.context`. Reason: The runner does not hand the prepared context to the gateway.

## Scope
**Release unit**: gateway-context
- One file: `scripts/agent/tool_runner.py`.

## Assumptions
- Repository evidence (from the Plan): `scripts/agent/tool_runner.py` `return await gateway.execute(ctx, name, args, grant=pc.grant)` (checked in Step 2).
- The new parameter is keyword-only, so the positional order of `ctx`, `tool_name`, `args`, `grant` stays as it is.

## Design decisions
- Path B: changes the signature of a runtime interface and more than three files.
- Signature: `execute(ctx, tool_name, args, grant=None, *, context: ToolExecutionContext)`; `_gate_write()` takes the same keyword-only `context`. `ToolExecutionContext` comes from `shared.transport_dto`, already imported by the module for `ToolCallResult`; no new layer edge.
- Alternative rejected: an optional context with a generated fallback. It would hide a missing context and would send a call id that the audit and call-state records do not know.
- Callers: `scripts/agent/tool_runner.py` is the only production caller of `gateway.execute()`. The approval dry-run preview calls the executor directly with a context and is not affected.
- Consumer scan (`RepositoryGateway.execute`): the docs hit is a reference row; the test hits are target rows; `rg` found the mock assertion in `tests/agent/test_tool_approval_preflight.py`.
- Fallout: module sizes are 8349 B and 29060 B (gate 32768 B); not affected. No new tool, inventory, or generated block.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/tool_runner.py`
### Procedure
- Pass `context=pc.context` in the gateway call of `_execute_prepared_call()`.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- `return await gateway.execute(ctx, name, args, grant=pc.grant, context=pc.context)`.
- `PreparedToolCall.context` is non-optional, so no `None` handling is added. The gateway-less branch already passes the context.

### Companion test files
- `tests/agent/test_tool_runner.py`
  - Procedure: In the three real-gateway cases, expect `context=` on the executor assertions for `write_file`, `read_text_file` and `shell_run` (use the prepared call's context).
  - Validation: `uv run pytest tests/agent/test_tool_runner.py` passes.
- `tests/agent/test_tool_approval_preflight.py`
  - Procedure: Add `context=pc.context` to the `gateway.execute.assert_awaited_once_with(ctx, "read_text_file", ...)` assertion.
  - Validation: `uv run pytest tests/agent/test_tool_approval_preflight.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_tool_runner.py tests/agent/test_tool_approval_preflight.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` report nothing.
- `PYTHONPATH=scripts uv run lint-imports` reports 0 broken contracts.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-1` (`REQ-002`, `REQ-003`): A READ call and a granted write call through the gateway each send one HTTP request carrying `X-Idempotency-Key` equal to the context `call_id` and `X-Execution-Mode` equal to the context `execution_mode`.

## Out of Scope
- The transport refusal rule; grant verification; policy preflight; gateway audit record content (issue mcpcallref002); any fallback context.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-125555 | 20261223-130156 | Step 2 clean: check_workitem_structure and detect_stale_references report no findings; cited evidence re-verified against current source (executor calls without context in repository_gateway.py, gateway call without context in tool_runner.py) Implemented and validated in the mcpcallref001 batch: targeted pytest (test_tool_runner.py, test_tool_approval_preflight.py, test_repository_gateway.py) 234 passed; ruff check/format clean; mypy 710 files clean; lint-imports 10 kept 0 broken; fast run_validation_gates.py all Pass |
| 2 | Add or update tests per Validation plan | Completed | 20261223-130156 | 20261223-130156 | Implemented and validated in the mcpcallref001 batch: targeted pytest (test_tool_runner.py, test_tool_approval_preflight.py, test_repository_gateway.py) 234 passed; ruff check/format clean; mypy 710 files clean; lint-imports 10 kept 0 broken; fast run_validation_gates.py all Pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-130156 | 20261223-130156 | Implemented and validated in the mcpcallref001 batch: targeted pytest (test_tool_runner.py, test_tool_approval_preflight.py, test_repository_gateway.py) 234 passed; ruff check/format clean; mypy 710 files clean; lint-imports 10 kept 0 broken; fast run_validation_gates.py all Pass |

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
- **Source issue**: issues/20261223-003809_mcpcallref001_gateway-drops-execution-context.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-011849_mcpcallref001_gateway-drops-execution-context.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094225
- **Related target files**: `scripts/agent/tool_runner.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_approval_preflight.py`
