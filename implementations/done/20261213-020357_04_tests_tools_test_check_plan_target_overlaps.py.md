## Goal
- Add the fixture tests that are red before the source change: the two-Plan shared-file test asserting the printed
  cells with `--show-rows`, and the byte-identical comparison with and without the option in all three formats
  (REQ-003, REQ-004, REQ-007; AC-2, AC-3, AC-6).

## Scope
**Release unit**: red tests, shared field, and option

- In scope: `tests/tools/test_check_plan_target_overlaps.py` — the new tests in the cross-plan overlap class.
- Out of Scope: the 11 existing tests, the live `plans/` tree, and the tool implementation (row 3).

## Assumptions
- The fixture `_plan_text()` at 19-36 already carries a `Reason for Modification` cell, so the new test asserts the
  printed cell with two plan fixtures and one shared file path, without a new fixture.
- `test_default_run_is_unchanged_without_plan` at 207 pins today's text output and stays green; the byte-identical
  test added here compares the with-and-without output in text, JSON, and CSV, so the existing test is extended or
  forms a new test without changing its existing assertions.
- The tests use the file's `tmp_path` and monkeypatched `ROOT_DIR` pattern, not the live corpus, so they do not
  depend on the current plan set.
- The tests are red before row 3 lands because the option and the print path do not exist; the red result is recorded
  with the command and the exit code.

## Design decisions
- Assert the exit code in the same test group, since the report-only posture is part of the contract the option
  could otherwise break.

## Alternatives considered
- Reusing the live `plans/` corpus for the two-Plan case: rejected, the plan corpus changes with every cycle, so a
  fixture-based assertion is the deterministic form.

## Implementation
### Target file
`tests/tools/test_check_plan_target_overlaps.py`

### Procedure
- Add `test_show_rows_prints_the_two_cells_per_overlapping_plan` (new): write two plan fixtures through `_plan_text()`
  sharing one file path, run with `--show-rows` on, and assert both rows' `Change Responsibility` and
  `Reason for Modification` cells appear as indented lines under the finding.
- Add `test_show_rows_keeps_default_and_machine_formats_byte_identical` (new): run the same fixtures with and without
  the option and compare the text, JSON, and CSV output byte-for-byte; `detail` is unchanged in both runs.
- Add the exit-code assertion for the tool with and without the option, both 0.
- Keep every existing test unchanged, including `test_default_run_is_unchanged_without_plan` and the format test.

### Method
- One fixture pair reused by both new tests, following the file's existing helper style.

### Details
- The recorded red run is `uv run pytest tests/tools/test_check_plan_target_overlaps.py -q` before row 3 lands.

## Compatibility considerations
- The class at 38 is `TestCrossPlanTargetOverlap`; the new tests are placed there so the shared-file setup is reused.
- The tests call the tool through the file's existing runner helper, so no new entry point is exercised.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- Revert the commit; the tests return to the red state, which is the state the release unit exists to leave.

## Validation plan
- `uv run pytest tests/tools/test_check_plan_target_overlaps.py` — red before row 3, green after it
- Mutation check: revert the print path, then this module's new test fails
- `uv run ruff check tests/tools/test_check_plan_target_overlaps.py`, `uv run mypy tests/tools/test_check_plan_target_overlaps.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The two new tests exist, are red before row 3 and green after it, and the 11 existing tests still pass.

## Out of Scope
- The tool implementation and the live smoke run (row 3 and the Plan's Phase 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two tests and record the red results against the unfixed tool | Completed | 2026-12-13 | 2026-12-13 | Red run: `uv run pytest tests/tools/test_check_plan_target_overlaps.py -q` exit 1, 2 failed (argparse "unrecognized arguments: --show-rows"), 11 passed |
| 2 | Re-run the module after row 3 lands and run the mutation check | Completed | 2026-12-13 | 2026-12-13 | Green: 13 passed; mutation (print path reverted) -> only these two tests fail; a Draft fixture was added to the shared setup to cover the frozen-only guard, asserting its cell is not printed |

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
- **Requirement ID**: `REQ-003` (the printed cells pinned by the two-Plan test), `REQ-004` (the byte-identical
  comparison), `REQ-007` (red-before/green-after tests)
- **Source issue**: issues/20261211-104225_ovlap001_show-overlap-row-details.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-192638_ovlap001_show-overlap-row-details.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-020357
- **Related target files**: `tests/tools/test_check_plan_target_overlaps.py`
