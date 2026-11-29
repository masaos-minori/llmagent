## Goal
- Update both `check_plan_target_rows.py` rows (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/TOOL_DESCRIPTIONS.md` only.

## Assumptions
- Row 1 is implemented first. The rows are the inventory row (starts `| check_plan_target_rows.py | Work item |`) and the description row (starts `| check_plan_target_rows.py | one Plan file under plans/ |`).
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 8 unchanged, 0 changed); the cited lines were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- Add the per-row lines and the 1-indexed seq to the description row, and a short phrase to the inventory row.

## Alternatives considered
N/A: wording-only change.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
Two Edits.

### Method
Use Edit with the exact old phrases.

### Details
- Description row (starts `| check_plan_target_rows.py | one Plan file under plans/ |`): replace `reports, per row, its `seq`, path, and `Related Tests` cell;` with `prints one `row {seq} {path} | tests: ...` line per row (`seq` is the 1-indexed row position, the same as a procedure's `seq`; the test cell is split on `,` and `;`) and reports`.
- Inventory row (starts `| check_plan_target_rows.py | Work item |`): replace `reports a Plan's `Implementation Target Files` companion test rows` with `lists a Plan's `Implementation Target Files` rows (1-indexed `seq`), reports its companion test rows`.

## Compatibility considerations
N/A: documentation text.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`.

## Completion criteria
Both rows describe the per-row lines and the 1-indexed seq and the sync checker exits 0.

## Out of Scope
- Other rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the two rows | Completed | 20261129-143500 | 20261129-143500 | Updated the two check_plan_target_rows.py rows (per-row lines, 1-indexed seq); the per-row sample avoids a pipe inside the table cell |
| 2 | Run `tools/check_tool_descriptions_sync.py` | Completed | 20261129-143500 | 20261129-143500 | check_tool_descriptions_sync passes |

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
- **Requirement ID**: `REQ-006` (the two rows)
- **Source issue**: issues/20261129-101701_flowopt016_plan-target-rows-backticks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-131627_flowopt016_plan-target-rows-backticks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-140147
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
