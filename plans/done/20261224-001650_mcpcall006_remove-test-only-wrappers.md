## Goal
- The test-only wrappers check_approval and append_event_async are gone and tests exercise the production paths.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Implement after mcpcall001 (shared agent_02 section and test_tool_approval_preflight.py) and after the agentboot plans that regenerate the manifest.

## Background
- Tests call them; production calls the underlying approval and append paths. A runtime document names `check_approval` as running preflight.

## Problem
Tests exercise a path production does not use.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Point the tests at _decide_approval and at the append worker, then delete the wrappers.

## Requirements
- `REQ-001`: check_approval and append_event_async are removed and no test or document refers to them.
- `REQ-002`: Append ordering and single-worker coverage remain.
- `REQ-003`: The documents name the live functions and the manifest and reference match.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_approval.py` | Modify: delete check_approval. | Only tests call it; production calls _decide_approval from run_approval_checks. | REQ-001; AC-1 | rg '\bcheck_approval\b' scripts (checked in Step 2) | `tests/agent/test_tool_approval_preflight.py` | Verified |
| `scripts/agent/tool_audit.py` | Modify: delete append_event_async and the asyncio import if unused afterwards. | Only tests call it. | REQ-001; AC-1 | rg append_event_async scripts (checked in Step 2) | `tests/agent/test_turn_path_write_offload.py` | Verified |
| `tests/agent/_approval_decision.py` | Create: add a helper that returns whether _decide_approval yields a decision. | Four test modules need the same boolean form. | REQ-001; AC-1 | check_approval body (checked in Step 2) | `tests/agent/_approval_decision.py` | Verified |
| `tests/agent/test_tool_approval_preflight.py` | Modify: call the helper instead of check_approval and update the module docstring. | The wrapper is removed. | REQ-001; AC-1 | rg check_approval (checked in Step 2) | `tests/agent/test_tool_approval_preflight.py` | Verified |
| `tests/agent/test_tool_approval_paths.py` | Modify: call the helper instead of check_approval. | The wrapper is removed. | REQ-001; AC-1 | rg check_approval (checked in Step 2) | `tests/agent/test_tool_approval_paths.py` | Verified |
| `tests/agent/test_tool_approval_repos.py` | Modify: call the helper instead of check_approval. | The wrapper is removed. | REQ-001; AC-1 | rg check_approval (checked in Step 2) | `tests/agent/test_tool_approval_repos.py` | Verified |
| `tests/agent/test_tool_approval_request_binding.py` | Modify: call the helper instead of check_approval. | The wrapper is removed. | REQ-001; AC-1 | rg check_approval (checked in Step 2) | `tests/agent/test_tool_approval_request_binding.py` | Verified |
| `tests/agent/test_turn_path_write_offload.py` | Modify: submit _append_core to append_executor in the ordering test and drop the async half of the failure-surfacing test. | The async wrapper is removed and ordering coverage must stay. | REQ-001, REQ-002; AC-1, AC-2 | test_gathered_group_appends_arrive_in_submission_order (checked in Step 2) | `tests/agent/test_turn_path_write_offload.py` | Verified |
| `tests/integration/test_audit_emission_migration.py` | Modify: submit _append_core to append_executor in the cross-thread ordering test. | The async wrapper is removed and ordering coverage must stay. | REQ-001, REQ-002; AC-1, AC-2 | asyncio.gather of append_event_async (checked in Step 2) | `tests/integration/test_audit_emission_migration.py` | Verified |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify: name run_approval_checks (through _decide_approval) as the approval-side enforcement point. | It names the removed wrapper. | REQ-001, REQ-003; AC-1, AC-3 | Enforcement Points list (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | Modify: replace the check_approval mentions with _decide_approval. | It names the removed wrapper. | REQ-001, REQ-003; AC-1, AC-3 | rg check_approval docs/23_agent (checked in Step 2) | N/A: no test covers it | Verified |
| `registry/manifests/agent_api.yaml` | Modify: regenerate the manifest without the two functions. | The functions are removed. | REQ-003; AC-3 | name: check_approval, name: append_event_async (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify: re-render the reference table from the manifest with tools/generate_reference_table.py. | It lists the removed functions. | REQ-003; AC-3 | rows for both names (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/tool_result_audit.py` | The production use of append_executor. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): rg -n -e '\bcheck_approval\b' -e 'append_event_async' scripts tests docs registry finds nothing.
- `AC-2` (`REQ-002`): The ordering tests still assert submission order on the audit-append worker.
- `AC-3` (`REQ-003`): uv run python tools/generate_reference_table.py --check passes.

## Tests
- tests/agent/test_tool_approval_preflight.py
- tests/agent/test_tool_approval_paths.py
- tests/agent/test_tool_approval_repos.py
- tests/agent/test_tool_approval_request_binding.py
- tests/agent/test_turn_path_write_offload.py
- tests/integration/test_audit_emission_migration.py

## Documentation Impact
agent_02, agent_06_02, and the regenerated agent_13.

## Assumptions
- Tests may import private functions of the module under test.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_approval.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/tool_audit.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/_approval_decision.py` | Create | Low | N/A | N/A | rsynced |
| `tests/agent/test_tool_approval_preflight.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_tool_approval_paths.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_tool_approval_repos.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_tool_approval_request_binding.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_turn_path_write_offload.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/integration/test_audit_emission_migration.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | Modify | Low | N/A | N/A | not applicable |
| `registry/manifests/agent_api.yaml` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | N/A | N/A | not applicable |

## Design
append_event already submits _append_core to the single worker, so ordering tests submit the same core directly.

## Implementation steps
1. **Phase 1: Move tests**
   - [ ] Add the helper and retarget tests. (REQ-001, REQ-002; `tests/agent/_approval_decision.py`, `tests/agent/test_tool_approval_preflight.py`, `tests/agent/test_tool_approval_paths.py`, `tests/agent/test_tool_approval_repos.py`, `tests/agent/test_tool_approval_request_binding.py`, `tests/agent/test_turn_path_write_offload.py`, `tests/integration/test_audit_emission_migration.py`)
2. **Phase 2: Delete wrappers**
   - [ ] Remove both functions. (REQ-001; `scripts/agent/tool_approval.py`, `scripts/agent/tool_audit.py`)
3. **Phase 3: Update documents**
   - [ ] Correct documents and regenerate. (REQ-003; `docs/23_agent/agent_02_runtime-architecture.md`, `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/agent/test_tool_approval_preflight.py tests/agent/test_tool_approval_paths.py tests/agent/test_tool_approval_repos.py tests/agent/test_tool_approval_request_binding.py tests/agent/test_turn_path_write_offload.py tests/integration/test_audit_emission_migration.py -q | all pass | not run at plan time |
| changed files | Static | uv run python tools/run_validation_gates.py | no new finding | not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Calling append_event inside the worker would deadlock. → **Mitigation**: Ordering tests submit _append_core, never append_event.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move tests | Completed | — | 20261224-013844 |  |
| 2 | Delete wrappers | Completed | — | 20261224-013844 |  |
| 3 | Update documents | Completed | — | 20261224-013844 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003623_01_scripts_agent_tool_approval.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003623_02_scripts_agent_tool_audit.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003623_03_tests_agent__approval_decision.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003623_05_tests_agent_test_tool_approval_paths.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003623_06_tests_agent_test_tool_approval_repos.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003623_07_tests_agent_test_tool_approval_request_binding.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003623_09_tests_integration_test_audit_emission_migration.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003623_10_docs_23_agent_agent_02_runtime-architecture.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003623_11_docs_23_agent_agent_06_02_tool-execution-and-approval-approval.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003623_12_registry_manifests_agent_api.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003623_13_docs_23_agent_agent_13_reference-api-generated.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234829_mcpcall006_remove-test-only-wrappers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001650
- **Evidence revision**: f380b284440ad791ddfbdeba2111b9a5d6fa2048
- **Related target files**: `scripts/agent/tool_approval.py`, `scripts/agent/tool_audit.py`, `tests/agent/_approval_decision.py`, `tests/agent/test_tool_approval_preflight.py`, `tests/agent/test_tool_approval_paths.py`, `tests/agent/test_tool_approval_repos.py`, `tests/agent/test_tool_approval_request_binding.py`, `tests/agent/test_turn_path_write_offload.py`, `tests/integration/test_audit_emission_migration.py`, `docs/23_agent/agent_02_runtime-architecture.md`, `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/tool_approval.py` | 2 | AC-1 | `tests/agent/test_tool_approval_preflight.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/tool_audit.py` | 2 | AC-1 | `tests/agent/test_turn_path_write_offload.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/_approval_decision.py` | 1 | AC-1 | `tests/agent/_approval_decision.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_tool_approval_preflight.py` | 1 | AC-1 | `tests/agent/test_tool_approval_preflight.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_tool_approval_paths.py` | 1 | AC-1 | `tests/agent/test_tool_approval_paths.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_tool_approval_repos.py` | 1 | AC-1 | `tests/agent/test_tool_approval_repos.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_tool_approval_request_binding.py` | 1 | AC-1 | `tests/agent/test_tool_approval_request_binding.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_turn_path_write_offload.py` | 1 | AC-1, AC-2 | `tests/agent/test_turn_path_write_offload.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_turn_path_write_offload.py` | 1 | AC-1, AC-2 | `tests/agent/test_turn_path_write_offload.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/integration/test_audit_emission_migration.py` | 1 | AC-1, AC-2 | `tests/integration/test_audit_emission_migration.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/integration/test_audit_emission_migration.py` | 1 | AC-1, AC-2 | `tests/integration/test_audit_emission_migration.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/23_agent/agent_02_runtime-architecture.md` | 3 | AC-1, AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/23_agent/agent_02_runtime-architecture.md` | 3 | AC-1, AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | 3 | AC-1, AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | 3 | AC-1, AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `registry/manifests/agent_api.yaml` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/23_agent/agent_13_reference-api-generated.md` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003623 -->
