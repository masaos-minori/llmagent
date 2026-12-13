## Goal
- Add the `--show-rows` option to `tools/check_plan_target_overlaps.py` and print each overlapping Plan's row cells
  for the shared file in text mode, so the Step 8b judgment reads them from the report (REQ-002, REQ-003, REQ-004,
  REQ-005; AC-2, AC-3, AC-4).

## Scope
**Release unit**: red tests, shared field, and option

- In scope: the option in `build_arg_parser()` (`tools/check_plan_target_overlaps.py`:178-200), the `collect_row_cells()`
  cells lookup, and the indented print path of `render_text()` (154-160).
- Out of scope: `render_json()` (162) and `render_csv()` (168), the three-key finding shape of `make_finding()` (98),
  the exit-code contract (`main()` 202-222, always 0), the `detail` string, and the shared parser (row 1).

## Assumptions
- The cells come from the fields row 1 exposes: `responsibility` already exists on `TargetRow` and `reason` is added
  there, so the tool reads cells through `target_rows()` and does not parse the table itself.
- `extract_target_file_rows()` (71-77) currently returns paths only; the row cells are carried as a separate lookup
  built when the option is set, so `render_json()` and `render_csv()` see only the three keys and stay byte-identical
  (the Plan's Design contract).
- `main()` is report-only and returns 0 in every case, so the option cannot change the exit code; the pinned exit-code
  tests stay green.
- The `plan-target-overlaps` hook (`rules/tool-gates.md` row 63) runs the tool with default arguments, so the default
  text output must stay byte-identical to today's.
- Module size is 7758 B against `DEFAULT_LIMIT` 32768 B (`tools/check_module_size.py`:43) with no baseline row;
  radon max B (7) at `find_cross_plan_target_overlaps()` and `main()`, A (3) at `render_text()`, so the print path
  keeps every function below the B threshold when the lookup is a small helper rather than extra branching inside the
  renderer.

## Design decisions
- The finding dict keeps the same three keys; the cells travel in a separate lookup keyed by the plan path and the
  shared file, so the machine formats are untouched (UNK-02, text-mode-only scope adopted by the Plan).
- The indented lines follow the finding in sorted plan order, the same order `find_cross_plan_target_overlaps()`
  already sorts for the `detail` string, so the printed order matches the named list.

## Alternatives considered
- Printing the cells inside `detail`: rejected, `test_default_run_is_unchanged_without_plan`
  (`tests/tools/test_check_plan_target_overlaps.py`:207) pins today's output byte-for-byte and the Plan keeps `detail`
  unchanged.

## Implementation
### Target file
`tools/check_plan_target_overlaps.py`

### Procedure
- Add `--show-rows` to `build_arg_parser()`, default off.
- `PlanDocument` gains a `rows` field (`list[TargetRow]`, empty default) filled by `discover_plan_documents()` from
  `target_rows()`, so the cells are available without re-parsing; the `rows` default keeps the
  `compute_plan_dependency_order.py` construction site unchanged.
- Read the flag in `main()`: a `collect_row_cells()` helper builds the `(plan rel_path, file) -> (responsibility,
  reason)` lookup for each run when the flag is set, and `render_text()` gains an optional `row_cells` argument. The
  flag is not passed into `find_cross_plan_target_overlaps()`: its list-of-findings return shape and three-key finding
  dicts are pinned by the existing tests, which the Plan keeps unchanged.
- In `render_text()`, when cells are provided, print them as indented lines under each finding in the detail's
  already-sorted plan order; without them the output is byte-identical to today's, including the total line.
- Read the cells through the returned `TargetRow` fields; do not resolve the header or the template position in this
  module.
- Keep `render_json()` and `render_csv()` unchanged, keep `detail` unchanged, and keep the exit codes as `main()`
  derives them.

### Method
- One helper for the cells lookup, so `find_cross_plan_target_overlaps()` stays at its current complexity and the
  renderer gains only the print path.

### Details
- The cells print for the row of the shared file only, in the finding's already-sorted plan order; a plan row without
  a reason cell prints the empty string from the default.

## Compatibility considerations
- `finalize_plan.py --stage post-freeze` invokes the tool with the pinned call tuple; the option reaches it only when
  the flag is set (row 5 of this Plan), so the hook and the default runner output are unchanged.
- `tests/tools/test_check_plan_target_overlaps.py` format tests at 138 pin the JSON and CSV shapes; they pass
  unchanged.
- `tools/TOOL_DESCRIPTIONS.md` row 389 must name the option in the same change (row 7 of this Plan).

## Security considerations
- N/A: a read-only report printer; no path, service, or configuration surface changes. `bandit` stays clean.

## Rollback considerations
- Revert the commit; the tool prints findings only again, which is the behavior this change adds the lookup for.

## Validation plan
- `uv run ruff format tools/check_plan_target_overlaps.py`, `uv run ruff check tools/check_plan_target_overlaps.py --fix`,
  `uv run mypy tools/check_plan_target_overlaps.py`, `uv run bandit tools/check_plan_target_overlaps.py`
- `uv run pytest tests/tools/test_check_plan_target_overlaps.py` — red before this change and green after it
- Mutation check: revert the print path and confirm the two-Plan test fails
- Coverage: `uv run pytest tests/tools/ --cov=tools --cov-report=term` (the option branch moves from uncovered to
  covered, 97% before the change) and `uv run diff-cover coverage.xml --compare-branch=HEAD --fail-under=90`
- Live data smoke run: `uv run python tools/check_plan_target_overlaps.py` then
  `uv run python tools/check_plan_target_overlaps.py --show-rows` — first run byte-identical to today's, exit 0;
  second run prints the current overlaps with both cells per shared file, exit 0; recorded with the commands and the
  exit codes
- `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py`

## Completion criteria
- `--show-rows` prints the two cells per overlapping Plan in text mode, the default output and both machine formats
  are byte-identical, `detail` is unchanged, the tool stays report-only, and the tests pass.

## Out of Scope
- Printing the cells in JSON or CSV, and judging the overlap automatically.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the option, the cells lookup, and the text-mode print path | Completed | 2026-12-13 | 2026-12-13 | `collect_row_cells()` helper + `PlanDocument.rows` (defaulted, keeps `compute_plan_dependency_order.py` unchanged); flag read in `main()` |
| 2 | Run the tool sequence, the mutation check, coverage, and the live smoke runs | Completed | 2026-12-13 | 2026-12-13 | 13 passed; ruff/mypy/bandit clean; mutation (`if False` on the print path) -> only the two new tests fail; diff-cover 100%; live runs: default and `--show-rows` both exit 0, `--show-rows` prints both cells for the current 1 finding |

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
- **Requirement ID**: `REQ-002` (`--show-rows`, default off), `REQ-003` (the two cells printed in text mode),
  `REQ-004` (byte-identical default and machine formats), `REQ-005` (report-only, exit 0)
- **Source issue**: issues/20261211-104225_ovlap001_show-overlap-row-details.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-192638_ovlap001_show-overlap-row-details.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-020357
- **Related target files**: `tools/check_plan_target_overlaps.py`
