## Goal
- Modify: add four helpers and rewire the method.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/services/mcp_status.py`, with its companion tests.

## Assumptions
- `radon cc` D(22) (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/services/mcp_status.py`
### Procedure
- Modify: add four helpers and rewire the method.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The method is radon B or better and each helper C or better.
- `REQ-002`: Every `McpProbeResult` value, log line, and call order is unchanged.

### Companion test files
- `tests/agent/services/test_agent_mcp_status.py`
  - Procedure: Modify: add helper tests.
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
- `radon cc` reports the grades.
- The existing suite passes unedited and the new helper tests pass.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-112844 | 20261224-112844 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-112844 | 20261224-112844 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-112844 | 20261224-112844 |  |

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
- **Source issue**: issues/20261224-105141_mcps001_mcp-probe-assembly-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-111628_mcps001_mcp-probe-assembly-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-112113
- **Related target files**: `scripts/agent/services/mcp_status.py`, `tests/agent/services/test_agent_mcp_status.py`
