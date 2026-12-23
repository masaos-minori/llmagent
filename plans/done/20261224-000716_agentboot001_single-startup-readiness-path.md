## Goal
- Startup readiness errors reach the pipeline through one direct path, one fatal per error.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `check_readiness` in `services/mcp_health.py` raises `RuntimeError` when `result.errors` is non-empty; `_check_service_readiness` in `startup_validation.py` then loops over `result.error_messages()`, which is unreachable.
- `rg -n 'check_readiness|check_service_health' scripts tests` shows startup as the only production caller of the wrapper, and the wrapper as the only production caller of `check_service_health`.
- The `gates=None` self-probe of `check_service_health` is used only by tests.
- Because the wrapper raises, readiness warnings are also lost on a failing startup.

## Problem
Errors reach the pipeline only through a broad exception handler, and the intended path is dead.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Call `check_service_health` directly with the collected gates, record each error as a fatal with its remediation, and remove the raising wrapper, the optional self-probe, and the then-unused `error_messages`.

## Requirements
- `REQ-001`: Each readiness error becomes one `readiness` FATAL naming the service label and message, with the matching remediation; startup still aborts on required-service, Safety, and Integrity failures, and warnings are recorded as well.
- `REQ-002`: `check_readiness`, `HealthCheckResult.error_messages`, and the `gates=None` self-probe are removed and `gates` is required.
- `REQ-003`: ADR citations, the registry manifest, and the generated reference name only existing functions.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/mcp_health.py` | Modify: delete `check_readiness`, make `gates` a required argument of `check_service_health` without the self-probe, turn `_remediation` into a public per-error `remediation_for`, and fix the docstrings. | The wrapper raises before the per-error loop can run. | REQ-001, REQ-002; AC-1, AC-2 | `check_readiness`, `check_service_health`, `_remediation` (checked in Step 2) | `tests/agent/test_mcp_health_posture.py`, `tests/agent/test_repl_health.py` | Verified |
| `scripts/agent/startup_validation.py` | Modify: in `_check_service_readiness` call `check_service_health(ctx, gates=gates)` and add one fatal per `result.errors` entry with `remediation_for`, keeping the probe exception handler, and update the module docstring. | This is the only production caller. | REQ-001, REQ-002; AC-1, AC-2 | `_check_service_readiness` (checked in Step 2) | `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Verified |
| `scripts/agent/shared/health_models.py` | Modify: delete `HealthCheckResult.error_messages`. | Its only production caller iterates `errors` after this change. | REQ-002; AC-2 | `rg error_messages` (checked in Step 2) | `tests/agent/test_repl_health.py` | Verified |
| `tests/agent/test_repl_health.py` | Modify: replace `TestCheckReadiness` raise assertions with `errors` assertions on `check_service_health` with explicit `gates`, and drop `error_messages` uses. | It imports the removed wrapper and omits `gates`. | REQ-002; AC-2 | `TestCheckReadiness` (checked in Step 2) | `tests/agent/test_repl_health.py` | Verified |
| `tests/agent/test_failure_handling_policy_cross_cutting.py` | Modify: collect gates and assert on `check_service_health(...).errors` instead of a raised RuntimeError. | It imports `check_readiness`. | REQ-001, REQ-002; AC-1, AC-2 | `TestFailureHandlingPolicy` (checked in Step 2) | `tests/agent/test_failure_handling_policy_cross_cutting.py` | Verified |
| `tests/agent/test_mcp_health_posture.py` | Modify: move the readiness-wrapper and optional-gates cases to `check_service_health` with explicit gates and `remediation_for`. | It tests the wrapper and the self-probe. | REQ-001, REQ-002; AC-1, AC-2 | `TestCheckReadinessPosture`, `TestOptionalGatesArgument` (checked in Step 2) | `tests/agent/test_mcp_health_posture.py` | Verified |
| `tests/agent/test_startup_validation.py` | Modify: patch `check_service_health` and add the required-service and Safety failure cases asserting one fatal per error with remediation. | It patches the removed name. | REQ-001, REQ-002; AC-1, AC-2 | mock dict key `check_readiness` (checked in Step 2) | `tests/agent/test_startup_validation.py` | Verified |
| `tests/agent/_startup_check_harness.py` | Modify: patch `agent.startup_validation.check_service_health` instead of `check_readiness`. | The patched attribute disappears. | REQ-002; AC-2 | mock dict key `check_readiness` (checked in Step 2) | `tests/agent/_startup_check_harness.py` | Verified |
| `tests/agent/test_startup_severity_classification.py` | Modify: replace the raise-based readiness case with an errors-based one and patch `check_service_health`. | It pins the old broad-except message. | REQ-001, REQ-002; AC-1, AC-2 | `test_readiness_fatal_via_production_mode_raise` (checked in Step 2) | `tests/agent/test_startup_severity_classification.py` | Verified |
| `tests/agent/test_startup_memory_failures.py` | Modify: patch `check_service_health` instead of `check_readiness`. | The patched attribute disappears. | REQ-002; AC-2 | mock dict key `check_readiness` (checked in Step 2) | `tests/agent/test_startup_memory_failures.py` | Verified |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Modify: patch `check_service_health` instead of `check_readiness` in every patch string. | The patch strings name the removed function. | REQ-002; AC-2 | `patch(f"{MODULE}.check_readiness")` (checked in Step 2) | `tests/agent/shared/test_startup_validation_pipeline.py` | Verified |
| `docs/10_adr/adr_01_index.md` | Modify: replace `check_readiness()` in the two ADR-004 invariant rows with `check_service_health()` and startup validation. | The named function is removed. | REQ-003; AC-3 | `rg check_readiness docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify: replace the `check_readiness()` citation with `check_service_health()`. | The named function is removed. | REQ-003; AC-3 | `rg check_readiness docs` (checked in Step 2) | N/A: no test covers it | Verified |
| `registry/manifests/agent_api.yaml` | Modify: regenerate the manifest so `check_readiness` is gone and `remediation_for` is listed. | The manifest mirrors public functions. | REQ-003; AC-3 | `check_readiness` entry (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify: re-render from the manifest with `tools/generate_reference_table.py --manifests`. | The generated table lists the removed function. | REQ-003; AC-3 | `check_readiness` row (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/startup.py` | `_finish_validation_stage` logs and raises on fatals. | REQ-001 |
| `scripts/agent/startup_reporter.py` | Prints message and remediation per outcome. | REQ-001 |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Fail-fast invariants and the `check_service_health` citation. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A test drives a required-service failure and a Safety failure through `check_services()` and finds one FATAL per error with label and remediation, and no discovery call.
- `AC-2` (`REQ-002`): `rg -n 'check_readiness|error_messages\(' scripts tests` finds no match on `HealthCheckResult` or the wrapper, and mypy passes with required `gates`.
- `AC-3` (`REQ-003`): `uv run python tools/generate_reference_table.py --check` passes and `rg -n check_readiness docs registry` finds nothing.

## Tests
- tests/agent/test_repl_health.py
- tests/agent/test_failure_handling_policy_cross_cutting.py
- tests/agent/test_mcp_health_posture.py
- tests/agent/test_startup_validation.py
- tests/agent/test_startup_severity_classification.py
- tests/agent/test_startup_memory_failures.py
- tests/agent/shared/test_startup_validation_pipeline.py

## Documentation Impact
`adr_01_index.md`, ADR-003, and the regenerated reference in `agent_14`.

## Assumptions
- The readiness summary counting several fatals instead of one is acceptable.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/mcp_health.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/startup_validation.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/shared/health_models.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_repl_health.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_failure_handling_policy_cross_cutting.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_mcp_health_posture.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_startup_validation.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/_startup_check_harness.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_startup_severity_classification.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_startup_memory_failures.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/10_adr/adr_01_index.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify | Low | N/A | N/A | not applicable |
| `registry/manifests/agent_api.yaml` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`gates = await collect_server_postures(ctx)`; `result = await check_service_health(ctx, gates=gates)`; warnings as before; `for e in result.errors: pipeline.add_fatal('readiness', f'{e.label}: {e.message}', remediation=remediation_for(e))`; add OK when no issues.

## Implementation steps
1. **Phase 1: Code**
   - [ ] Remove the wrapper and report errors directly. (REQ-001, REQ-002; `scripts/agent/services/mcp_health.py`, `scripts/agent/startup_validation.py`, `scripts/agent/shared/health_models.py`)
2. **Phase 2: Tests**
   - [ ] Retarget tests and patch strings. (REQ-001, REQ-002; `tests/agent/test_repl_health.py`, `tests/agent/test_failure_handling_policy_cross_cutting.py`, `tests/agent/test_mcp_health_posture.py`, `tests/agent/test_startup_validation.py`, `tests/agent/_startup_check_harness.py`, `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup_memory_failures.py`, `tests/agent/shared/test_startup_validation_pipeline.py`)
3. **Phase 3: Documents**
   - [ ] Update ADR citations, manifest, and generated reference. (REQ-003; `docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: removing the functions breaks the old tests

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/agent/test_repl_health.py tests/agent/test_failure_handling_policy_cross_cutting.py tests/agent/test_mcp_health_posture.py tests/agent/test_startup_validation.py tests/agent/test_startup_severity_classification.py tests/agent/test_startup_memory_failures.py tests/agent/shared/test_startup_validation_pipeline.py | All pass | Not run at plan time |
| scripts/agent | Static | uv run ruff check scripts/agent tests/agent | No findings | All checks passed |
| scripts/agent | Static | uv run mypy scripts/agent | No issues | Success, 169 source files |
| import contracts | Static | uv run lint-imports | No broken contract | 10 kept, 0 broken |
| whole repository | Regression | uv run pytest | All pass | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A startup abort is lost because nothing raises inside readiness. → **Mitigation**: The pipeline test asserts that each error is FATAL and discovery is skipped.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code | Completed | — | 20261224-011057 |  |
| 2 | Tests | Completed | — | 20261224-011057 |  |
| 3 | Documents | Completed | — | 20261224-011057 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003237_01_scripts_agent_services_mcp_health.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003237_02_scripts_agent_startup_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003237_03_scripts_agent_shared_health_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003237_04_tests_agent_test_repl_health.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003237_05_tests_agent_test_failure_handling_policy_cross_cutting.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003237_08_tests_agent__startup_check_harness.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003237_09_tests_agent_test_startup_severity_classification.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003237_10_tests_agent_test_startup_memory_failures.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003237_12_docs_10_adr_adr_01_index.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003237_13_docs_10_adr_adr_02_02_003_agent-runtime-tool-registry-routing-authority.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003237_14_registry_manifests_agent_api.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003237_15_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234329_agentboot001_single-startup-readiness-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-000716
- **Evidence revision**: 68eaa872f6573ef575e072f3ae93465008aa1e05
- **Related target files**: `scripts/agent/services/mcp_health.py`, `scripts/agent/startup_validation.py`, `scripts/agent/shared/health_models.py`, `tests/agent/test_repl_health.py`, `tests/agent/test_failure_handling_policy_cross_cutting.py`, `tests/agent/test_mcp_health_posture.py`, `tests/agent/test_startup_validation.py`, `tests/agent/_startup_check_harness.py`, `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup_memory_failures.py`, `tests/agent/shared/test_startup_validation_pipeline.py`, `docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/services/mcp_health.py` | 1 | AC-1, AC-2 | `tests/agent/test_mcp_health_posture.py`, `tests/agent/test_repl_health.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/services/mcp_health.py` | 1 | AC-1, AC-2 | `tests/agent/test_mcp_health_posture.py`, `tests/agent/test_repl_health.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/startup_validation.py` | 1 | AC-1, AC-2 | `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/startup_validation.py` | 1 | AC-1, AC-2 | `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/shared/health_models.py` | 1 | AC-2 | `tests/agent/test_repl_health.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_repl_health.py` | 2 | AC-2 | `tests/agent/test_repl_health.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_failure_handling_policy_cross_cutting.py` | 2 | AC-1, AC-2 | `tests/agent/test_failure_handling_policy_cross_cutting.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_failure_handling_policy_cross_cutting.py` | 2 | AC-1, AC-2 | `tests/agent/test_failure_handling_policy_cross_cutting.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_mcp_health_posture.py` | 2 | AC-1, AC-2 | `tests/agent/test_mcp_health_posture.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_mcp_health_posture.py` | 2 | AC-1, AC-2 | `tests/agent/test_mcp_health_posture.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_startup_validation.py` | 2 | AC-1, AC-2 | `tests/agent/test_startup_validation.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_startup_validation.py` | 2 | AC-1, AC-2 | `tests/agent/test_startup_validation.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/_startup_check_harness.py` | 2 | AC-2 | `tests/agent/_startup_check_harness.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_startup_severity_classification.py` | 2 | AC-1, AC-2 | `tests/agent/test_startup_severity_classification.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_startup_severity_classification.py` | 2 | AC-1, AC-2 | `tests/agent/test_startup_severity_classification.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_startup_memory_failures.py` | 2 | AC-2 | `tests/agent/test_startup_memory_failures.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/shared/test_startup_validation_pipeline.py` | 2 | AC-2 | `tests/agent/shared/test_startup_validation_pipeline.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/10_adr/adr_01_index.md` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `registry/manifests/agent_api.yaml` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003237 -->
