# Wire or remove the agent-side reconcile request

## Priority
Low

## Summary
The reconcile request has a client method and a service method but nothing in the agent triggers it.

## Background
The server endpoint POST /v1/call_state/{key}/reconcile is documented as called by the Agent. The service docstring calls it an operator-triggered path.
Verification (2026-12-23, adversarial re-check): Confirmed, and worse than filed.
- McpCallRecoveryService.reconcile() cannot succeed against a real server: it validates the answer with _validated_resolution(), which requires lease_live, and ReconcileResponse (scripts/mcp_servers/models.py, extra="forbid") has no such field. tests/integration/test_call_state_crash_injection_across_processes.py asserts that reconcile() returns None for a successful server reconcile; tests/agent/test_mcp_call_recovery.py passes only because its mocked payload adds lease_live.
- ControlClient.request_reconcile() is also the client the integration tests use to exercise the server endpoint (two call sites), so deleting it is not free.
- plans/done/20261123-090353_mcpdl004 requires the two server endpoints (REQ-001) and an Agent recovery service consulted during classify_stale_pending (REQ-005). It does not require an Agent-side reconcile trigger; the implementation procedure only calls reconcile() an "operator-triggered path".
- Consequence to record: with no trigger, no production path POSTs to the reconcile endpoint, so server-side reconcilers run only for a caller outside this repository (an operator holding the control token).

## Problem
Explicit in code (rg over scripts/): McpCallRecoveryService.reconcile() has no production caller, and ControlClient.request_reconcile() is called only from it. No slash command or startup step triggers reconciliation. Tests call reconcile().

## Reason for Change
An operator path that cannot be operated misleads readers of the design.

## Implementation Intent
Remove McpCallRecoveryService.reconcile() and the request selector in _read(). Keep ControlClient.request_reconcile() as the client of the server endpoint. Correct the documents. An operator trigger is a separate feature and is not built here.

## Target Files or Areas
- scripts/agent/mcp_call_recovery.py
- tests/agent/test_mcp_call_recovery.py
- tests/integration/test_call_state_crash_injection_across_processes.py
- docs/22_mcp/mcp_02_01_endpoints-and-transport.md
- docs/23_agent/agent_14_reference-api-subpackages-generated.md or agent_13 (regenerate)

## Required Changes
- Delete reconcile() and the request parameter of _read(); update the module docstring if it mentions reconcile.
- Delete the two reconcile() unit tests (and the mocked lease_live reconcile payloads) and the reconcile() assertion in the integration test; keep its request_reconcile() and resolve_state() assertions.
- In mcp_02_01, state that the reconcile path is called with the control token and that the Agent has no built-in trigger for it.

## Constraints
The server endpoint and the automatic state read must not change.

## Acceptance Criteria
- rg finds no reconcile( call on McpCallRecoveryService in scripts/ or tests/.
- The integration tests that POST to the reconcile endpoint still pass.
- mcp_02_01 no longer says the Agent calls the reconcile path.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
Required: the endpoint table names the Agent as caller of the reconcile path.

## Out of Scope
Server-side reconcilers.

## Dependencies
N/A: none

## Unresolved Questions
Resolved (recommended option, proceed): remove the Agent-side method. It is unreachable and cannot succeed, and wiring it would need a new command plus a response-validation fix, which is a feature to be requested on its own.

## AI Implementation Instruction
Do not change the server endpoint or ControlClient.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003820
- **Related target files**: scripts/agent/mcp_call_recovery.py, tests/integration/test_call_state_crash_injection_across_processes.py, tests/agent/test_mcp_call_recovery.py, docs/22_mcp/mcp_02_01_endpoints-and-transport.md
