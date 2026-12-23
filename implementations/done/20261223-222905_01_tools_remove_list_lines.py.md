## Goal
- Add the prefix mode with the archived-only guard and dry run.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tools/remove_list_lines.py`.

## Assumptions
- The Plan claims about this file were checked against the current source before writing.

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tools/remove_list_lines.py`
### Procedure
- Make `names` optional and add `--prefix` and `--dry-run`; call `parser.error` unless exactly one of names or prefix is given.
- In prefix mode, reuse the matching, guard, and messages of the memo tool: nothing is written unless every matched line is archived.
- Keep name mode's matching, messages, and exit codes.
### Method
- Direct edit of the file.
### Details
- N/A: the Procedure bullets are complete.

### Companion test files
- `tests/tools/test_remove_list_lines.py`
  - Procedure: port the four memo cases and add the usage-error and name-mode dry-run cases.
  - Validation: the file's tests pass.

## Compatibility considerations
N/A: no public contract or persisted data changes.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_remove_list_lines.py -q`

## Completion criteria
- AC-1, AC-2, AC-3 hold.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-232504 | 20261223-232504 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261223-232504 | 20261223-232504 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-232504 | 20261223-232504 |  |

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
- **Source issue**: issues/20261223-213948_toolmrg001_merge-list-line-removers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-215956_toolmrg001_merge-list-line-removers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-222905
- **Related target files**: `tools/remove_list_lines.py`, `tests/tools/test_remove_list_lines.py`
