## Goal
Pin `--blast` with fixtures that fail first (`REQ-003`).

## Scope
**Release unit**: blast-write

## Assumptions
- The module has `_plan(root, rows, affected="")` and the `repo` fixture (lines 69-122) and calls the tool's functions and `main`.
- `insert_rows` already preserves a Blast Radius value written by hand in an existing row (line 224); the new option supplies it at the first run.
- Fails before seq 06, passes after.

## Design decisions
- Use the existing Plan builder with two target rows and call `main([plan, "--insert", "--blast", ...])`.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tests/tools/test_fill_affected_areas.py`

### Procedure
1. Add four tests.
2. Run the module against the unchanged tool and confirm they fail.

### Method
- `--blast tools/a.py=Low: only a test helper` replaces the placeholder of that row and keeps the other row's placeholder.
- An unknown file is refused (exit 1, nothing written).
- An unknown level is refused.
- Without `--blast` the written rows equal today's rows.

### Details
- New test names: `test_blast_option_sets_the_value_for_a_target_row` (new), `test_blast_option_refuses_an_unknown_file` (new), `test_blast_option_refuses_an_unknown_level` (new), `test_without_blast_the_rows_are_unchanged` (new).

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_fill_affected_areas.py -q`; the new tests fail before seq 06; `uv run ruff format` and `uv run ruff check` on the file.

## Completion criteria
- Four new tests exist and fail on the unchanged tool, pass after seq 06 (`REQ-003`).

## Out of Scope
- Changing existing tests or the tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the four tests | Completed | 20261211-130525 | 20261211-130525 | Files: tests/tools/test_fill_affected_areas.py |
| 2 | Run against the unchanged tool and confirm they fail | Completed | 20261211-130837 | 20261211-130837 | release-unit allowed red state: 3 new tests failed on the unchanged tool (argparse: unrecognized --blast); test_without_blast_the_rows_are_unchanged passed before and after by design (behavior-preservation guard); 38 others passed |
| 3 | Run ruff format and ruff check | Completed | 20261211-131459 | 20261211-131459 | release-unit: ruff format and ruff check pass; row maps to the validation-sequence row and stayed In Progress until the end-of-unit full suite (blast-write): 19237 passed, 1 skipped; coverage xml and diff-cover --fail-under=90 exit 0 (N/A: no scripts/ change) |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261211-104223_planfin001_plan-finalize-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105528_planfin001_plan-finalize-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-111215
- **Related target files**: `tests/tools/test_fill_affected_areas.py`
