# Forward the execution context through RepositoryGateway to the transport

## Priority
High

## Summary
RepositoryGateway calls ToolExecutor.execute() without a ToolExecutionContext, and the HTTP transport refuses every call that has no context. In the current source, every tool call from the LLM tool loop goes through the gateway and is therefore refused before it is sent.

## Background
The transport refuses a call without a logical call id (mcpdl001 AC-3). agent.factory builds a RepositoryGateway unconditionally, and tool_runner._execute_prepared_call() uses the gateway whenever it is present.
Verification (2026-12-23, adversarial re-check): Confirmed, with scope corrections.
- Reproduced through the real tool_runner._execute_prepared_call(), real RepositoryGateway, real ToolExecutor and real HttpTransport over httpx.MockTransport. READ and granted WRITE calls returned error_type="routing" and sent 0 requests; the same calls with gateway=None sent one request each carrying X-Idempotency-Key equal to the context call_id. Stubbed: route resolution, operation classification, preflight, gateway audit. Not exercised: build_agent_context() itself or a live MCP server.
- No other path supplies the context: factory.py wraps the plain ToolExecutor, there is no subclass, wrapper or ContextVar for ToolExecutionContext, and no other transport implementation.
- The gate and the gateway rewrite both arrived in commit 4837a21e8 (mcpdl001); the two executor calls in the gateway were not given the context there.
- The approval dry-run preview (tool_approval._build_preview_with_dry_run) passes a context directly to the executor, so previews are not affected.
- The deployed tree /opt/llm/scripts (read-only inspection) is older: its transport has no 'logical call id' refusal. The defect is in the repository source and would reach production on the next deploy.

## Problem
- Explicit in code: tool_runner._execute_prepared_call() calls gateway.execute(ctx, name, args, grant=pc.grant) and does not pass pc.context.
- Explicit in code: RepositoryGateway.execute() (READ branch) and RepositoryGateway._gate_write() call self._executor.execute(tool_name, args) with no context.
- Explicit in code: HttpTransport.call() returns error_type='routing' with 'has no logical call id for X-Idempotency-Key' when context is None.
- Operationally observed (2026-12-23): a real ToolExecutor wrapped in a real RepositoryGateway, with an httpx mock transport and a stubbed route and operation type, returned that refusal for a READ tool and sent 0 HTTP requests.
- Explicit in code: tests/agent/test_repository_gateway.py and tests/agent/test_tool_runner.py (the cases that build a real RepositoryGateway) use a mocked executor and assert it is awaited without a context; other runner tests set gateway to None or mock gateway.execute. No test crosses the gateway to the transport.

## Reason for Change
With the current source, no tool call from the LLM tool loop can succeed once deployed. The X-Idempotency-Key and X-Execution-Mode headers are also lost on this path. This blocks the next deploy.

## Implementation Intent
Make the context a required argument of RepositoryGateway.execute() and forward it unchanged on both branches. Add one test that runs the real gateway and the real executor down to a mocked HTTP layer, so the seam is covered.

## Target Files or Areas
- scripts/agent/repository_gateway.py
- scripts/agent/tool_runner.py
- tests/agent/test_repository_gateway.py
- tests/agent/test_tool_runner.py

## Required Changes
- Add a required ToolExecutionContext parameter to RepositoryGateway.execute() and _gate_write() and pass it to ToolExecutor.execute() on both branches.
- Pass pc.context from tool_runner._execute_prepared_call().
- Update every test that calls gateway.execute() and every assertion that pins the context-less executor call (in both test modules).
- Add an end-to-end seam test: gateway, executor, transport, mocked HTTP; assert the request headers carry the call id and execution mode.

## Constraints
Grant verification and preflight behavior must not change. A preview or applied mode must reach the server as prepared.

## Acceptance Criteria
- A READ call and a granted write call through the gateway each send one HTTP request carrying X-Idempotency-Key equal to the context call_id and X-Execution-Mode equal to the context execution_mode.
- RepositoryGateway.execute() has no default for the context, and both of its ToolExecutor.execute() calls pass it.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
Check docs/23_agent/agent_02_runtime-architecture.md; no change is expected.

## Out of Scope
Changing the transport's refusal rule.

## Dependencies
Blocks issues/20261223-003810_mcpcallref002_gateway-duplicate-audit-record.md (same method; fix this first).

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Fix only the context forwarding and its tests. Do not relax the transport gate and do not add a fallback context.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003809
- **Related target files**: scripts/agent/repository_gateway.py, scripts/agent/tool_runner.py, tests/agent/test_repository_gateway.py, tests/agent/test_tool_runner.py
