## Goal
- Modify: state that a wrong type is rejected.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`.

## Assumptions
- `sensitive_fields` entry (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`
### Procedure
- Modify: state that a wrong type is rejected.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: A non-list value or a non-string element raises `ValueError` that names the key and not the value.
- Design (from the Plan): `_build_diagnostics_config` raises `ValueError` naming `diagnostics.sensitive_fields` and the received type, never the value. The characterization test that pins the lenient fallback is replaced.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- Parametrized tests cover string, table, integer, and a mixed list.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-125951 | 20261224-125951 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-125951 | 20261224-125951 |  |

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
- **Source issue**: issues/20261224-115028_cfgsens001_reject-wrong-sensitive-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-120212_cfgsens001_reject-wrong-sensitive-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-121406
- **Related target files**: `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`
