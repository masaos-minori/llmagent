## Goal
- REQ-001 and REQ-002: check every operand after `--`.

## Scope
**Release unit**: N/A: not part of a release unit

- The one target file below and its companion test.

## Assumptions
- The Plan's assumptions apply.

## Design decisions
- Only add candidates; keep the existing `--name=value` extraction.

## Alternatives considered
N/A: see the Plan Design section.

## Implementation
### Target file
`scripts/agent/tool_policy.py`
### Procedure
1. Add the failing tests.
2. Change `_iter_path_candidates`.
### Method
A flag set once the first `--` token has been processed.
### Details
While the flag is set, append the token even when it starts with `-`. Update the docstring.

### Companion test files
- `tests/agent/test_tool_policy.py`
  - Procedure: add tests to the working-directory class.
  - Validation: the new tests fail before and pass after.

## Compatibility considerations
N/A: no contract, persistence, or security boundary is widened.

## Security considerations
N/A: no contract, persistence, or security boundary is widened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_tool_policy.py` passes.

## Completion criteria
- An outside dash-prefixed operand after `--` is `high`.

## Out of Scope
- Everything outside the target file and its companion.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-075205 | 20261226-075205 | implemented; affected tests and gates pass |
| 2 | Add or update tests per Validation plan | Completed | 20261226-075205 | 20261226-075205 | implemented; affected tests and gates pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-075205 | 20261226-075205 | implemented; affected tests and gates pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261226-075205 | 20261226-075205 | implemented; affected tests and gates pass |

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
- **Source issue**: issues/20261226-074111_shelldash001_check-dash-prefixed-operands.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-074256_shelldash001_check-dash-prefixed-operands.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-074638
- **Related target files**: `scripts/agent/tool_policy.py`, `tests/agent/test_tool_policy.py`
