## Goal
- Modify: delete get_servers and validate_tool_names_match and correct the module docstring's drift list.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/shared/tool_registry.py`.

## Assumptions
- rg -e 'get_servers' -e 'validate_tool_names_match' scripts tests (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/shared/tool_registry.py`
### Procedure
- Modify: delete get_servers and validate_tool_names_match and correct the module docstring's drift list.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The routing validation module exposes only validate_routing_against_live, and ToolRegistry has no get_servers or validate_tool_names_match.
- `REQ-003`: Docstrings and documents name only existing functions.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- rg -n -e 'verify_routing' -e 'verify_tool_safety' -e 'verify_unknown' -e 'safety_tiers\(' -e 'RoutingCheck' -e 'get_servers\b' -e 'validate_tool_names_match' scripts tests docs finds nothing apart from test file names.
- The listed documents and docstrings name no removed member.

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/done/20261223-234826_mcpcall003_remove-unused-routing-validators.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001703_mcpcall003_remove-unused-routing-validators.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003650
- **Related target files**: `scripts/shared/tool_registry.py`
