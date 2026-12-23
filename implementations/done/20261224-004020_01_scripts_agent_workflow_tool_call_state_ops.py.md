## Goal
- Modify: delete the three symbols and the unused imports, return the mapped rows, and restate the rule as a property of the `state='interrupted'` query.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/workflow/tool_call_state_ops.py`, with its companion tests.

## Assumptions
- reconstruct_replay_directives WHERE state='interrupted' (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/workflow/tool_call_state_ops.py`
### Procedure
- Modify: delete the three symbols and the unused imports, return the mapped rows, and restate the rule as a property of the `state='interrupted'` query.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `_NO_AUTO_RETRY_STATES`, `_is_no_auto_retry`, and `_without_no_auto_retry` are removed.
- `REQ-002`: An `outcome_unknown` row is never reconstructed as a replay directive.

### Companion test files
- `tests/agent/workflow/test_workflow_state_store.py`
  - Procedure: Modify: delete the constructed-row filter test and drop the private-symbol assertions from the shared-constant gate test, keeping its empty-result assertion.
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
- `rg -n -e _NO_AUTO_RETRY_STATES -e _is_no_auto_retry -e _without_no_auto_retry scripts tests` finds nothing.
- The query-level tests asserting no directive for an `outcome_unknown` row pass.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-015124 | 20261224-015124 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-015124 | 20261224-015124 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-015124 | 20261224-015124 |  |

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
- **Source issue**: issues/done/20261223-235211_workflow002_remove-inert-retry-filter.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002410_workflow002_remove-inert-retry-filter.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004020
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`, `tests/agent/workflow/test_workflow_state_store.py`
