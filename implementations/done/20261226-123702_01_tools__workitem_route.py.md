## Goal
- Report a small Path A Plan without a route line, or with `procedure` and no reason.

## Scope
**Release unit**: N/A: not part of a release unit
- In: `tools/_workitem_route.py` and its companion test file. Out: every other file.

## Assumptions
- Requirements: REQ-001, REQ-002.

- Plan claims were checked against the repository on 2026-12-26; corrections are recorded in the Plan.
- Overlapping Frozen Plans change different sections of the shared files (compatible); the Plan order is the fix order.

## Design decisions
- Both findings need `**Task path**: A` and 1 to `MAX_DIRECT_ROWS` target rows. The reason is the text after the token on the same line, separators stripped. Update the module docstring.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`tools/_workitem_route.py`
### Procedure
- Narrow the two field patterns to spaces and tabs; extend `route_problems` for a missing route and a reason-less `procedure`.
### Method
- Edit in place, following the surrounding style.
### Details
- Both findings need `**Task path**: A` and 1 to `MAX_DIRECT_ROWS` target rows. The reason is the text after the token on the same line, separators stripped. Update the module docstring.

### Companion test files
- `tests/tools/test_check_workitem_structure.py`
  - Procedure: Add cases for a missing route, a reason-less and a reasoned `procedure`, a Plan without a task path, and a route value on the next line.
  - Validation: run `uv run pytest tests/tools/test_check_workitem_structure.py -q`

## Compatibility considerations
N/A: existing Plans and callers stay valid.

## Security considerations
N/A: repository tooling and instructions only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_workitem_structure.py -q`

## Completion criteria
- Report a small Path A Plan without a route line, or with `procedure` and no reason.

## Out of Scope
- Behavior not named by REQ-001, REQ-002.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-124405 | 20261226-124405 | Implemented and verified by the gates and tests of this cycle |
| 2 | Add or update tests per Validation plan | Completed | 20261226-124405 | 20261226-124405 | Implemented and verified by the gates and tests of this cycle |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-124405 | 20261226-124405 | Implemented and verified by the gates and tests of this cycle |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261226-074451_artsize001_widen-direct-route.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-075401_artsize001_widen-direct-route.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-123702
- **Related target files**: `tools/_workitem_route.py`, `tests/tools/test_check_workitem_structure.py`
