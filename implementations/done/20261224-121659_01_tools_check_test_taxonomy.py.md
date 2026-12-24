## Goal
- Modify: emit the annotations.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `tools/check_test_taxonomy.py`, with its companion tests.

## Assumptions
- `render_report` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tools/check_test_taxonomy.py`
### Procedure
- Modify: emit the annotations.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: A characterization failure produces a warning annotation and does not change the exit code.
- Design (from the Plan): In report mode, when `GITHUB_ACTIONS` (new) is set, `tools/check_test_taxonomy.py` prints one `::warning::` line per module with characterization failures. The exit code is unchanged. `rules/toolchain.md` records that the warning is the intended signal.

### Companion test files
- `tests/tools/test_check_test_taxonomy.py`
  - Procedure: Modify: add the annotation cases.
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
- Tests cover the annotation with and without the variable, and the unchanged exit code.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-125951 | 20261224-125951 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-125951 | 20261224-125951 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-125951 | 20261224-125951 |  |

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
- **Source issue**: issues/20261224-115025_cichar001_gate-characterization-test-failures.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-120309_cichar001_gate-characterization-test-failures.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-121659
- **Related target files**: `tools/check_test_taxonomy.py`, `tests/tools/test_check_test_taxonomy.py`
