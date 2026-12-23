## Goal
- Unused startup status members, single-use result types, and unreachable guards are gone.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: The FATAL branch of `_record_rag_unverified`, `OutputTag.SKIPPED`, ADR-004, and every other file.
- **Dependencies**: agentboot001 and agentboot002 first (shared files).

## Background
- `rg -n 'add_skipped|fatal_messages' scripts tests` shows definitions and tests only, so no startup check records `SKIPPED` and the reporter's skipped count is always 0. `StartupValidationResult.warning_messages` also has no production caller.
- The FATAL branch of `_record_rag_unverified` is not removed: it is the consumer of the single ADR-004 severity policy point `_rag_unverified_status`, documented in `agent_10_01` and pinned by `test_the_policy_point_alone_decides_the_severity`.
- In `factory.py`, `LlmClientResult` and `ToolExecutorResult` are used once each, `_build_audit_client` ignores its argument, and the module docstring says `CommandRegistry` and `Orchestrator` remain on `AgentREPL` although `ComponentInitializer` constructs them. The `ReplInputLoop.bind()` call named in `build_agent_context` still exists.
- `StartupBanner.n_tools`, `StartupOrchestrator.run`, and `ComponentInitializer.initialize` guard against values that are always set.
- `OutputTag.SKIPPED` is used by `tool_output.py` and stays.

## Problem
Dead branches and stale docstrings make the startup sequence read as more complex than it is.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the dead members and branches, return tuples from the factory and initializer, and correct stale docstrings.

## Requirements
- `REQ-001`: `add_skipped`, `fatal_messages`, `StartupValidationResult.warning_messages`, `StartupCheckStatus.SKIPPED`, and the skipped reporting are removed; fatal and warning output is unchanged.
- `REQ-002`: `factory.py` has no single-use result types or unused parameter and its docstrings match the wiring.
- `REQ-003`: The unreachable guards in the banner, orchestrator, and initializer are removed.
- `REQ-004`: Documentation, manifest, and generated reference describe no removed item.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/shared/health_models.py` | Modify: delete `add_skipped`, `fatal_messages`, `StartupValidationResult.warning_messages`, and `StartupCheckStatus.SKIPPED`. | No production caller exists. | REQ-001; AC-1 | `rg add_skipped/fatal_messages` (checked in Step 2) | `tests/agent/shared/test_startup_validation_pipeline.py` | Verified |
| `scripts/agent/startup_reporter.py` | Modify: remove the SKIPPED count, status word, display branch, and the skipped figure in the three summary lines. | No check records SKIPPED. | REQ-001; AC-1 | `_count_by_status`, `_status_word` (checked in Step 2) | `tests/agent/test_startup_reporter.py` | Verified |
| `scripts/agent/factory.py` | Modify: return tuples from `_build_llm_client` and `_build_tool_executor`, delete the two result dataclasses, drop the `_build_audit_client` parameter, and correct the docstrings. | Each type is used once and the parameter is ignored. | REQ-002; AC-2 | `LlmClientResult`, `ToolExecutorResult`, `_build_audit_client` (checked in Step 2) | `tests/agent/test_agent_factory.py`, `tests/integration/test_audit_writer_roundtrip.py` | Verified |
| `scripts/agent/startup_banner.py` | Modify: remove the `services is None` guard from `n_tools` and its docstring note. | The banner prints only after startup assigns services. | REQ-003; AC-3 | `StartupBanner.n_tools` (checked in Step 2) | `tests/agent/test_repl.py` | Verified |
| `scripts/agent/startup.py` | Modify: keep `cmds` and `orchestrator` as locals in `run()` and remove the two attributes and the None check. | `initialize()` always returns both. | REQ-003; AC-3 | `StartupOrchestrator.run` (checked in Step 2) | `tests/agent/test_startup_rollback.py` | Verified |
| `scripts/agent/startup_component_init.py` | Modify: have `_init_command_registry`, `_init_orchestrator`, and `_initialize` return values and remove the two attributes and None checks. | The values are always set on success. | REQ-003; AC-3 | `ComponentInitializer.initialize` (checked in Step 2) | `tests/agent/test_startup_component_init.py` | Verified |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Modify: assert on `outcomes` instead of the removed methods and delete the skipped test. | It calls the removed members. | REQ-001; AC-1 | `add_skipped`, `fatal_messages` (checked in Step 2) | `tests/agent/shared/test_startup_validation_pipeline.py` | Verified |
| `tests/agent/test_startup_reporter.py` | Modify: delete the skipped-count cases and assert the new summary line. | It uses `StartupCheckStatus.SKIPPED`. | REQ-001; AC-1 | `test_report_readiness_rag_line_shows_skipped_count` (checked in Step 2) | `tests/agent/test_startup_reporter.py` | Verified |
| `tests/agent/test_agent_factory.py` | Modify: unpack the tuple returned by `_build_tool_executor`. | It reads `result.lifecycle`. | REQ-002; AC-2 | `test_build_tool_executor_injects_the_configured_confirm_window` (checked in Step 2) | `tests/agent/test_agent_factory.py` | Verified |
| `tests/integration/test_audit_writer_roundtrip.py` | Modify: call `_build_audit_client()` without arguments. | The parameter is removed. | REQ-002; AC-2 | `_build_audit_client(cast(...))` (checked in Step 2) | `tests/integration/test_audit_writer_roundtrip.py` | Verified |
| `tests/agent/test_startup_component_init.py` | Modify: use the return values of the initializer helpers instead of `_cmds` and `_orchestrator` attributes. | The attributes are removed. | REQ-003; AC-3 | `setattr(init, "_cmds", ...)` (checked in Step 2) | `tests/agent/test_startup_component_init.py` | Verified |
| `tests/agent/test_startup_rollback.py` | Modify: assert that `run()` returns the stubbed `initialize()` pair instead of setting private attributes. | The attributes are removed. | REQ-003; AC-3 | `orch._cmds` (checked in Step 2) | `tests/agent/test_startup_rollback.py` | Verified |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify: delete the SKIPPED row of the severity table. | The status is removed. | REQ-004; AC-4 | Severity Mapping table (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md` | Modify: change the status list to FATAL / WARNING / OK. | The status is removed. | REQ-004; AC-4 | Severity pointer sentence (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md` | Modify: delete the SKIPPED subsection. | The status is removed. | REQ-004; AC-4 | `#### SKIPPED` (checked in Step 2) | N/A: no test covers it | Verified |
| `registry/manifests/agent_api.yaml` | Modify: regenerate the manifest without the two result classes. | They are removed. | REQ-004; AC-4 | `LlmClientResult`, `ToolExecutorResult` entries (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify: re-render from the manifest with `tools/generate_reference_table.py --manifests`. | The generated table lists the classes. | REQ-004; AC-4 | `LlmClientResult` row (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/repl.py` | Calls `run()` and `ReplInputLoop.bind()`. | REQ-003 |
| `scripts/agent/context.py` | `services` and `services_required` contract. | REQ-003 |
| `scripts/agent/output_tags.py` | `OutputTag.SKIPPED` is used elsewhere and stays. | REQ-001 |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Lists status removal as out of its scope. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'add_skipped|fatal_messages\(|StartupCheckStatus.SKIPPED' scripts tests` finds nothing and the reporter tests pass with fatal and warning counts only.
- `AC-2` (`REQ-002`): `rg -n 'LlmClientResult|ToolExecutorResult' scripts tests` finds nothing and the factory and audit round-trip tests pass.
- `AC-3` (`REQ-003`): The component-init and rollback tests pass, `run()` returns the initializer's pair, and mypy passes.
- `AC-4` (`REQ-004`): `uv run python tools/generate_reference_table.py --check` passes and no startup page lists a `SKIPPED` status.

## Tests
- tests/agent/shared/test_startup_validation_pipeline.py
- tests/agent/test_startup_reporter.py
- tests/agent/test_agent_factory.py
- tests/agent/test_startup_component_init.py
- tests/agent/test_startup_rollback.py
- tests/integration/test_audit_writer_roundtrip.py
- tests/agent/test_repl.py
- tests/agent/test_import_smoke.py

## Documentation Impact
`agent_10_01`, `agent_10_04`, `mcp_06_09`, and the regenerated `agent_13`.

## Assumptions
- Dropping the always-zero skipped figure from the readiness summary is acceptable.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/shared/health_models.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/startup_reporter.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/factory.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/startup_banner.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/startup.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/startup_component_init.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_startup_reporter.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_agent_factory.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/integration/test_audit_writer_roundtrip.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_startup_component_init.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_startup_rollback.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md` | Modify | Low | N/A | N/A | not applicable |
| `registry/manifests/agent_api.yaml` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Factory helpers return plain tuples; `run()` unpacks `await ComponentInitializer(...).initialize()` into locals.

## Implementation steps
1. **Phase 1: Status members**
   - [ ] Remove skipped status and unused methods. (REQ-001; `scripts/agent/shared/health_models.py`, `scripts/agent/startup_reporter.py`, `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/agent/test_startup_reporter.py`)
2. **Phase 2: Factory**
   - [ ] Inline result types. (REQ-002; `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`, `tests/integration/test_audit_writer_roundtrip.py`)
3. **Phase 3: Guards**
   - [ ] Remove unreachable guards. (REQ-003; `scripts/agent/startup_banner.py`, `scripts/agent/startup.py`, `scripts/agent/startup_component_init.py`, `tests/agent/test_startup_component_init.py`, `tests/agent/test_startup_rollback.py`)
4. **Phase 4: Documents**
   - [ ] Update pages, manifest, and reference. (REQ-004; `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md`, `docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/agent/shared/test_startup_validation_pipeline.py tests/agent/test_startup_reporter.py tests/agent/test_agent_factory.py tests/agent/test_startup_component_init.py tests/agent/test_startup_rollback.py tests/integration/test_audit_writer_roundtrip.py tests/agent/test_repl.py tests/agent/test_import_smoke.py | All pass | Not run at plan time |
| scripts/agent | Static | uv run ruff check scripts/agent tests/agent | No findings | All checks passed |
| scripts/agent | Static | uv run mypy scripts/agent | No issues | Success, 169 source files |
| import contracts | Static | uv run lint-imports | No broken contract | 10 kept, 0 broken |
| whole repository | Regression | uv run pytest | All pass | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A test stubs initializer helpers by attribute side effects. → **Mitigation**: Both initializer test modules are updated in the same phase.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Status members | Completed | — | 20261224-011304 |  |
| 2 | Factory | Completed | — | 20261224-011304 |  |
| 3 | Guards | Completed | — | 20261224-011304 |  |
| 4 | Documents | Completed | — | 20261224-011304 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003311_01_scripts_agent_shared_health_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003311_02_scripts_agent_startup_reporter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003311_03_scripts_agent_factory.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003311_04_scripts_agent_startup_banner.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003311_05_scripts_agent_startup.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003311_06_scripts_agent_startup_component_init.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003311_13_docs_23_agent_agent_10_01_operations-and-observability-startup-and-health.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-003311_14_docs_23_agent_agent_10_04_operations-and-observability-validation-and-troubleshooting.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-003311_15_docs_22_mcp_mcp_06_09_startup-validation-behavior-tool_definitions_strict.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-003311_16_registry_manifests_agent_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-003311_17_docs_23_agent_agent_13_reference-api-generated.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234331_agentboot003_remove-dead-startup-code.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-000729
- **Evidence revision**: 68eaa872f6573ef575e072f3ae93465008aa1e05
- **Related target files**: `scripts/agent/shared/health_models.py`, `scripts/agent/startup_reporter.py`, `scripts/agent/factory.py`, `scripts/agent/startup_banner.py`, `scripts/agent/startup.py`, `scripts/agent/startup_component_init.py`, `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/agent/test_startup_reporter.py`, `tests/agent/test_agent_factory.py`, `tests/integration/test_audit_writer_roundtrip.py`, `tests/agent/test_startup_component_init.py`, `tests/agent/test_startup_rollback.py`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md`, `docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/shared/health_models.py` | 1 | AC-1 | `tests/agent/shared/test_startup_validation_pipeline.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/startup_reporter.py` | 1 | AC-1 | `tests/agent/test_startup_reporter.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/factory.py` | 2 | AC-2 | `tests/agent/test_agent_factory.py`, `tests/integration/test_audit_writer_roundtrip.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/startup_banner.py` | 3 | AC-3 | `tests/agent/test_repl.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/startup.py` | 3 | AC-3 | `tests/agent/test_startup_rollback.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/startup_component_init.py` | 3 | AC-3 | `tests/agent/test_startup_component_init.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/shared/test_startup_validation_pipeline.py` | 1 | AC-1 | `tests/agent/shared/test_startup_validation_pipeline.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_startup_reporter.py` | 1 | AC-1 | `tests/agent/test_startup_reporter.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_agent_factory.py` | 2 | AC-2 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/integration/test_audit_writer_roundtrip.py` | 2 | AC-2 | `tests/integration/test_audit_writer_roundtrip.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_startup_component_init.py` | 3 | AC-3 | `tests/agent/test_startup_component_init.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_startup_rollback.py` | 3 | AC-3 | `tests/agent/test_startup_rollback.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 4 | AC-4 | targeted tests | Confirmed by repository evidence |
| REQ-004 | Required Changes | `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md` | 4 | AC-4 | targeted tests | Confirmed by repository evidence |
| REQ-004 | Required Changes | `docs/22_mcp/mcp_06_09_startup-validation-behavior-tool_definitions_strict.md` | 4 | AC-4 | targeted tests | Confirmed by repository evidence |
| REQ-004 | Required Changes | `registry/manifests/agent_api.yaml` | 4 | AC-4 | targeted tests | Confirmed by repository evidence |
| REQ-004 | Required Changes | `docs/23_agent/agent_13_reference-api-generated.md` | 4 | AC-4 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003311 -->
