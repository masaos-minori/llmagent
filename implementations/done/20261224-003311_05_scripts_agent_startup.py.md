## Goal
- Modify: keep `cmds` and `orchestrator` as locals in `run()` and remove the two attributes and the None check.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/startup.py`, with its companion tests.

## Assumptions
- `StartupOrchestrator.run` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/startup.py`
### Procedure
- Modify: keep `cmds` and `orchestrator` as locals in `run()` and remove the two attributes and the None check.
### Method
- Direct edit of the file.
### Details
- `REQ-003`: The unreachable guards in the banner, orchestrator, and initializer are removed.

### Companion test files
- `tests/agent/test_startup_rollback.py`
  - Procedure: Modify: assert that `run()` returns the stubbed `initialize()` pair instead of setting private attributes.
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
- The component-init and rollback tests pass, `run()` returns the initializer's pair, and mypy passes.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-011055 | 20261224-011055 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-011055 | 20261224-011055 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-011055 | 20261224-011055 |  |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/done/20261223-234331_agentboot003_remove-dead-startup-code.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-000729_agentboot003_remove-dead-startup-code.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003311
- **Related target files**: `scripts/agent/startup.py`, `tests/agent/test_startup_rollback.py`
