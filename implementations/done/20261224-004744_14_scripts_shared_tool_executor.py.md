## Goal
- Modify: import `LifecycleProtocol` from `shared.tool_transport_invoker`.

## Scope
**Release unit**: change
- One target file: `scripts/shared/tool_executor.py`, with its companion tests.

## Assumptions
- an import line (module shared.tool_lifecycle import LifecycleProtocol) (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/shared/tool_executor.py`
### Procedure
- Modify: import `LifecycleProtocol` from `shared.tool_transport_invoker`.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The four modules are deleted, their contents live in `otel_tracer.py`, `config_loader.py`, `tool_transport_invoker.py`, and `db/helper.py`, and every importer, including `deploy/init_db.sh`, is updated.

### Companion test files
- `tests/shared/test_tool_executor_routing.py`
  - Procedure: Modify: import the lifecycle names from `shared.tool_transport_invoker`.
  - Validation: the file's tests pass, or the file is gone when deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg 'otel_noop|config_errors|tool_lifecycle|shared\.db_maintenance' scripts tests deploy` returns nothing, `lint-imports` passes, and each target is under 32768 bytes.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-024307 | 20261224-024307 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-024307 | 20261224-024307 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-024307 | 20261224-024307 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261224-000310_shared006_merge-small-support-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003205_shared006_merge-small-support-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004744
- **Related target files**: `scripts/shared/tool_executor.py`, `tests/shared/test_tool_executor_routing.py`
