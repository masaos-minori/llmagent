## Goal
Pin `record --write` with fixtures that fail before the tool change (`REQ-001`).

## Scope
**Release unit**: evidence-write

## Assumptions
- The module has the helpers `_plan`, `_check`, `_commit`, `_write`, and `_git` for building a throwaway repository and a Plan, and calling the tool (lines 28-75).
- The fixtures fail before seq 02 and pass after.

## Design decisions
- The Plan fixture carries the line `- **Evidence revision**: <40 hex>` and a cited tracked file; the revision after the write must equal `HEAD`.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tests/tools/test_check_evidence_freshness.py`

### Procedure
1. Add four tests after the existing `record` tests.
2. Run the module against the unchanged tool and confirm they fail.

### Method
- `record --write` on a Plan whose revision line holds an old SHA replaces only that value with `HEAD` and leaves every other byte unchanged.
- A Plan without the revision line: returns 1, file unchanged, message names the missing line.
- A cited file with uncommitted changes: returns 1, file unchanged (existing refusal).
- Without `--write`: the output and the file are unchanged (the printed line only).

### Details
- New test names: `test_record_write_replaces_only_the_revision_value` (new), `test_record_write_refuses_without_the_revision_line` (new), `test_record_write_refuses_uncommitted_cited_files` (new), `test_record_without_write_does_not_touch_the_file` (new).

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_check_evidence_freshness.py -q`; the new tests fail before seq 02; `uv run ruff format` and `uv run ruff check` on the file.

## Completion criteria
- Four new tests exist; the first three fail on the unchanged tool and pass after seq 02 (`REQ-001`).

## Out of Scope
- Changing existing tests or the tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the four `record --write` tests | Completed | 20261211-123758 | 20261211-123758 | Files: tests/tools/test_check_evidence_freshness.py |
| 2 | Run the module against the unchanged tool and confirm the first three fail | Completed | 20261211-123758 | 20261211-123758 | release-unit allowed red state: 3 new tests fail on the unchanged tool (argparse: unrecognized --write); 16 others pass including the no-write fixture |
| 3 | Run ruff format and ruff check | Completed | 20261211-130158 | 20261211-130158 | release-unit: row maps to the validation-sequence row; ruff format and ruff check pass; end-of-unit full suite (evidence-write and traceability-write combined): 19233 passed, 1 skipped; coverage xml and diff-cover --fail-under=90 exit 0 (N/A: no scripts/ change) |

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
- **Source issue**: issues/20261211-104223_planfin001_plan-finalize-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105528_planfin001_plan-finalize-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-111215
- **Related target files**: `tests/tools/test_check_evidence_freshness.py`
