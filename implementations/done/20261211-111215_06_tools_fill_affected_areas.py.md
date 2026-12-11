## Goal
Add the repeatable `--blast FILE=LEVEL[: reason]` option (`REQ-003`).

## Scope
**Release unit**: blast-write

## Assumptions
- `render_row(item, blast=PLACEHOLDER)` renders one row; `insert_rows(lines, items)` preserves an existing row's Blast cell and renders new rows with the placeholder; `run(plan, root, since, insert, dry_run)` drives both (lines 197-257); `build_arg_parser` defines the options (lines 259-272).
- Levels are `Low`, `Medium`, `High`, each optionally followed by `: reason` (the template's `Blast Radius` is a qualitative level with an explanation).

## Design decisions
- `parse_blast(values: list[str], targets: list[Target]) -> dict[str, str]` (new) validates each value and returns path to cell text; `insert_rows` and the printed rows take the map; a value from the map wins over the placeholder only, never over a Blast cell the author already wrote.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tools/fill_affected_areas.py`

### Procedure
1. Add `--blast` (`action="append"`, default empty) to `build_arg_parser`.
2. Add `parse_blast` (new), refusing an unknown file or level with `Refusal`.
3. Thread the map through `run` to `render_row` for the printed rows and to `insert_rows` (new rows and rows still holding the placeholder).
4. Keep default behavior unchanged when the map is empty.

### Method
- Pass the map as a keyword argument with an empty default so existing callers and tests are unaffected.

### Details
- New symbol: `parse_blast` (new). Size 10426 bytes before; measure after.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_fill_affected_areas.py -q`; mutation check: ignore the map and confirm the first seq 05 test fails; ruff, mypy, bandit on the file; size gate.

## Completion criteria
- `--blast` values appear in the written rows; unknown input is refused; no flag keeps today's output (`REQ-003`).

## Out of Scope
- Judging Blast Radius automatically; other columns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the option and `parse_blast` (new) | Completed | 20261211-130837 | 20261211-130837 | Files: tools/fill_affected_areas.py |
| 2 | Thread the map through `run` and `insert_rows` | Completed | 20261211-130837 | 20261211-130837 |  |
| 3 | Run the tests and the mutation check | Completed | 20261211-130837 | 20261211-130845 | 41 passed; mutation check: ignoring the blast map made test_blast_option_sets_the_value_for_a_target_row fail |
| 4 | Run ruff, mypy, bandit, and the size gate | Completed | 20261211-131459 | 20261211-131459 | ruff, mypy, bandit and the size gate pass (12454 B, no new violations); coverage gap: no seq 05 fixture covers the rule that a supplied value never overwrites an author-written Blast cell; release-unit: row maps to the validation-sequence row and stayed In Progress until the end-of-unit full suite (blast-write): 19237 passed, 1 skipped; coverage xml and diff-cover --fail-under=90 exit 0 (N/A: no scripts/ change) |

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
- **Related target files**: `tools/fill_affected_areas.py`
