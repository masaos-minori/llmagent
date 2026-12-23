## Goal
- Every tool call executes through RepositoryGateway, with no bypass path.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Implement after repl004 and session002, which edit some of the same test modules; before mcpcall006, which edits the same agent_02 section.

## Background
- The only production constructor, in `factory.py`, always sets `gateway`; `_execute_prepared_call` in `tool_runner.py` keeps a preflight and grant check for `gateway is None` that duplicates `RepositoryGateway`.
- Test fixtures in `tests/agent` and `tests/integration` set `gateway = None` and reach execution through the fallback, and several tests patch `agent.tool_runner.check_preflight`; they need a gateway.

## Problem
A second, weaker authorization path exists beside the gateway.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Make the gateway a required service and delete the fallback preflight, the duplicate grant check and its helper; keep the per-attempt side-effect flag.

## Requirements
- `REQ-001`: AppServices requires a gateway, and tool_runner executes only through it with no fallback, duplicate grant check, or helper.
- `REQ-002`: An ungranted or policy-violating side-effecting call is not executed and is reported as a denied result by the gateway, covered by tests.
- `REQ-003`: Documentation and test text describe the gateway as the single execution path.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_runner.py` | Modify: replace the body of _execute_prepared_call with the side-effect flag and gateway.execute, delete _grant_denied_result, the unused tools parameter and the check_preflight and PolicyViolationError imports. | Production always sets the gateway, so the fallback is a second authorization path. | REQ-001, REQ-002; AC-1, AC-2 | factory.py passes gateway=RepositoryGateway; rg 'gateway is not None' scripts (checked in Step 2) | `tests/agent/test_tool_runner.py` | Verified |
| `scripts/agent/context.py` | Modify: make gateway a required AppServices parameter checked against None and correct the docstring. | The type must not allow the removed state. | REQ-001; AC-1 | AppServices.__init__ gateway default None (checked in Step 2) | `tests/agent/test_context.py` | Verified |
| `tests/agent/_gateway_stub.py` | Create: add a helper returning a gateway stand-in whose execute forwards to ctx.services_required.tools.execute at call time. | MagicMock contexts need one shared forwarding gateway. | REQ-001; AC-1 | tests assign ctx.services_required.tools.execute after building the context (checked in Step 2) | `tests/agent/_gateway_stub.py` | Verified |
| `tests/agent/test_tool_runner.py` | Modify: use the stub in the context fixtures, move the grant and policy denial tests to a real RepositoryGateway with the check_preflight patch target in agent.repository_gateway, and delete the bypass-only tests. | Those tests rely on gateway None or on runner-side checks. | REQ-001, REQ-002; AC-1, AC-2 | rg -e 'gateway = None' -e 'agent.tool_runner.check_preflight' -e 'Gateway-bypass' tests/agent/test_tool_runner.py (checked in Step 2) | `tests/agent/test_tool_runner.py` | Verified |
| `tests/agent/test_context.py` | Modify: pass a gateway to every AppServices construction and add the None rejection case. | The parameter becomes required. | REQ-001; AC-1 | TestAppServicesValidation (checked in Step 2) | `tests/agent/test_context.py` | Verified |
| `tests/agent/test_dedup_audit_correlation.py` | Modify: replace gateway None with the forwarding stub. | None is no longer a supported state. | REQ-001; AC-1 | ctx.services_required.gateway = None (checked in Step 2) | `tests/agent/test_dedup_audit_correlation.py` | Verified |
| `tests/agent/test_agent_repl_tool_exec.py` | Modify: replace gateway None with the forwarding stub. | None is no longer a supported state. | REQ-001; AC-1 | ctx.services_required.gateway = None (checked in Step 2) | `tests/agent/test_agent_repl_tool_exec.py` | Verified |
| `tests/integration/test_rag_turn_integration.py` | Modify: replace gateway None with the forwarding stub. | None is no longer a supported state. | REQ-001; AC-1 | ctx.services_required.gateway = None (checked in Step 2) | `tests/integration/test_rag_turn_integration.py` | Verified |
| `tests/agent/test_tool_approval_preflight.py` | Modify: delete test_gateway_bypass_gap_resolved and the T-04 test that describes a missing gateway, keeping its check_preflight assertions where no other test covers them. | They describe the removed path. | REQ-003; AC-3 | rg 'gateway_bypass' tests/agent (checked in Step 2) | `tests/agent/test_tool_approval_preflight.py` | Verified |
| `tests/agent/test_tool_policy.py` | Modify: reword or remove the T-04 gateway-bypass test so it describes only check_preflight. | It describes the removed path. | REQ-003; AC-3 | test_t04_gateway_bypass_gap_resolved (checked in Step 2) | `tests/agent/test_tool_policy.py` | Verified |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify: delete the execute_one_tool_call enforcement point for a missing gateway from Preflight Gate Coverage. | The path no longer exists. | REQ-003; AC-3 | Enforcement Points list (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/repository_gateway.py` | The grant check and denied result shape the runner now relies on. | REQ-002 |
| `scripts/agent/factory.py` | The only production AppServices construction. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): rg -n -e 'gateway is (not )?None' -e '_grant_denied_result' scripts finds nothing.
- `AC-2` (`REQ-002`): Tests with a real RepositoryGateway show a missing grant and a policy violation return a denied result and never call the executor.
- `AC-3` (`REQ-003`): rg -n -i -e 'gateway.bypass' -e 'no gateway is configured' docs tests scripts finds nothing.

## Tests
- tests/agent/test_tool_runner.py
- tests/agent/test_context.py
- tests/agent/test_dedup_audit_correlation.py
- tests/agent/test_agent_repl_tool_exec.py
- tests/integration/test_rag_turn_integration.py
- tests/agent/test_tool_approval_preflight.py
- tests/agent/test_tool_policy.py
- tests/agent/test_tool_loop_guard_wiring.py
- tests/agent/test_repository_gateway.py

## Documentation Impact
agent_02 Preflight Gate Coverage.

## Assumptions
- A policy violation changes from a raised exception to a denied result only on the removed path.
- The tools None guard in execute_one_tool_call stays.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_runner.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/context.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/_gateway_stub.py` | Create | Low | N/A | N/A | rsynced |
| `tests/agent/test_tool_runner.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_context.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_dedup_audit_correlation.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_agent_repl_tool_exec.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/integration/test_rag_turn_integration.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_tool_approval_preflight.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_tool_policy.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify | Low | N/A | N/A | not applicable |

## Design
The runner classifies the call, sets attempt_side_effect unless the mode is preview, and returns gateway.execute; grant and policy decisions live only in the gateway.

## Implementation steps
1. **Phase 1: Require the gateway**
   - [ ] Change the runner and the container. (REQ-001, REQ-002; `scripts/agent/tool_runner.py`, `scripts/agent/context.py`)
2. **Phase 2: Move tests**
   - [ ] Add the stub and move the tests. (REQ-001, REQ-002, REQ-003; `tests/agent/_gateway_stub.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_context.py`, `tests/agent/test_dedup_audit_correlation.py`, `tests/agent/test_agent_repl_tool_exec.py`, `tests/integration/test_rag_turn_integration.py`, `tests/agent/test_tool_approval_preflight.py`, `tests/agent/test_tool_policy.py`)
3. **Phase 3: Update document**
   - [ ] Update the preflight list. (REQ-003; `docs/23_agent/agent_02_runtime-architecture.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/agent/test_tool_runner.py tests/agent/test_context.py tests/agent/test_dedup_audit_correlation.py tests/agent/test_agent_repl_tool_exec.py tests/integration/test_rag_turn_integration.py tests/agent/test_tool_approval_preflight.py tests/agent/test_tool_policy.py tests/agent/test_tool_loop_guard_wiring.py tests/agent/test_repository_gateway.py -q | all pass | not run at plan time |
| changed files | Static | uv run python tools/run_validation_gates.py | no new finding | not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A MagicMock gateway left in a fixture hides a missing grant check. → **Mitigation**: Denial tests use a real RepositoryGateway.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Require the gateway | Completed | — | 20261224-013525 |  |
| 2 | Move tests | Completed | — | 20261224-013525 |  |
| 3 | Update document | Completed | — | 20261224-013525 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003609_01_scripts_agent_tool_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003609_02_scripts_agent_context.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003609_03_tests_agent__gateway_stub.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003609_06_tests_agent_test_dedup_audit_correlation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003609_07_tests_agent_test_agent_repl_tool_exec.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003609_08_tests_integration_test_rag_turn_integration.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003609_09_tests_agent_test_tool_approval_preflight.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003609_10_tests_agent_test_tool_policy.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003609_11_docs_23_agent_agent_02_runtime-architecture.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234824_mcpcall001_require-repository-gateway.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001644
- **Evidence revision**: f380b284440ad791ddfbdeba2111b9a5d6fa2048
- **Related target files**: `scripts/agent/tool_runner.py`, `scripts/agent/context.py`, `tests/agent/_gateway_stub.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_context.py`, `tests/agent/test_dedup_audit_correlation.py`, `tests/agent/test_agent_repl_tool_exec.py`, `tests/integration/test_rag_turn_integration.py`, `tests/agent/test_tool_approval_preflight.py`, `tests/agent/test_tool_policy.py`, `docs/23_agent/agent_02_runtime-architecture.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/tool_runner.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/tool_runner.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/context.py` | 1 | AC-1 | `tests/agent/test_context.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/_gateway_stub.py` | 2 | AC-1 | `tests/agent/_gateway_stub.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_tool_runner.py` | 2 | AC-1, AC-2 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_tool_runner.py` | 2 | AC-1, AC-2 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_context.py` | 2 | AC-1 | `tests/agent/test_context.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_dedup_audit_correlation.py` | 2 | AC-1 | `tests/agent/test_dedup_audit_correlation.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_agent_repl_tool_exec.py` | 2 | AC-1 | `tests/agent/test_agent_repl_tool_exec.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/integration/test_rag_turn_integration.py` | 2 | AC-1 | `tests/integration/test_rag_turn_integration.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_tool_approval_preflight.py` | 2 | AC-3 | `tests/agent/test_tool_approval_preflight.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_tool_policy.py` | 2 | AC-3 | `tests/agent/test_tool_policy.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/23_agent/agent_02_runtime-architecture.md` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003609 -->
