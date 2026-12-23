## Goal
- The startup routing_drift stage that can never report is gone.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: `shared/tool_routing_validation.py` (its function is still used by `verify_tool_safety_tiers`) and every other file.
- **Dependencies**: N/A: none.

## Background
- `check_config` runs before `_discover_tools`, the only production assignment of `runtime_tools`, so `check_routing_safety_tiers` returns an empty list.
- `rg -n check_routing_safety_tiers scripts tests config deploy docs tools` shows one production call.
- `check_tool_safety_tiers` in `shared/tool_routing_validation.py` is also called by `verify_tool_safety_tiers` in the same module and is cited by MCP documentation, so it stays.
- Coverage after removal: `validate_tool_schema_v2` rejects an entry without a declared `agent_safety_tier` (FATAL for a required server, otherwise the tool is not registered), and discovery reports live routing drift as FATAL.

## Problem
A safety check appears to exist at startup but cannot fire.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the config-stage block and its wrapper without moving the check after discovery, and document which checks cover routing drift and safety tiers.

## Requirements
- `REQ-001`: The `routing_drift` stage and `check_routing_safety_tiers` are removed and startup results are unchanged.
- `REQ-002`: Documentation states the remaining coverage and names no removed stage or nonexistent caller; the manifest and generated reference match.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/startup_validation.py` | Modify: delete `check_routing_safety_tiers`, the config-stage `routing_drift` block, and the drift wording in the module docstring. | The live registry is empty when the stage runs. | REQ-001; AC-1 | `check_config` runs before `_discover_tools` (checked in Step 2) | `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Verified |
| `tests/agent/test_startup_validation.py` | Modify: remove the drift-stage tests and `check_routing_safety_tiers` mocks. | They patch the removed name. | REQ-001; AC-1 | `TestCheckConfigStage` (checked in Step 2) | `tests/agent/test_startup_validation.py` | Verified |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Modify: remove the drift patch strings, the two `check_routing_safety_tiers` tests with their import, and the safety-tier stage-failure case. | They reference the removed function. | REQ-001; AC-1 | `patch(f"{MODULE}.check_routing_safety_tiers")` (checked in Step 2) | `tests/agent/shared/test_startup_validation_pipeline.py` | Verified |
| `tests/agent/test_startup_severity_classification.py` | Modify: remove the three `routing_drift` cases and fix the module docstring. | They assert the removed stage. | REQ-001; AC-1 | `check_routing_safety_tiers` mocks (checked in Step 2) | `tests/agent/test_startup_severity_classification.py` | Verified |
| `tests/agent/test_startup_memory_failures.py` | Modify: remove the `check_routing_safety_tiers` mock. | Patching a missing attribute fails. | REQ-001; AC-1 | mock dict (checked in Step 2) | `tests/agent/test_startup_memory_failures.py` | Verified |
| `tests/agent/_startup_check_harness.py` | Modify: remove the `check_routing_safety_tiers` mock and fix the mock count in the docstring. | Patching a missing attribute fails. | REQ-001; AC-1 | mock dict (checked in Step 2) | `tests/agent/_startup_check_harness.py` | Verified |
| `tests/agent/test_security_audit_config_isolation.py` | Modify: remove the `check_routing_safety_tiers` mock in `_run_config_stage`. | Patching a missing attribute fails. | REQ-001; AC-1 | `_run_config_stage` (checked in Step 2) | `tests/agent/test_security_audit_config_isolation.py` | Verified |
| `tests/agent/services/test_routing_drift.py` | Delete: the whole module. | It tests only the removed function; `tests/shared/test_tool_safety_tiers.py` covers the shared check. | REQ-001; AC-1 | imports `check_routing_safety_tiers` (checked in Step 2) | `tests/agent/services/test_routing_drift.py` | Verified |
| `tools/test_taxonomy_baseline.txt` | Modify: remove the line for `tests/agent/services/test_routing_drift.py`. | The baselined file is deleted. | REQ-001; AC-1 | `rg test_routing_drift tools` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify: drop `routing_drift` from the stage list and notes and state that the schema-2.0 entry validation and discovery live-drift findings cover safety tiers and routing drift. | The page describes the removed stage. | REQ-002; AC-2 | Severity Mapping section (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md` | Modify: remove `routing_drift` from the list of per-check severity rules. | The stage no longer exists. | REQ-002; AC-2 | Severity pointer sentence (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Modify: state that `check_tool_safety_tiers` has no startup caller and name the coverage. | It names `agent/services/routing_drift.py`, which does not exist. | REQ-002; AC-2 | Safety Tier Verification section (checked in Step 2) | N/A: no test covers it | Verified |
| `registry/manifests/agent_api.yaml` | Modify: regenerate the manifest without `check_routing_safety_tiers`. | The function is removed. | REQ-002; AC-2 | `check_routing_safety_tiers` entry (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify: re-render from the manifest with `tools/generate_reference_table.py --manifests`. | The generated table lists the removed function. | REQ-002; AC-2 | `check_routing_safety_tiers` row (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/tool_routing_validation.py` | `verify_tool_safety_tiers` keeps using the shared check. | REQ-001 |
| `scripts/agent/services/mcp_tool_discovery.py` | `_build_drift_findings` covers live drift. | REQ-002 |
| `scripts/agent/services/mcp_tool_discovery_fetch.py` | Schema-2.0 validation rejects undeclared tiers. | REQ-002 |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | INV-07 Safety Tier Fail-Closed. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'check_routing_safety_tiers|"routing_drift"' scripts tests` finds nothing and the startup tests pass.
- `AC-2` (`REQ-002`): `uv run python tools/generate_reference_table.py --check` passes and `rg -n 'routing_drift|routing_drift.py' docs/23_agent/agent_10_01* docs/23_agent/agent_10_04* docs/22_mcp` finds nothing.

## Tests
- tests/agent/test_startup_validation.py
- tests/agent/shared/test_startup_validation_pipeline.py
- tests/agent/test_startup_severity_classification.py
- tests/agent/test_startup_memory_failures.py
- tests/agent/test_security_audit_config_isolation.py
- tests/shared/test_tool_safety_tiers.py

## Documentation Impact
`agent_10_01`, `agent_10_04`, `mcp_03_02`, and the regenerated `agent_13`.

## Assumptions
- INV-07 stays satisfied: undeclared tiers are rejected at discovery and live drift is FATAL.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/startup_validation.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_startup_validation.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_startup_severity_classification.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_startup_memory_failures.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/_startup_check_harness.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_security_audit_config_isolation.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/services/test_routing_drift.py` | Delete | Low | N/A | N/A | rsynced |
| `tools/test_taxonomy_baseline.txt` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Modify | Low | N/A | N/A | not applicable |
| `registry/manifests/agent_api.yaml` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Delete the block; no replacement stage. A tool rejected on a non-required server stays unregistered with a WARNING, as today.

## Implementation steps
1. **Phase 1: Code**
   - [ ] Remove the stage. (REQ-001; `scripts/agent/startup_validation.py`)
2. **Phase 2: Tests**
   - [ ] Remove drift tests, mocks, and the baseline line. (REQ-001; `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup_memory_failures.py`, `tests/agent/_startup_check_harness.py`, `tests/agent/test_security_audit_config_isolation.py`, `tests/agent/services/test_routing_drift.py`, `tools/test_taxonomy_baseline.txt`)
3. **Phase 3: Documents**
   - [ ] Update pages, manifest, and reference. (REQ-002; `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md`, `docs/22_mcp/mcp_03_02_tool-registry.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: removing the function breaks the old tests

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/agent/test_startup_validation.py tests/agent/shared/test_startup_validation_pipeline.py tests/agent/test_startup_severity_classification.py tests/agent/test_startup_memory_failures.py tests/agent/test_security_audit_config_isolation.py tests/shared/test_tool_safety_tiers.py | All pass | Not run at plan time |
| scripts/agent | Static | uv run ruff check scripts/agent tests/agent | No findings | All checks passed |
| scripts/agent | Static | uv run mypy scripts/agent | No issues | Success, 169 source files |
| import contracts | Static | uv run lint-imports | No broken contract | 10 kept, 0 broken |
| whole repository | Regression | uv run pytest | All pass | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A reader expects a startup safety-tier check. → **Mitigation**: The coverage is recorded in `agent_10_01`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code | Completed | — | 20261224-011200 |  |
| 2 | Tests | Completed | — | 20261224-011200 |  |
| 3 | Documents | Completed | — | 20261224-011200 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003253_01_scripts_agent_startup_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003253_04_tests_agent_test_startup_severity_classification.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003253_05_tests_agent_test_startup_memory_failures.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003253_06_tests_agent__startup_check_harness.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003253_07_tests_agent_test_security_audit_config_isolation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003253_08_tests_agent_services_test_routing_drift.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003253_09_tools_test_taxonomy_baseline.txt.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003253_10_docs_23_agent_agent_10_01_operations-and-observability-startup-and-health.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003253_11_docs_23_agent_agent_10_04_operations-and-observability-validation-and-troubleshooting.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003253_12_docs_22_mcp_mcp_03_02_tool-registry.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003253_13_registry_manifests_agent_api.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003253_14_docs_23_agent_agent_13_reference-api-generated.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234330_agentboot002_remove-inert-routing-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-000722
- **Evidence revision**: 68eaa872f6573ef575e072f3ae93465008aa1e05
- **Related target files**: `scripts/agent/startup_validation.py`, `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup_memory_failures.py`, `tests/agent/_startup_check_harness.py`, `tests/agent/test_security_audit_config_isolation.py`, `tests/agent/services/test_routing_drift.py`, `tools/test_taxonomy_baseline.txt`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md`, `docs/22_mcp/mcp_03_02_tool-registry.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/startup_validation.py` | 1 | AC-1 | `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_startup_validation.py` | 2 | AC-1 | `tests/agent/test_startup_validation.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/shared/test_startup_validation_pipeline.py` | 2 | AC-1 | `tests/agent/shared/test_startup_validation_pipeline.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_startup_severity_classification.py` | 2 | AC-1 | `tests/agent/test_startup_severity_classification.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_startup_memory_failures.py` | 2 | AC-1 | `tests/agent/test_startup_memory_failures.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/_startup_check_harness.py` | 2 | AC-1 | `tests/agent/_startup_check_harness.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_security_audit_config_isolation.py` | 2 | AC-1 | `tests/agent/test_security_audit_config_isolation.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/services/test_routing_drift.py` | 2 | AC-1 | `tests/agent/services/test_routing_drift.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tools/test_taxonomy_baseline.txt` | 2 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 3 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md` | 3 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_03_02_tool-registry.md` | 3 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `registry/manifests/agent_api.yaml` | 3 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_13_reference-api-generated.md` | 3 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003253 -->
