## Goal
- Ignore work-item paths in the scope decision.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tools/select_cycle_tests.py`.

## Assumptions
- The Plan claims about this file were checked against the current source before writing.

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tools/select_cycle_tests.py`
### Procedure
- Filter paths under `issues/`, `plans/`, `implementations/` out of the change set at the start of `decide`.
- When a non-empty set becomes empty, return a no-test scope with no argv before the freshness rule.
- In `main`, return 0 without calling the runner and omit the command line.
### Method
- Direct edit of the file.
### Details
- N/A: the Procedure bullets are complete.

## Compatibility considerations
N/A: no public contract or persisted data changes.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_select_cycle_tests.py -q`

## Completion criteria
- AC-1 to AC-3 of the Plan hold.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-212453 | 20261223-212453 | Implemented and validated |
| 2 | Add or update tests per Validation plan | Completed | 20261223-212453 | 20261223-212453 | Implemented and validated |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-212453 | 20261223-212453 | Implemented and validated |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261223-192355_wfimp001_cycle-tests-workitem-dirs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-194556_wfimp001_cycle-tests-workitem-dirs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-212414
- **Related target files**: `tools/select_cycle_tests.py`
