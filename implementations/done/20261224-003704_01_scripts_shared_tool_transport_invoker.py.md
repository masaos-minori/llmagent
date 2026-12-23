## Goal
- Modify: delete get_error_counters, stat_tool_errors, stat_transport_errors, _increment_counter and the increments, and update the method docstrings.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/shared/tool_transport_invoker.py`, with its companion tests.

## Assumptions
- rg -e 'get_error_counters' -e 'stat_transport_errors' scripts (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/shared/tool_transport_invoker.py`
### Procedure
- Modify: delete get_error_counters, stat_tool_errors, stat_transport_errors, _increment_counter and the increments, and update the method docstrings.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The counters and accessor are removed while health recording and returned results are unchanged.

### Companion test files
- `tests/shared/test_tool_transport_invoker.py`
  - Procedure: Modify: remove the counter assertions or assignments and keep or add the health-registry assertion for the same case.
  - Validation: the file's tests pass, or the file is gone when deleted.
- `tests/shared/test_tool_executor.py`
  - Procedure: Modify: remove the counter assertions or assignments and keep or add the health-registry assertion for the same case.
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
- rg -n -e 'get_error_counters' -e 'stat_transport_errors' -e '_increment_counter' scripts tests finds nothing and the transport tests pass.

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
- **Source issue**: issues/done/20261223-234827_mcpcall004_remove-unread-error-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001710_mcpcall004_remove-unread-error-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003704
- **Related target files**: `scripts/shared/tool_transport_invoker.py`, `tests/shared/test_tool_transport_invoker.py`, `tests/shared/test_tool_executor.py`
