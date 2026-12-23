## Goal
- Modify: add `_check_service_readiness` (new), `_discover_tools` (new) and `_check_rag_consistency` (new) and reduce `check_services` to calls and skip conditions.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/startup_validation.py`.

## Assumptions
- The startref013 Plan lands first and leaves `check_services` itself unchanged.

## Design decisions
- Path A: one file, no interface change.
- `_check_service_readiness(ctx, pipeline)` returns the gate mapping, or `None` when probing raises.
- `_discover_tools(ctx, pipeline, gates)` takes that mapping and publishes the registry as now.
- `_check_rag_consistency(ctx, pipeline)` owns the stop event, the executor call, the timeout and the three handlers; `CancelledError` still propagates.
- `check_services` returns early when the pipeline has a fatal outcome or when the gates are `None`; the second condition only narrows the type, because a missing mapping always comes with a fatal outcome.
- The functions are module-level like the two existing stage helpers, so they read `check_readiness`, `McpToolDiscoveryService` and `RagMaintenanceService` from module globals and patches keep working. Fallout check: the module grows by well under 1 KB from about 16 KB; no inventory or pinned count changes.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/startup_validation.py`
### Procedure
- Change `scripts/agent/startup_validation.py` by adding the three stage functions and reducing `check_services` (REQ-001, REQ-002, REQ-003, REQ-004).
- Run the Validation plan for `scripts/agent/startup_validation.py` (REQ-003, REQ-004).
- Hand off deployment to `skills/deploy/SKILL.md` for `scripts/agent/startup_validation.py` after commit and push; deploying is the user's decision.
### Method
- Three stages are inline in one method.
### Details
- Three stages are inline in one method.
- `REQ-001`: `check_services` contains only stage calls and skip conditions, in the current order.
- `REQ-002`: The readiness stage returns the posture gates that discovery reuses, and returns no gates when probing fails, so postures are still observed once per run.
- `REQ-003`: Severities, messages, remediation, the RAG timeout, and the setting of the stop event on cancellation and timeout are unchanged.
- `REQ-004`: Patch targets on module-level names of `agent.startup_validation` still resolve.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_startup_memory_failures.py tests/agent/test_startup_severity_classification.py tests/agent/test_startup_validation.py tests/agent/shared/test_startup_validation_pipeline.py tests/agent/test_security_audit_config_isolation.py`
- `uv run python tools/check_module_size.py`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (REQ-001): `check_services` has no `try` statement and calls the embedding, readiness, discovery and RAG functions in that order with the current early returns.
- `AC-2` (REQ-003): The five startup test files pass without edits.
- `AC-3` (REQ-002): `collect_server_postures` is called only in the readiness function, and discovery receives its return value.
- `AC-4` (REQ-004): `tools/check_mock_patch_targets.py` passes and no test is edited.

## Out of Scope
- Severities, messages, remediation texts, discovery internals, `check_config`, and the existing embedding and mandatoriness helpers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261223-002434_startref014_validation-stage-functions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-025639_startref014_validation-stage-functions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124457
- **Related target files**: `scripts/agent/startup_validation.py`
