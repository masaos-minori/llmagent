## Goal
- Four small support modules are merged into their consumers.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Apply after db005 and shared005. Apply after the frozen plans that share files: agentboot001 (test_startup_validation_pipeline.py); agentboot002 (test_startup_validation_pipeline.py); agentboot003 (test_startup_validation_pipeline.py); mcpboot003 (server.py); mcpboot004 (check_docstrings_baseline.txt); mcpboot005 (server.py, test_config_isolation_fail_closed.py, test_mcp_server_base.py); mcpboot006 (server.py, test_mcp_server_base.py); mcpcall003 (shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md); mcpcall004 (test_tool_executor_routing.py, tool_transport_invoker.py); repl004 (llm_turn_runner.py, test_llm_turn_runner.py); session002 (test_llm_turn_runner.py); workflow002 (workflow_engine.py).

## Background
- `otel_noop.py` belongs with `otel_tracer.py`, `config_errors.py` with `config_loader.py`, `tool_lifecycle.py` with `tool_transport_invoker.py`, and `count_table` of `db_maintenance.py` with `db/helper.py`.

## Problem
Small modules beside their consumers.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Merge each into its target and leave no shim; other small shared modules stay.

## Requirements
- `REQ-001`: The four modules are deleted, their contents live in `otel_tracer.py`, `config_loader.py`, `tool_transport_invoker.py`, and `db/helper.py`, and every importer, including `deploy/init_db.sh`, is updated.
- `REQ-002`: The shared document cites the new location.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/otel_noop.py` | Delete: after moving `NoOpTracer` and `NoOpSpan`. | Small module. | REQ-001; AC-1 | `rg otel_noop` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/shared/otel_tracer.py` | Modify: add `NoOpTracer` and `NoOpSpan`. | Owner of tracer construction. | REQ-001; AC-1 | `from shared.otel_noop import NoOpTracer` (checked in Step 2) | `tests/shared/test_otel_tracer.py` | Verified |
| `scripts/agent/llm_turn_runner.py` | Modify: import `NoOpSpan` from `shared.otel_tracer`. | Import moved. | REQ-001; AC-1 | `rg otel_noop` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/agent/workflow/workflow_engine.py` | Modify: import `NoOpSpan` from `shared.otel_tracer`. | Import moved. | REQ-001; AC-1 | `rg otel_noop` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/shared/config_errors.py` | Delete: after moving the five exception classes. | Small module. | REQ-001; AC-1 | `rg config_errors` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/shared/config_loader.py` | Modify: define the five exception classes. | Main raiser. | REQ-001; AC-1 | `from shared.config_errors import (` (checked in Step 2) | `tests/shared/test_config_loader.py` | Verified |
| `scripts/shared/mcp_dedup_config.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors scripts` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/mcp_servers/mdq/startup_config.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors scripts` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/mcp_servers/server.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors scripts` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/agent/config_builders.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors scripts` (checked in Step 2) | N/A: no test covers it | Verified |
| `deploy/init_db.sh` | Modify: import the config errors from `shared.config_loader` in the dedup heredoc. | The old module is gone. | REQ-001; AC-1 | `from shared.config_errors import` in the script (checked in Step 2) | `tests/deploy/test_init_db_schema_gate.py` | Verified |
| `scripts/shared/tool_lifecycle.py` | Delete: after moving the protocol and cooldown error. | Small module. | REQ-001; AC-1 | `rg tool_lifecycle` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/shared/tool_transport_invoker.py` | Modify: define `ServerCooldownError`, `_PERMITTED_LIFECYCLE_EXCEPTIONS`, and `LifecycleProtocol`. | Consumer of the protocol. | REQ-001; AC-1 | `from shared.tool_lifecycle import` (checked in Step 2) | `tests/shared/test_tool_transport_invoker.py` | Verified |
| `scripts/shared/tool_executor.py` | Modify: import `LifecycleProtocol` from `shared.tool_transport_invoker`. | Import moved. | REQ-001; AC-1 | `from shared.tool_lifecycle import LifecycleProtocol` (checked in Step 2) | `tests/shared/test_tool_executor_routing.py` | Verified |
| `scripts/agent/lifecycle_router.py` | Modify: import `ServerCooldownError` from `shared.tool_transport_invoker`. | Import moved. | REQ-001; AC-1 | `from shared.tool_lifecycle import ServerCooldownError` (checked in Step 2) | `tests/agent/test_lifecycle.py` | Verified |
| `scripts/shared/db_maintenance.py` | Delete: after moving `count_table`. | Small module. | REQ-001; AC-1 | `rg count_table` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/db/helper.py` | Modify: add the `count_table` function. | It operates on `SQLiteHelper`; `agent` may import `db`. | REQ-001; AC-1 | `count_table(db, ...)` callers (checked in Step 2) | `tests/db/test_sqlite_helper.py` | Verified |
| `scripts/agent/services/rag_maintenance_service.py` | Modify: import `count_table` from `db.helper`. | Import moved. | REQ-001; AC-1 | `from shared.db_maintenance import count_table` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/agent/services/db_maintenance_service.py` | Modify: import `count_table` from `db.helper`. | Import moved. | REQ-001; AC-1 | `from shared.db_maintenance import count_table` (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: delete the `shared/db_maintenance.py` line. | The file no longer exists. | REQ-001; AC-1 | baseline entry (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/shared/test_otel_tracer.py` | Modify: import the no-op classes from `shared.otel_tracer`. | Import moved. | REQ-001; AC-1 | `rg otel_noop tests` (checked in Step 2) | `tests/shared/test_otel_tracer.py` | Verified |
| `tests/agent/test_llm_turn_runner.py` | Modify: import the no-op classes from `shared.otel_tracer`. | Import moved. | REQ-001; AC-1 | `rg otel_noop tests` (checked in Step 2) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `tests/agent/workflow/test_workflow_engine.py` | Modify: import the no-op classes from `shared.otel_tracer`. | Import moved. | REQ-001; AC-1 | `rg otel_noop tests` (checked in Step 2) | `tests/agent/workflow/test_workflow_engine.py` | Verified |
| `tests/shared/test_mcp_dedup.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors tests` (checked in Step 2) | `tests/shared/test_mcp_dedup.py` | Verified |
| `tests/shared/test_config_loader.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors tests` (checked in Step 2) | `tests/shared/test_config_loader.py` | Verified |
| `tests/agent/test_startup_config_error.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors tests` (checked in Step 2) | `tests/agent/test_startup_config_error.py` | Verified |
| `tests/agent/test_config_builders.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors tests` (checked in Step 2) | `tests/agent/test_config_builders.py` | Verified |
| `tests/agent/test_startup.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors tests` (checked in Step 2) | `tests/agent/test_startup.py` | Verified |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors tests` (checked in Step 2) | `tests/agent/shared/test_startup_validation_pipeline.py` | Verified |
| `tests/agent/test_config_permission_cross_server.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors tests` (checked in Step 2) | `tests/agent/test_config_permission_cross_server.py` | Verified |
| `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors tests` (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py` | Verified |
| `tests/mcp_servers/test_mcp_server_base.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors tests` (checked in Step 2) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `tests/mcp_servers/test_config_isolation_fail_closed.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors tests` (checked in Step 2) | `tests/mcp_servers/test_config_isolation_fail_closed.py` | Verified |
| `tests/mcp_servers/test_shipped_dedup_config.py` | Modify: import the config errors from `shared.config_loader`. | Import moved. | REQ-001; AC-1 | `rg config_errors tests` (checked in Step 2) | `tests/mcp_servers/test_shipped_dedup_config.py` | Verified |
| `tests/shared/test_tool_executor_routing.py` | Modify: import the lifecycle names from `shared.tool_transport_invoker`. | Import moved. | REQ-001; AC-1 | `rg tool_lifecycle tests` (checked in Step 2) | `tests/shared/test_tool_executor_routing.py` | Verified |
| `tests/agent/test_lifecycle.py` | Modify: import the lifecycle names from `shared.tool_transport_invoker`. | Import moved. | REQ-001; AC-1 | `rg tool_lifecycle tests` (checked in Step 2) | `tests/agent/test_lifecycle.py` | Verified |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Modify: cite `shared/tool_transport_invoker.py` for `LifecycleProtocol`. | The cited file is deleted. | REQ-002; AC-2 | section 4b (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.importlinter` | Layer contracts | REQ-001 |
| `scripts/shared/runtime_paths.py` | Cycle check | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg 'otel_noop|config_errors|tool_lifecycle|shared\.db_maintenance' scripts tests deploy` returns nothing, `lint-imports` passes, and each target is under 32768 bytes.
- `AC-2` (`REQ-002`): `rg 'tool_lifecycle' docs/40_shared` returns nothing.

## Tests
- Existing tests with updated imports.

## Documentation Impact
`shared_03_02` only; `db` documents do not name `count_table`, and the historical `docs/test_audit_report.md` is left as recorded.

## Assumptions
- No patch string targets the removed modules.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/otel_noop.py` | Delete | Low | N/A | N/A | rsynced |
| `scripts/shared/otel_tracer.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/llm_turn_runner.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/workflow/workflow_engine.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/config_errors.py` | Delete | Low | N/A | N/A | rsynced |
| `scripts/shared/config_loader.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/mcp_dedup_config.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/mdq/startup_config.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/config_builders.py` | Modify | Low | N/A | N/A | rsynced |
| `deploy/init_db.sh` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/tool_lifecycle.py` | Delete | Low | N/A | N/A | rsynced |
| `scripts/shared/tool_transport_invoker.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/tool_executor.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/lifecycle_router.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/shared/db_maintenance.py` | Delete | Low | N/A | N/A | rsynced |
| `scripts/db/helper.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/services/rag_maintenance_service.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/services/db_maintenance_service.py` | Modify | Low | N/A | N/A | rsynced |
| `tools/check_docstrings_baseline.txt` | Modify | Low | N/A | N/A | not applicable |
| `tests/shared/test_otel_tracer.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_llm_turn_runner.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/workflow/test_workflow_engine.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_mcp_dedup.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_config_loader.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_startup_config_error.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_config_builders.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_startup.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_config_permission_cross_server.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/test_mcp_server_base.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/test_config_isolation_fail_closed.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/test_shipped_dedup_config.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_tool_executor_routing.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_lifecycle.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`shared` gains no `db` import: `count_table` moves into `db` and only `agent` calls it. `config_loader` imports only `shared.runtime_paths`, which is stdlib-only, so no cycle arises. `otel_tracer` still loads OpenTelemetry lazily. `db/helper.py` grows to about 26 KB.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001; `scripts/shared/otel_noop.py`, `scripts/shared/otel_tracer.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/workflow/workflow_engine.py`, `scripts/shared/config_errors.py`, `scripts/shared/config_loader.py`, `scripts/shared/mcp_dedup_config.py`, `scripts/mcp_servers/mdq/startup_config.py`, `scripts/mcp_servers/server.py`, `scripts/agent/config_builders.py`, `deploy/init_db.sh`, `scripts/shared/tool_lifecycle.py`, `scripts/shared/tool_transport_invoker.py`, `scripts/shared/tool_executor.py`, `scripts/agent/lifecycle_router.py`, `scripts/shared/db_maintenance.py`, `scripts/db/helper.py`, `scripts/agent/services/rag_maintenance_service.py`, `scripts/agent/services/db_maintenance_service.py`, `tools/check_docstrings_baseline.txt`, `tests/shared/test_otel_tracer.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/workflow/test_workflow_engine.py`, `tests/shared/test_mcp_dedup.py`, `tests/shared/test_config_loader.py`, `tests/agent/test_startup_config_error.py`, `tests/agent/test_config_builders.py`, `tests/agent/test_startup.py`, `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/agent/test_config_permission_cross_server.py`, `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py`, `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_config_isolation_fail_closed.py`, `tests/mcp_servers/test_shipped_dedup_config.py`, `tests/shared/test_tool_executor_routing.py`, `tests/agent/test_lifecycle.py`)
2. **Phase 2: Documentation**
   - [ ] Bring the documents in step (REQ-002; `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: the documents would name removed or moved code if the phases landed separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest tests/agent/shared/test_startup_validation_pipeline.py tests/agent/test_config_builders.py tests/agent/test_config_permission_cross_server.py tests/agent/test_lifecycle.py tests/agent/test_llm_turn_runner.py tests/agent/test_startup.py tests/agent/test_startup_config_error.py tests/agent/workflow/test_workflow_engine.py tests/mcp_servers/mdq/test_mdq_config_error_degradation.py tests/mcp_servers/test_config_isolation_fail_closed.py tests/mcp_servers/test_mcp_server_base.py tests/mcp_servers/test_shipped_dedup_config.py tests/shared/test_config_loader.py tests/shared/test_mcp_dedup.py tests/shared/test_otel_tracer.py tests/shared/test_tool_executor_routing.py | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A function-level or heredoc import is missed and fails only at runtime → **Mitigation**: Search scripts, tests, and deploy for each module name and run the deploy tests.
- **Risk**: Layering breach → **Mitigation**: Run `lint-imports`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-025243 |  |
| 2 | Documentation | Completed | — | 20261224-025243 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004744_01_scripts_shared_otel_noop.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_02_scripts_shared_otel_tracer.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_03_scripts_agent_llm_turn_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_04_scripts_agent_workflow_workflow_engine.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_05_scripts_shared_config_errors.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_06_scripts_shared_config_loader.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_07_scripts_shared_mcp_dedup_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_08_scripts_mcp_servers_mdq_startup_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_09_scripts_mcp_servers_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_10_scripts_agent_config_builders.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_11_deploy_init_db.sh.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_12_scripts_shared_tool_lifecycle.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_13_scripts_shared_tool_transport_invoker.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_14_scripts_shared_tool_executor.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_15_scripts_agent_lifecycle_router.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_16_scripts_shared_db_maintenance.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_17_scripts_db_helper.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_18_scripts_agent_services_rag_maintenance_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_19_scripts_agent_services_db_maintenance_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_20_tools_check_docstrings_baseline.txt.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_22_tests_agent_test_llm_turn_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_23_tests_agent_workflow_test_workflow_engine.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_24_tests_shared_test_mcp_dedup.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_26_tests_agent_test_startup_config_error.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_27_tests_agent_test_config_builders.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_28_tests_agent_test_startup.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_29_tests_agent_shared_test_startup_validation_pipeline.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_30_tests_agent_test_config_permission_cross_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_31_tests_mcp_servers_mdq_test_mdq_config_error_degradation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_32_tests_mcp_servers_test_mcp_server_base.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_33_tests_mcp_servers_test_config_isolation_fail_closed.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_34_tests_mcp_servers_test_shipped_dedup_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004744_37_docs_40_shared_shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-000310_shared006_merge-small-support-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003205
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/shared/otel_noop.py`, `scripts/shared/otel_tracer.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/workflow/workflow_engine.py`, `scripts/shared/config_errors.py`, `scripts/shared/config_loader.py`, `scripts/shared/mcp_dedup_config.py`, `scripts/mcp_servers/mdq/startup_config.py`, `scripts/mcp_servers/server.py`, `scripts/agent/config_builders.py`, `deploy/init_db.sh`, `scripts/shared/tool_lifecycle.py`, `scripts/shared/tool_transport_invoker.py`, `scripts/shared/tool_executor.py`, `scripts/agent/lifecycle_router.py`, `scripts/shared/db_maintenance.py`, `scripts/db/helper.py`, `scripts/agent/services/rag_maintenance_service.py`, `scripts/agent/services/db_maintenance_service.py`, `tools/check_docstrings_baseline.txt`, `tests/shared/test_otel_tracer.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/workflow/test_workflow_engine.py`, `tests/shared/test_mcp_dedup.py`, `tests/shared/test_config_loader.py`, `tests/agent/test_startup_config_error.py`, `tests/agent/test_config_builders.py`, `tests/agent/test_startup.py`, `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/agent/test_config_permission_cross_server.py`, `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py`, `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_config_isolation_fail_closed.py`, `tests/mcp_servers/test_shipped_dedup_config.py`, `tests/shared/test_tool_executor_routing.py`, `tests/agent/test_lifecycle.py`, `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/otel_noop.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/otel_tracer.py` | 1 | AC-1 | `tests/shared/test_otel_tracer.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/llm_turn_runner.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/workflow/workflow_engine.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/config_errors.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/config_loader.py` | 1 | AC-1 | `tests/shared/test_config_loader.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/mcp_dedup_config.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/startup_config.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/server.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/config_builders.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `deploy/init_db.sh` | 1 | AC-1 | `tests/deploy/test_init_db_schema_gate.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/tool_lifecycle.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/tool_transport_invoker.py` | 1 | AC-1 | `tests/shared/test_tool_transport_invoker.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/tool_executor.py` | 1 | AC-1 | `tests/shared/test_tool_executor_routing.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/lifecycle_router.py` | 1 | AC-1 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/db_maintenance.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/helper.py` | 1 | AC-1 | `tests/db/test_sqlite_helper.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/rag_maintenance_service.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/db_maintenance_service.py` | 1 | AC-1 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tools/check_docstrings_baseline.txt` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_otel_tracer.py` | 1 | AC-1 | `tests/shared/test_otel_tracer.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_llm_turn_runner.py` | 1 | AC-1 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/workflow/test_workflow_engine.py` | 1 | AC-1 | `tests/agent/workflow/test_workflow_engine.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_mcp_dedup.py` | 1 | AC-1 | `tests/shared/test_mcp_dedup.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_config_loader.py` | 1 | AC-1 | `tests/shared/test_config_loader.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_startup_config_error.py` | 1 | AC-1 | `tests/agent/test_startup_config_error.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_config_builders.py` | 1 | AC-1 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_startup.py` | 1 | AC-1 | `tests/agent/test_startup.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/shared/test_startup_validation_pipeline.py` | 1 | AC-1 | `tests/agent/shared/test_startup_validation_pipeline.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_config_permission_cross_server.py` | 1 | AC-1 | `tests/agent/test_config_permission_cross_server.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py` | 1 | AC-1 | `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/test_mcp_server_base.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/test_config_isolation_fail_closed.py` | 1 | AC-1 | `tests/mcp_servers/test_config_isolation_fail_closed.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/test_shipped_dedup_config.py` | 1 | AC-1 | `tests/mcp_servers/test_shipped_dedup_config.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_tool_executor_routing.py` | 1 | AC-1 | `tests/shared/test_tool_executor_routing.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_lifecycle.py` | 1 | AC-1 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004744 -->
