## Goal
- Name the new option on both tool rows and the newly exposed column on the shared-parser row of
  `tools/TOOL_DESCRIPTIONS.md` (REQ-008; AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: catalog rows 100 (`_workitem_markdown.py`), 140 and 379 (`finalize_plan.py`), 152 and 388
  (`check_plan_target_overlaps.py`).
- Out of scope: every other catalog row, the weak-verb prose count on line 5, the generated blocks, and the tool
  implementations (rows 1, 3, 5).

## Assumptions
- The sync check compares the catalog against the live directory, so the row text must match the implemented behavior
  at the time the check runs; extend the rows in the same change as the implementations.
- Cross-plan overlap on this file with the testref001 and testhost001 Plans is compatible: those Plans add a new tool
  row each and reconcile the weak-verb prose count on line 5, while this Plan extends existing rows and writes no
  prose count; re-read the file immediately before editing and keep the edits to the five named rows. Whichever lands
  second must re-read the file.
- The Plan's own row numbers are the ones measured at the recorded revision; re-read the file before editing because
  a catalog change by another Plan can shift row positions.

## Design decisions
- One clause per added fact, in each row's existing style, and no change history in the rows.

## Alternatives considered
- Naming the option only on the overlap tool's row: rejected, `finalize_plan.py`'s row and its post-freeze
  description both document what the runner forwards, and AC-7 requires both.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
- Row 100: name the `Reason for Modification` column among the columns `target_rows()` resolves, matching the field
  row 1 adds.
- Rows 140 and 379: name `--show-rows` as a `finalize_plan.py` option and state that the post-freeze stage passes it
  to the overlap tool only when the flag is set.
- Rows 152 and 388: name `--show-rows` as a `check_plan_target_overlaps.py` option, state that it prints each
  overlapping Plan's `Change Responsibility` and `Reason for Modification` cells in text mode only, and that the
  default output and the JSON and CSV formats are unchanged.
- Change nothing in the other rows and keep the generated blocks untouched.

### Method
- Re-read the file immediately before editing, then extend each named row in place.

### Details
- The rows are the ones `check_tool_descriptions_sync.py` compares; run the check after the implementations land so
  the text and the behavior agree.

## Compatibility considerations
- `rules/tool-gates.md` requires the catalog row and the tool to change in the same change, so this row's steps run
  after rows 1, 3, and 5 land.
- No document cites the catalog by line number in this change, so no citation moves.

## Security considerations
- N/A: catalog text.

## Rollback considerations
- Revert the commit; the rows then document options and a column the tools do not implement, which the sync check
  reports.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The five rows name the option on both tools and the exposed column, and the sync check passes.

## Out of Scope
- The tool implementations and any prose count in the catalog header.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read the catalog and extend the five named rows | Pending | — | — | |
| 2 | Run `check_tool_descriptions_sync.py` and the validation gates | Pending | — | — | |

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
- **Requirement ID**: `REQ-008` (the catalog names the option on both tools and the exposed column)
- **Source issue**: issues/20261211-104225_ovlap001_show-overlap-row-details.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-192638_ovlap001_show-overlap-row-details.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-020357
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
