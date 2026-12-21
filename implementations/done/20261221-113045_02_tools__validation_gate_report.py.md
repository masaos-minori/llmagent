## Goal

- Add the optional deleted-path count to `tools/_validation_gate_report.py`'s `render_summary` so the fast-mode summary prints it next to the changed-file count, with default rendering unchanged when the count is absent (Plan REQ-003, AC-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Verified at HEAD `d4342e9ef`: `render_summary` is defined at `tools/_validation_gate_report.py:101` with parameters `results, changed, mode, base, verbose, failures_only`; the two header printers that print `changed files: {len(changed)}` are `_print_header` at `:38` (print at `:43`) and `_print_count_header` at `:62` (print at `:65`).
- The overlap report against the other Frozen Plans finds no shared target file for this Plan (`tools/check_plan_target_overlaps.py` run at Step 2 of this cycle).
- The runner row document passes the count from its `main`; until that call is updated, every existing call renders exactly as today (the parameter defaults to absent).

## Design decisions

- Optional trailing parameter (`deleted_count: int | None = None`) on `render_summary` and on the two header printers, not a changed-list inspection inside the report: the report module has no existence knowledge, and the count decision belongs to the runner (Plan Design, runner row document step 2).
- Omit the deleted count text entirely when the parameter is `None` so the existing `render_summary` test cases (extended by the tests row document) keep their current expectations for absent-count calls.

## Alternatives considered

- Derive the count inside `render_summary` by testing existence of each changed path: rejected — it puts filesystem state knowledge into a pure rendering module and changes behavior of existing calls.

## Implementation
### Target file
`tools/_validation_gate_report.py`

### Procedure
1. Add `deleted_count: int | None = None` as a trailing keyword parameter to `render_summary` at `tools/_validation_gate_report.py:101` and to `_print_header` (line 38) and `_print_count_header` (line 62), and thread it from `render_summary` to both printers.
2. In both header print statements (line 43 and line 65), append `", deleted files: {deleted_count}"` to the `changed files: {len(changed)}` fragment only when `deleted_count` is not `None`.

### Method
- No other rendering (rows, failures-only path, `_changed_line`) changes: the count joins the single header line the runners already print.

### Details
- The header fragments today read `Validation gates — mode: {mode}, base: {base}, changed files: {len(changed)}` at line 43 and line 65; the count appears after `changed files: N` so both summary shapes stay on one line.
- `_render_failures_only` (line 70) reaches the header through `_print_count_header`; threading the parameter keeps the failures-only shape consistent.

## Compatibility considerations

- Existing callers pass at most six positional arguments; a trailing optional parameter keeps every current call valid (AC-004 default case). The companion runner call site is updated in the runner row document.

## Security considerations

- N/A: summary rendering change; no secrets, network, or production access.

## Rollback considerations

- `git revert` of the implementing commit restores the module.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/_validation_gate_report.py` | Unit (via the tests row document) | `uv run pytest tests/tools/test_run_validation_gates.py -m "not integration and not production_paths_allowed"` | Extended `render_summary` cases show the count and the unchanged default rendering |

## Completion criteria

- `render_summary` with a count prints `changed files: N, deleted files: M`; with no count its output is byte-identical to today; the extended test cases pass (Plan AC-004).

## Out of Scope

- Computing the deleted count and passing it (the runner row document). The new and extended test cases (the tests row document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261221-151144 | 20261221-151144 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261221-151144 | 20261221-151144 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-151144 | 20261221-151144 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261221-151144 | 20261221-151144 |  |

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
- **Requirement ID**: REQ-003 (deleted count in the summary)
- **Source issue**: issues/20261220-122354_gatesdel001_gates-skip-deletions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-073836_gatesdel001_gates-skip-deletions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-113045
- **Related target files**: `tools/_validation_gate_report.py`
