## Goal
- Modify: add `_coerce_path_value` (new) and flatten the loop.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/tool_policy.py`, with its companion tests.

## Assumptions
- `_iter_path_arg_values` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/tool_policy.py`
### Procedure
- Modify: add `_coerce_path_value` (new) and flatten the loop.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The generator body is one loop and nesting in the coercion is at most two levels.
- `REQ-002`: Yield order, skips, and both error messages are unchanged.

### Companion test files
- `tests/agent/test_tool_policy.py`
  - Procedure: Modify: add coercion cases before the change.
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
- Inspection of the two functions.
- New tests pin yield-before-raise and both messages; the existing suites pass unedited.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-112857 | 20261224-112857 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-112857 | 20261224-112857 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-112857 | 20261224-112857 |  |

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
- **Source issue**: issues/20261224-105246_policy001_flatten-path-value-coercion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-111639_policy001_flatten-path-value-coercion.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-112140
- **Related target files**: `scripts/agent/tool_policy.py`, `tests/agent/test_tool_policy.py`
