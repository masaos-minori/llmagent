## Goal
Pin table-skeleton generation and `--columns` with fixtures that fail first (`REQ-002`).

## Scope
**Release unit**: traceability-write

## Assumptions
- The module already builds Plan texts and calls the tool's functions and `main`; reuse its helpers (read the first fixtures before adding).
- The fixtures fail before seq 04 and pass after.

## Design decisions
- A Plan whose `### Requirement Traceability` section has only the heading and the sentence; a Plan with the placeholder row; a Plan with filled rows.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tests/tools/test_generate_requirement_traceability.py`

### Procedure
1. Add the five tests.
2. Run the module against the unchanged tool and confirm they fail.

### Method
- Bare heading: `--insert` writes header, separator, and one row per Requirement and target file.
- `--columns` fills `source`, `status`, and `test` only where the generated cell is empty or `N/A`.
- A filled cell is never overwritten.
- An ID absent from the map keeps empty cells.
- An unreadable or non-object JSON file is refused (exit 1, nothing written).

### Details
- New test names: `test_insert_generates_the_table_when_only_the_heading_exists` (new), `test_columns_fill_only_empty_cells` (new), `test_columns_never_overwrite_a_filled_cell` (new), `test_id_missing_from_the_map_keeps_empty_cells` (new), `test_invalid_columns_file_is_refused` (new).

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_generate_requirement_traceability.py -q`; the new tests fail before seq 04; `uv run ruff format` and `uv run ruff check` on the file.

## Completion criteria
- Five new tests exist and fail on the unchanged tool, pass after seq 04 (`REQ-002`).

## Out of Scope
- Changing existing tests or the tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the five tests | Completed | 20261211-124751 | 20261211-124751 | Files: tests/tools/test_generate_requirement_traceability.py |
| 2 | Run against the unchanged tool and confirm they fail | Completed | 20261211-125237 | 20261211-125237 | release-unit allowed red state: 5 new tests failed on the unchanged tool (no placeholder row to replace, unrecognized --columns); 14 others passed |
| 3 | Run ruff format and ruff check | Completed | 20261211-130158 | 20261211-130158 | release-unit: ruff format and ruff check pass; row maps to the validation-sequence row and stayed In Progress until the end-of-unit full suite (evidence-write and traceability-write combined): 19233 passed, 1 skipped; coverage xml and diff-cover --fail-under=90 exit 0 (N/A: no scripts/ change) |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261211-104223_planfin001_plan-finalize-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105528_planfin001_plan-finalize-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-111215
- **Related target files**: `tests/tools/test_generate_requirement_traceability.py`
