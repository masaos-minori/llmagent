## Goal
- Modify: run the three common checks, then `server_checks` only if none failed, and delete the unused hooks, parameter, stages, mapping, and result type.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/shared/security/startup_flow.py`, with its companion tests.

## Assumptions
- rg run_startup_validation scripts/mcp_servers: only declared_tools and server_checks (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/shared/security/startup_flow.py`
### Procedure
- Modify: run the three common checks, then `server_checks` only if none failed, and delete the unused hooks, parameter, stages, mapping, and result type.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `run_startup_validation` has no `schema_checks`, `dependency_checks`, `tool_capability_checks`, or `policy_version` parameter, and `StartupStage`, `EXECUTED_STAGES`, `StageOutcome` are gone.
- `REQ-002`: Postures, check ids, messages, log lines, and stop-on-failure behavior are unchanged for every server.

### Companion test files
- `tests/shared/test_security_startup_flow.py`
  - Procedure: Modify: delete tests of removed members and keep or add tests for order, stop-on-failure, and the raising-hook result.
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
- `rg -n -e StartupStage -e StageOutcome -e EXECUTED_STAGES -e schema_checks -e dependency_checks -e tool_capability_checks scripts tests` finds nothing.
- Server health posture tests pass unchanged, and a failed common check still skips `server_checks`.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-021721 | 20261224-021721 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-021721 | 20261224-021721 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-021721 | 20261224-021721 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/done/20261223-235342_mcpboot002_remove-unused-startup-hooks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002443_mcpboot002_remove-unused-startup-hooks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004145
- **Related target files**: `scripts/shared/security/startup_flow.py`, `tests/shared/test_security_startup_flow.py`
