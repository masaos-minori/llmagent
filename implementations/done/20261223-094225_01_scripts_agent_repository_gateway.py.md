## Goal
- Modify `execute()` and `_gate_write()` to require a keyword-only `context` and forward it as `context=` to both executor calls. Reason: Both executor calls drop the context.

## Scope
**Release unit**: gateway-context
- One file: `scripts/agent/repository_gateway.py`.

## Assumptions
- Repository evidence (from the Plan): `scripts/agent/repository_gateway.py` `return await self._executor.execute(tool_name, args)` in `execute()` and `result = await self._executor.execute(tool_name, args)` in `_gate_write()` (checked in Step 2).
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
`scripts/agent/repository_gateway.py`
### Procedure
- Add a required keyword-only `context` parameter to `execute()` and `_gate_write()`.
- Forward it to both executor calls and from `execute()` to `_gate_write()`.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- Signature: `execute(ctx, tool_name, args, grant=None, *, context: ToolExecutionContext)`; `_gate_write()` takes the same keyword-only `context`.
- Import `ToolExecutionContext` from `shared.transport_dto`, which the module already imports for `ToolCallResult`.
- Executor calls become `self._executor.execute(tool_name, args, context=context)` in the READ branch and in `_gate_write()`.
- No default and no generated fallback. Do not change grant verification, preflight or their order. Mention the parameter in the `execute()` docstring.

### Companion test files
- `tests/agent/test_repository_gateway.py`
  - Procedure: Pass `context=` in every `gw.execute()` call, expect `context=` in executor-call assertions, and add a seam test that uses a real `ToolExecutor` with `HttpTransport` over a mocked HTTP layer (`httpx.MockTransport`; see `_make_http_executor()` in `tests/integration/test_agent_mcp_integration.py`), for a READ call and a granted WRITE call, one of them with `execution_mode="preview"`, asserting that `X-Idempotency-Key` equals `context.call_id` and `X-Execution-Mode` equals `context.execution_mode`. Run it once before the source change and confirm that it fails.
  - Validation: `uv run pytest tests/agent/test_repository_gateway.py` passes.

## Compatibility considerations
`RepositoryGateway.execute()` gains a required keyword-only argument; the only production caller is `scripts/agent/tool_runner.py`, changed by the next document.

## Security considerations
The idempotency key and execution mode now reach the server, which restores server-side deduplication and preview handling. No gate is removed.

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_repository_gateway.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` report nothing.
- `PYTHONPATH=scripts uv run lint-imports` reports 0 broken contracts.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-1` (`REQ-002`, `REQ-003`): A READ call and a granted write call through the gateway each send one HTTP request carrying `X-Idempotency-Key` equal to the context `call_id` and `X-Execution-Mode` equal to the context `execution_mode`.
- `AC-2` (`REQ-001`, `REQ-004`): `RepositoryGateway.execute()` has no default for `context`, both of its `ToolExecutor.execute()` calls pass it, and the existing grant and preflight tests pass with unchanged assertions on their outcomes.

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
- **Requirement ID**: `REQ-001`, `REQ-004`
- **Source issue**: issues/20261223-003809_mcpcallref001_gateway-drops-execution-context.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-011849_mcpcallref001_gateway-drops-execution-context.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094225
- **Related target files**: `scripts/agent/repository_gateway.py`, `tests/agent/test_repository_gateway.py`
