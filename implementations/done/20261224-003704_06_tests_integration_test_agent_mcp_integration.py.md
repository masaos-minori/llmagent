## Goal
- Modify: remove the counter assertions or assignments and keep or add the health-registry assertion for the same case.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `tests/integration/test_agent_mcp_integration.py`.

## Assumptions
- rg -e 'stat_tool_errors' -e 'stat_transport_errors' (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/integration/test_agent_mcp_integration.py`
### Procedure
- Modify: remove the counter assertions or assignments and keep or add the health-registry assertion for the same case.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The counters and accessor are removed while health recording and returned results are unchanged.
- `REQ-002`: Tests and documents no longer mention the invoker counters.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- rg -n -e 'get_error_counters' -e 'stat_transport_errors' -e '_increment_counter' scripts tests finds nothing and the transport tests pass.
- rg -n -e 'get_error_counters' -e 'stat_transport_errors' docs finds nothing and stat_tool_errors remains only for the session statistics.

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
- **Source issue**: issues/done/20261223-234827_mcpcall004_remove-unread-error-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001710_mcpcall004_remove-unread-error-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003704
- **Related target files**: `tests/integration/test_agent_mcp_integration.py`
