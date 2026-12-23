## Goal
- Modify: delete check_tool_safety_tiers, check_unknown_tool_safety_tiers, the three verify functions, RoutingCheckStatus, RoutingCheckOutcome, the check and reason constants, and the unused imports.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/shared/tool_routing_validation.py`, with its companion tests.

## Assumptions
- rg -e 'verify_' -e 'check_tool_safety_tiers' -e 'check_unknown' scripts (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/shared/tool_routing_validation.py`
### Procedure
- Modify: delete check_tool_safety_tiers, check_unknown_tool_safety_tiers, the three verify functions, RoutingCheckStatus, RoutingCheckOutcome, the check and reason constants, and the unused imports.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The routing validation module exposes only validate_routing_against_live, and ToolRegistry has no get_servers or validate_tool_names_match.

### Companion test files
- `tests/shared/test_tool_routing_validation.py`
  - Procedure: Modify: delete the verify and outcome-construction test classes and their imports, keeping the routing authority tests.
  - Validation: the file's tests pass, or the file is gone when deleted.
- `tests/shared/test_tool_safety_tiers.py`
  - Procedure: Modify: compare the producer registry names with get_registry().get_all_tool_names() directly in both directions, delete the early-return tests, and fix the docstring.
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
- rg -n -e 'verify_routing' -e 'verify_tool_safety' -e 'verify_unknown' -e 'safety_tiers\(' -e 'RoutingCheck' -e 'get_servers\b' -e 'validate_tool_names_match' scripts tests docs finds nothing apart from test file names.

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261223-234826_mcpcall003_remove-unused-routing-validators.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001703_mcpcall003_remove-unused-routing-validators.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003650
- **Related target files**: `scripts/shared/tool_routing_validation.py`, `tests/shared/test_tool_routing_validation.py`, `tests/shared/test_tool_safety_tiers.py`
