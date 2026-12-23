## Goal
- Modify: replace the body of _execute_prepared_call with the side-effect flag and gateway.execute, delete _grant_denied_result, the unused tools parameter and the check_preflight and PolicyViolationError imports.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/tool_runner.py`, with its companion tests.

## Assumptions
- factory.py passes gateway=RepositoryGateway; rg 'gateway is not None' scripts (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/tool_runner.py`
### Procedure
- Modify: replace the body of _execute_prepared_call with the side-effect flag and gateway.execute, delete _grant_denied_result, the unused tools parameter and the check_preflight and PolicyViolationError imports.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: AppServices requires a gateway, and tool_runner executes only through it with no fallback, duplicate grant check, or helper.
- `REQ-002`: An ungranted or policy-violating side-effecting call is not executed and is reported as a denied result by the gateway, covered by tests.

### Companion test files
- `tests/agent/test_tool_runner.py`
  - Procedure: Modify: use the stub in the context fixtures, move the grant and policy denial tests to a real RepositoryGateway with the check_preflight patch target in agent.repository_gateway, and delete the bypass-only tests.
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
- rg -n -e 'gateway is (not )?None' -e '_grant_denied_result' scripts finds nothing.
- Tests with a real RepositoryGateway show a missing grant and a policy violation return a denied result and never call the executor.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-013258 | 20261224-013258 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-013258 | 20261224-013258 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-013258 | 20261224-013258 |  |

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
- **Source issue**: issues/done/20261223-234824_mcpcall001_require-repository-gateway.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001644_mcpcall001_require-repository-gateway.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003609
- **Related target files**: `scripts/agent/tool_runner.py`, `tests/agent/test_tool_runner.py`
