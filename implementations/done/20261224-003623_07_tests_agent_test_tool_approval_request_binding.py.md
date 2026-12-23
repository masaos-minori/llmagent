## Goal
- Modify: call the helper instead of check_approval.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `tests/agent/test_tool_approval_request_binding.py`.

## Assumptions
- rg check_approval (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/agent/test_tool_approval_request_binding.py`
### Procedure
- Modify: call the helper instead of check_approval.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: check_approval and append_event_async are removed and no test or document refers to them.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- rg -n -e '\bcheck_approval\b' -e 'append_event_async' scripts tests docs registry finds nothing.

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
- **Source issue**: issues/done/20261223-234829_mcpcall006_remove-test-only-wrappers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001650_mcpcall006_remove-test-only-wrappers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003623
- **Related target files**: `tests/agent/test_tool_approval_request_binding.py`
