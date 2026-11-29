## Goal
- Update both `append_plan_work_items.py` rows of `tools/TOOL_DESCRIPTIONS.md` to the release-unit and earlier-pass behavior (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/TOOL_DESCRIPTIONS.md` only.

## Assumptions
- Row 1 (the tool) is implemented first. The two rows are the inventory row and the Work Items row; `rg -n '^\| `append_plan_work_items.py`' tools/TOOL_DESCRIPTIONS.md` finds exactly those two.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 15 unchanged, 0 changed); the Plan's stale line citations of the tool were corrected in Step 3a (`DOC_RELEASE_UNIT_RE` at `:43-45`, `PATH_RE` at `:46`, uncovered-row handling at `:187-206`).
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan edits only the two `append_plan_work_items.py` rows, a compatible overlap.

## Design decisions
- Edit only the phrases below; keep the flowopt003 sentence about the workflow Step 4 and the command cell.

## Alternatives considered
N/A: wording-only change.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
Edit the two table rows in place.

### Method
Use Edit with the exact old phrase of each row.

### Details
- Inventory row: replace `and the phase each document names against the phases that cite its row` with `and the release unit each document names against the Plan's `### Release units``.
- Work Items row: replace `and each document's `Release unit` phase among the phases that cite its row. Then prints` with `and each document's `Release unit` against the Plan's `### Release units` (a named unit must be declared and cite the row in one of its phases; `N/A` needs the row's phases outside every unit); a row already covered by an earlier document of the same Plan (`implementations/` or `implementations/done/`, same `Source plan` file name) is skipped. Then prints`.
- Work Items row: replace ``workflow-edge.md` lists the checks it lacks and its known refusals.` with `` `workflow-edge.md` lists the checks it lacks.` ``.

## Compatibility considerations
N/A: documentation text; no consumer parses these phrases (`check_tool_descriptions_sync.py` reads the tool-name column).

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`.

## Completion criteria
Both rows describe the new behavior and the sync checker exits 0.

## Out of Scope
- Adjacent rows (parallel Plans adrr009 and adrr011 edit other rows of this file).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the three phrases in the two rows | Completed | 20261129-095500 | 20261129-095500 | Changed tools/TOOL_DESCRIPTIONS.md |
| 2 | Run `tools/check_tool_descriptions_sync.py` | Completed | 20261129-095500 | 20261129-095500 | check_tool_descriptions_sync passes |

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
- **Requirement ID**: `REQ-005` (update the two tool rows)
- **Source issue**: issues/20261129-084626_flowopt014_append-work-items-current-formats.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-092431_flowopt014_append-work-items-current-formats.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-092933
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
