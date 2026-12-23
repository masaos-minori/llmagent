## Goal
`view_workitem.py order` prints the covering document per target row and checks a work list against the row order (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `tools/view_workitem.py`.
- Out of scope: Generating work lists, execution-time enforcement, the sibling resolution of `detect_stale_references.py`.

## Assumptions
- A procedure's first `Related target files` path covers its row and later paths are companions.
- A procedure's `seq` (file name) equals its row position; the work order is the row order.
- The order line is informational; the exit code stays 0.
- Process note: this document was written after the change was applied, so it records what was done.
- Overlap judgment (Step 8b of the Plan): `tools/TOOL_DESCRIPTIONS.md` is shared with the wf001 and wf002 Plans; compatible (different rows).

## Design decisions
- Reuse `order_procedures`; only the directory scan widens (`implementations/done/`) when `--rows` or `--work-list` is given, so the default output is unchanged.

## Alternatives considered
Rejected: a new tool (the viewer already owns procedures-of-one-Plan in order).

## Implementation
### Target file
`tools/view_workitem.py`

### Procedure
Add `--rows` and `--work-list PATH...` to `order`; add `_row_report`, `_order_lines`, and `_listed_targets`; extend `_print_order` and `cmd_order`.

### Method
Edit `tools/view_workitem.py` (module docstring included).

### Details
- `_row_report(plan_text, entries, root)`: per `target_rows` row: the covering document(s), `companion of row N`, or `uncovered`.
- `_order_lines(entries, work_list)`: one line per listed pair with `first.seq > second.seq`; an unknown path warns on stderr.
- JSON: `rows` and `order` keys only when the option is given.

### Companion test files
- `tests/tools/test_view_workitem.py`
  - Procedure: Add a Plan fixture with a target table and procedures (one under `done/`); test the row mapping, an in-order and a swapped work list, JSON keys, and the unchanged default.
  - Validation: `uv run pytest tests/tools/test_view_workitem.py`: all pass.

## Compatibility considerations
Without the options the output is unchanged.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_view_workitem.py`: all pass.
- `uv run python tools/view_workitem.py order plans/done/20261222-190958_crawlrev005_file-url-predicate-residue.md --rows`: row 6 is `companion of row 1`.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`, `AC-3`: row mapping, work-list order lines, JSON form.

## Out of Scope
- Generating work lists, execution-time enforcement, the sibling resolution of `detect_stale_references.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-101909 | 20261223-101909 | Implemented; gates pass |
| 2 | Add or update tests per the companion test file | Completed | 20261223-101909 | 20261223-101909 | Implemented; gates pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-101909 | 20261223-101909 | Implemented; gates pass |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261223-093124_wf004_plan-row-mapping-order.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-100301_wf004_plan-row-mapping-order.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-101716
- **Related target files**: `tools/view_workitem.py`, `tests/tools/test_view_workitem.py`
