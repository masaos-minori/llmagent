## Goal
- Modify: correct the `_build_replay_directives` docstring that describes a store filter.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/workflow/workflow_engine.py`.

## Assumptions
- _build_replay_directives docstring (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/workflow/workflow_engine.py`
### Procedure
- Modify: correct the `_build_replay_directives` docstring that describes a store filter.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `_NO_AUTO_RETRY_STATES`, `_is_no_auto_retry`, and `_without_no_auto_retry` are removed.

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261223-235211_workflow002_remove-inert-retry-filter.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-002410_workflow002_remove-inert-retry-filter.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004020
- **Related target files**: `scripts/agent/workflow/workflow_engine.py`
