## Goal
- Give the readiness, tool discovery and RAG consistency stages of `check_services` one function each, so that the method lists the stages and their skip rules.

## Priority
Low

## Scope
- **In-Scope**: Extracting three module-level stage functions in `startup_validation.py` and reducing `check_services` to stage calls and skip conditions.
- **Out-of-Scope**: Severities, messages, remediation texts, discovery internals, `check_config`, and the existing embedding and mandatoriness helpers.
- **Dependencies**: Runs after the startref013 Plan, which adds a function to the same module. Its merge approval is recorded there.
  - **Depends on**: plans/20261223-025605_startref013_routing-drift-module-merge.md | phase all | it edits the same module

## Background
The module already has `_check_embedding_dimensions` and `_check_component_mandatoriness` as stage functions, while readiness, discovery and RAG consistency are inline in `check_services`.

## Problem
One method holds three stages, their exception handling, the executor and timeout handling for the RAG check, and the early returns between stages.

## Reason for Change
Stage order and skip rules are hard to read, and a stage cannot be exercised alone.

## Implementation Intent
Move each stage body verbatim into its own function and keep the early returns in `check_services`.

## Requirements
- `REQ-001`: `check_services` contains only stage calls and skip conditions, in the current order.
- `REQ-002`: The readiness stage returns the posture gates that discovery reuses, and returns no gates when probing fails, so postures are still observed once per run.
- `REQ-003`: Severities, messages, remediation, the RAG timeout, and the setting of the stop event on cancellation and timeout are unchanged.
- `REQ-004`: Patch targets on module-level names of `agent.startup_validation` still resolve.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/startup_validation.py` | Modify: add `_check_service_readiness`, `_discover_tools` and `_check_rag_consistency` and reduce `check_services` to calls and skip conditions. | Three stages are inline in one method. | REQ-001, REQ-002, REQ-003, REQ-004 / AC-1, AC-2, AC-3, AC-4 | `async def check_services(self) -> StartupValidationResult:` holds the three stages inline (checked in Step 2) | `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup_memory_failures.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/mcp_health.py` | `collect_server_postures` never raises by contract and returns the gate mapping. | REQ-002 |
| `scripts/agent/services/mcp_tool_discovery.py` | The discovery service takes the gates as a mapping. | REQ-002 |
| `scripts/agent/startup.py` | The only caller of `check_services`. | REQ-001 |
| `tests/agent/test_startup_severity_classification.py` | Pins the severity of each pipeline source. | REQ-003 |
| `tests/agent/test_startup_memory_failures.py` | Runs the stages with patched module names. | REQ-004 |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Patches module names and checks the pipeline. | REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-001): `check_services` has no `try` statement and calls the embedding, readiness, discovery and RAG functions in that order with the current early returns.
- `AC-2` (REQ-003): The five startup test files pass without edits.
- `AC-3` (REQ-002): `collect_server_postures` is called only in the readiness function, and discovery receives its return value.
- `AC-4` (REQ-004): `tools/check_mock_patch_targets.py` passes and no test is edited.

## Tests
- Existing tests pin sources, severities, skip rules and patch targets; they pass unchanged (REQ-001, REQ-002, REQ-003, REQ-004).
- No new test: the change moves code without changing behavior.

## Documentation Impact
N/A: internal refactoring; the generated reference lists public symbols only and none changes (REQ-001).

## Assumptions
- The startref013 Plan lands first and leaves `check_services` itself unchanged.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/startup_validation.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A: one file, no interface change.

- `_check_service_readiness(ctx, pipeline)` returns the gate mapping, or `None` when probing raises.
- `_discover_tools(ctx, pipeline, gates)` takes that mapping and publishes the registry as now.
- `_check_rag_consistency(ctx, pipeline)` owns the stop event, the executor call, the timeout and the three handlers; `CancelledError` still propagates.
- `check_services` returns early when the pipeline has a fatal outcome or when the gates are `None`; the second condition only narrows the type, because a missing mapping always comes with a fatal outcome.

The functions are module-level like the two existing stage helpers, so they read `check_readiness`, `McpToolDiscoveryService` and `RagMaintenanceService` from module globals and patches keep working. Fallout check: the module grows by well under 1 KB from about 16 KB; no inventory or pinned count changes.

## Implementation steps
1. **Phase 1: Extract the stages**
   - [ ] Change `scripts/agent/startup_validation.py` by adding the three stage functions and reducing `check_services` (REQ-001, REQ-002, REQ-003, REQ-004).
2. **Phase 2: Verification**
   - [ ] Run the Validation plan for `scripts/agent/startup_validation.py` (REQ-003, REQ-004).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/agent/startup_validation.py` after commit and push; deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Startup tests | Unit | `uv run pytest tests/agent/test_startup_memory_failures.py tests/agent/test_startup_severity_classification.py tests/agent/test_startup_validation.py tests/agent/shared/test_startup_validation_pipeline.py tests/agent/test_security_audit_config_isolation.py` | All pass | 88 passed |
| `scripts/` | Size | `uv run python tools/check_module_size.py` | Pass | Pass |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: The shared posture observation is split so discovery probes again. → **Mitigation**: The gates are passed as a value from the readiness stage.
- **Risk**: Cancellation handling is lost in the move. → **Mitigation**: The RAG body moves verbatim, including both `stop.set()` calls.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extract the stage functions | Completed | — | 20261223-131540 |  |
| 2 | Verify and hand off | Completed | — | 20261223-131540 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-124457_01_scripts_agent_startup_validation.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002434_startref014_validation-stage-functions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-025639
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/startup_validation.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Acceptance Criteria | `scripts/agent/startup_validation.py` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup_memory_failures.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Explicit in issue |
| REQ-002 | Issue Constraints | `scripts/agent/startup_validation.py` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup_memory_failures.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Explicit in issue |
| REQ-003 | Issue Constraints | `scripts/agent/startup_validation.py` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup_memory_failures.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria | `scripts/agent/startup_validation.py` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup_memory_failures.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-124457 -->
