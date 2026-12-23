## Goal
- The unread per-server error counters and their accessor are gone.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Implement after mcpcall002 and mcpcall003, which edit documents in the same area; no frozen plan shares these files.

## Background
- `get_error_counters` has no caller and no production code reads `stat_tool_errors` or `stat_transport_errors` of the invoker; `ctx.stats.stat_tool_errors` is a different, live counter.

## Problem
Dead bookkeeping documented as a diagnostic.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the accessor, both dictionaries, the increment helper and calls; health recording is unchanged.

## Requirements
- `REQ-001`: The counters and accessor are removed while health recording and returned results are unchanged.
- `REQ-002`: Tests and documents no longer mention the invoker counters.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/tool_transport_invoker.py` | Modify: delete get_error_counters, stat_tool_errors, stat_transport_errors, _increment_counter and the increments, and update the method docstrings. | Nothing reads the counters in production. | REQ-001; AC-1 | rg -e 'get_error_counters' -e 'stat_transport_errors' scripts (checked in Step 2) | `tests/shared/test_tool_transport_invoker.py`, `tests/shared/test_tool_executor.py` | Verified |
| `tests/shared/test_tool_transport_invoker.py` | Modify: remove the counter assertions or assignments and keep or add the health-registry assertion for the same case. | The attributes are removed. | REQ-001, REQ-002; AC-1, AC-2 | rg -e 'stat_tool_errors' -e 'stat_transport_errors' (checked in Step 2) | `tests/shared/test_tool_transport_invoker.py` | Verified |
| `tests/shared/test_tool_executor.py` | Modify: remove the counter assertions or assignments and keep or add the health-registry assertion for the same case. | The attributes are removed. | REQ-001, REQ-002; AC-1, AC-2 | rg -e 'stat_tool_errors' -e 'stat_transport_errors' (checked in Step 2) | `tests/shared/test_tool_executor.py` | Verified |
| `tests/shared/test_tool_executor_routing.py` | Modify: remove the counter assertions or assignments and keep or add the health-registry assertion for the same case. | The attributes are removed. | REQ-001, REQ-002; AC-1, AC-2 | rg -e 'stat_tool_errors' -e 'stat_transport_errors' (checked in Step 2) | `tests/shared/test_tool_executor_routing.py` | Verified |
| `tests/shared/test_tool_executor_order.py` | Modify: remove the counter assertions or assignments and keep or add the health-registry assertion for the same case. | The attributes are removed. | REQ-001, REQ-002; AC-1, AC-2 | rg -e 'stat_tool_errors' -e 'stat_transport_errors' (checked in Step 2) | `tests/shared/test_tool_executor_order.py` | Verified |
| `tests/integration/test_agent_mcp_integration.py` | Modify: remove the counter assertions or assignments and keep or add the health-registry assertion for the same case. | The attributes are removed. | REQ-001, REQ-002; AC-1, AC-2 | rg -e 'stat_tool_errors' -e 'stat_transport_errors' (checked in Step 2) | `tests/integration/test_agent_mcp_integration.py` | Verified |
| `tests/integration/test_robustness_chaos.py` | Modify: remove the counter assertions or assignments and keep or add the health-registry assertion for the same case. | The attributes are removed. | REQ-001, REQ-002; AC-1, AC-2 | rg -e 'stat_tool_errors' -e 'stat_transport_errors' (checked in Step 2) | `tests/integration/test_robustness_chaos.py` | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify: delete the sentence that tool errors are tracked through stat_tool_errors. | It documents the removed counters. | REQ-002; AC-2 | record_success sentence (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/22_mcp/mcp_03_03_transport-and-health.md` | Modify: remove the counter clauses from the tool-level and transport-level error bullet. | It documents the removed counters. | REQ-002; AC-2 | stat_tool_errors mention (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Modify: remove the counter line from the trace example and the two counter rows from the comparison table. | It documents the removed counters. | REQ-002; AC-2 | stat_transport_errors mention (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Modify: delete the Per-Server Error Counters section. | It documents the removed counters. | REQ-002; AC-2 | get_error_counters mention (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Modify: delete the paragraph about per-server counters. | It documents the removed counters. | REQ-002; AC-2 | Tool Errors And Transport Errors section (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md` | Modify: state that error_type drives the health record only. | It documents the removed counters. | REQ-002; AC-2 | error counter aggregation phrase (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/tool_executor.py` | Subclass of the invoker. | REQ-001 |
| `scripts/agent/tool_runner.py` | ctx.stats.stat_tool_errors is a different live counter. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): rg -n -e 'get_error_counters' -e 'stat_transport_errors' -e '_increment_counter' scripts tests finds nothing and the transport tests pass.
- `AC-2` (`REQ-002`): rg -n -e 'get_error_counters' -e 'stat_transport_errors' docs finds nothing and stat_tool_errors remains only for the session statistics.

## Tests
- tests/shared/test_tool_transport_invoker.py
- tests/shared/test_tool_executor.py
- tests/shared/test_tool_executor_routing.py
- tests/shared/test_tool_executor_order.py
- tests/integration/test_agent_mcp_integration.py
- tests/integration/test_robustness_chaos.py

## Documentation Impact
Five MCP pages and shared_03_03.

## Assumptions
- ctx.stats counters stay.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/tool_transport_invoker.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_tool_transport_invoker.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_tool_executor.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_tool_executor_routing.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_tool_executor_order.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/integration/test_agent_mcp_integration.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/integration/test_robustness_chaos.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_03_03_transport-and-health.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Deletion of write-only state.

## Implementation steps
1. **Phase 1: Delete code**
   - [ ] Remove the counters. (REQ-001; `scripts/shared/tool_transport_invoker.py`)
2. **Phase 2: Update tests**
   - [ ] Retarget assertions to health state. (REQ-001, REQ-002; `tests/shared/test_tool_transport_invoker.py`, `tests/shared/test_tool_executor.py`, `tests/shared/test_tool_executor_routing.py`, `tests/shared/test_tool_executor_order.py`, `tests/integration/test_agent_mcp_integration.py`, `tests/integration/test_robustness_chaos.py`)
3. **Phase 3: Update documents**
   - [ ] Remove the descriptions. (REQ-002; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_03_03_transport-and-health.md`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/shared/test_tool_transport_invoker.py tests/shared/test_tool_executor.py tests/shared/test_tool_executor_routing.py tests/shared/test_tool_executor_order.py tests/integration/test_agent_mcp_integration.py tests/integration/test_robustness_chaos.py -q | all pass | not run at plan time |
| changed files | Static | uv run python tools/run_validation_gates.py | no new finding | not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A test loses its only assertion. → **Mitigation**: Assert the health registry state in the same case.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete code | Completed | — | 20261224-013712 |  |
| 2 | Update tests | Completed | — | 20261224-013712 |  |
| 3 | Update documents | Completed | — | 20261224-013712 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003704_01_scripts_shared_tool_transport_invoker.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003704_04_tests_shared_test_tool_executor_routing.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003704_05_tests_shared_test_tool_executor_order.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003704_06_tests_integration_test_agent_mcp_integration.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003704_07_tests_integration_test_robustness_chaos.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003704_08_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003704_09_docs_22_mcp_mcp_03_03_transport-and-health.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003704_10_docs_22_mcp_mcp_03_04_tool-call-tracing-and-lifecycle.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003704_11_docs_22_mcp_mcp_06_06_end-to-end-tool-call-tracing.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003704_12_docs_22_mcp_mcp_06_10_health-reasons-and-error-kinds.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003704_13_docs_40_shared_shared_03_03_runtime_and_execution-llm-and-mcp-clients.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234827_mcpcall004_remove-unread-error-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001710
- **Evidence revision**: f380b284440ad791ddfbdeba2111b9a5d6fa2048
- **Related target files**: `scripts/shared/tool_transport_invoker.py`, `tests/shared/test_tool_transport_invoker.py`, `tests/shared/test_tool_executor.py`, `tests/shared/test_tool_executor_routing.py`, `tests/shared/test_tool_executor_order.py`, `tests/integration/test_agent_mcp_integration.py`, `tests/integration/test_robustness_chaos.py`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_03_03_transport-and-health.md`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/tool_transport_invoker.py` | 1 | AC-1 | `tests/shared/test_tool_transport_invoker.py`, `tests/shared/test_tool_executor.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_tool_transport_invoker.py` | 2 | AC-1, AC-2 | `tests/shared/test_tool_transport_invoker.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/shared/test_tool_transport_invoker.py` | 2 | AC-1, AC-2 | `tests/shared/test_tool_transport_invoker.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_tool_executor.py` | 2 | AC-1, AC-2 | `tests/shared/test_tool_executor.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/shared/test_tool_executor.py` | 2 | AC-1, AC-2 | `tests/shared/test_tool_executor.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_tool_executor_routing.py` | 2 | AC-1, AC-2 | `tests/shared/test_tool_executor_routing.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/shared/test_tool_executor_routing.py` | 2 | AC-1, AC-2 | `tests/shared/test_tool_executor_routing.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_tool_executor_order.py` | 2 | AC-1, AC-2 | `tests/shared/test_tool_executor_order.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/shared/test_tool_executor_order.py` | 2 | AC-1, AC-2 | `tests/shared/test_tool_executor_order.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/integration/test_agent_mcp_integration.py` | 2 | AC-1, AC-2 | `tests/integration/test_agent_mcp_integration.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/integration/test_agent_mcp_integration.py` | 2 | AC-1, AC-2 | `tests/integration/test_agent_mcp_integration.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/integration/test_robustness_chaos.py` | 2 | AC-1, AC-2 | `tests/integration/test_robustness_chaos.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/integration/test_robustness_chaos.py` | 2 | AC-1, AC-2 | `tests/integration/test_robustness_chaos.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 3 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_03_03_transport-and-health.md` | 3 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | 3 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | 3 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 3 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md` | 3 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003704 -->
